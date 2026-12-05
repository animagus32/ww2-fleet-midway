import test from 'node:test';
import assert from 'node:assert/strict';
import {tailThreats} from '../lib/fleet-dogfight.mjs';
import {beginPass} from '../lib/fleet-flight.mjs';
import {defaultLayout, startGame, STEP, stepGame} from '../lib/fleet-game.mjs';
import {angleDelta} from '../lib/fleet-motion.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';

function chase({variation=.3, distance=4, offset=0, model='zero'}={}) {
    const layout = defaultLayout().filter(u=>!u.slot || u.id==='red3' || u.id==='blue3');
    layout.find(u=>u.id==='red3').model = model;
    const game = startGame(layout);
    const plane = game.units.find(u=>u.id==='red3'), pursuer = game.units.find(u=>u.id==='blue3');
    for (const unit of game.units) unit.cooldown = 200;
    const airborne = {y:32,heading:0,altitude:3.25,pitch:0,bank:0,launch:null,entry:null,
        phase:'cruise',flightMix:1,nextChoice:100};
    Object.assign(plane,airborne,{x:40+distance,variation,cooldown:0});
    Object.assign(pursuer,airborne,{x:40,y:32+offset,cooldown:.32});
    return {game,plane,pursuer};
}

test('tail detection requires an armed enemy lined up behind the aircraft', () => {
    const {game,plane,pursuer} = chase();
    assert.equal(tailThreats(game.units).get(plane.id)?.id,pursuer.id);
    assert.deepEqual(tailThreats(game.units),tailThreats(game.units.toReversed()));
    for (const change of [
        {x:48,heading:Math.PI}, {x:44,y:35,heading:-Math.PI/2}, {altitude:7},
        {x:30}, {side:plane.side}, {ammo:{burst:0}}, {entry:{x:41,y:32}}, {resupply:{}},
    ]) {
        assert.ok(!tailThreats([plane,{...pursuer,...change}]).has(plane.id));
    }
    stepGame(game,STEP);
    pursuer.heading = Math.PI;
    stepGame(game,2*STEP);
    assert.equal(plane.dogfight,undefined);
});

test('a banked break and a diving break can each leave a live burst trajectory', () => {
    for (const [variation, phase] of [[.3,'evadeTurn'],[.7,'evadeDive']]) {
        const {game,plane,pursuer} = chase({variation});
        const {hp, altitude, heading} = plane;
        const ammo = plane.ammo.burst;
        let burst;
        for (let i=0; i<10; i++) {
            const {bank,pitch} = plane;
            stepGame(game,STEP);
            assert.ok(Math.abs(plane.bank-bank) < .19);
            assert.ok(Math.abs(plane.pitch-pitch) < .13);
            assert.ok(plane.altitude >= .75);
            burst ??= game.hits.find(hit=>hit.from===pursuer.id && hit.to===plane.id);
        }
        assert.equal(plane.phase,phase);
        assert.ok(Math.abs(angleDelta(plane.heading-heading)) > .5);
        if (phase==='evadeDive') assert.ok(altitude-plane.altitude > .8);
        else assert.ok(Math.abs(plane.altitude-altitude) < .1);
        assert.equal(burst?.outcome,'miss');
        assert.equal(plane.hp,hp);
        assert.equal(plane.ammo.burst,ammo);
    }
});

test('after clearing the tail, a plane can line up a countershot in live play and replay', () => {
    const {game,plane,pursuer} = chase({variation:.7,distance:5,offset:.4});
    const replay = new FleetReplay(game);
    let engagedAt, counterAt, burst;
    for (let i=0; i<70; i++) {
        stepGame(game,STEP);
        replay.record(game);
        if (plane.phase==='evadeDive') engagedAt ??= game.time;
        if (plane.phase==='counter') {
            counterAt ??= game.time;
            assert.equal(plane.target,pursuer.id);
            burst ??= game.hits.find(hit=>hit.from===plane.id && hit.to===pursuer.id && hit.time===game.time);
        }
        if (burst?.outcome==='hit') break;
    }
    assert.ok(counterAt > engagedAt);
    assert.equal(burst?.outcome,'hit');
    assert.equal(pursuer.hp,pursuer.maxHp-burst.hpLoss);
    assert.equal(replay.seek(engagedAt).units.find(u=>u.id===plane.id).phase,'evadeDive');
    assert.equal(replay.seek(counterAt).units.find(u=>u.id===plane.id).phase,'counter');
    const replayed = replay.seek(game.time).hits.find(hit=>hit.id===burst.id);
    assert.deepEqual(replayed,burst);
});

test('an attack plane can break off its run before release and keep its payload', () => {
    const {game,plane} = chase({model:'val'});
    const ship = game.units.find(u=>u.id==='blue0');
    beginPass(plane,ship);
    stepGame(game,4*STEP);
    assert.equal(plane.phase,'evadeTurn');
    assert.equal(plane.pass,null);
    assert.equal(plane.ammo.bomb,1);
    assert.equal(plane.resupply,null);
    assert.ok(!game.hits.some(hit=>hit.from===plane.id));
});
