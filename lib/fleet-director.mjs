import {isAir} from './fleet-motion.mjs';

// Shots belong to the recording, never to the simulation. Generate them even
// in chart view so opening the director halfway through gives the same cut.
export const SHOT_LABELS = {
    launch:'甲板放飞', duel:'空中交锋', dive:'俯冲进场', skim:'掠海进场', landing:'归航着舰',
    impact:'舰体受损', fall:'飞机坠落', sink:'舰船沉没', fleet:'舰队全景',
};

export function recordShot(shots, game) {
    const {time, units} = game;
    const last = shots.at(-1);
    const age = last ? time-last.time : Infinity;
    const focus = units.find(u => u.id === last?.id);
    // Hold the full fall or sinking sequence, including the splash. Only a
    // newly lost flagship can interrupt it.
    const terminal = units.filter(u => !u.hp && u.submergedAt > time &&
        (u.damage?.sinkAt ?? u.airDamage?.fallAt) > (last?.time ?? -1) &&
        (age >= 1.5 || u === focus || !isAir(u)))
        .sort((a,b) => a.slot-b.slot)[0];
    if (last?.until > time && terminal?.slot !== 0) return;
    if (terminal) {
        shots.push({time,id:terminal.id,side:terminal.side,kind:isAir(terminal) ? 'fall' : 'sink',
            across:terminal.damage?.listSide ?? terminal.airDamage?.marks.at(-1)?.across,
            until:terminal.submergedAt+.55});
        return;
    }
    const valid = focus?.hp && focus.phase !== 'offboard';
    if (valid && age < 4-1e-8) return;
    let best, score = -Infinity;
    function offer(unit, kind, weight, target, mark) {
        if (!unit?.hp || unit.phase === 'offboard') return;
        if (last?.kind === kind && (kind !== 'fleet' || last.id === unit.id)) return;
        const previous = shots.at(-2);
        if (kind === 'impact' && previous?.kind === kind && time-previous.time < 12) return;
        const repeat = previous?.kind === kind && previous.side === unit.side;
        const value = weight + (last && unit.side !== focus?.side ? 1 : 0) - (repeat ? 2 : 0);
        if (value <= score) return;
        score = value;
        best = {time,id:unit.id,side:unit.side,kind};
        if (target) {
            const other = units.find(o => o.id === target);
            if (other) {
                best.target = target;
                // Keep a stable viewing axis even if the two aircraft cross.
                best.bearing = Math.atan2(other.y-unit.y,other.x-unit.x);
            }
        }
        if (mark) {
            best.across = mark.across;
            best.along = mark.along;
            best.height = mark.height;
        }
    }
    for (const hit of game.hits) {
        if (!(hit.hullContact?.index >= 0) || time-hit.time-hit.impactDelay > .45) continue;
        const ship = units.find(u => u.id === hit.to);
        const mark = ship?.damage?.marks[hit.hullContact.index];
        if (mark && time >= mark.times[0]) offer(ship,'impact',ship.slot ? 8 : 10,null,mark);
    }
    for (const u of units) {
        if (!u.hp) continue;
        if (u.slot === 0) {
            const escort = units.find(o => o.hp && o.side === u.side && o.slot && !isAir(o));
            offer(u,'fleet',0,escort?.id);
        }
        if (!isAir(u)) continue;
        if (u.pass && !u.pass.released && ['lineup','dive','approach','skim'].includes(u.phase)) {
            offer(u,u.pass.kind === 'bomb' ? 'dive' : 'skim',u.phase === 'lineup' ? 5 : 7,u.pass.target);
        } else if (u.dogfight) {
            offer(u,'duel',6,u.dogfight.pursuer);
        } else if (u.phase === 'gunTrack') {
            const other = units.find(o => o.id === u.target);
            // Pick up converging aircraft before the first crossing.
            if (other?.hp && isAir(other) && Math.hypot(u.x-other.x,u.y-other.y) < 11.5) offer(u,'duel',5,other.id);
        } else if (u.phase === 'landing') {
            offer(u,'landing',3,units.find(ship => ship.side === u.side && !ship.slot)?.id);
        } else if (u.launch && u.launch.start-time <= .6 && !u.launch.origin) {
            offer(u,'launch',2,u.launch.carrier);
        }
    }
    if (!best) return;
    const hold = last?.kind === 'launch' ? 7.5 : last?.kind === 'fleet' ? 6 : 5;
    if (valid && age < hold-1e-8 && score < 8) return;
    shots.push(best);
}

export function shotAt(shots, time) {
    return shots.findLast(shot => shot.time <= time+1e-8);
}
