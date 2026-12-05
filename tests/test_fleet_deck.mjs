import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultLayout, isAir, place, startGame, stepGame, STEP} from '../lib/fleet-game.mjs';
import {deckPose, onDeck} from '../lib/fleet-deck.mjs';

test('Akagi embarks the deployed aircraft at distinct spots and restores the same lineup on replay', () => {
    const layout = defaultLayout(), carrier = layout[0], first = layout[3];
    place(carrier, 9, 52, layout);
    place(first, 43, 8, layout);
    first.model = 'val';
    const original = structuredClone(layout);
    const game = startGame(layout);
    const planes = game.units.filter(u => u.side === 'red' && isAir(u));
    assert.equal(game.units.length, layout.length);
    assert.equal(planes.length, 6);
    assert.equal(planes[0].model, 'val');
    assert.deepEqual(planes[0].entry, {x:43, y:8});
    const spots = planes.map(plane => {
        const pose = deckPose(plane, carrier);
        assert.equal(plane.phase, 'deck');
        assert.deepEqual([plane.x, plane.y, plane.altitude], [pose.x, pose.y, pose.altitude]);
        return plane.x;
    });
    assert.equal(new Set(spots).size, planes.length);
    stepGame(game, 3.5);
    assert.equal(planes[0].phase, 'roll');
    game.paused = true;
    const paused = structuredClone(game);
    stepGame(game, 4);
    assert.deepEqual(game, paused);
    assert.deepEqual(layout, original);
    assert.deepEqual(startGame(layout).units.filter(u => u.side === 'red' && isAir(u)).map(u => u.x), spots);
});

test('a turning carrier launches the whole queue in order before aircraft join at their own markers', () => {
    const layout = defaultLayout();
    place(layout[0], 13, 5, layout);
    // Include a marker behind the bow and exercise an order with the aircraft listed first.
    place(layout[3], 7, 5, layout);
    layout[3].policy = 'guard';
    const game = startGame(layout.reverse());
    for (const u of game.units) u.cooldown = 200;
    const carrier = game.units.find(u => u.model === 'ship');
    const planes = game.units.filter(u => u.side === carrier.side && isAir(u));
    const stages = new Map(planes.map(p => [p.id, ['deck']]));
    const departures = [];
    let turned = false;
    while (game.time < 90 && planes.some(p => p.entry)) {
        stepGame(game, STEP);
        assert.ok(planes.filter(p => p.phase === 'taxi' || p.phase === 'roll').length <= 1);
        for (const p of planes) {
            const seen = stages.get(p.id);
            if (seen.at(-1) !== p.phase && seen.at(-1) !== 'cruise') seen.push(p.phase);
            if (p.phase === 'deck') {
                const pose = deckPose(p, carrier);
                assert.deepEqual([p.x, p.y, p.heading], [pose.x, pose.y, pose.heading]);
                if (Math.abs(carrier.heading) > .02) turned = true;
            }
            if (p.phase === 'launchClimb') {
                if (!departures.includes(p.slot)) departures.push(p.slot);
                assert.ok(!onDeck(p) && p.altitude >= p.launch.origin.altitude && p.flightMix >= p.lastFlightMix);
                if (p.lastFlightMix > 0) assert.ok(p.altitude >= p.lastAltitude);
            }
            assert.ok(Math.hypot(p.x-p.lastX, p.y-p.lastY) <= p.speed*STEP+1e-6, p.id+' jumped');
        }
    }
    assert.ok(turned);
    assert.deepEqual(departures, [3,4,5,6,7,8]);
    for (const p of planes) {
        assert.deepEqual(stages.get(p.id), ['deck','taxi','roll','launchClimb','cruise']);
        assert.deepEqual([p.launch, p.entry, p.flightMix], [null, null, 1]);
    }
    assert.equal(planes.find(p => p.slot === 3).action, 'guard');
});

test('default flagships Akagi and Yorktown each launch six planes from their own moving deck in slot order', () => {
    const layout = defaultLayout().reverse();
    const blue = layout.find(u => u.id === 'blue0');
    assert.equal(blue.model, 'yorktown');
    place(blue,75,10,layout);
    const first = layout.find(u => u.id === 'blue3');
    place(first,83,39,layout);
    const game = startGame(layout);
    for (const unit of game.units) unit.cooldown = 200;
    const planes = side => game.units.filter(u => u.side === side && isAir(u));
    const departed = {red:[], blue:[]};
    for (const side of ['red','blue']) {
        const carrier = game.units.find(u => u.id === side+'0');
        for (const plane of planes(side)) {
            assert.equal(plane.launch.carrier,carrier.id);
            const marker = layout.find(u => u.id === plane.id);
            assert.deepEqual(plane.entry,{x:marker.x,y:marker.y});
            const preview = deckPose(marker,layout.find(u=>u.id===carrier.id));
            assert.deepEqual([plane.x,plane.y,plane.altitude,plane.heading],
                [preview.x,preview.y,preview.altitude,preview.heading]);
        }
    }
    for (let i=0;i<700 && (departed.blue.length<6 || departed.red.length<6);i++) {
        stepGame(game,STEP);
        for (const side of ['red','blue']) {
            const queue = planes(side);
            assert.ok(queue.filter(u=>u.phase==='taxi'||u.phase==='roll').length<=1);
            for (const plane of queue.filter(u=>u.phase==='launchClimb')) {
                if (!departed[side].includes(plane.slot)) departed[side].push(plane.slot);
            }
            if (i===12) assert.equal(queue.find(u=>u.slot===3).phase,'taxi');
        }
        if (i===12) {
            game.paused=true;
            const paused=structuredClone(game);
            stepGame(game,2);
            assert.deepEqual(game,paused);
            game.paused=false;
        }
    }
    assert.deepEqual(departed.blue,[3,4,5,6,7,8]);
    assert.deepEqual(departed.red,[3,4,5,6,7,8]);
    assert.equal(startGame(layout).units.find(u=>u.id==='blue3').phase,'deck');
    blue.model='northampton';
    const inbound=startGame(layout).units.find(u=>u.id==='blue3');
    assert.ok(!inbound.launch);
    assert.equal(inbound.x,100);
    assert.deepEqual(inbound.entry,{x:first.x,y:first.y});
});
