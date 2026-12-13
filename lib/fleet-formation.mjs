import {isCarrier} from './fleet-deck.mjs';
import {hullOffset, moveShip, shipSpacing} from './fleet-motion.mjs';

export function setFormation(ships, flagships, style) {
    for (const ship of ships) {
        const leader = flagships.find(flag => flag.side === ship.side);
        if (ship === leader) {
            const red = ship.side === 'red';
            const middle = style === 'patrol' && ship.policy === 'free';
            const y = middle ? ship.y : ship.y + (red ? 14 : -14);
            ship.patrol = {x:red ? (middle ? 30 : 24) : 76, y:Math.max(20,Math.min(44,y))};
        } else if (leader) {
            ship.station = hullOffset(leader, ship.x, ship.y);
        }
    }
}

export function sail(unit, target, ships, flagships, time, dt, style) {
    if (unit.evasion) {
        const {course} = unit.evasion;
        unit.sailing = '规避鱼雷';
        moveShip(unit,unit,0,dt,ships,false,{x:unit.speed*Math.cos(course),y:unit.speed*Math.sin(course),
            turn:2.2,evasive:true});
        return;
    }
    const leader = flagships.find(flag => flag.side === unit.side && flag.hp > 0);
    const order = unit.policy === 'guard' ? 'guard' : unit.policy === 'press' ? 'advance' : unit.action;
    const hold = order === 'guard';
    const foe = flagships.find(flag => flag.side !== unit.side && flag.hp > 0);
    unit.stationLeader = null;

    const advance = style ? order === 'advance' : unit.policy === 'press';
    if (unit === leader && (hold || (isCarrier(unit) && !advance))) {
        unit.sailing = hold ? '留守部署海域' : '在己方海域巡航';
        const patrol = unit.patrol;
        const radius = Math.hypot(unit.x-patrol.x,unit.y-patrol.y);
        const radial = radius > .1 ?
            Math.atan2(unit.y-patrol.y, unit.x-patrol.x) : unit.heading - Math.PI/2;
        const c = Math.cos(radial), s = Math.sin(radial);
        const inward = Math.max(-.16,Math.min(.34,(radius-17)*.035));
        const edge = unit.side === 'red' ? -.09*Math.max(0,unit.x-36) : .09*Math.max(0,64-unit.x);
        const pace = {x:-.25*s-inward*c+edge,y:.25*c-inward*s,limit:.25,turn:.8,homeEdge:unit.side === 'red' ? 48 : 52};
        moveShip(unit, unit, 0, dt, ships, false, pace);
        return;
    }

    const station = unit.station;
    if (leader && station && order !== 'advance') {
        const c = Math.cos(leader.heading), s = Math.sin(leader.heading);
        const forward = station.along*c-station.across*s, lateral = station.along*s+station.across*c;
        const position = {x:leader.x+forward, y:leader.y+lateral};
        const error = Math.hypot(position.x-unit.x, position.y-unit.y);
        const leash = Math.hypot(station.along, station.across);
        const light = unit.model === 'arashi' || unit.model === 'nowaki' || unit.model === 'hammann';
        const rival = light && !hold && ships.reduce((nearest, ship) => {
            if (!ship.hp || ship.side === unit.side) return nearest;
            const distance = Math.hypot(unit.x-ship.x, unit.y-ship.y);
            return distance <= unit.reach+1 && (!nearest || distance < nearest.distance) ? {ship,distance} : nearest;
        }, null)?.ship;
        const detached = unit.formationState === 'detached';
        const leave = rival && error < leash &&
            (detached ? time-unit.detachedAt < 24 : error < 2 && time >= (unit.nextDetachment ?? 0));
        const side = Math.abs(station.across) < 1 ? '' : station.across > 0 ? '右侧' : '左侧';
        const pace = {x:leader.sailSpeed*c-leader.turnRate*lateral, y:leader.sailSpeed*s+leader.turnRate*forward};
        unit.stationLeader = leader.id;
        if (leave) {
            if (!detached) unit.detachedAt = time;
            unit.formationState = 'detached';
            unit.sailing = '暂时离队';
            const dx = rival.x-position.x, dy = rival.y-position.y;
            const sortie = Math.min(1,leash*.65/Math.max(.01,Math.hypot(dx,dy)));
            const intercept = {x:position.x+dx*sortie,y:position.y+dy*sortie};
            moveShip(unit, intercept, 0, dt, ships, false, pace);
        } else {
            if (detached) unit.nextDetachment = time+20;
            const returning = error >= 2 && (detached || unit.formationState === 'returning' || error >= 4);
            unit.formationState = returning ? 'returning' : 'following';
            unit.sailing = (returning ? side+'归队' : side+'随行');
            moveShip(unit, position, 0, dt, ships, false, pace);
        }
        return;
    }

    delete unit.formationState;
    const marker = target && target.side !== unit.side && !target.entry && target.slot < 3 ? target : foe;
    if (marker) {
        unit.sailing = unit === leader ? '率队推进' : '独立推进';
        moveShip(unit, marker, Math.max(unit.reach*.8, shipSpacing(unit, marker)+1), dt, ships, true);
    }
}
