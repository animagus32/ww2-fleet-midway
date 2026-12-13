import test from 'node:test';
import assert from 'node:assert/strict';
import {applyDecisions, defaultLayout, restoreLayout, startGame, STEP, stepGame} from '../lib/fleet-game.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';
import {shipDamageAt, wreckEffectsUntil} from '../lib/fleet-damage.mjs';
import {english} from '../lib/i18n/translate.mjs';

test('review reproduces the played match across external orders, rewinds and the final tick', () => {
    const layout = defaultLayout();
    layout.find(u => u.id === 'blue0').model = 'yorktown';
    const game = startGame(layout, 2.7), history = new FleetReplay(game);
    const sampled = new Map([[0, structuredClone(game)]]);
    const inputs = [36, 55];
    let tick = 0;
    while (!game.winner) {
        tick++;
        stepGame(game, STEP);
        history.record(game);
        if (inputs.includes(tick)) {
            applyDecisions(game, 'blue', [{id:'blue1', action:tick === 36 ? 'guard' : 'advance', reason:'回放测试'}]);
            history.checkpoint(game);
        }
        if ([34, 36, 39, 50, 55, 61, 299, 314].includes(tick) || game.winner) sampled.set(tick, structuredClone(game));
    }
    const final = structuredClone(game);
    for (const index of [tick, 39, 55, 299, 34, 314, 36, 50, 61, 0, tick]) {
        assert.deepEqual(history.seek(index*STEP), sampled.get(index));
    }
    assert.deepEqual(game, final);
    assert.deepEqual(history.seek(-3), sampled.get(0));
    assert.deepEqual(history.seek(game.time+100), final);
    const endOfEffects = Math.max(game.time, ...game.hits.map(h => h.time + h.duration),
        ...game.units.map(wreckEffectsUntil));
    assert.ok(history.duration + 1e-8 >= endOfEffects && history.duration < endOfEffects + STEP);
    assert.equal(history.moments.filter(m => m.label.includes('首架')).length, 2);
    assert.equal(history.moments.at(-1).time, game.time);
    for (const m of history.moments.filter(m => m.label.includes('首架'))) {
        assert.equal(history.seek(m.time).units.find(u => u.id === m.id).phase, 'launchClimb');
    }
    for (const sample of history.integrity) {
        const flags = history.seek(sample.time).units.filter(u => u.slot === 0);
        for (const flag of flags) assert.equal(sample[flag.side], flag.hp / flag.maxHp);
    }
});

test('a submarine sinking gets its own replay even after an earlier loss on the same side', () => {
    const game = startGame(defaultLayout());
    for (const unit of game.units) unit.cooldown = 500;
    for (const [id,impactDelay] of [['blue1',.2],['blue2',.6]]) {
        const ship = game.units.find(u=>u.id===id);
        game.hits.push({id:ship.slot,kind:'shell',time:0,impactDelay,duration:2.3,surfaceTarget:true,to:id,
            outcome:'pending',power:ship.maxHp,toPoint:{x:ship.x,y:ship.y-.14,z:.06}});
    }
    const history = new FleetReplay(game);
    for (let i=0;i<100;i++) {stepGame(game,STEP); history.record(game);}
    const sinks = history.moments.filter(m=>m.sinking);
    assert.equal(sinks.length,1);
    const [moment] = sinks;
    assert.equal(english(moment.label),'Nautilus begins to sink');
    assert.equal(moment.time,.6);
    assert.ok(history.moments.some(m=>m.id==='blue1' && m.label.endsWith('退场')));
    const at = t => history.seek(t).units.find(u=>u.id==='blue2');
    assert.deepEqual(moment.sinking,{id:'blue2',across:at(.6).damage.listSide});
    const pose = shipDamageAt(at(5.2),5.2);
    assert.ok(pose.sinking && pose.drop>0);
    assert.equal(at(.3).damage,undefined);
    assert.deepEqual(shipDamageAt(at(5.2),5.2),pose);
});

test('saved formations restore models, policies and placements and recover from stale data', () => {
    const layout = defaultLayout();
    Object.assign(layout.find(u => u.id === 'blue0'), {model:'northampton', policy:'guard', x:86, y:34});
    Object.assign(layout[3], {model:'val', policy:'press', x:11, y:28});
    assert.deepEqual(restoreLayout(structuredClone(layout).reverse()), layout);
    assert.deepEqual(restoreLayout(null), defaultLayout());
    assert.deepEqual(restoreLayout(layout.slice(1)), defaultLayout());
    for (const bad of [{x:NaN}, {model:'wildcat'}, {policy:'old-policy'}, {id:'retired-slot'}]) {
        const copy = structuredClone(layout);
        Object.assign(copy[0], bad);
        assert.deepEqual(restoreLayout(copy), defaultLayout());
    }
    const crowded = defaultLayout();
    Object.assign(crowded[1], {x:17,y:32});
    const restored = restoreLayout(crowded);
    assert.notDeepEqual([restored[1].x,restored[1].y], [17,32]);
});
