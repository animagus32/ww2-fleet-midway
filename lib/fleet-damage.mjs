import {displayLength, hullOffset, WORLD_SCALE} from './fleet-motion.mjs';

export const SHIP_SINK_TIME = 6;
export const SINK_DESCENT_START = .41;
export const WRECK_DRIFT_TIME = 3;
export const DAMAGE_LABELS = ['', '受损', '中度受损', '重度受损'];
const cap = value => Math.max(0, Math.min(1, value));
const smooth = value => { const t = cap(value); return t*t*(3-2*t); };

export function recordShipDamage(ship, pose, hit, time) {
    const {along, across} = hullOffset(pose, hit.toPoint.x, hit.toPoint.y);
    const length = displayLength(ship);
    const zone = along*WORLD_SCALE < -.15*length ? 0 : along*WORLD_SCALE > .15*length ? 2 : 1;
    const damage = ship.damage ??= {marks:[]};
    let mark = damage.marks[zone];
    if (!mark) {
        mark = {along:along*WORLD_SCALE, across:across*WORLD_SCALE, waterline:hit.kind === 'torpedo', times:[]};
        damage.marks[zone] = mark;
    }
    if (mark.times.length < 4) mark.times.push(time);
    if (ship.hp <= ship.maxHp*.5) damage.smokeAt ??= time;
    if (ship.hp <= ship.maxHp*.25 && damage.listAt === undefined) {
        damage.listAt = time;
        damage.listSide = Math.sign(across) || 1;
    }
    if (!ship.hp) damage.sinkAt = time;
}

export function shipDamageAt(ship, time) {
    const damage = ship.damage;
    const level = !damage ? 0 : time >= damage.listAt ? 3 : time >= damage.smokeAt ? 2 :
        damage.marks.some(mark => time >= mark.times[0]) ? 1 : 0;
    const sinking = time >= damage?.sinkAt;
    const progress = sinking ? cap((time-damage.sinkAt)/SHIP_SINK_TIME) : 0;
    const descent = cap((progress-SINK_DESCENT_START)/(1-SINK_DESCENT_START));
    const flooding = cap(descent*3.4)*cap((1-progress)/.17);
    const list = level === 3 ? .15*smooth((time-damage.listAt)/3) : 0;
    return {
        level, sinking, progress, descent, flooding,
        roll:(damage?.listSide || 1)*(list+.74*smooth(progress/.72)),
        pitch:-.16*smooth(progress),
        drop:displayLength(ship)*.45*smooth(descent)**1.35,
    };
}

export function wreckEffectsUntil(ship) {
    return ship.damage?.sinkAt === undefined ? (ship.submergedAt || 0) :
        ship.damage.sinkAt + SHIP_SINK_TIME + WRECK_DRIFT_TIME;
}
