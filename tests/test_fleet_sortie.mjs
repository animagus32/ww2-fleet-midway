import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultLayout, startGame, stepGame, STEP} from '../lib/fleet-game.mjs';
import {deckPose, touchdownAlong} from '../lib/fleet-deck.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';
import {loadout, passKind, showsPayload} from '../lib/fleet-sortie.mjs';
import {angleDelta, hullOffset} from '../lib/fleet-motion.mjs';

for (const flagship of ['yorktown', 'northampton']) {
    test('aircraft spend finite stores, visit their home, and fly again with ' + flagship, () => {
        const layout = defaultLayout();
        layout.find(u => u.id === 'blue0').model = flagship;
        const game = startGame(layout), history = new FleetReplay(game);
        // Keep the same miniatures on the board for several trips.
        for (const unit of game.units) unit.hp = unit.maxHp = 10000;
        history.checkpoint(game);
        const planes = game.units.filter(u => u.ammo);
        const serviced = new Map(), relaunched = new Set(), firedAgain = new Set();
        const expected = new Map(planes.map(p => [p.id, loadout(p.model)]));
        const samples = new Map();
        while (!game.winner) {
            stepGame(game, STEP);
            history.record(game);
            for (const side of ['red', 'blue']) {
                assert.ok(planes.filter(p => p.side === side && ['taxi','roll','landing','landingRoll','parking'].includes(p.phase)).length <= 1);
            }
            for (const plane of planes) {
                const stores = expected.get(plane.id);
                for (const shot of game.hits.filter(h => h.from === plane.id && h.time === game.time)) {
                    assert.ok(!plane.resupply && !plane.launch && !plane.entry);
                    assert.ok(stores[shot.kind] > 0);
                    stores[shot.kind]--;
                    if (serviced.has(plane.id)) firedAgain.add(plane.model);
                    if (shot.kind !== 'burst') {
                        assert.ok(showsPayload(plane, game.time-.001));
                        assert.ok(!showsPayload(plane, game.time));
                    }
                }
                if (plane.phase === 'rearm' || plane.phase === 'offboard') {
                    assert.equal(plane.ammo[passKind(plane.model) || 'burst'], 0);
                    const shore = flagship === 'northampton' && plane.side === 'blue';
                    assert.equal(plane.phase, shore ? 'offboard' : 'rearm');
                    if (shore) assert.deepEqual([plane.x,plane.y], [100,plane.deployment.y]);
                    else {
                        const home = game.units.find(u => u.id === plane.side+'0');
                        const spot = deckPose(plane, home);
                        assert.deepEqual([plane.x,plane.y,plane.altitude], [spot.x,spot.y,spot.altitude]);
                    }
                    if (!samples.has(plane.phase)) {
                        samples.set(plane.phase, {time:game.time, plane:structuredClone(plane)});
                        game.paused = true;
                        const frozen = structuredClone(game);
                        stepGame(game, 9); assert.deepEqual(game, frozen);
                        game.paused = false;
                    }
                    if (passKind(plane.model)) assert.ok(!showsPayload(plane,game.time));
                    serviced.set(plane.id, plane.resupply.until);
                }
                if (plane.loadedAt === game.time) {
                    assert.ok(game.time >= serviced.get(plane.id));
                    assert.ok(game.time < serviced.get(plane.id) + STEP + 1e-7);
                    Object.assign(stores, loadout(plane.model));
                    assert.deepEqual(plane.entry, plane.deployment);
                    if (passKind(plane.model)) {
                        assert.ok(!showsPayload(plane,game.time-.001));
                        assert.ok(showsPayload(plane,game.time));
                    }
                }
                if (serviced.has(plane.id) && (plane.phase === 'launchClimb' || plane.phase === 'cruise' && plane.loadedAt)) {
                    relaunched.add(plane.id);
                }
                assert.deepEqual(plane.ammo, stores);
            }
        }
        assert.deepEqual(firedAgain, new Set(planes.map(p => p.model)));
        assert.ok([...relaunched].some(id => id.startsWith('blue')));
        assert.ok(samples.has('rearm'));
        assert.equal(samples.has('offboard'), flagship === 'northampton');
        for (const {time,plane} of samples.values()) {
            assert.deepEqual(history.seek(time).units.find(u => u.id === plane.id), plane);
        }
    });
}

function incomingFixture(side) {
    const layout = defaultLayout().filter(unit=>unit.slot === 0 || unit.id === side+'3');
    const game = startGame(layout);
    for (const unit of game.units) unit.cooldown = 200;
    const carrier = game.units.find(unit=>unit.id===side+'0'), plane = game.units.find(unit=>unit.id===side+'3');
    const c = Math.cos(carrier.heading), s = Math.sin(carrier.heading);
    Object.assign(plane,{launch:null,entry:null,phase:'cruise',flightMix:1,ammo:{burst:0},altitude:2.8,
        x:carrier.x+3*c-4*s,y:carrier.y+3*s+4*c,heading:carrier.heading+Math.PI/2,bank:0,pitch:0});
    return {game,plane,carrier};
}

test('an aircraft arriving from the wrong bearing banks into a stern approach and rolls before parking', () => {
    for (const side of ['red','blue']) {
        const {game,plane,carrier} = incomingFixture(side);
        carrier.deckBusyUntil = 8;
        const phases = [];
        let maxBank = 0, firstLanding, contact, stopAlong, lastRollSpeed;
        while (game.time < 90 && plane.phase !== 'rearm') {
            const before = {...plane};
            stepGame(game,STEP);
            if (phases.at(-1)!==plane.phase) phases.push(plane.phase);
            const move = Math.hypot(plane.x-before.x,plane.y-before.y);
            const yaw = Math.abs(angleDelta(plane.heading-before.heading));
            assert.ok(move <= .36 && yaw <= .17, side+' at '+game.time);
            maxBank = Math.max(maxBank,Math.abs(plane.bank));
            const local = hullOffset(carrier,plane.x,plane.y);
            if (plane.phase === 'landing' && !firstLanding) {
                firstLanding = {at:game.time,altitude:plane.altitude};
                assert.ok(game.time>=8 && local.along < touchdownAlong(carrier)-5);
                assert.ok(Math.abs(angleDelta(plane.heading-carrier.heading))<.27);
            }
            if (plane.phase === 'landingRoll' && !contact) {
                contact = {altitude:plane.altitude,along:local.along};
                assert.ok(Math.abs(local.across)<.10 && Math.abs(local.along-touchdownAlong(carrier))<.18);
                assert.ok(Math.abs(angleDelta(plane.heading-carrier.heading))<.13);
                assert.ok(firstLanding.altitude-contact.altitude>.6 && game.time-firstLanding.at>4);
            }
            if (plane.phase === 'landingRoll' && before.phase === 'landingRoll') {
                const {along} = hullOffset(carrier,plane.lastX,plane.lastY);
                const speed = local.along-along;
                if (lastRollSpeed !== undefined) assert.ok(speed <= lastRollSpeed+.006);
                lastRollSpeed = speed;
            }
            if (plane.phase === 'parking') stopAlong ??= local.along;
        }
        assert.ok(maxBank>.40);
        assert.deepEqual(phases,['returning','holding','landing','landingRoll','parking','rearm']);
        assert.ok(stopAlong>contact.along+.20);
        const spot = deckPose(plane,carrier);
        assert.deepEqual([plane.x,plane.y,plane.altitude],[spot.x,spot.y,spot.altitude]);
    }
});

test('a late misaligned approach climbs away and releases the runway', () => {
    const {game,plane,carrier} = incomingFixture('red');
    const along = touchdownAlong(carrier)+.32;
    Object.assign(plane,{x:carrier.x+along,y:carrier.y+.30,heading:carrier.heading,altitude:1.6,
        phase:'landing',resupply:{requestedAt:0,speed:1.05,vertical:-.1,deadline:4,busyUntil:15}});
    carrier.deckRecovery = plane.id;
    carrier.deckBusyUntil = 15;
    stepGame(game,STEP);
    assert.equal(plane.phase,'goAround');
    assert.equal(carrier.deckRecovery,undefined);
    const height = plane.altitude;
    for (let i=0;i<15;i++) stepGame(game,STEP);
    assert.equal(plane.phase,'goAround');
    assert.ok(plane.altitude>height+.35);
});
