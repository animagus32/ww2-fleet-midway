import {onDeck} from './fleet-deck.mjs';
import {angleDelta, hullOffset, isAir} from './fleet-motion.mjs';

export const airEvading = plane => plane.dogfight?.stage === 'break';
export const canDogfight = plane =>
    isAir(plane) && plane.hp > 0 && !plane.launch && !plane.entry && !plane.resupply &&
    !onDeck(plane) && plane.phase !== 'offboard';

export function tailThreats(live) {
    const planes = live.filter(canDogfight);
    const armed = planes.filter(plane => plane.ammo.burst > 0 && !plane.pass && !airEvading(plane));
    const threats = new Map();
    // Sample all pursuits before any aircraft moves, regardless of roster order.
    for (const plane of planes) {
        let closest = Infinity;
        for (const enemy of armed) {
            if (enemy.side === plane.side) continue;
            const {along, across} = hullOffset(plane,enemy.x,enemy.y);
            const range = Math.hypot(along,across);
            if (along > -.75 || Math.abs(across) > -along*.65 || range > enemy.reach+2 ||
                Math.abs(angleDelta(plane.heading-enemy.heading)) > .7) continue;
            const bearing = Math.atan2(plane.y-enemy.y,plane.x-enemy.x);
            const elevation = Math.atan2(plane.altitude-enemy.altitude,range);
            if (Math.abs(angleDelta(bearing-enemy.heading)) > .34 || Math.abs(elevation-enemy.pitch) > .32) continue;
            if (range < closest || (range === closest && enemy.id < threats.get(plane.id).id)) {
                closest = range;
                threats.set(plane.id,{id:enemy.id,across,altitude:enemy.altitude});
            }
        }
    }
    return threats;
}

function breakAway(plane, threat, time) {
    const dive = plane.altitude > 2.4 && (plane.variation > .5 || threat.altitude > plane.altitude+.25);
    const turn = dive ? 1.12 : 1.82;
    const bankSide = Math.sign(plane.bank) || (plane.variation > .5 ? 1 : -1);
    const hand = Math.abs(threat.across) < .55 ? bankSide : -Math.sign(threat.across);
    const preferred = plane.heading+hand*turn, alternate = plane.heading-hand*turn;
    const room = course => {
        const x = plane.x+Math.cos(course)*5, y = plane.y+Math.sin(course)*5;
        return Math.min(x,100-x,y,64-y);
    };
    const clearance = room(preferred);
    const course = clearance < 4 && room(alternate) > clearance ? alternate : preferred;
    plane.dogfight = {stage:'break',pursuer:threat.id,dive,course,until:time+(dive ? 1.6 : 1.9),
        vertical:plane.dogfight?.vertical ?? Math.tan(plane.pitch)*plane.speed};
    delete plane.tailWarning;
    delete plane.gunBreak;
    // An attack aircraft can disengage before it has dropped its payload.
    if (plane.pass && !plane.pass.released) plane.pass = null;
}

export function respondToTail(plane, threat, time) {
    const fight = plane.dogfight;
    if (airEvading(plane)) {
        if (time < fight.until-1e-9) return;
        if (threat) {
            breakAway(plane,threat,time);
            return;
        }
        fight.stage = 'counter';
        fight.until = time+4.5;
    } else if (fight && time >= fight.until) {
        delete plane.dogfight;
    }
    if (!threat || plane.pass?.released) {
        delete plane.tailWarning;
        return;
    }
    if (plane.tailWarning?.pursuer !== threat.id) plane.tailWarning = {pursuer:threat.id,from:time};
    if (time-plane.tailWarning.from >= .2-1e-9) breakAway(plane,threat,time);
}
