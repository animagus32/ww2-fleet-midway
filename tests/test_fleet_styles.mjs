import test from 'node:test';
import assert from 'node:assert/strict';
import {applyDecisions, defaultLayout, matchStyle, snapshot, startGame, STEP, stepGame} from '../lib/fleet-game.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';

const byId = (units, id) => units.find(unit => unit.id === id);

test('seeded openings are repeatable and leave the saved formation and AI contract intact', () => {
    const layout = defaultLayout();
    const original = structuredClone(layout);
    const classic = startGame(layout);
    assert.equal(classic.style, null);
    assert.deepEqual(classic.units[0].patrol, {x:24, y:44});
    assert.deepEqual([0,1,2,3].map(matchStyle), ['patrol','push','escort','patrol']);
    for (const seed of [0,1,2,4,0xffffffff]) {
        const style = matchStyle(seed);
        const game = startGame(layout, null, seed, style);
        assert.deepEqual(game, startGame(layout, null, seed, matchStyle(seed)));
        assert.equal(game.style, style);
        assert.deepEqual(snapshot(game, 'red'), snapshot(classic, 'red'));
        stepGame(game, STEP);
        assert.ok(game.units.every(unit => unit.policy === 'free'));
    }
    assert.deepEqual(layout, original);
});

test('middle patrol follows the chosen opening lane within its bounds, except for explicit orders', () => {
    const layout = defaultLayout();
    for (const [y, expected] of [[5,20],[32,32],[59,44]]) {
        for (const unit of layout.filter(unit => !unit.slot)) unit.y = y;
        const game = startGame(layout, null, 0, 'patrol');
        assert.deepEqual(byId(game.units,'red0').patrol, {x:30,y:expected});
        assert.deepEqual(byId(game.units,'blue0').patrol, {x:76,y:expected});
    }
    byId(layout,'red0').policy = 'guard';
    byId(layout,'blue0').policy = 'press';
    const game = startGame(layout, null, 0, 'patrol');
    stepGame(game, STEP);
    assert.equal(byId(game.units,'red0').patrol.x, 24);
    assert.equal(byId(game.units,'red0').sailing, '留守部署海域');
    assert.equal(byId(game.units,'blue0').sailing, '率队推进');
});

test('the advancing side keeps its escorts, including with the cruiser, while explicit policies win', () => {
    for (const model of ['yorktown','northampton']) {
        const layout = defaultLayout();
        byId(layout,'blue0').model = model;
        for (const seed of [1,4]) {
            const game = startGame(layout, null, seed, 'push');
            stepGame(game, STEP);
            const side = game.pushSide;
            assert.equal(side, seed === 1 ? 'red' : 'blue');
            assert.equal(byId(game.units,side+'0').sailing, '率队推进');
            for (const slot of [1,2]) {
                const escort = byId(game.units,side+slot);
                assert.equal(escort.action, 'guard');
                assert.equal(escort.stationLeader, side+'0');
            }
        }
        byId(layout,'red0').policy = 'guard';
        byId(layout,'blue1').policy = 'press';
        const game = startGame(layout, null, 1, 'push');
        stepGame(game, STEP);
        assert.equal(game.pushSide, 'blue');
        assert.equal(byId(game.units,'red0').action, 'guard');
        assert.equal(byId(game.units,'blue1').sailing, '独立推进');
    }
});

test('custom orders suppress opening captions for moves that cannot happen', () => {
    const layout = defaultLayout();
    for (const ship of layout.filter(unit => unit.slot < 3)) ship.policy = 'guard';
    for (const seed of [0,1,2,5]) {
        const game = startGame(layout, null, seed, matchStyle(seed));
        const replay = new FleetReplay(game);
        assert.equal(replay.moments[0].label,'双方出航 · 自定方针');
        stepGame(game, STEP);
        assert.ok(game.units.filter(unit => unit.slot < 3).every(ship => ship.action === 'guard'));
    }
});

test('odd seeds send the second escort ahead immediately unless given explicit orders', () => {
    const layout = defaultLayout();
    for (const policy of ['free','guard']) {
        byId(layout,'blue2').policy = policy;
        const game = startGame(layout, null, 5, 'escort');
        stepGame(game, STEP);
        assert.equal(byId(game.units,'red2').sailing, '独立推进');
        assert.equal(byId(game.units,'blue2').action, policy === 'free' ? 'advance' : 'guard');
        for (const side of ['red','blue']) assert.equal(byId(game.units,side+'1').stationLeader, side+'0');
    }
});

test('even seeds send the first escorts ahead after 20 seconds on the simulation clock', () => {
    const game = startGame(defaultLayout(), null, 2, 'escort');
    stepGame(game, 19.9);
    for (const side of ['red','blue']) assert.equal(byId(game.units,side+'1').stationLeader, side+'0');
    game.paused = true;
    stepGame(game, 5);
    game.paused = false;
    assert.ok(game.time < 20);
    stepGame(game, 3);
    for (const side of ['red','blue']) {
        assert.equal(byId(game.units,side+'1').sailing, '独立推进');
        assert.equal(byId(game.units,side+'2').stationLeader, side+'0');
    }
});

test('external decisions override the style until expiry and are reproducible after a seek', () => {
    const game = startGame(defaultLayout(), null, 1, 'push');
    const replay = new FleetReplay(game);
    const advance = ticks => {
        for (let n=0; n<ticks; n++) {
            stepGame(game, STEP);
            replay.record(game);
        }
    };
    advance(2);
    const orderTime = game.time;
    applyDecisions(game, 'red', [{id:'red0',action:'guard',reason:'回放测试'}]);
    replay.checkpoint(game);
    advance(7);
    const during = structuredClone(game);
    assert.equal(during.units[0].sailing, '留守部署海域');
    game.paused = true;
    stepGame(game, 30);
    game.paused = false;
    assert.deepEqual(game, during);
    advance(280);
    assert.equal(game.units[0].source, 'local');
    assert.equal(game.units[0].action, 'advance');
    assert.deepEqual(replay.seek(game.time), game);
    assert.deepEqual(replay.seek(during.time), during);
    assert.equal(replay.seek(orderTime).units[0].source, 'model');
    assert.equal(replay.seek(STEP).units[0].source, 'local');
});
