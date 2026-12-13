// Staging uses each miniature's local coordinates (+X points toward its bow).
import {displayLength, isAir, WORLD_SCALE} from './fleet-motion.mjs';
import {MODELS} from './fleet-models.mjs';

const decks = {
    ship: {first:-7, spacing:18, lane:3.3, bow:119, touchdown:-95,
        height:x => 20.55 - .00015*Math.max(Math.abs(x)-67,0)**2},
    yorktown: {first:-10, spacing:17, lane:1.2, bow:117, touchdown:-95, height:() => 16.7},
};
export const isCarrier = unit => unit.slot === 0 && Object.hasOwn(decks,unit.model);
export const carrierScale = unit => displayLength(unit)/MODELS[unit.model][2];
const taxiTime = 2.4, taxiRun = 19, liftSpeed = 78, climbTime = 4.8;
const taxiSpeed = 2*taxiRun/taxiTime;
const smooth = t => t*t*(3-2*t);
const spotX = (plane, deck) => plane.deckSpot?.x ?? deck.first - (plane.slot-3)*deck.spacing;
const rollTime = (plane, deck) => 2*(deck.bow-spotX(plane,deck)-taxiRun)/(taxiSpeed+liftSpeed);

export const onDeck = plane => plane.phase === 'deck' || plane.phase === 'taxi' || plane.phase === 'roll' ||
    plane.phase === 'landingRoll' || plane.phase === 'parking' || plane.phase === 'rearm';

export function deckPose(plane, carrier, elapsed = 0) {
    const deck = decks[carrier.model];
    let x = spotX(plane,deck), y = plane.deckSpot?.y ?? (plane.slot%2 ? -deck.lane : deck.lane);
    let turn = 0, pitch = .18, phase = 'deck';
    if (elapsed > 0 && elapsed < taxiTime) {
        phase = 'taxi';
        const q = (elapsed/taxiTime)**2;
        x += taxiRun*q;
        turn = Math.atan2(-y*6*q*(1-q),taxiRun);
        y *= 1-smooth(q);
    } else if (elapsed >= taxiTime) {
        phase = 'roll';
        const duration = rollTime(plane,deck), t = Math.min(1,(elapsed-taxiTime)/duration);
        x += taxiRun + duration*(taxiSpeed*t + (liftSpeed-taxiSpeed)*t*t/2);
        y = 0;
        pitch = .18-.15*smooth(Math.min(1,t*2))+.09*smooth(Math.max(0,t*2-1));
    }
    return deckSurfacePose(plane,carrier,x,y,pitch,turn,phase);
}

export const touchdownAlong = carrier => decks[carrier.model].touchdown*carrierScale(carrier)/WORLD_SCALE;

// The simulation uses a common wheel set. The renderer offsets each imported
// model from this reference without changing takeoff, recovery or replay.
export function deckClearance(plane, pitch) {
    const wheel = plane.model === 'val' ? .34 : .31;
    const axleX = plane.model === 'val' ? 1.07 : .94;
    return wheel + 1.50*Math.cos(pitch)-axleX*Math.sin(pitch);
}

export function deckSurfacePose(plane, carrier, x, y, pitch, turn, phase) {
    const deck = decks[carrier.model], boardScale = carrierScale(carrier)/WORLD_SCALE;
    const heading = carrier.heading ?? (carrier.side === 'blue' ? Math.PI : 0), c = Math.cos(heading), s = Math.sin(heading);
    // Match the modeled deck camber and keep the main wheels on the planking.
    const clearance = deckClearance(plane, pitch);
    return {x:carrier.x+(x*c-y*s)*boardScale, y:carrier.y+(x*s+y*c)*boardScale,
        altitude:(deck.height(x)+clearance)*boardScale-.08/WORLD_SCALE, heading:heading+turn,
        bank:0, pitch, phase, flightMix:0};
}

export function departureOrigin(plane, units) {
    const carrier = units.find(unit => unit.side === plane.side && isCarrier(unit));
    return carrier ? {carrier, x:carrier.x, y:carrier.y} :
        {carrier:null, x:plane.side === 'blue' ? 100 : 0, y:plane.y};
}

export function queueDeparture(plane, carrier, earliest) {
    const start = Math.max(earliest, carrier.deckBusyUntil ?? 0);
    plane.launch = {carrier:carrier.id, start};
    carrier.deckBusyUntil = start + taxiTime + rollTime(plane,decks[carrier.model]) + .45;
}

export function embark(units) {
    for (const plane of units.filter(isAir).sort((a,b)=>a.slot-b.slot)) {
        plane.entry = {x:plane.x,y:plane.y};
        plane.deployment = {...plane.entry};
        const {carrier, x} = departureOrigin(plane, units);
        if (!carrier) {
            plane.x = x;
            continue;
        }
        queueDeparture(plane,carrier,.5);
        Object.assign(plane,deckPose(plane,carrier));
    }
}

export function advanceDeparture(plane, carrier, time, dt) {
    const launch = plane.launch, elapsed = time-launch.start;
    const lift = taxiTime+rollTime(plane,decks[carrier.model]);
    if (elapsed < lift) {
        Object.assign(plane,deckPose(plane,carrier,elapsed));
        return;
    }
    const age = elapsed-lift;
    if (!launch.origin) {
        // Detach at the exact substep, then fly independently of subsequent ship turns.
        const f = Math.max(0,1-age/dt);
        const atLift = {...carrier, x:carrier.lastX+(carrier.x-carrier.lastX)*f,
            y:carrier.lastY+(carrier.y-carrier.lastY)*f, heading:carrier.lastHeading+carrier.turnRate*dt*f};
        launch.origin = deckPose(plane,atLift,lift);
        launch.speed = liftSpeed*carrierScale(carrier)/WORLD_SCALE + carrier.sailSpeed;
    }
    const origin = launch.origin, t = Math.min(1,age/climbTime), mix = smooth(t);
    const travel = climbTime*(launch.speed*t+(plane.speed-launch.speed)*t*t/2);
    plane.phase = 'launchClimb'; plane.flightMix = mix;
    plane.heading = origin.heading; plane.bank = 0;
    plane.x = origin.x+Math.cos(plane.heading)*travel;
    plane.y = origin.y+Math.sin(plane.heading)*travel;
    const rise = plane.cruise-origin.altitude, slope = launch.speed*Math.tan(origin.pitch);
    plane.altitude = origin.altitude + rise*mix + slope*climbTime*t*(1-t)**2;
    plane.pitch = Math.atan2(rise*6*t*(1-t)/climbTime+slope*(1-t)*(1-3*t),
        launch.speed+(plane.speed-launch.speed)*t);
    if (t === 1) { plane.launch = null; plane.phase = 'cruise'; }
}
