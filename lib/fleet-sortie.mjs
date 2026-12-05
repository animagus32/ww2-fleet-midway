import {carrierScale, deckPose, deckSurfacePose, isCarrier, queueDeparture, touchdownAlong} from './fleet-deck.mjs';
import {angleDelta, hullOffset, steerPlane, WORLD_SCALE} from './fleet-motion.mjs';

export const passKind = model => model === 'devastator' ? 'torpedo' :
    (model === 'val' || model === 'dauntless') ? 'bomb' : null;

// Counters are game pieces: one burst counter plays one entire burst animation.
export function loadout(model) {
    const payload = passKind(model);
    return payload ? {burst:3, [payload]:1} : {burst:6};
}
export const needsResupply = unit => unit.ammo?.[passKind(unit.model) || 'burst'] === 0;
export function showsPayload(plane, time) {
    if (!plane.ammo || plane.droppedAt > time) return true;
    return plane.ammo[passKind(plane.model)] > 0 && !(plane.loadedAt > time);
}
const serviceTime = 8;
const smooth = t => t*t*(3-2*t);
const clamp = (value, low, high) => Math.max(low,Math.min(high,value));
const approach = (value, target, amount) => value+clamp(target-value,-amount,amount);
const gate = -8.8;
const glide = .17;
const landingPitch = .12;
const brakes = .68;
const approachLimit = 11;
const taxiTime = 2.5;

function replenish(plane, carrier, time) {
    plane.ammo = loadout(plane.model);
    plane.loadedAt = time;
    plane.resupply = null;
    delete plane.landingGear;
    plane.entry = {...plane.deployment};
    if (carrier) {
        queueDeparture(plane,carrier,time + .5);
        Object.assign(plane,deckPose(plane,carrier));
    } else {
        plane.phase = 'cruise';
        plane.heading = plane.side === 'red' ? 0 : Math.PI;
        plane.bank = plane.pitch = 0;
    }
}

// Airspeed changes gradually. The bank produces the turn and speed sets its radius.
function flyRecovery(plane, course, speed, altitude, dt, {bankLimit=.65, descent=0, flare=0} = {}) {
    const recovery = plane.resupply;
    recovery.speed = approach(recovery.speed,speed,dt*.52);
    const track = steerPlane(plane,course,dt,recovery.speed,bankLimit,.94), travel = recovery.speed*dt;
    plane.x += travel*Math.cos(track);
    plane.y += travel*Math.sin(track);

    const vertical = clamp((altitude-plane.altitude)*1.55+descent,-.58,.54);
    recovery.vertical = approach(recovery.vertical,vertical,dt*.91);
    plane.altitude += dt*recovery.vertical;
    plane.pitch = approach(plane.pitch,Math.atan2(recovery.vertical,recovery.speed)+flare,dt*.67);
}

function deckScale(carrier) {
    return carrierScale(carrier)/WORLD_SCALE;
}

function contactPose(plane, carrier, along, across = 0, pitch = landingPitch, turn = 0, phase = 'landingRoll') {
    const scale = deckScale(carrier);
    return deckSurfacePose(plane,carrier,along/scale,across/scale,pitch,turn,phase);
}

function freeDeck(carrier, plane, time) {
    if (!carrier || carrier.deckRecovery !== plane.id) return;
    if (carrier.deckBusyUntil === plane.resupply.busyUntil) carrier.deckBusyUntil = time+.45;
    delete carrier.deckRecovery;
}

function goAround(plane, carrier, time) {
    freeDeck(carrier,plane,time);
    plane.phase = 'goAround';
    plane.resupply.retry = time+2.8;
    plane.resupply.course = plane.heading;
}

function rollAndPark(plane, carrier, time) {
    const recovery = plane.resupply;
    if (plane.phase === 'landingRoll') {
        const {start,along,across,heading,speed,pitch,bank,clearance} = recovery.roll;
        const stop = speed/brakes, t = Math.min(stop,time-start), fraction = smooth(t/stop);
        const x = along+speed*t-.5*brakes*t*t;
        Object.assign(plane,contactPose(plane,carrier,x,across*(1-fraction),
            pitch+(.14-pitch)*fraction,heading*(1-fraction)));
        plane.altitude += clearance*(1-fraction);
        plane.bank = bank*(1-fraction);
        if (t < stop) return;
        recovery.taxi = {start:time,along:x};
        plane.phase = 'parking';
        return;
    }
    const {start,along} = recovery.taxi;
    const t = clamp((time-start)/taxiTime,0,1), u = smooth(t);
    const travel = .43+.049*(plane.slot-3), lane = plane.slot%2 ? -.146 : .146;
    const x = along+u*travel, y = lane*smooth(u);
    const turn = Math.atan2(lane*6*u*(1-u),travel);
    Object.assign(plane,contactPose(plane,carrier,x,y,.14+.04*u,turn,'parking'));
    if (t < 1) return;
    const scale = deckScale(carrier);
    plane.deckSpot = {x:x/scale,y:y/scale};
    freeDeck(carrier,plane,time);
    Object.assign(plane,deckPose(plane,carrier),{phase:'rearm'});
    plane.resupply = {until:time+serviceTime};
}

function finalApproach(plane, home, carrier, time, dt) {
    const recovery = plane.resupply;
    const along = carrier ? touchdownAlong(carrier) : 0;
    const before = hullOffset(home,plane.x,plane.y);
    const distance = Math.max(0,along-before.along);
    const fast = carrier ? Math.min(plane.speed*.64,.94+.104*distance) : plane.speed*.71;
    const correction = clamp(-before.across*.87+(home.turnRate || 0)*before.along,-.44,.44);
    const course = home.heading+Math.atan2(correction,recovery.speed);
    const flare = carrier ? landingPitch*(1-clamp(distance/1.32,0,1)) : 0;
    const touchdown = carrier && contactPose(plane,carrier,along);
    const slope = glide*(Math.hypot(distance,.8)-.8);
    const altitude = carrier ? touchdown.altitude+slope+.012 : plane.cruise;
    const sink = carrier ? -glide*distance/Math.hypot(distance,.8)*(recovery.speed-(home.sailSpeed || 0)) : 0;
    flyRecovery(plane,course,fast,altitude,dt,{bankLimit:.38,descent:sink,flare});
    const after = hullOffset(home,plane.x,plane.y);
    const heading = angleDelta(plane.heading-home.heading);
    if (carrier) {
        const deck = contactPose(plane,carrier,after.along,after.across,plane.pitch,heading);
        const clearance = plane.altitude-deck.altitude;
        plane.flightMix = clamp((distance+.16)/1.76,.08,1);
        plane.landingGear = approach(plane.landingGear,distance < 6 ? 1 : 0,dt*.68);
        if (after.along >= along && Math.abs(after.across)<.097 && Math.abs(heading)<.13 &&
            Math.abs(plane.bank)<.18 && Math.abs(clearance)<.072) {
            const speed = Math.max(.25,recovery.speed*Math.cos(heading)-(carrier.sailSpeed || 0));
            recovery.roll = {start:time,...after,heading,speed,pitch:plane.pitch,bank:plane.bank,clearance};
            plane.phase = 'landingRoll';
            return;
        }
    } else if (after.along >= 0 && Math.abs(after.across)<.15 && Math.abs(heading)<.14) {
        plane.x = home.x; plane.y = home.y;
        plane.phase = 'offboard';
        plane.resupply = {until:time+serviceTime};
        return;
    }
    if (after.along > along+.36 || time>=recovery.deadline || (distance<2.8 && Math.abs(after.across)>.90)) {
        goAround(plane,carrier,time);
    }
}

export function advanceResupply(plane, game, dt) {
    const carrier = game.units.find(unit => unit.side === plane.side && isCarrier(unit) && unit.hp > 0);
    const time = game.time;
    if (carrier?.deckRecovery) {
        const arriving = game.units.find(unit => unit.id === carrier.deckRecovery);
        if (arriving?.hp === 0) freeDeck(carrier,arriving,time);
    }
    if (!plane.resupply) {
        plane.resupply = {requestedAt:time,speed:plane.speed,vertical:clamp(Math.tan(plane.pitch)*plane.speed,-.58,.54)};
        plane.phase = 'returning';
        plane.altitude = plane.lastAltitude ?? plane.altitude;
        plane.flightMix ??= 1;
        plane.landingGear = 0;
        plane.spacingLift = 0;
    }
    if (plane.phase === 'rearm' || plane.phase === 'offboard') {
        if (carrier) Object.assign(plane,deckPose(plane,carrier),{phase:'rearm'});
        if (time >= plane.resupply.until) replenish(plane, carrier, time);
        return;
    }
    if (carrier && (plane.phase === 'landingRoll' || plane.phase === 'parking')) {
        rollAndPark(plane,carrier,time);
        return;
    }
    const home = carrier ?? {x:plane.side === 'red' ? 0 : 100,y:plane.deployment.y,heading:plane.side === 'red' ? Math.PI : 0};
    if (plane.phase === 'landing' || plane.phase === 'shoreApproach') {
        finalApproach(plane,home,carrier,time,dt);
        return;
    }
    const recovery = plane.resupply;
    if (plane.phase === 'goAround' && time < recovery.retry) {
        flyRecovery(plane,recovery.course,plane.speed*.72,plane.cruise,dt);
        plane.flightMix = approach(plane.flightMix,1,dt*.6);
        plane.landingGear = approach(plane.landingGear,0,dt*.55);
        return;
    }
    const {along,across} = hullOffset(home,plane.x,plane.y);
    const radius = 3.6+plane.variation*.80, side = plane.slot%2 ? 1 : -1;
    const x = along-gate, y = across-side*radius, range = Math.hypot(x,y);
    plane.phase = range < radius+2 ? 'holding' : 'returning';
    const next = carrier && game.units.reduce((first, other) => {
        if (other.side !== plane.side || other.phase !== 'holding' || !other.hp || !other.resupply) return first;
        return !first || other.resupply.requestedAt<first.resupply.requestedAt ||
            (other.resupply.requestedAt===first.resupply.requestedAt && other.slot<first.slot) ? other : first;
    },null);
    const preparing = !carrier || next === plane;
    const clear = preparing && (!carrier || (!carrier.deckRecovery && time >= (carrier.deckBusyUntil ?? 0)));
    const circuit = carrier ? contactPose(plane,carrier,touchdownAlong(carrier)).altitude+glide*(-gate+touchdownAlong(carrier)-.8) :
        plane.cruise;
    const targetAltitude = circuit + (preparing ? 0 : .54+.62*(plane.slot-3));
    const capture = clear && Math.abs(x)<1.55 && Math.abs(across)<.58 &&
        Math.abs(angleDelta(plane.heading-home.heading))<.25 && Math.abs(plane.altitude-circuit)<.32;
    if (capture) {
        recovery.deadline = time+approachLimit;
        if (carrier) {
            carrier.deckRecovery = plane.id;
            recovery.busyUntil = carrier.deckBusyUntil = time+approachLimit+taxiTime+2.6;
        }
        plane.phase = carrier ? 'landing' : 'shoreApproach';
        finalApproach(plane,home,carrier,time,dt);
        return;
    }
    // A moving circuit is tangent to the final course at the stern gate.
    const bearing = Math.atan2(y,x)+side*(Math.PI/2+Math.atan((range-radius)*.82));
    const speed = plane.speed*(plane.phase === 'holding' ? .62 : .78);
    const vx = Math.cos(bearing)*speed+(home.sailSpeed || 0)-(home.turnRate || 0)*across;
    const vy = Math.sin(bearing)*speed+(home.turnRate || 0)*along;
    flyRecovery(plane,home.heading+Math.atan2(vy,vx),Math.hypot(vx,vy),targetAltitude,dt);
    plane.flightMix = approach(plane.flightMix,1,dt*.6);
}
