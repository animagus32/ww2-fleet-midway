import {angleDelta, hullOffset} from './fleet-motion.mjs';

// Each board-game salvo draws from a per-match seed. A replay can derive the
// same response without calling the browser RNG or depending on render order.
function roll(seed, salvo) {
    let value = seed^Math.imul(salvo,0x9e3779b9);
    value = Math.imul(value^(value>>>16),0x21f0aaad);
    value = Math.imul(value^(value>>>15),0x735a2d97);
    return ((value^(value>>>15))>>>0)/0x100000000;
}

export function scheduleEvasion(shot, target, seed) {
    if (!shot.surfaceTarget || shot.kind !== 'torpedo') return;
    const underway = Math.max(0,target.sailSpeed)/target.speed;
    const alertness = .40+.42*(target.speed-.38)/.26+.11*underway;
    if (roll(seed,shot.id) >= alertness) return;
    const wakeAt = shot.time+shot.entryDelay+(shot.impactDelay-shot.entryDelay)*shot.wakeStart;
    const delay = .22+.52*roll(seed^0x5d31f0e9,shot.id);
    shot.evadeAt = wakeAt+delay;
}

export function updateEvasion(ship, hits, time) {
    const active = ship.evasion;
    if (active && time < active.until) return;
    const incoming = hits.reduce((earliest, shot) => {
        const arrival = shot.time+shot.impactDelay;
        if (shot.to !== ship.id || shot.outcome !== 'pending' || !(time >= shot.evadeAt) || arrival-time < .24) return earliest;
        return !earliest || arrival < earliest.time+earliest.impactDelay ? shot : earliest;
    },null);
    if (!incoming) {
        delete ship.evasion;
        return;
    }
    const {across} = hullOffset(ship,incoming.toPoint.x,incoming.toPoint.y);
    const direction = across > 0 ? -1 : 1;
    ship.evasion = {id:incoming.id,from:time,heading:ship.heading,
        course:angleDelta(ship.heading+direction*.78),until:incoming.time+incoming.impactDelay+.6};
}

export function completedEvasion(ship, shot, pose) {
    return ship.evasion?.id === shot.id && Math.abs(angleDelta(pose.heading-ship.evasion.heading)) > .035;
}
