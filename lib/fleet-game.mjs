import {displayLength, displayPose, hullOffset, isAir, place, reactToSplash, WORLD_SCALE} from './fleet-motion.mjs';
import {embark, isCarrier, onDeck} from './fleet-deck.mjs';
import {sail, setFormation} from './fleet-formation.mjs';
import {recordShipDamage, SHIP_SINK_TIME} from './fleet-damage.mjs';
import {idleSwivel, poseFittings, SWIVELS} from './fleet-swivels.mjs';
import {MODELS} from './fleet-models.mjs';
import {flightState, fly, beginPass, passKind, spaceFlights} from './fleet-flight.mjs';
import {createExchange, effectKind, exchangeLanding} from './fleet-effects.mjs';
import {needsResupply} from './fleet-sortie.mjs';
import {completedEvasion, scheduleEvasion, updateEvasion} from './fleet-evasion.mjs';
import {coversAirBurst} from './fleet-air-guns.mjs';
import {airEvading, tailThreats} from './fleet-dogfight.mjs';
import {SHIP_GUNS, SHIP_MOUNTS} from './fleet-mounts.mjs';
export {isAir, place, MODELS};
export const STEP = .1;
export const AIR_SPLASH_TIME = 1;

// Distances, endurance and timing are board-game values on a 100 × 64 board.
export const LIMIT = 300;
export const SIDES = ['red', 'blue'];
export const SIDE_NAME = {red: '赤城舰队', blue: '约克城舰队'};
export const POLICIES = {free: '自由行动', guard: '照应旗舰', press: '主动争胜'};
export const ACTIONS = {advance: '争夺旗舰', guard: '照应旗舰', contest: '就近交锋'};
export const FLEETS = {
    red: [['ship'], ['arashi', 'nowaki', 'haruna'], ['zero', 'val']],
    blue: [['yorktown', 'northampton'], ['hammann', 'sub'], ['wildcat', 'dauntless', 'devastator']],
};
const STATS = {
    旗舰: [240, .38, 5, 27], 轻型护航: [88, .64, 4, 23], 重型护航: [120, .47, 5, 25],
    战斗机: [20, 2.9, 1.2, 5], 攻击机: [28, 2.15, 2, 9],
};
export const clamp = (n, min, max) => Math.max(min, Math.min(max, n));
export const slotType = slot => slot === 0 ? 0 : slot < 3 ? 1 : 2;
const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const other = side => side === 'red' ? 'blue' : 'red';
const sheltered = unit => unit.entry || onDeck(unit) || unit.phase === 'offboard';
function availableEffect(unit, target) {
    const kind = effectKind(unit, target);
    return kind && (!isAir(unit) || unit.ammo[kind] > 0) ? kind : null;
}

export function defaultLayout() {
    const models = {
        red: ['ship','arashi','haruna','zero','val','zero','val','zero','val'],
        blue: [FLEETS.blue[0][0],'hammann','sub','wildcat','dauntless','wildcat','devastator','wildcat','dauntless'],
    };
    const points = [[17,32],[23,22],[23,42],[40,9],[40,55],[19,15],[38,31],[18,49],[11,41]];
    return SIDES.flatMap(side => points.map(([x, y], slot) => ({
        id: side + slot, side, slot, model: models[side][slot], policy: 'free', x: side === 'red' ? x : 100-x, y,
    })));
}

export function restoreLayout(saved) {
    const layout = defaultLayout();
    if (!Array.isArray(saved) || saved.length !== layout.length) return layout;
    const placed = [];
    for (const unit of layout) {
        const item = saved.find(candidate => candidate?.id === unit.id);
        if (!item || !FLEETS[unit.side][slotType(unit.slot)].includes(item.model) ||
            !Object.hasOwn(POLICIES, item.policy) || !Number.isFinite(item.x) || !Number.isFinite(item.y)) {
            return defaultLayout();
        }
        unit.model = item.model;
        unit.policy = item.policy;
        place(unit, item.x, item.y, placed);
        placed.push(unit);
    }
    return layout;
}

const MATCH_STYLES = ['patrol', 'push', 'escort'];
export function matchStyle(seed) {
    return MATCH_STYLES[(seed >>> 0) % MATCH_STYLES.length];
}

const escortSlot = seed => seed & 1 ? 2 : 1;

export function startGame(layout, previewTime = null, evasionSeed = 0, style = null) {
    const units = layout.map(item => {
        const [maxHp, speed, power, reach] = STATS[MODELS[item.model][1]];
        return {...item, maxHp, hp: maxHp, speed, power, reach, cooldown: 0, surfaceSalvos: 0,
            ...(isAir(item) ? flightState(item) : {}),
            entry: null,
            heading: item.side === 'red' ? 0 : Math.PI, sailSpeed: 0, turnRate: 0, nextChoice: 0, modelUntil: 0,
            action: 'contest', target: null, reason: '正在读取开局方针。', source: 'local'};
    });
    const placed = [];
    for (const ship of units.filter(unit => !isAir(unit))) {
        place(ship, ship.x, ship.y, placed);
        if (SWIVELS[ship.model]) ship.swivels = SWIVELS[ship.model].map((rig,i) =>
            previewTime === null ? 0 : idleSwivel(rig,i,previewTime));
        placed.push(ship);
    }
    const flagships = placed.filter(ship => ship.slot === 0);
    // Don't announce a move that the player's explicit orders rule out.
    const free = flagships.filter(ship => ship.policy === 'free');
    if ((style === 'push' && !free.length) ||
        (style === 'patrol' && !free.some(isCarrier)) ||
        (style === 'escort' && !placed.some(ship => ship.slot === escortSlot(evasionSeed) && ship.policy === 'free'))) {
        style = 'custom';
    }
    setFormation(placed, flagships, style);
    embark(units);
    const game = {time:0,units,winner:null,hits:[],sequence:0,paused:false,evasionSeed,style};
    if (style === 'push') {
        game.pushSide = free.length === 1 ? free[0].side : (evasionSeed & 1 ? 'red' : 'blue');
    }
    return game;
}

function nearest(unit, candidates) {
    return candidates.reduce((best, next) => !best || distance(unit, next) < distance(unit, best) ? next : best, null);
}

function resolveTarget(game, unit) {
    const foe = other(unit.side);
    if (unit.action === 'guard') return game.units.find(u => u.side === unit.side && u.slot === 0);
    if (unit.action === 'advance') return game.units.find(u => u.side === foe && u.slot === 0);
    return nearest(unit, game.units.filter(u => u.side === foe && u.hp > 0 && !sheltered(u) && availableEffect(unit, u)));
}

function decideLocally(game, unit) {
    const flagship = game.units.find(u => u.side === unit.side && u.slot === 0);
    // Match styles only steer local decisions. Keep the player's saved orders
    // intact so that the model and replay see the actual deployment.
    const freeShip = unit.policy === 'free' && !isAir(unit);
    if (freeShip && game.style === 'push' && unit.side === game.pushSide && flagship.policy === 'free') {
        unit.action = unit === flagship ? 'advance' : 'guard';
        unit.reason = unit === flagship ? '旗舰带队前出，护航舰随行。' : '跟随前出的旗舰，保持编队。';
    } else if (freeShip && game.style === 'escort' && unit.slot === escortSlot(game.evasionSeed) &&
        (unit.slot === 2 || game.time >= 20)) {
        unit.action = 'advance';
        unit.reason = unit.slot === 1 ? '作为第一艘护航舰，先行离队推进。' : '作为第二艘护航舰，先行离队推进。';
    } else if (unit.policy === 'guard' || (unit.policy === 'free' && unit.slot !== 0 && flagship.hp < flagship.maxHp * .45)) {
        unit.action = 'guard';
        unit.reason = unit.policy === 'guard' ? '按开局方针留在旗舰附近。' : '己方旗舰耐久偏低，回到它身边。';
    } else if (unit.policy === 'press' || (unit.slot === 0 && !isCarrier(unit)) || passKind(unit.model)) {
        unit.action = 'advance';
        unit.reason = unit.policy === 'press' ? '按主动争胜方针推进，争取尽早结束对局。' : '对方旗舰仍在场，向胜利目标推进。';
    } else if (isCarrier(unit)) {
        unit.action = 'contest';
        unit.reason = game.style === 'patrol' ? '沿中路巡航，为舰载机起降保持航速。' : '在己方部署海域巡航，为舰载机起降保持航速。';
    } else if (!isAir(unit)) {
        unit.action = 'contest';
        unit.reason = '按开局布阵随旗舰行动，留意附近的交锋。';
    } else {
        unit.action = 'contest';
        unit.reason = '选择距离最近的对手参与交锋。';
    }
    unit.source = 'local';
}

// The surface target occupies an oval on the tabletop. Its position is sampled
// at the presentation's contact time, including when it falls between game ticks.
function coversLandingMark(unit, pose, mark) {
    const length = displayLength(unit)/WORLD_SCALE;
    const {along, across} = hullOffset(pose, mark.x, mark.y);
    return (along/(.48*length))**2 + (across/(.075*length))**2 <= 1;
}

// Resolve in the miniature's YZX frame once. Debris and falling aircraft keep
// their contact velocity even after the unit leaves the simulation.
function recordAirDamage(unit,pose,event,at,dt) {
    const damage = unit.airDamage ??= {marks:[],trail:[]};
    const {along,across} = hullOffset(pose,event.toPoint.x,event.toPoint.y);
    const rise = event.toPoint.z-pose.altitude;
    const vertical = rise*Math.cos(pose.pitch)-along*Math.sin(pose.pitch);
    const mark = {
        id:event.id,at,...pose,
        along:WORLD_SCALE*(along*Math.cos(pose.pitch)+rise*Math.sin(pose.pitch)),
        across:WORLD_SCALE*(across*Math.cos(pose.bank)-vertical*Math.sin(pose.bank)),
        vx:(unit.x-unit.lastX)/dt, vy:(unit.y-unit.lastY)/dt,
        vz:clamp((unit.altitude-unit.lastAltitude)/dt,-1.1,1.1),
        level:unit.hp>unit.maxHp/2 ? 1 : unit.hp>unit.maxHp/4 ? 2 : 3,
    };
    event.airContact = {index:damage.marks.length,fatal:!unit.hp};
    damage.marks.push(mark);
    if (!unit.hp) {
        const gravity = 3.1;
        damage.fallAt = at;
        const duration = clamp((mark.vz+Math.sqrt(mark.vz**2+2*gravity*Math.max(.08,pose.altitude)))/gravity,.35,2.15);
        unit.submergedAt = at+duration;
        damage.splash = {x:pose.x+mark.vx*.64*duration,y:pose.y+mark.vy*.64*duration,z:0};
    }
}

function settleArrivals(game, dt) {
    const due = [];
    for (const event of game.hits) {
        if (event.outcome !== 'pending') continue;
        const at = event.time + event.impactDelay;
        const unit = game.units.find(u => u.id === event.to);
        if (!unit?.hp || onDeck(unit) || unit.phase === 'offboard') { event.outcome = 'cancelled'; continue; }
        const blend = clamp(1-(game.time-at)/dt,0,1);
        const pose = displayPose(unit,blend);
        if (!event.surfaceTarget && !event.fixedGun) {
            const offset = event.contactOffset;
            event.toPoint = {x:pose.x+offset.x, y:pose.y+offset.y, z:pose.altitude+offset.z};
        }
        if (at <= game.time+1e-9) due.push({event,unit,pose,at});
    }
    // Resolve in contact order, then evaluate both flagships together for this tick.
    due.sort((a,b) => a.at-b.at);
    for (const {event,unit,pose,at} of due) {
        if (!unit.hp) { event.outcome = 'cancelled'; continue; }
        const missed = event.surfaceTarget ?
            !coversLandingMark(unit,pose,event.toPoint) ||
                (event.fixedGun && event.toPoint.z > displayLength(unit)*.11/WORLD_SCALE) :
            event.fixedGun && !coversAirBurst(pose,event.toPoint);
        if (missed) {
            event.outcome = 'miss';
            if (completedEvasion(unit,event,pose)) {
                event.evaded = true;
                unit.lastDodgeAt = at;
            }
            const landing = exchangeLanding(event);
            if (landing) reactToSplash(unit,pose,landing.point);
            continue;
        }
        event.outcome = 'hit';
        event.hpLoss = Math.min(unit.hp,event.power);
        unit.hp -= event.hpLoss;
        if (event.surfaceTarget) recordShipDamage(unit, pose, event, at);
        else recordAirDamage(unit,pose,event,at,dt);
        if (!unit.hp) {
            if (!isAir(unit)) unit.submergedAt = at+SHIP_SINK_TIME;
            unit.sailSpeed = 0;
            // Stop at the contact pose for the sinking animation.
            unit.x = unit.lastX = pose.x; unit.y = unit.lastY = pose.y;
            unit.heading = unit.lastHeading = pose.heading;
            if (isAir(unit)) {
                unit.flightMix = unit.lastFlightMix = pose.flightMix;
                unit.altitude = unit.lastAltitude = pose.altitude; unit.pitch = unit.lastPitch = pose.pitch;
                unit.bank = unit.lastBank = pose.bank; unit.propellerAngle = unit.lastPropellerAngle = pose.propellerAngle;
            }
        }
    }
}

export function displayedHp(game, unit, time) {
    let hp = unit.hp;
    for (const hit of game.hits) {
        if (hit.to===unit.id && hit.hpLoss && hit.time+hit.impactDelay>time+1e-9) hp += hit.hpLoss;
    }
    return hp;
}

function queueExchange(game, unit, rival, exchange, power) {
    exchange.outcome = 'pending';
    exchange.power = power;
    scheduleEvasion(exchange,rival,game.evasionSeed);
    if (!exchange.surfaceTarget && !exchange.fixedGun) {
        exchange.contactOffset = {x:exchange.toPoint.x-rival.x, y:exchange.toPoint.y-rival.y,
            z:exchange.toPoint.z-rival.altitude};
    }
    game.sequence++;
    game.hits.push(exchange);
    unit.lastExchangeKind = exchange.kind;
    unit.lastMountName = exchange.mount;
}

function fireShip(game, unit, live, dt) {
    const battery = SHIP_GUNS[unit.model] ?? [];
    const mounts = SHIP_MOUNTS[unit.model];
    const enemies = live.filter(u=>u.side!==unit.side && u.hp>0 && !sheltered(u));
    const ships = enemies.filter(u=>!isAir(u) && distance(unit,u)<=unit.reach+1);
    const surface = ships.find(u=>u.id===unit.target) ?? nearest(unit,ships);
    const aircraft = mounts?.burst ? nearest(unit,enemies.filter(u=>isAir(u) && distance(unit,u)<=8)) : null;
    poseFittings(unit,surface ?? enemies.find(u=>u.id===unit.target && !isAir(u)),game.time,dt,aircraft);
    if (unit.cooldown > 0) return;

    const now = game.time, salvo = [];
    let torpedo = false;
    if (aircraft && now+1e-9 >= (unit.defenseReadyAt ?? 0)) {
        const shot = createExchange(unit,aircraft,game.sequence+1,now,{kind:'burst',mount:mounts.burst});
        if (shot) {
            queueExchange(game,unit,aircraft,shot,unit.power);
            unit.defenseReadyAt = now+2.8;
        }
    }
    if (surface && mounts?.torpedo && (!battery.length || unit.surfaceSalvos%3===2) &&
        now+1e-9 >= (unit.torpedoReadyAt ?? 0)) {
        const shot = createExchange(unit,surface,game.sequence+1,now,{kind:'torpedo',mount:mounts.torpedo});
        if (shot) {
            queueExchange(game,unit,surface,shot,unit.power);
            unit.torpedoReadyAt = now+(battery.length ? 7.8 : 2.8);
            torpedo = true;
        }
    }
    if (surface) {
        const range = distance(unit,surface);
        for (const [index,mount] of battery.entries()) {
            if (now+1e-9 < (unit.gunReadyAt?.[index] ?? 0) || range > (unit.reach+1)*mount.reach) continue;
            const shot = createExchange(unit,surface,game.sequence+salvo.length+1,now,{kind:'shell',mount,index});
            if (!shot) continue;
            (unit.gunReadyAt ??= [])[index] = now+mount.reload;
            salvo.push({shot,mount});
        }
        for (const {shot,mount} of salvo) {
            shot.salvoSize = salvo.length;
            queueExchange(game,unit,surface,shot,unit.power*mount.share);
        }
    }
    if (torpedo || salvo.length) unit.surfaceSalvos++;
    if (salvo.length > 1) unit.lastMountName = salvo.length+' 座炮位齐射';
}

export function stepGame(game, dt) {
    if (game.winner || game.paused || dt <= 0) return;
    // The interactive clock uses fixed steps. Also cover callers advancing a larger interval.
    while (dt > STEP + 1e-9 && !game.winner) {
        stepGame(game, STEP);
        dt -= STEP;
    }
    if (game.winner) return;
    dt = Math.min(dt, LIMIT - game.time);
    game.time += dt;
    game.hits = game.hits.filter(hit => hit.time + hit.duration + STEP > game.time);
    const live = game.units.filter(u => u.hp > 0);
    const tails = tailThreats(live);
    const ships = game.units.filter(unit => !isAir(unit) && (unit.hp > 0 || unit.submergedAt > game.time));
    const flagships = ships.filter(ship => ship.slot === 0);
    const releases = new Map();
    // A deck pose uses the carrier at the end of this tick, even for reordered rosters.
    const sailing = live.filter(u=>!isAir(u)).sort((a,b) => a.slot-b.slot);
    for (const unit of [...sailing, ...live.filter(isAir)]) {
        unit.lastX = unit.x; unit.lastY = unit.y; unit.lastHeading = unit.heading;
        if (game.time >= unit.nextChoice && game.time >= unit.modelUntil) {
            decideLocally(game, unit);
            unit.nextChoice = game.time + 2 + (unit.variation || 0);
        }
        const target = resolveTarget(game, unit);
        unit.target = unit.pass && !unit.pass.released ? unit.pass.target : target?.id;
        if (!isAir(unit)) {
            updateEvasion(unit,game.hits,game.time);
            sail(unit, target, ships, flagships, game.time, dt, game.style);
            if (unit.detour && !unit.evasion) unit.sailing = '转向开阔水域';
        } else {
            const released = fly(unit, target, game, dt, tails.get(unit.id));
            if (unit.resupply) unit.target = null;
            if (released) releases.set(unit, released);
        }
    }
    spaceFlights(live,dt);
    settleArrivals(game,dt);
    for (const unit of live) {
        // Short fixed-step history keeps the smoke ribbon on the same curved
        // flight path when the camera switches, pauses or seeks backwards.
        if (unit.airDamage && unit.hp) {
            const {trail,marks} = unit.airDamage;
            if (marks.at(-1).level >= 2 || game.time-marks.at(-1).at < .6) {
                trail.push({at:game.time,x:unit.x,y:unit.y,altitude:unit.altitude,
                    heading:unit.heading,bank:unit.bank,pitch:unit.pitch});
                if (trail.length > 10) trail.shift();
            }
        }
        unit.cooldown -= dt;
        if (sheltered(unit) || unit.launch || unit.resupply || needsResupply(unit) || !unit.hp || airEvading(unit)) continue;
        if (!isAir(unit)) {
            fireShip(game,unit,live,dt);
            continue;
        }
        let rival = releases.get(unit);
        if (rival && !rival.hp) continue;
        if (!rival) {
            if (unit.cooldown > 0 || unit.pass) continue;
            const nearby = live.filter(u => {
                return u.side !== unit.side && u.hp > 0 && !sheltered(u) && distance(u, unit) <= unit.reach+1 && availableEffect(unit, u);
            });
            rival = nearby.find(u => u.id === unit.target) || (unit.phase !== 'counter' && nearest(unit, nearby));
            if (!rival) continue;
            if (passKind(unit.model) && !isAir(rival)) {
                beginPass(unit, rival);
                unit.target = rival.id;
                continue;
            }
        }
        const exchange = createExchange(unit, rival, game.sequence + 1, game.time);
        if (!exchange) continue;
        unit.ammo[exchange.kind]--;
        unit.cooldown = 2.8 + (unit.variation || 0);
        queueExchange(game,unit,rival,exchange,unit.power);
        if (releases.has(unit)) unit.droppedAt = game.time;
        if (!isAir(rival)) unit.surfaceSalvos++;
    }
    const [red, blue] = SIDES.map(side => game.units.find(u => u.side === side && !u.slot));
    if (!red.hp || !blue.hp || game.time >= LIMIT) {
        for (const hit of game.hits) if (hit.outcome === 'pending') hit.outcome = 'cancelled';
        const diff = red.hp / red.maxHp - blue.hp / blue.maxHp;
        game.winner = diff === 0 ? 'draw' : diff > 0 ? 'red' : 'blue';
    }
}

export function snapshot(game, side) {
    return {side, time: Math.floor(game.time), units: game.units.map(u => ({
        id: u.id, kind: MODELS[u.model][1], hp: Math.ceil(100 * u.hp / u.maxHp), policy: u.policy, action: u.action,
        lane: u.y < 22 ? 'upper' : u.y > 42 ? 'lower' : 'middle',
        zone: u.x < 40 ? 'red' : u.x > 60 ? 'blue' : 'center',
    }))};
}

export function applyDecisions(game, side, decisions) {
    if (game.winner || !Array.isArray(decisions)) return;
    for (const item of decisions) {
        const unit = game.units.find(u => u.side === side && u.id === item?.id && u.hp > 0);
        if (!unit || unit.resupply || !Object.hasOwn(ACTIONS, item.action) || typeof item.reason !== 'string' || !item.reason.trim()) continue;
        unit.action = item.action;
        unit.reason = item.reason.trim().slice(0, 90);
        unit.reasonEn = typeof item.reasonEn === 'string' ? item.reasonEn.trim().slice(0, 240) : '';
        unit.source = 'model';
        unit.modelUntil = game.time + 28;
        unit.target = resolveTarget(game, unit)?.id;
    }
}
