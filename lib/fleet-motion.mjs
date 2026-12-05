// These dimensions describe the miniatures on the game board.
export const WORLD_SCALE = 10;
export const isAir = unit => unit.slot >= 3;
export const displayLength = unit => isAir(unit) ? 3.9 : unit.slot === 0 ? 46 : 28;
export const hullRadius = unit => displayLength(unit) / (2 * WORLD_SCALE) + .18;
// Empty water around opposing miniatures, in board units.
export function shipSpacing(a, b) {
    const length = Math.max(displayLength(a), displayLength(b))/WORLD_SCALE;
    const openWater = a.side === b.side ? .8*length : Math.max(10, 3*length);
    return hullRadius(a) + hullRadius(b) + openWater;
}
export const angleDelta = radians => Math.atan2(Math.sin(radians), Math.cos(radians));
const clamp = (value, lo, hi) => Math.max(lo, Math.min(hi, value));
const approach = (value, goal, amount) => value + clamp(goal - value, -amount, amount);

export function hullOffset(pose, x, y) {
    const c = Math.cos(pose.heading), s = Math.sin(pose.heading);
    return {along:(x-pose.x)*c+(y-pose.y)*s, across:(y-pose.y)*c-(x-pose.x)*s};
}

export function steerPlane(unit, course, dt, speed = unit.speed, bankLimit = .75, rollSpeed = 1.85) {
    // The board compresses distances and speeds. A bank still supplies the
    // lateral acceleration, so the hull cannot change heading independently.
    const gravity = 2.7;
    const heading = unit.heading, bank = unit.bank;
    const requestedRate = angleDelta(course-heading)*2.9;
    const target = clamp(Math.atan(requestedRate*speed/gravity),-bankLimit,bankLimit);
    unit.bank = approach(bank,target,rollSpeed*dt);
    const turn = dt*gravity*Math.tan((bank+unit.bank)*.5)/speed;
    unit.heading = angleDelta(heading+turn);
    return heading+turn*.5;
}

const DEG = Math.PI / 180;
const HANDLING = {
    flagship: {accel: .065, brake: .13, turn: 1 * DEG},
    heavy: {accel: .085, brake: .16, turn: 1.3 * DEG},
    light: {accel: .12, brake: .21, turn: 1.8 * DEG},
};

export function place(unit, x, y, fleet = []) {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const left = unit.side === 'red' ? 5 : 54, right = unit.side === 'red' ? 46 : 95;
    x = clamp(x, left, right); y = clamp(y, 5, 59);
    const neighbors = isAir(unit) ? [] : fleet.filter(other => other !== unit && !isAir(other));
    const fits = (px, py) => neighbors.every(other =>
        Math.hypot(px - other.x, py - other.y) >= shipSpacing(unit, other));
    if (fits(x, y)) { unit.x = x; unit.y = y; return; }
    // A crowded drop snaps just the dragged ship to the nearest free patch.
    const start = Math.atan2(unit.y - y, unit.x - x);
    for (let radius = .4; radius < 20; radius += .4) {
        for (let i = 0; i < 32; i++) {
            const angle = start + i * Math.PI / 16;
            const px = clamp(x + radius * Math.cos(angle), left, right);
            const py = clamp(y + radius * Math.sin(angle), 5, 59);
            if (fits(px, py)) { unit.x = px; unit.y = py; return; }
        }
    }
}

// Keep each whole hull clear throughout a forward step, including while it turns.
function clearTravel(ship, ships, dx, dy, travel, fromX = ship.x, fromY = ship.y, leadTime = 0, homeEdge) {
    const r = hullRadius(ship);
    if (dx > 0) travel = Math.min(travel, (100-r-fromX)/dx);
    if (dx < 0) travel = Math.min(travel, (r-fromX)/dx);
    if (dy > 0) travel = Math.min(travel, (64-r-fromY)/dy);
    if (dy < 0) travel = Math.min(travel, (r-fromY)/dy);
    if (homeEdge !== undefined && dx*(ship.side === 'red' ? 1 : -1) > 0) {
        travel = Math.min(travel,(homeEdge-fromX)/dx);
    }
    for (const other of ships) {
        if (ship === other) continue;
        const drift = leadTime * (other.sailSpeed || 0);
        const x = other.x - fromX + (drift ? Math.cos(other.heading)*drift : 0);
        const y = other.y - fromY + (drift ? Math.sin(other.heading)*drift : 0);
        const ahead = x * dx + y * dy;
        if (ahead <= 0) continue;
        const across = x * dy - y * dx;
        const gap = shipSpacing(ship, other);
        if (Math.abs(across) >= gap) continue;
        const entry = ahead - Math.sqrt(gap * gap - across * across);
        travel = Math.min(travel, Math.max(0, entry - .001));
    }
    return Math.max(0, travel);
}

// Follow the same curvature a miniature can actually draw, checking the open
// water ahead. This avoids discovering a neighbour only when the bows meet.
function roomOnCourse(ship, ships, course, radius, horizon, homeEdge) {
    let x = ship.x, y = ship.y, heading = ship.heading;
    const stride = horizon / 10, bend = stride / radius;
    for (let i = 0; i < 10; i++) {
        heading += clamp(angleDelta(course - heading), -bend, bend);
        const dx = Math.cos(heading), dy = Math.sin(heading);
        const leadTime = Math.min(16, i * stride / ship.speed);
        const clear = clearTravel(ship,ships,dx,dy,stride,x,y,leadTime,homeEdge);
        if (clear < stride) return i * stride + clear;
        x += dx * stride;
        y += dy * stride;
    }
    return horizon;
}

function detourCourse(ship, ships, course, homeEdge) {
    let best, score = 0;
    for (const turn of [-1.05,1.05,-1.65,1.65,-2.25,2.25,Math.PI]) {
        const heading = ship.heading+turn, dx = Math.cos(heading), dy = Math.sin(heading);
        const room = clearTravel(ship,ships,dx,dy,7,ship.x,ship.y,0,homeEdge);
        if (room < 1.6) continue;
        const value = room - .85*Math.abs(turn) - .38*Math.abs(angleDelta(course-heading));
        if (value > score) { score = value; best = heading; }
    }
    return best;
}

// A visible splash can briefly nudge a miniature's course. The cue begins
// only once the water is disturbed and plays through on the simulation clock.
export function reactToSplash(ship, pose, point) {
    if (ship.splashTurn) return;
    const dx = point.x - pose.x, dy = point.y - pose.y;
    if (Math.hypot(dx, dy) > displayLength(ship) / WORLD_SCALE) return;
    const side = dy * Math.cos(pose.heading) - dx * Math.sin(pose.heading);
    ship.splashTurn = {age:0, direction:side > 0 ? -1 : 1};
}

export function moveShip(ship, destination, stop, dt, ships, cruise = false, pace = null) {
    const h = ship.slot === 0 ? HANDLING.flagship :
        ship.model === 'haruna' || ship.model === 'sub' ? HANDLING.heavy : HANDLING.light;
    const dx = destination.x - ship.x, dy = destination.y - ship.y;
    const distance = Math.hypot(dx, dy), remaining = Math.max(0, distance - stop);
    let course = remaining > .06 ? Math.atan2(dy, dx) : ship.heading;
    let desired = Math.min(ship.speed, Math.sqrt(2 * h.brake * remaining));
    if (pace) {
        const correction = Math.min(.065, .30 / Math.max(distance,.01));
        const edge = (value, low, high) => .045*(Math.max(0,low-value)-Math.max(0,value-high));
        const vx = pace.x + dx * correction + edge(ship.x,7,93);
        const vy = pace.y + dy * correction + edge(ship.y,7,57);
        desired = Math.min(pace.limit ?? ship.speed, Math.hypot(vx, vy));
        if (desired > .01) course = Math.atan2(vy, vx);
    }
    if (cruise) {
        // Ease from an approach into a broad arc around the board marker. Start
        // the bend early enough for the miniature's existing turning radius.
        const radius = ship.speed / h.turn;
        const inward = clamp((distance - stop) / (1.85 * radius), -1, 1);
        // A common circulation direction keeps neighbouring pieces flowing past each other.
        course = Math.atan2(dy, dx) - Math.acos(inward);
        desired = ship.speed * (.72 + .28 * Math.max(0, inward));
    }
    if (ship.splashTurn) {
        const cue = ship.splashTurn;
        cue.age = Math.min(8, cue.age + dt);
        course += cue.direction * 14 * DEG * Math.sin(Math.PI * cue.age / 8) ** 2;
        if (cue.age >= 8) delete ship.splashTurn;
    }
    const forwardX = Math.cos(ship.heading), forwardY = Math.sin(ship.heading);
    const homeEdge = pace?.homeEdge;
    const helmSpeed = ship.speed * (pace ? .22 : cruise ? .58 : 1);
    const canSwing = (pace || cruise) && ships.every(other => other === ship ||
        Math.hypot(other.x-ship.x,other.y-ship.y) > hullRadius(ship)+hullRadius(other)+.35);
    const forwardRoom = canSwing ? clearTravel(ship,ships,forwardX,forwardY,1.9,ship.x,ship.y,0,homeEdge) : 0;
    if (ship.detour) {
        const route = ship.detour, distance = Math.hypot(ship.x-route.x,ship.y-route.y);
        const linedUp = Math.abs(angleDelta(route.course-ship.heading))<.52;
        if (pace?.evasive || (distance>=3 && linedUp) || (route.age += dt)>=50) delete ship.detour;
        else if (route.backing && (distance>=2.6 || linedUp)) route.backing = false;
    }
    if (!ship.detour && !pace?.evasive && canSwing && ship.sailSpeed < ship.speed*.37 && forwardRoom<1.2) {
        const open = detourCourse(ship,ships,course,homeEdge);
        if (open !== undefined) ship.detour = {course:open,x:ship.x,y:ship.y,age:0,backing:forwardRoom<.8};
    }
    if (ship.detour) {
        course = ship.detour.course;
        desired = ship.speed*.84;
    } else if (cruise || pace || remaining > .06) {
        const radius = Math.max(helmSpeed, ship.sailSpeed) / h.turn;
        const horizon = cruise ? 2 * radius : pace ? Math.max(2.5,.80*radius) : Math.min(2 * radius, remaining);
        let room = roomOnCourse(ship,ships,course,radius,horizon,homeEdge);
        if (room < horizon - .01) {
            const first = angleDelta(course - ship.heading) >= 0 ? 1 : -1;
            for (const sign of [first, -first]) {
                const alternative = ship.heading + sign * 2;
                const available = roomOnCourse(ship,ships,alternative,radius,horizon,homeEdge);
                if (available > room + .2) {
                    course = alternative;
                    room = available;
                }
            }
            desired *= clamp(Math.sqrt(room / horizon), .24, 1);
        }
    }
    const error = angleDelta(course - ship.heading);
    desired *= 1 - .55 * Math.min(1, Math.abs(error));
    // Back off a blocked approach before committing to the turn. The same
    // clearance checks apply to the stern as to forward travel.
    if (ship.detour?.backing && canSwing) {
        if (clearTravel(ship,ships,-forwardX,-forwardY,.35,ship.x,ship.y,0,homeEdge)>.15) {
            desired = -.37*ship.speed;
        } else {
            ship.detour.backing = false;
        }
    }
    const speed = approach(ship.sailSpeed, desired, dt * (desired > ship.sailSpeed ? h.accel : h.brake));
    // A slow hull needs headway to swing. Ease into the turn over several seconds.
    const turn = h.turn*(ship.detour ? 1.58 : (pace?.turn ?? 1));
    const headway = ship.detour && canSwing ? Math.max(Math.abs(speed),helmSpeed*.74) :
        pace ? Math.max(Math.abs(speed),helmSpeed*.26) : Math.abs(speed);
    const limit = turn * Math.min(1, headway / helmSpeed);
    const wantedTurn = clamp(error * .30, -limit, limit);
    const response = ship.detour || pace?.evasive ? .52 : pace?.turn ? .10 : pace ? .30 : .20;
    let rate = approach(ship.turnRate,wantedTurn,turn*response*dt);
    rate = clamp(rate, -limit, limit);
    let heading = angleDelta(ship.heading + rate * dt);
    const direction = speed < 0 ? -1 : 1, distanceStep = Math.abs(speed)*dt;
    let ux = Math.cos(heading)*direction, uy = Math.sin(heading)*direction;
    let travel = clearTravel(ship,ships,ux,uy,distanceStep,ship.x,ship.y,0,homeEdge);
    if (!pace && !(ship.detour && canSwing) && travel + 1e-8 < distanceStep) {
        // A blocked ship can finish its forward step, but cannot pivot against its neighbor.
        heading = ship.heading;
        ux = forwardX*direction; uy = forwardY*direction;
        travel = clearTravel(ship,ships,ux,uy,distanceStep);
        rate = 0;
    }
    ship.turnRate = rate;
    ship.heading = heading;
    ship.x += ux * travel; ship.y += uy * travel;
    ship.sailSpeed = direction*travel/dt;
}

export function displayPose(unit, blend = 1) {
    const heading = unit.heading ?? (unit.side === 'red' ? 0 : Math.PI);
    const lerp = (a,b) => (a ?? b) + (b - (a ?? b)) * blend;
    const flight = isAir(unit) ? {
        flightMix:lerp(unit.lastFlightMix, unit.flightMix ?? 1),
        propellerAngle:lerp(unit.lastPropellerAngle, unit.propellerAngle ?? 0),
        altitude:lerp(unit.lastAltitude, unit.altitude ?? 2.6),
        pitch:lerp(unit.lastPitch, unit.pitch ?? 0),
        bank:lerp(unit.lastBank, unit.bank ?? 0),
        landingGear:unit.landingGear === undefined ? undefined : lerp(unit.lastLandingGear,unit.landingGear),
    } : {};
    if (unit.lastX === undefined) return {x:unit.x, y:unit.y, heading, ...flight};
    return {
        ...flight, x:unit.lastX + (unit.x - unit.lastX) * blend,
        y:unit.lastY + (unit.y - unit.lastY) * blend,
        heading:unit.lastHeading + angleDelta(heading - unit.lastHeading) * blend,
    };
}
