// Choreography for individual flying miniatures. Heights use the same units as the board.
import {advanceDeparture} from './fleet-deck.mjs';
import {angleDelta, isAir, steerPlane} from './fleet-motion.mjs';
import {advanceResupply, loadout, needsResupply, passKind} from './fleet-sortie.mjs';
import {burstLead} from './fleet-air-guns.mjs';
import {airEvading, canDogfight, respondToTail} from './fleet-dogfight.mjs';
export {passKind};

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const ease = t => t*t*(3-2*t);
// Local GLB coordinates (bow, up, starboard) of the carried model's center.
export const PAYLOAD_CENTER = {devastator:[.095,-1.17,.02], val:[0,-1.26,0], dauntless:[0,-1.12,0]};
export const FLIGHT_NAMES = {
    deck:'甲板待飞', taxi:'甲板滑行', roll:'起飞滑跑', launchClimb:'离舰爬升',
    lineup:'转入航线', cruise:'巡航', turn:'盘旋转弯', climb:'爬升', descend:'缓降', dive:'俯冲', approach:'下降进场',
    skim:'贴海平飞', recover:'拉起爬升',
    gunTrack:'转向瞄准', gunBreak:'拉开距离',
    evadeTurn:'急转规避', evadeDive:'俯冲规避', counter:'转向反击',
    returning:'返航补给', holding:'绕行进场', landing:'对正进近', landingRoll:'接地减速', parking:'滑行停靠',
    goAround:'复飞爬升', shoreApproach:'场外进场', rearm:'甲板补弹', offboard:'场外补给',
};

// A sampled three-blade silhouette stays legible at the follow camera's frame rate.
export const PROPELLER_SPEED = 10.2;
export function aircraftEngineRate(plane) {
    if (plane.phase === 'deck' || plane.phase === 'rearm') return .45;
    if (plane.phase === 'taxi') return .72;
    if (plane.phase === 'roll' || plane.phase === 'launchClimb') return 1.14;
    if (plane.phase === 'landing') return .69+.14*(plane.resupply?.speed ?? plane.speed)/plane.speed;
    if (plane.phase === 'landingRoll') return .58;
    if (plane.phase === 'parking') return .53;
    if (plane.phase === 'goAround') return 1.13;
    return 1 - (plane.pitch || 0)*.38 + (plane.variation || 0)*.12;
}

export function flightState(unit) {
    const seed = unit.slot + (unit.side === 'blue' ? 9 : 0);
    const variation = (seed * .618034) % 1;
    const cruise = (passKind(unit.model) ? 3.25 : 2.6) + variation;
    return {variation, cruise, ammo:loadout(unit.model), resupply:null, propellerAngle:variation*2*Math.PI, altitude:cruise, pitch:0, bank:0, phase:'cruise', pass:null,
        maneuver:seed, nextManeuver:0, cooldown:.4 + variation*2};
}

export function beginPass(unit, target) {
    // The staged motion starts at the plane's current visible height.
    unit.spacingLift = 0;
    const kind = passKind(unit.model);
    const bearing = Math.atan2(target.y-unit.y,target.x-unit.x);
    // The low fly-by is staged beside the miniature so the wings clear its deck.
    const offset = kind === 'torpedo' ? (unit.variation < .5 ? -3.8 : 3.8) : 0;
    unit.pass = {kind, target:target.id, offsetX:-Math.sin(bearing)*offset, offsetY:Math.cos(bearing)*offset,
        elapsed:0, start:unit.altitude, released:false};
    unit.phase = 'lineup';
}

function recover(unit, pass) {
    pass.start = unit.altitude;
    pass.slope = Math.tan(unit.pitch) * unit.speed;
    pass.elapsed = 0;
    unit.phase = 'recover';
}

function animatePass(unit, target, dt) {
    const pass = unit.pass;
    if (!target && unit.phase !== 'recover') recover(unit, pass);
    pass.elapsed += dt;
    if (unit.phase === 'recover') {
        const duration = 2.8, t = Math.min(1, pass.elapsed / duration);
        // The first tangent carries the nose through the bottom of the dive.
        unit.altitude = pass.start + (unit.cruise-pass.start)*ease(t) + pass.slope*duration*t*(1-t)**2;
        if (t === 1) { unit.pass = null; unit.phase = 'cruise'; }
    } else if (!pass.released) {
        const dive = pass.kind === 'bomb', duration = dive ? 1.9 : 2.4;
        const t = Math.min(1, pass.elapsed / duration);
        const low = dive ? 1.55 : .38;
        unit.altitude = pass.start + (low-pass.start) * (dive ? t*t*(2-t) : ease(t));
        if (!dive && t === 1) unit.phase = 'skim';
        if (pass.elapsed + 1e-8 >= duration + (dive ? 0 : 1.0)) {
            pass.released = true;
            return target;
        }
    }
    return null;
}

export function fly(unit, objective, game, dt, threat) {
    unit.lastAltitude = unit.altitude; unit.lastPitch = unit.pitch; unit.lastBank = unit.bank;
    unit.altitude -= unit.spacingLift || 0;
    unit.lastPropellerAngle = unit.propellerAngle;
    unit.lastFlightMix = unit.flightMix ?? 1;
    unit.lastLandingGear = unit.landingGear;
    let release = null;
    if (unit.launch) {
        const carrier = game.units.find(u=>u.id===unit.launch.carrier);
        advanceDeparture(unit,carrier,game.time,dt);
    } else if (unit.resupply || (!unit.pass && needsResupply(unit))) {
        delete unit.dogfight;
        delete unit.tailWarning;
        advanceResupply(unit,game,dt);
    } else {
        release = flyFree(unit,objective,game,dt,threat);
    }
    unit.propellerAngle += PROPELLER_SPEED * aircraftEngineRate(unit) * dt;
    return release;
}

function flyFree(unit, objective, game, dt, threat) {
    respondToTail(unit,threat,game.time);
    const fight = unit.dogfight, evading = airEvading(unit), altitude = unit.altitude;
    const counter = fight?.stage === 'counter' && unit.ammo.burst > 0 &&
        game.units.find(u=>u.id===fight.pursuer && canDogfight(u));
    if (counter) {
        objective = counter;
        unit.target = counter.id;
    }
    if (unit.pass?.released && unit.phase !== 'recover') recover(unit, unit.pass);
    let course = unit.heading, travel = unit.speed * dt, release = null;
    if (evading) {
        course = fight.course;
        unit.target = fight.pursuer;
        unit.phase = fight.dive ? 'evadeDive' : 'evadeTurn';
    } else if (unit.pass) {
        const pass = unit.pass, target = game.units.find(u => u.id === pass.target && u.hp > 0);
        if (unit.phase === 'lineup' && target) {
            const dx = clamp(target.x+pass.offsetX,2,98)-unit.x;
            const dy = clamp(target.y+pass.offsetY,2,62)-unit.y;
            pass.elapsed += dt;
            course = Math.atan2(dy,dx);
            const runLength = pass.kind === 'bomb' ? 5.3 : 8.6;
            if (Math.hypot(dx,dy) <= runLength && Math.abs(angleDelta(course-unit.heading)) < .35) {
                pass.elapsed = 0;
                unit.phase = pass.kind === 'bomb' ? 'dive' : 'approach';
            } else if (pass.elapsed >= 9) {
                // An obstructed pass at a board edge gives way to the next maneuver.
                recover(unit, pass);
                unit.cooldown = 5;
            }
        }
        if (unit.phase !== 'lineup' || !target) release = animatePass(unit, target, dt);
    } else if (unit.entry) {
        const dx = unit.entry.x-unit.x, dy = unit.entry.y-unit.y;
        course = Math.atan2(dy,dx);
        const remaining = Math.hypot(dx,dy);
        const arrival = unit.side === 'red' ? unit.speed + travel : travel+.1;
        if (remaining <= arrival) { travel = Math.min(travel,remaining); unit.entry = null; }
    } else if (objective) {
        if (game.time >= unit.nextManeuver) {
            unit.maneuver++;
            unit.nextManeuver = game.time + 2.4 + 2.1*unit.variation + .5*Math.sin(unit.maneuver);
        }
        const dx = objective.x-unit.x, dy = objective.y-unit.y, range = Math.hypot(dx,dy);
        const hand = Math.sin(unit.maneuver*1.7) < 0 ? -1 : 1;
        const radius = 3.2 + unit.variation*2.1;
        const airTarget = isAir(objective);
        if (objective.side !== unit.side && (airTarget || !passKind(unit.model)) && unit.ammo.burst > 0) {
            if (game.time >= (unit.gunBreak?.until ?? 0)) delete unit.gunBreak;
            if (!unit.gunBreak && range < (airTarget ? 1.2 : 3.2)) {
                unit.gunBreak = {course:unit.heading+hand*1.24,until:game.time+1.8};
            }
            if (unit.gunBreak) {
                course = unit.gunBreak.course;
                unit.altitude += (unit.cruise-unit.altitude)*(1-Math.exp(-.62*dt));
                unit.phase = counter ? 'counter' : 'gunBreak';
            } else {
                const aim = burstLead(objective);
                const ax = aim.x-unit.x, ay = aim.y-unit.y;
                const aimRange = Math.hypot(ax,ay);
                const spread = clamp((aimRange-7)/7,0,1)*hand*(.06+.15*unit.variation);
                course = Math.atan2(ay,ax)+spread;
                const slope = (aim.z-unit.altitude)/Math.max(2.8,aimRange);
                unit.altitude = Math.max(.75,unit.altitude+clamp(slope*unit.speed,-1.25,1.25)*dt);
                unit.phase = counter ? 'counter' : 'gunTrack';
            }
        } else {
            course = Math.atan2(dy,dx);
            if (range < radius*1.8) course += hand * Math.acos(clamp((range-radius)/radius,-.8,1));
            else course += hand * (.08 + .18*unit.variation);
            const height = unit.cruise + .75*Math.sin(unit.maneuver*1.9);
            unit.altitude += (height-unit.altitude)*(1-Math.exp(-.6*dt));
            unit.phase = range < radius*1.8 ? 'turn' :
                Math.abs(height-unit.altitude) < .24 ? 'cruise' : height > unit.altitude ? 'climb' : 'descend';
        }
    }
    // Curve back before reaching the edge of the tabletop.
    if (!unit.entry && (unit.x < 3 || unit.x > 97 || unit.y < 3 || unit.y > 61)) {
        const inward = Math.atan2(clamp(unit.y,8,56)-unit.y,clamp(unit.x,8,92)-unit.x);
        if (Math.cos(course-inward) < .3) course = inward;
    }
    if (fight && !unit.pass) {
        let vertical = (unit.altitude-altitude)/dt;
        if (evading) vertical = fight.dive ? -clamp((altitude-.8)*2.8,0,1.95) : clamp(1.15-altitude,0,.55);
        fight.vertical += clamp(vertical-fight.vertical,-3.4*dt,3.4*dt);
        unit.altitude = Math.max(.75,altitude+fight.vertical*dt);
    }
    const track = steerPlane(unit,course,dt,unit.speed,evading ? .96 : counter ? .88 : .75);
    unit.x = clamp(unit.x + Math.cos(track)*travel, 0, 100);
    unit.y = clamp(unit.y + Math.sin(track)*travel, 0, 64);
    unit.pitch = Math.atan2(unit.altitude-unit.lastAltitude+(unit.spacingLift || 0), Math.max(.001, travel));
    return release;
}

// Compare the two miniatures' horizontal paths over a short animation interval.
function pathsOverlap(a, b, dt) {
    const dx = a.x-b.x, dy = a.y-b.y;
    const vx = ((a.x-a.lastX)-(b.x-b.lastX))/dt;
    const vy = ((a.y-a.lastY)-(b.y-b.lastY))/dt;
    const ahead = clamp(-(dx*vx+dy*vy)/(vx*vx+vy*vy || 1),0,.75);
    return Math.hypot(dx+vx*ahead,dy+vy*ahead)<.95;
}

export function spaceFlights(live, dt) {
    // Fixed choreography has priority. Stable ID order gives stacked deployments
    // the same result regardless of simulation or roster ordering.
    const planes = live.filter(p => isAir(p) && p.phase !== 'offboard');
    const fixed = p => p.launch || p.pass || p.resupply;
    const placed = planes.filter(fixed).map(p => ({plane:p,height:p.altitude}));
    const free = planes.filter(p => !fixed(p)).sort((a,b) => a.id.localeCompare(b.id));
    const gap = .60, blend = 1-Math.exp(-2.8*dt);
    for (const plane of free) {
        const nearby = placed.filter(other => pathsOverlap(plane,other.plane,dt)).map(other => other.height);
        const clears = h => nearby.every(v => Math.abs(h-v)>=gap-1e-7);
        const previous = plane.spacingLift || 0;
        const current = plane.altitude+previous;
        let height = plane.altitude;
        if (!clears(height)) {
            const choices = nearby.flatMap(v => [Math.max(.75,v+gap),v-gap]).filter(h => h>=.75 && clears(h));
            height = choices.reduce((best,h) => Math.abs(h-current)<Math.abs(best-current) ? h : best);
        }
        placed.push({plane,height});
        plane.spacingLift = previous + clamp((height-current)*blend,-dt,dt);
        if (Math.abs(plane.spacingLift)<1e-6) plane.spacingLift = 0;
        if (previous || plane.spacingLift) {
            plane.altitude += plane.spacingLift;
            plane.pitch = Math.atan2(plane.altitude-plane.lastAltitude,plane.speed*dt);
        }
    }
}
