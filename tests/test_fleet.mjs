import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {english} from '../lib/i18n/translate.mjs';
import {defaultLayout, place, startGame, stepGame, snapshot, applyDecisions, displayedHp, LIMIT} from '../lib/fleet-game.mjs';
import {FleetAI} from '../lib/fleet-ai.mjs';
import {shipDamageAt, SHIP_SINK_TIME} from '../lib/fleet-damage.mjs';
import {hullOffset} from '../lib/fleet-motion.mjs';

const tick = (game, count = 1) => { for (let i = 0; i < count; i++) stepGame(game, .1); };
const fresh = () => startGame(defaultLayout());
const byId = (units, id) => units.find(u => u.id === id);
function cruiserLayout() {
    const layout = defaultLayout();
    byId(layout, 'blue0').model = 'northampton';
    return layout;
}

test('deployment bounds, copied lineup and blue aircraft entry with the cruiser flagship', () => {
    const layout = cruiserLayout();
    place(layout[1], 120, -3);
    assert.deepEqual([layout[1].x, layout[1].y], [46, 5]);
    const deployment = byId(layout, 'blue3');
    place(deployment, 14, 100);
    deployment.policy = 'guard';
    assert.deepEqual([deployment.x, deployment.y], [54, 59]);
    const game = startGame(layout);
    const air = byId(game.units, 'blue3');
    assert.equal(air.x, 100);
    assert.deepEqual(air.entry, {x:54, y:59});
    tick(game, 200);
    assert.equal(air.entry, null);
    assert.equal(air.action, 'guard');
    assert.deepEqual([deployment.x, deployment.y, deployment.policy], [54, 59, 'guard']);
    assert.deepEqual(byId(startGame(layout).units, 'blue3').entry, {x:54, y:59});
});

test('flagship loss, simultaneous elimination and timed outcomes', () => {
    for (const [red, blue, expected] of [[0, 1, 'blue'], [1, 0, 'red'], [0, 0, 'draw']]) {
        const game = fresh(); game.units[0].hp = red; byId(game.units, 'blue0').hp = blue;
        tick(game); assert.equal(game.winner, expected);
    }
    const game = startGame(cruiserLayout()), [red, blue] = game.units.filter(u => !u.slot);
    Object.assign(red, {x:39, y:32, heading:1.95, hp:1}); Object.assign(blue, {x:61, y:32, hp:1});
    tick(game); assert.equal(game.winner, null);
    assert.deepEqual([red.hp,blue.hp],[1,1]);
    tick(game,6); assert.equal(game.winner, 'draw');
    for (const [redHP, blueHP, result] of [[80,80,'draw'], [90,80,'red'], [80,90,'blue']]) {
        const game = fresh(); game.time = LIMIT - .02;
        game.units[0].hp = redHP; byId(game.units, 'blue0').hp = blueHP;
        tick(game); assert.equal(game.time, LIMIT); assert.equal(game.winner, result);
    }
});

test('an exchange settles at contact once, survives a lost shooter, and can splash beyond a moving hull', () => {
    for (const offset of [0, 1.7, 5]) {
        const g = fresh(), ship = byId(g.units,'red2'), target = byId(g.units,'blue0');
        for (const u of g.units) u.cooldown = 200;
        Object.assign(ship,{x:36,y:32,heading:0,cooldown:0});
        Object.assign(target,{x:58,y:32});
        tick(g);
        const shot = g.hits.find(h => h.from===ship.id && h.to===target.id);
        assert.ok(shot);
        assert.equal(shot.outcome,'pending');
        assert.equal(target.hp,target.maxHp);
        const landing = {...shot.toPoint};
        ship.hp=0;
        target.y += offset;
        tick(g,5);
        assert.equal(shot.outcome,'pending');
        assert.equal(target.splashTurn, undefined);
        g.paused=true; stepGame(g,4); g.paused=false;
        assert.equal(target.hp,target.maxHp);
        tick(g);
        assert.equal(shot.outcome,offset ? 'miss' : 'hit');
        assert.equal(Boolean(target.splashTurn), offset === 1.7);
        assert.deepEqual(shot.toPoint,landing);
        const expected = target.maxHp-(offset ? 0 : shot.power);
        assert.equal(target.hp,expected);
        assert.equal(displayedHp(g,target,shot.time+shot.impactDelay-.001),target.maxHp);
        assert.equal(displayedHp(g,target,shot.time+shot.impactDelay+.001),expected);
        assert.equal(shipDamageAt(target,shot.time+shot.impactDelay-.001).level,0);
        assert.equal(shipDamageAt(target,shot.time+shot.impactDelay+.001).level,offset ? 0 : 1);
        tick(g,6);
        assert.equal(target.hp,expected);
        assert.equal(shipDamageAt(target,g.time).level,offset ? 0 : 1);
    }
});

test('surface damage uses timed local marks and the last impact starts a six-second sinking animation', () => {
    const game = fresh(), target=byId(game.units,'blue0');
    for (const unit of game.units) unit.cooldown=500;
    function impact(power, across) {
        const landing = game.time+.05;
        game.hits.push({kind:'shell', outcome:'pending', to:target.id, time:game.time, impactDelay:.05,
            power, duration:.6, surfaceTarget:true, toPoint:{x:target.x,y:target.y+across,z:.3}});
        tick(game);
        return landing;
    }
    const first = impact(100,.12), smoke = impact(20,.12), fire = impact(60,.12);
    assert.equal(shipDamageAt(target,first-.001).level,0);
    assert.equal(shipDamageAt(target,first).level,1);
    assert.equal(shipDamageAt(target,smoke).level,2);
    assert.equal(shipDamageAt(target,fire).level,3);
    assert.equal(target.damage.marks.filter(Boolean).length,1);
    const mark = target.damage.marks.find(Boolean);
    assert.ok(mark.across < 0);
    assert.deepEqual(mark.times,[first,smoke,fire]);
    const contact = impact(60,-.1);
    assert.equal(game.winner,'red');
    assert.equal(target.submergedAt,contact+SHIP_SINK_TIME);
    assert.equal(shipDamageAt(target,contact-.001).sinking,false);
    const half = shipDamageAt(target,contact+3);
    assert.ok(half.drop > 0 && half.roll < 0);
    assert.equal(shipDamageAt(target,target.submergedAt).progress,1);
    assert.equal(shipDamageAt(byId(fresh().units,'blue0'),game.time).level,0);
});

test('the time limit cancels unfinished exchanges', () => {
    const g=fresh(), shooter=byId(g.units,'red2'), target=byId(g.units,'blue0');
    for (const u of g.units) u.cooldown=200;
    Object.assign(shooter,{x:36,y:32,heading:0,cooldown:0});
    Object.assign(target,{x:58,y:32});
    g.time=LIMIT-.2;
    tick(g,2);
    assert.equal(g.winner,'draw');
    assert.equal(target.hp,target.maxHp);
    assert.equal(g.hits.find(h=>h.from===shooter.id).outcome,'cancelled');
});

test('unattended local match reaches a result and pause freezes the game', () => {
    const game = fresh();
    game.paused = true; const before = structuredClone(game); tick(game, 50); assert.deepEqual(game, before);
    game.paused = false;
    tick(game, 3001);
    assert.ok(game.winner); assert.ok(game.sequence > 0);
    const after = structuredClone(game); tick(game); assert.deepEqual(game, after);
});

test('individual model intention changes movement and expires to local rules', () => {
    const game = fresh(), unit = game.units[1], local = fresh();
    tick(game); tick(local);
    const reason = '此轮向对方旗舰推进。';
    applyDecisions(game,'red',[{id:unit.id, action:'advance', reason}, {id:'blue1', action:'guard', reason},
        {id:'red2', action:'unknown', reason}]);
    tick(game, 2); tick(local, 2);
    assert.equal(unit.source, 'model'); assert.equal(unit.target, 'blue0'); assert.equal(unit.reason, reason);
    assert.equal(unit.sailing,'独立推进'); assert.equal(local.units[1].stationLeader,'red0');
    assert.notEqual(unit.x, local.units[1].x); assert.equal(game.units[2].source, 'local'); assert.equal(byId(game.units, 'blue1').source, 'local');
    tick(game, 290); assert.equal(unit.source, 'local');
    const board = snapshot(game,'red'); assert.equal(board.units.length, 18); assert.ok(board.units.every(u=>typeof u.hp === 'number'));
});

test('an escort turns with its deployed side and recovers the station after a temporary displacement', () => {
    for (const side of [-1,1]) {
        const layout = defaultLayout().filter(unit => ['red0','red1','blue0'].includes(unit.id));
        Object.assign(layout[1],{x:17,y:32+side*10,policy:'guard'});
        const game = startGame(layout), [flag, escort] = game.units;
        tick(game,300);
        assert.ok(Math.abs(flag.heading) > .1);
        const offset = () => hullOffset(flag,escort.x,escort.y);
        assert.ok(Math.abs(offset().across-side*10) < 1);
        escort.x -= 4.5;
        tick(game);
        assert.equal(escort.formationState,'returning');
        tick(game,350);
        assert.ok(Math.abs(offset().across-side*10) < 2);
        assert.ok(Math.abs(offset().along) < 2);
        assert.equal(escort.formationState,'following');
    }
});

const flush = () => new Promise(resolve => setImmediate(resolve));
test('batched requests respect cooldown, in-flight limit, pause, expiry and match changes', async () => {
    const calls = [];
    const ai = new FleetAI((board, signal) => new Promise((resolve, reject) => calls.push({board, signal, resolve, reject})));
    const g = fresh();
    ai.update(g, 0); ai.update(g, 500); ai.update(g, 13500);
    assert.deepEqual(calls.map(c => c.board.side), ['red','blue']);
    const reply = {provider:'test', decisions:[{id:'red1',action:'guard',reason:'该棋子靠近己方旗舰。'}]};
    calls[0].resolve(reply); calls[1].reject(new Error('timeout')); await flush();
    g.paused = true; ai.update(g, 14000); assert.equal(g.units[1].source, 'local');
    g.paused = false; ai.update(g, 14500); assert.equal(g.units[1].source,'model');
    assert.equal(calls.length, 4);
    ai.reset(); assert.ok(calls[2].signal.aborted);
    calls[2].resolve(reply); calls[3].resolve(reply); await flush();
    const next = fresh(); ai.update(next, 15000); assert.equal(next.units[1].source,'local');
    calls[4].resolve(reply); calls[5].resolve({provider:'local',decisions:[]}); await flush();
    ai.update(next, 36000); assert.equal(next.units[1].source,'local'); // expired while paused/backgrounded
    ai.reset(); calls[6].resolve(reply); calls[7].resolve(reply); await flush();
});

test('ship acceleration, heading and displacement remain continuous after an order reversal', async () => {
    const {moveShip, angleDelta, displayPose} = await import('../lib/fleet-motion.mjs');
    const degree = Math.PI/180, dt = .1;
    for (const [slot, maxDegrees] of [[0,1], [1,1.8], [2,1.3]]) {
        const ship = fresh().units[slot], ships = [ship];
        const maxRate = maxDegrees*degree;
        for (let i=0; i<160; i++) {
            const destination = {x: i<80 ? 90 : 5, y:ship.y};
            const before = {...ship};
            moveShip(ship, destination, 0, dt, ships);
            const dx = ship.x-before.x, dy = ship.y-before.y;
            const yaw = Math.abs(angleDelta(ship.heading-before.heading));
            assert.ok(Math.hypot(dx,dy) <= ship.speed*dt + 1e-8);
            assert.ok(Math.abs(ship.sailSpeed-before.sailSpeed) <= (slot === 0 ? .01301 : .02101));
            assert.ok(yaw <= maxRate*dt*ship.sailSpeed/ship.speed + 1e-8);
            assert.ok(Math.abs(ship.turnRate-before.turnRate) <= maxRate*.20*dt + 1e-8);
            assert.ok(Math.abs(dx*Math.sin(ship.heading)-dy*Math.cos(ship.heading)) < 1e-10);
            if (i === 0) assert.ok(ship.sailSpeed > 0 && ship.sailSpeed < .015);
        }
        assert.ok(Math.abs(ship.heading) > degree);
        assert.ok(Math.abs(ship.heading) < maxRate*8);
    }
    const pose = displayPose({x:10,y:5,heading:-3.12,lastX:9,lastY:5,lastHeading:3.12},.5);
    assert.ok(Math.abs(pose.heading-Math.PI) < .001);
    assert.equal(pose.x,9.5);
});

test('a ship stopped at another hull cannot pivot in place', async () => {
    const {moveShip, hullRadius} = await import('../lib/fleet-motion.mjs');
    const [ship, other] = fresh().units;
    Object.assign(ship, {x:40, y:32, heading:0, sailSpeed:.3, turnRate:.01});
    Object.assign(other, {x:40+hullRadius(ship)+hullRadius(other), y:32});
    for (let i=0; i<40; i++) moveShip(ship, {x:70, y:40}, 0, .1, [ship,other]);
    assert.deepEqual([ship.x,ship.y,ship.heading,ship.turnRate],[40,32,0,0]);
});

test('opposing flagships keep moving and turning at engagement distance', async () => {
    const {angleDelta} = await import('../lib/fleet-motion.mjs');
    for (const model of ['northampton', 'yorktown']) {
        const layout = defaultLayout().filter(u => u.slot === 0);
        layout[0].x = 36; layout[1].x = 64; layout[1].model = model;
        const game = startGame(layout);
        tick(game, 300);
        const travel = [0, 0], turn = [0, 0];
        let movingSalvos = 0;
        for (let i = 0; i < 700 && !game.winner; i++) {
            tick(game);
            const [red, blue] = game.units;
            if (Math.hypot(red.x-blue.x, red.y-blue.y) > red.reach+1) continue;
            for (const [index, ship] of game.units.entries()) {
                travel[index] += Math.hypot(ship.x-ship.lastX, ship.y-ship.lastY);
                turn[index] += Math.abs(angleDelta(ship.heading-ship.lastHeading));
            }
            movingSalvos += game.hits.filter(hit => hit.time === game.time && hit.kind === 'shell'
                && byId(game.units, hit.from).sailSpeed > .01).length;
        }
        for (const distance of travel) assert.ok(distance > 1, model);
        for (const yaw of turn) assert.ok(yaw > Math.PI/36, model);
        if (model === 'northampton') assert.ok(movingSalvos > 0);
    }
});

test('a nearby splash gently deflects a moving hull, then the course cue expires', async () => {
    const {moveShip, reactToSplash} = await import('../lib/fleet-motion.mjs');
    for (const side of [-1, 1]) {
        const ship = fresh().units[0], destination = {x:90, y:32};
        Object.assign(ship, {x:30, y:32, heading:0, sailSpeed:ship.speed});
        reactToSplash(ship, ship, {x:ship.x, y:ship.y + side});
        assert.equal(ship.heading, 0);
        for (let i = 0; i < 40; i++) moveShip(ship, destination, 0, .1, [ship]);
        assert.ok(ship.heading * side < 0);
        assert.ok(Math.abs(ship.heading) < 4*Math.PI/180);
        for (let i = 0; i < 45; i++) moveShip(ship, destination, 0, .1, [ship]);
        assert.equal(ship.splashTurn, undefined);
    }
});

test('surface hulls stay separated in deployment, crowded turns, escorts and near the board edge', async () => {
    const {hullRadius, isAir, shipSpacing} = await import('../lib/fleet-motion.mjs');
    for (const pattern of ['default', 'crowded', 'corner', 'crossing']) {
        const layout = defaultLayout();
        for (const unit of layout.filter(u => !isAir(u))) {
            if (pattern === 'crowded' || pattern === 'corner') {
                unit.x = unit.side === 'red' ? 46 : 54; unit.y = pattern === 'corner' ? 5 : 32;
                unit.policy = unit.slot > 0 ? 'guard' : 'press';
            } else if (pattern === 'crossing') {
                unit.y = unit.side === 'red' ? 30+unit.slot*2 : 34-unit.slot*2;
                unit.policy = 'press';
            }
        }
        const g = startGame(layout);
        function check() {
            const ships = g.units.filter(u => !isAir(u) && (u.hp > 0 || g.time < u.submergedAt));
            for (let i=0; i<ships.length; i++) {
                const a = ships[i], r = hullRadius(a);
                assert.ok(a.x >= r-.00001 && a.x <= 100-r+.00001 && a.y >= r-.00001 && a.y <= 64-r+.00001);
                for (const b of ships.slice(i+1)) {
                    assert.ok(Math.hypot(a.x-b.x,a.y-b.y) >= shipSpacing(a,b)-.00001,
                        pattern+' '+a.id+' / '+b.id+' at '+g.time);
                }
            }
        }
        check();
        while (!g.winner) { stepGame(g,.1); check(); }
    }
    const layout=defaultLayout(), [flag,escort]=layout;
    const flagBefore={...flag}; place(escort,flag.x,flag.y,layout);
    assert.deepEqual(flag,flagBefore);
    assert.ok(Math.hypot(flag.x-escort.x,flag.y-escort.y)>=hullRadius(flag)+hullRadius(escort));
});

test('exchange artwork follows the unit model and the opposing piece, including swapped flight slots', async () => {
    const {effectKind} = await import('../lib/fleet-effects.mjs');
    const g = startGame(cruiserLayout()), [flag, escort, heavy, fighter, bomber] = g.units;
    const [cruiser, destroyer, sub, wildcat, dauntless] = g.units.filter(u=>u.side === 'blue');
    const tbd = {...wildcat,model:'devastator'};
    const effect = (u,v) => effectKind(u,v) ?? undefined;
    for (const u of [flag,cruiser,heavy,escort,destroyer]) assert.equal(effect(u,cruiser),'shell');
    for (const u of [escort,destroyer,{...escort,model:'nowaki'}]) {
        assert.equal(effect({...u,surfaceSalvos:2},cruiser),'torpedo');
    }
    for (const u of [bomber,dauntless,{...fighter,model:'val'}]) assert.equal(effect(u,cruiser),'bomb');
    for (const u of [sub,tbd]) assert.equal(effect(u,flag),'torpedo');
    for (const u of [...g.units,tbd]) assert.equal(effect(u,wildcat), ['haruna','sub'].includes(u.model) ? undefined : 'burst');
    assert.equal(effect({...bomber,model:'zero'},cruiser),'burst');
});

test('bullets and shells fire differently, bombs fall and torpedo foam stays on the water', async () => {
    const {createExchange,exchangeFrame} = await import('../lib/fleet-effects.mjs');
    const g=fresh(), [flag,,heavy,fighter,bomber]=g.units, cruiser=g.units.find(u=>u.id==='blue0'), sub=g.units.find(u=>u.model==='sub');
    const hit=u=>createExchange(u,cruiser,1,0);
    const burst=hit({...fighter,pitch:0}), shell=hit(heavy), bomb=hit(bomber), shipFish=createExchange(sub,flag,1,0);
    const airFish=hit({...fighter, model:'devastator'});
    assert.equal(exchangeFrame(burst,.24).streaks.length,3);
    assert.equal(exchangeFrame(shell,.24).streaks.length,1);
    const early=exchangeFrame(bomb,.16), late=exchangeFrame(bomb,.74);
    assert.ok(early.drop.head.z>late.drop.head.z);
    assert.equal(early.flash,0); assert.equal(late.wake,null);
    const drop=exchangeFrame(airFish,.15);
    assert.ok(drop.drop.head.z>airFish.entryPoint.z); assert.equal(drop.wake,null);
    assert.ok(exchangeFrame(airFish,.33).entrySplash>0);
    for (const torpedo of [airFish,shipFish]) {
        const sample=exchangeFrame(torpedo,.84);
        assert.equal(sample.drop,null); assert.equal(sample.flash,0);
        assert.equal(sample.wake.head.z,torpedo.toPoint.z); assert.equal(sample.wake.tail.z,torpedo.toPoint.z);
        assert.ok(sample.wake.head.z < .02);
        const impact=exchangeFrame(torpedo,torpedo.impactDelay+.1);
        assert.ok(impact.impact>0); assert.equal(impact.wake.head.z,torpedo.toPoint.z);
        assert.equal(exchangeFrame(torpedo,torpedo.duration).wake,null);
    }
    const frozen=structuredClone(shell.fromPoint);
    heavy.x+=5; cruiser.y-=3; assert.deepEqual(shell.fromPoint,frozen);
    assert.equal(exchangeFrame(createExchange(sub,flag,1,0),.01).entrySplash,0);
});

test('surface exchanges leave multiple hull lengths of open water and originate at a fitting', async () => {
    const {isAir, shipSpacing} = await import('../lib/fleet-motion.mjs');
    const g = fresh();
    let salvos = 0;
    while (!g.winner) {
        stepGame(g,.1);
        for (const hit of g.hits.filter(h=>h.time === g.time)) {
            const u = byId(g.units,hit.from), v = byId(g.units,hit.to);
            if (isAir(u)) continue;
            assert.ok(hit.mount);
            if (isAir(v)) continue;
            assert.ok(Math.hypot(u.x-v.x, u.y-v.y) >= shipSpacing(u,v)-1e-6);
            salvos++;
        }
    }
    assert.ok(salvos > 1);
});

test('a miniature without an aircraft-facing mount cannot damage a nearby plane', async () => {
    const {createExchange} = await import('../lib/fleet-effects.mjs');
    const g = fresh(), sub = byId(g.units,'blue2'), fighter = byId(g.units,'red3');
    Object.assign(sub, {x:80,y:3});
    Object.assign(fighter, {x:81,y:3,launch:null,entry:null,phase:'cruise',altitude:fighter.cruise,flightMix:1});
    for (const unit of g.units) if (unit !== sub) unit.cooldown = 200;
    tick(g,10);
    assert.equal(createExchange(sub,fighter,1,0),null);
    assert.ok(!g.hits.some(h=>h.from===sub.id && h.to===fighter.id));
    assert.equal(fighter.hp,fighter.maxHp);
});

test('individual fighters have distinct paths and accept separate orders', async () => {
    const g = fresh(), a = byId(g.units,'red3'), b = byId(g.units,'red5');
    for (const plane of [a,b]) Object.assign(plane,
        {x:40,y:9,heading:0,launch:null,entry:null,phase:'cruise',altitude:plane.cruise,flightMix:1});
    tick(g,18);
    assert.notEqual(a.nextManeuver,b.nextManeuver);
    assert.ok(Math.hypot(a.x-b.x,a.y-b.y) > .1);
    assert.ok(Math.abs(a.altitude-b.altitude) > .1);
    assert.ok(Math.abs(a.bank)+Math.abs(b.bank) > .001);
    applyDecisions(g,'red',[{id:a.id,action:'guard',reason:'留在旗舰附近。'}]);
    tick(g);
    assert.equal(a.target,'red0'); assert.notEqual(b.target,'red0');
});

test('dive and low fly-by each release once from the moving model and recover', async () => {
    const {displayPose} = await import('../lib/fleet-motion.mjs');
    for (const [id, model, kind] of [['red4','val','bomb'],['blue4','dauntless','bomb'],['blue6','devastator','torpedo']]) {
        const g = fresh(), plane = byId(g.units,id);
        assert.equal(plane.model, model);
        const phases = new Set(); let release, lowTime = 0, climbing = false;
        while (!g.winner && !(climbing && plane.phase === 'cruise')) {
            stepGame(g,.1);
            phases.add(plane.phase);
            if (plane.phase === 'skim' && Math.abs(plane.pitch)<.02) lowTime += .1;
            if (plane.phase === 'recover' && plane.pitch > .18 && plane.altitude > plane.lastAltitude) climbing = true;
            for (const hit of g.hits.filter(h=>h.from===id && h.kind===kind && h.time===g.time)) {
                assert.ok(!release);
                release = hit;
                assert.ok(hit.fromPoint.z < plane.altitude);
                assert.ok(Math.hypot(hit.fromPoint.x-plane.x,hit.fromPoint.y-plane.y) < .1);
                assert.ok(kind==='bomb' ? plane.pitch < -.3 && plane.altitude < plane.lastAltitude :
                    lowTime >= .8 && plane.altitude < .5 && Math.abs(plane.pitch)<.02);
                const mid = displayPose(plane,.5);
                assert.equal(mid.altitude,(plane.altitude+plane.lastAltitude)/2);
                assert.equal(mid.pitch,(plane.pitch+plane.lastPitch)/2);
            }
        }
        assert.ok(phases.has(kind==='bomb'?'dive':'approach'));
        assert.ok(release && climbing);
        assert.ok(plane.altitude > 2.5);
    }
});

test('a pass recovers without releasing when its target leaves the board', async () => {
    const g = fresh(), plane = byId(g.units,'red4');
    while (!g.winner && plane.phase !== 'dive') tick(g);
    assert.ok(plane.pass);
    const target = byId(g.units,plane.pass.target);
    assert.notEqual(target.slot,0);
    target.hp = 0;
    tick(g);
    assert.equal(plane.phase,'recover');
    tick(g,30);
    assert.ok(!g.hits.some(h=>h.from===plane.id && h.to===target.id));
});

test('fleet.html uses immersive title and war-room structure with unique ids and complete English i18n', () => {
    const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
    const html = fs.readFileSync(path.join(root, 'fleet.html'), 'utf8');
    const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map(m => m[1]);
    const duplicates = [...new Set(ids.filter((id, i) => ids.indexOf(id) !== i))];
    assert.deepEqual(duplicates, [], 'fleet.html must not contain duplicate ids');
    for (const id of [
        'fleet-shell', 'title-overlay', 'command-shell', 'enter-command', 'quick-start',
        'back-to-title', 'flagship-cards', 'drawer-toggle', 'command-drawer', 'field',
        'scoreboard', 'rules'
    ]) {
        assert.ok(html.includes(`id="${id}"`), `fleet.html should carry #${id}`);
    }
    for (const text of [
        '进入指挥室 →', '直接开战', '← 封面', '收起编成', '选择美方旗舰',
        '指挥模式', '航母 · 甲板放飞', '重巡 · 东侧进场', '每方 9 个单位',
        '5 分钟决胜', '赤城舰队 vs 约克城舰队', '赤城舰队 vs 北安普敦舰队'
    ]) {
        const translated = english(text);
        assert.ok(!/\p{Script=Han}/u.test(translated), `Untranslated Han in "${text}" -> "${translated}"`);
    }
});
