// Cosmetic cues are in board coordinates (z is height) and use the replay clock.
import {displayLength, isAir, WORLD_SCALE} from './fleet-motion.mjs';

import {hullOnSwell} from './fleet-bow-spray.mjs';
import {shipDamageAt} from './fleet-damage.mjs';
import {SHIP_GUNS, SHIP_MOUNTS, gunMuzzles, mountPose} from './fleet-mounts.mjs';
import {MODELS} from './fleet-models.mjs';
import {passKind, PAYLOAD_CENTER} from './fleet-flight.mjs';
import {BURST_CONTACT,BURST_COUNT,BURST_SPACING,BURST_FLIGHT,forwardBurst} from './fleet-air-guns.mjs';
import {GUN_SMOKE_END} from './fleet-gun-timing.mjs';
export {BURST_COUNT,BURST_SPACING};

export const EFFECT_NAMES = {shell:'舰炮', burst:'机枪／机炮', torpedo:'鱼雷', bomb:'航空炸弹'};
const WATER = .012;
const impactTail = kind => kind === 'burst' ? .18 : .5;
export function effectKind(unit, target) {
    if (isAir(unit)) return isAir(target) ? 'burst' : passKind(unit.model) || 'burst';
    const mounts = SHIP_MOUNTS[unit.model];
    if (isAir(target)) return mounts?.burst ? 'burst' : null;
    if (mounts?.torpedo && (!mounts.shell || unit.surfaceSalvos % 3 === 2)) return 'torpedo';
    return SHIP_GUNS[unit.model] ? 'shell' : null;
}

function anchor(unit, departure, side, kind, mark = 0) {
    const heading = unit.heading, size = displayLength(unit) / WORLD_SCALE;
    const payload = departure && (kind === 'torpedo' || kind === 'bomb');
    const scale = size / MODELS[unit.model][2];
    const [localX, localY, localZ] = payload ? PAYLOAD_CENTER[unit.model].map(v=>v*scale) :
        [size*(departure ? .23 : mark-.06), 0, side*size*(isAir(unit) ? .18 : .055)];
    const bank = unit.bank || 0, pitch = unit.pitch || 0;
    const vertical = localY*Math.cos(bank)-localZ*Math.sin(bank);
    const lateral = localY*Math.sin(bank)+localZ*Math.cos(bank);
    const forward = localX*Math.cos(pitch)-vertical*Math.sin(pitch);
    return {
        x: unit.x + forward * Math.cos(heading) - lateral * Math.sin(heading),
        y: unit.y + forward * Math.sin(heading) + lateral * Math.cos(heading),
        z: isAir(unit) ? (unit.altitude ?? 2.6) + localX*Math.sin(pitch)+vertical*Math.cos(pitch) : size * (departure ? .094 : .065),
    };
}

function between(a, b, t) {
    return {x:a.x+(b.x-a.x)*t, y:a.y+(b.y-a.y)*t, z:a.z+(b.z-a.z)*t};
}

// Place the cue on the rendered miniature after the board has selected its socket.
function floatingSocket(ship, socket, time) {
    const pose = hullOnSwell(ship.x*WORLD_SCALE,ship.y*WORLD_SCALE,ship.heading,displayLength(ship),
        (ship.sailSpeed || 0)*WORLD_SCALE,time);
    const damage = shipDamageAt(ship,time);
    const c = Math.cos(ship.heading), s = Math.sin(ship.heading);
    const along = (socket.x-ship.x)*c+(socket.y-ship.y)*s;
    const across = (socket.y-ship.y)*c-(socket.x-ship.x)*s;
    const height = socket.z+.08/WORLD_SCALE;
    const cr = Math.cos(damage.roll), sr = Math.sin(damage.roll);
    const rollHeight = height*cr-across*sr;
    const cp = Math.cos(pose.pitch), sp = Math.sin(pose.pitch);
    const forward = along*cp-rollHeight*sp;
    const lateral = across*cr+height*sr;
    return {x:ship.x+forward*c-lateral*s, y:ship.y+forward*s+lateral*c,
        z:(pose.heave-.08)/WORLD_SCALE+along*sp+rollHeight*cp};
}

// Mask the wake where the ship miniature covers the sea, in the ship's local rectangle.
function uncoveredWater(ship, a, b) {
    const c = Math.cos(ship.heading), s = Math.sin(ship.heading), length = displayLength(ship)/WORLD_SCALE;
    const dx = a.x-ship.x, dy = a.y-ship.y, vx = b.x-a.x, vy = b.y-a.y;
    const axes = [[dx*c+dy*s,vx*c+vy*s,length*.51], [dy*c-dx*s,vy*c-vx*s,length*.085]];
    let exit = 1;
    for (const [start, travel, edge] of axes) {
        if (Math.abs(start) >= edge) return 0;
        if (travel) exit = Math.min(exit,(Math.sign(travel)*edge-start)/travel);
    }
    return exit;
}

export function createExchange(unit, target, id, time, weapon) {
    let kind = weapon?.kind ?? effectKind(unit, target);
    if (!kind) return null;
    const side = id % 2 ? 1 : -1;
    // Stagger surface landing marks along the board miniature.
    const surfaceTarget = !isAir(target);
    const mark = surfaceTarget ? [0,.07,-.12,.28,-.32][id%5] : 0;
    let toPoint = anchor(target, false, -side, kind, mark);
    const fittings = SHIP_MOUNTS[unit.model];
    let mount = weapon?.mount ?? fittings?.[kind] ?? SHIP_GUNS[unit.model]?.[0], fromPoint, muzzles;
    if (weapon?.kind === 'shell') {
        muzzles = gunMuzzles(unit,target,mount).map(point=>floatingSocket(unit,point,time));
        if (!muzzles.length) return null;
        fromPoint = muzzles[0];
    } else if (mount) {
        function visibleMuzzle(part) {
            const {point,heading} = mountPose(unit,target,part);
            const bearing = Math.atan2(toPoint.y-point.y,toPoint.x-point.x);
            return Math.cos(bearing-heading)>=.84 ? point : null;
        }
        fromPoint = visibleMuzzle(mount);
        if (!weapon && !fromPoint && kind==='torpedo' && fittings.shell) {
            kind = 'shell'; mount = fittings.shell; fromPoint = visibleMuzzle(mount);
        }
        if (!fromPoint) return null;
        fromPoint = floatingSocket(unit,fromPoint,time);
    } else fromPoint = anchor(unit,true,side,kind);
    // Vary the visual landing height without moving the two-dimensional board mark.
    if (surfaceTarget && kind === 'shell') {
        const rise = (id*.381966)%1;
        toPoint.z = displayLength(target)/WORLD_SCALE*(.013+rise*(target.slot === 0 ? .068 : .035));
    }
    const fixedGun = kind === 'burst' && isAir(unit);
    if (fixedGun) {
        toPoint = forwardBurst(unit,target,fromPoint);
        if (!toPoint) return null;
    }
    let entryPoint = null, entryDelay = 0, impactDelay, wakeStart = 0;
    if (kind === 'torpedo') {
        toPoint.z = WATER;
        entryDelay = isAir(unit) ? .3 : .16;
        const distance = Math.hypot(toPoint.x-fromPoint.x, toPoint.y-fromPoint.y);
        impactDelay = entryDelay+Math.min(6.3,3.7+distance*.07);
        // Lead the miniature along its current arc once, then keep the wake fixed.
        const bend = (target.turnRate || 0)*impactDelay;
        const travel = (target.sailSpeed || 0)*impactDelay;
        const heading = target.heading+bend*.5;
        toPoint.x += Math.cos(heading)*travel;
        toPoint.y += Math.sin(heading)*travel;
        entryPoint = between(fromPoint, toPoint, Math.min(.12, (isAir(unit) ? .5 : .25)/Math.max(.01, distance)));
        entryPoint.z = WATER;
        if (mount) wakeStart = uncoveredWater(unit,entryPoint,toPoint);
    } else {
        impactDelay = {shell:.60, bomb:.86, burst:BURST_CONTACT}[kind];
    }
    const duration = Math.max(impactDelay+impactTail(kind),muzzles ? GUN_SMOKE_END : 0);
    const gunIndex = weapon?.index, muzzleSize = muzzles ? .55+1.25*mount.share : undefined;
    return {id, time, from:unit.id, to:target.id, model:unit.model, kind, mount:mount?.label, fromPoint, muzzles, toPoint, entryPoint, entryDelay,
        wakeStart, impactDelay, duration, surfaceTarget, fixedGun, gunIndex, muzzleSize};
}

function falling(a, b, t) {
    const p = between(a, b, t);
    p.z = a.z + (b.z-a.z)*t*t;
    return p;
}

export function exchangeLanding(hit) {
    if (hit.outcome === 'hit' || hit.outcome === undefined) return {kind:'impact', point:hit.toPoint};
    if (hit.outcome === 'miss' && hit.surfaceTarget && (!hit.fixedGun || hit.toPoint.z<=WATER+.02)) {
        return {kind:'splash', point:{...hit.toPoint,z:WATER}};
    }
    return null;
}

export function exchangeFrame(hit, time) {
    const age = time - hit.time;
    const frame = {streaks:[], drop:null, wake:null, entrySplash:0, missSplash:null, flash:0, impact:0, impactAge:0};
    if (age < 0 || age >= hit.duration) return frame;
    const {kind, fromPoint:a, toPoint:b, impactDelay} = hit;
    if (kind === 'burst' || kind === 'shell') {
        const burst = kind === 'burst', flight = burst ? BURST_FLIGHT : impactDelay;
        for (let i=0; i<(burst ? BURST_COUNT : 1); i++) {
            const since = age-i*BURST_SPACING;
            if (since < 0) continue;
            frame.flash = Math.max(frame.flash, 1-since/(burst ? .065 : .13));
            const t = since/flight;
            if (t < 1) {
                for (const muzzle of hit.muzzles ?? [a]) {
                    const trace = u => {
                        const p = between(muzzle,b,u);
                        if (!burst) p.z += .7*u*(1-u);
                        else if (!hit.fixedGun) p.y += (i-1)*.07*u;
                        return p;
                    };
                    frame.streaks.push({head:trace(t), tail:trace(Math.max(0, t - (burst ? .13 : .06)))});
                }
            }
            if (burst && hit.outcome === undefined && since >= flight && since < flight+.16) {
                frame.impactAge = (since-flight)/.16; frame.impact = 1-frame.impactAge;
            }
        }
    } else if (kind === 'bomb' || age < hit.entryDelay) {
        const end = kind === 'bomb' ? b : hit.entryPoint;
        const t = age/(kind === 'bomb' ? impactDelay : hit.entryDelay);
        if (!hit.wakeStart && t < 1) frame.drop = {head:falling(a,end,t), tail:falling(a,end,Math.max(0,t-.06))};
    } else {
        const elapsed = age-hit.entryDelay, run = impactDelay-hit.entryDelay;
        if (!hit.wakeStart && hit.entryDelay) frame.entrySplash = Math.max(0,1-elapsed/.24);
        const progress = Math.min(1,elapsed/run);
        if (progress > (hit.wakeStart || 0)) {
            const head = between(hit.entryPoint,b,progress);
            const tail = between(hit.entryPoint,b,Math.min(1,Math.max(hit.wakeStart || 0,(elapsed-.42)/run)));
            if (Math.hypot(head.x-tail.x,head.y-tail.y) > .001) frame.wake = {head,tail};
        }
    }
    if (time >= hit.time+impactDelay && age < impactDelay+impactTail(kind)) {
        const landing = exchangeLanding(hit);
        frame.impactAge = (age-impactDelay)/impactTail(kind);
        if (landing?.kind === 'splash') frame.missSplash = landing.point;
        if (landing?.kind === 'impact') frame.impact = 1-frame.impactAge;
    }
    return frame;
}
