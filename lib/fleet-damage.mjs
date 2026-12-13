import {displayLength, hullOffset, WORLD_SCALE} from './fleet-motion.mjs';

export const SHIP_SINK_TIME = 6;
export const SINK_DESCENT_START = .41;
export const WRECK_DRIFT_TIME = 3;
export const MAX_HULL_CUTS = 12;
export const DAMAGE_LABELS = ['', '受损', '中度受损', '重度受损'];
const cap = value => Math.max(0, Math.min(1, value));
const smooth = value => { const t = cap(value); return t*t*(3-2*t); };

export function recordShipDamage(ship, pose, hit, time) {
    if (hit.surfaceTarget === false || (hit.outcome && hit.outcome !== 'hit')) return;
    const offset = hullOffset(pose, hit.toPoint.x, hit.toPoint.y);
    const along = offset.along*WORLD_SCALE, across = offset.across*WORLD_SCALE;
    const length = displayLength(ship);
    const damage = ship.damage ??= {marks:[]};
    const {marks} = damage;
    let mark;
    const shell = hit.kind === 'shell';
    const airStrike = hit.outcome === 'hit' && (hit.kind === 'bomb' ||
        (hit.kind === 'burst' && hit.fixedGun) || (hit.kind === 'torpedo' && hit.model === 'devastator'));
    if (shell || airStrike) {
        // Only merge like marks. A scuff on deck must never grow into a hole in the side.
        const height = hit.toPoint.z*WORLD_SCALE;
        let gap = length*(hit.kind === 'burst' ? .023 : .042), cuts = 0;
        for (const spot of marks) {
            if (spot.shell || (spot.airStrike && !spot.dent)) cuts++;
            if (shell ? !spot.shell : spot.airStrike !== hit.kind) continue;
            const distance = Math.hypot(spot.along-along,spot.across-across,shell ? spot.height-height : 0);
            if (distance < gap && spot.across*across >= 0) { mark = spot; gap = distance; }
        }
        if (!mark && (airStrike || cuts < MAX_HULL_CUTS)) {
            mark = {along,across,height,times:[]};
            if (shell) mark.shell = true;
            else {
                mark.airStrike = hit.kind;
                mark.waterline = hit.kind === 'torpedo';
                // Shallow dents have their own geometry and need no shader cut.
                mark.dent = hit.kind === 'burst' || cuts >= MAX_HULL_CUTS;
            }
            marks.push(mark);
        }
        hit.hullContact = {index:marks.indexOf(mark),x:pose.x,y:pose.y,heading:pose.heading};
        if (airStrike) hit.hullContact.airStrike = hit.kind;
    } else {
        const zone = along < -.15*length ? 0 : along > .15*length ? 2 : 1;
        mark = marks.find(spot => spot.zone === zone);
        if (!mark) {
            mark = {along,across,zone,waterline:hit.kind === 'torpedo',times:[]};
            marks.push(mark);
        }
    }
    if (mark && mark.times.length < 4) mark.times.push(time);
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
    if (ship.model === 'sub' && (level || sinking)) {
        // Settle lower as the casing floods. The bow dips first, then the sail slips under.
        const settle = time >= damage.smokeAt ? smooth((time-damage.smokeAt)/4) : 0;
        const list = level === 3 ? smooth((time-damage.listAt)/4) : 0;
        const descent = smooth(progress);
        return {
            level, sinking, progress, descent,
            flooding:smooth(progress/.42)*smooth((1-progress)/.22),
            roll:(damage.listSide || 1)*(.09*list+.16*descent),
            pitch:-.014*list-.092*smooth(progress/.64),
            drop:displayLength(ship)*(.006*settle+.007*list+.022*smooth(progress/.55)+.145*progress**3),
        };
    }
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
