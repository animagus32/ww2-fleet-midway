import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultLayout, startGame, stepGame, STEP} from '../lib/fleet-game.mjs';
import {waterHeightAt} from '../lib/fleet-bow-spray.mjs';
import {hullDamageSounds} from '../lib/fleet-audio.mjs';
import {SHIP_SINK_TIME, SINK_DESCENT_START, WRECK_DRIFT_TIME} from '../lib/fleet-damage.mjs';
import {sinkingSurface, visitSinkingParticles} from '../lib/fleet-sink-effects.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';

function particles(wreck, time) {
    const samples = [];
    visitSinkingParticles(wreck,time,(...point)=>samples.push(point));
    return samples;
}

test('sinking wash begins with flooding audio and leaves deterministic debris on the swell', () => {
    const ship = startGame(defaultLayout()).units[1];
    const sink = 20;
    ship.damage = {marks:[],listAt:18,sinkAt:sink,listSide:-1};
    const onset = sink+SHIP_SINK_TIME*SINK_DESCENT_START;
    assert.equal(sinkingSurface(ship,onset-.01), null);
    assert.equal(hullDamageSounds(ship,onset-.01).some(c=>c.kind==='flooding'),false);
    const rising = sinkingSurface(ship,onset+.01);
    assert.ok(rising.flooding>0 && rising.foam>0);
    const time = sink+4.3, wreck = sinkingSurface(ship,time);
    const flood = hullDamageSounds(ship,time).find(c=>c.kind==='flooding');
    assert.equal(flood.amount,.76*wreck.flooding);
    const active = particles(wreck,time);
    assert.ok(active.some(p=>p[5]===0) && active.some(p=>p[5]===1) && active.some(p=>p[5]===2));
    for (const [x,y,z] of active) assert.ok(y>=waterHeightAt(x,z,time));
    const under = sink+SHIP_SINK_TIME;
    const tail = sinkingSurface(ship,under+.5), lingering = particles(tail,under+.5);
    assert.ok(tail.debris.length && tail.foam>0 && lingering.length);
    assert.ok(lingering.every(p=>p[5]>0));
    assert.equal(hullDamageSounds(ship,under+.5).length,0);
    const drifted = sinkingSurface(ship,under+2);
    assert.equal(drifted.foam,0);
    assert.notDeepEqual(drifted.debris[1],tail.debris[1]);
    assert.equal(sinkingSurface(ship,under+WRECK_DRIFT_TIME+.01),null);
    assert.deepEqual(particles(sinkingSurface(ship,time),time),active);
    assert.deepEqual(sinkingSurface(ship,time).debris,wreck.debris);
});

test('final flagship sinking keeps the sea effects available in the replay tail', () => {
    const game = startGame(defaultLayout());
    const target = game.units.find(unit=>unit.id==='blue0');
    for (const unit of game.units) unit.cooldown = 100;
    game.hits.push({kind:'shell',outcome:'pending',to:target.id,time:0,impactDelay:.05,power:target.hp,
        duration:.6,surfaceTarget:true,toPoint:{x:target.x,y:target.y,z:.3}});
    const replay = new FleetReplay(game);
    stepGame(game,STEP);
    replay.record(game);
    assert.equal(game.winner,'red');
    const under = target.submergedAt;
    assert.ok(replay.duration>=under+WRECK_DRIFT_TIME-1e-8);
    const time = under+1, restored = replay.seek(time).units.find(unit=>unit.id===target.id);
    assert.ok(sinkingSurface(restored,time).debris.length);
    const before = replay.seek(0).units.find(unit=>unit.id===target.id);
    assert.equal(sinkingSurface(before,0),null);
});
