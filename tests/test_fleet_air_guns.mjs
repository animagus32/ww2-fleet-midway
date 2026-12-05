import test from 'node:test';
import assert from 'node:assert/strict';
import {createExchange,exchangeFrame} from '../lib/fleet-effects.mjs';
import {defaultLayout,startGame,stepGame,STEP} from '../lib/fleet-game.mjs';

function gunRun(heading = 0) {
    const layout = defaultLayout().filter(u=>u.slot===0 || u.id==='red3' || u.id==='blue3');
    const game = startGame(layout);
    const shooter = game.units.find(u=>u.id==='red3'), target = game.units.find(u=>u.id==='blue3');
    for (const plane of [shooter,target]) Object.assign(plane,{y:32,altitude:3,pitch:0,bank:0,
        phase:'cruise',launch:null,entry:null,flightMix:1});
    for (const unit of game.units) unit.cooldown = 200;
    Object.assign(shooter,{x:40,heading,cooldown:0});
    Object.assign(target,{x:44,heading:0});
    return {game,shooter,target};
}

test('aircraft guns reject targets beside, behind, and above the fixed barrel direction', () => {
    for (const heading of [Math.PI/2,Math.PI]) {
        const {game,shooter,target} = gunRun(heading);
        const ammo = shooter.ammo.burst;
        assert.equal(createExchange(shooter,target,1,0),null);
        stepGame(game,STEP);
        assert.equal(shooter.ammo.burst,ammo);
        assert.ok(!game.hits.some(hit=>hit.from===shooter.id));
    }
    const {game,shooter,target} = gunRun();
    assert.equal(createExchange(shooter,{...target,altitude:5},1,0),null);
    const ship = {...game.units.find(u=>u.id==='blue0'),x:45,y:32};
    assert.equal(createExchange(shooter,ship,1,0),null);
    const diving = {...shooter,pitch:Math.atan2(.299-shooter.altitude,ship.x-shooter.x)};
    assert.ok(createExchange(diving,ship,1,0)?.fixedGun);
});

test('a burst travels in the launch direction and a turning target can leave that line', () => {
    const {game,shooter,target} = gunRun();
    const ammo = shooter.ammo.burst;
    stepGame(game,STEP);
    const shot = game.hits.find(hit=>hit.from===shooter.id);
    assert.ok(shot?.fixedGun);
    assert.equal(shooter.ammo.burst,ammo-1);
    const point = {...shot.toPoint}, muzzle = shot.fromPoint;
    for (const {head,tail} of exchangeFrame(shot,shot.time+.244).streaks) {
        assert.ok(Math.abs(Math.atan2(head.y-tail.y,head.x-tail.x)-shooter.heading)<1e-9);
    }
    assert.ok(Math.abs(Math.atan2(point.z-muzzle.z,Math.hypot(point.x-muzzle.x,point.y-muzzle.y))-shooter.pitch)<1e-9);
    target.y += 1.75;
    const health = target.hp;
    while (shot.outcome==='pending') stepGame(game,STEP);
    assert.equal(shot.outcome,'miss');
    assert.deepEqual(shot.toPoint,point);
    assert.equal(target.hp,health);
});
