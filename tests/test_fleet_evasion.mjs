import test from 'node:test';
import assert from 'node:assert/strict';
import {createExchange,exchangeFrame} from '../lib/fleet-effects.mjs';
import {scheduleEvasion} from '../lib/fleet-evasion.mjs';
import {defaultLayout,startGame,stepGame,STEP} from '../lib/fleet-game.mjs';
import {angleDelta,moveShip,shipSpacing} from '../lib/fleet-motion.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';

function torpedoRun(seed) {
    const layout = defaultLayout().filter(u=>u.slot===0 || u.id==='red1' || u.id==='blue2');
    const game = startGame(layout,null,seed);
    for (const unit of game.units) unit.cooldown = 50;
    const shooter = game.units.find(u=>u.id==='blue2'), target = game.units.find(u=>u.id==='red1');
    Object.assign(shooter,{x:63,y:32,heading:Math.PI});
    Object.assign(target,{x:34,y:32,heading:0,sailSpeed:.51,policy:'press'});
    const shot = createExchange(shooter,target,7,0);
    Object.assign(shot,{power:5,outcome:'pending'});
    scheduleEvasion(shot,target,game.evasionSeed);
    game.hits.push(shot);
    return {game,target,shot};
}

test('the same torpedo can be dodged by steering, or hit when there is no reaction', () => {
    for (const [seed,avoids] of [[0,true],[4,false]]) {
        const {game,target,shot} = torpedoRun(seed), history = new FleetReplay(game);
        const endpoint = {...shot.toPoint};
        const arrival = shot.time+shot.impactDelay;
        let dodgingAt;
        while (shot.outcome === 'pending') {
            stepGame(game,STEP);
            history.record(game);
            if (target.evasion) dodgingAt ??= game.time;
            if (game.time < arrival-1e-8) assert.equal(target.hp,target.maxHp);
        }
        assert.equal(shot.outcome,avoids ? 'miss' : 'hit');
        assert.equal(Boolean(shot.evaded),avoids);
        assert.equal(target.hp,target.maxHp-(avoids ? 0 : shot.power));
        assert.deepEqual(shot.toPoint,endpoint);
        assert.equal(Boolean(exchangeFrame(shot,arrival+.08).missSplash),avoids);
        if (avoids) {
            assert.ok(dodgingAt>=shot.evadeAt && dodgingAt<arrival-2);
            assert.ok(Math.abs(angleDelta(target.heading-target.evasion.heading))>.1);
            assert.ok(history.moments.some(moment=>moment.id===target.id && moment.time===arrival));
        } else assert.equal(dodgingAt,undefined);
        const settled = history.seek(game.time).hits.find(event=>event.id===shot.id);
        history.seek(0);
        assert.deepEqual(history.seek(game.time).hits.find(event=>event.id===shot.id),settled);
    }
});

test('a blocked ship finds open water without crossing the separation radius', () => {
    const game = startGame(defaultLayout()), ship = game.units.find(u=>u.id==='red1');
    const opponent = game.units.find(u=>u.id==='blue1'), gap = shipSpacing(ship,opponent);
    Object.assign(ship,{x:40,y:32,heading:0});
    Object.assign(opponent,{x:40+gap,y:32,heading:Math.PI});
    let backedAway = false, sailedClear = false;
    for (let i=0;i<460;i++) {
        moveShip(ship,opponent,gap,STEP,[ship,opponent],true);
        assert.ok(Math.hypot(ship.x-opponent.x,ship.y-opponent.y)>=gap-1e-6);
        if (i<100 && ship.x<39 && ship.sailSpeed<0) backedAway = true;
        if (Math.abs(ship.y-32)>1.3 && ship.sailSpeed>.08) sailedClear = true;
    }
    assert.ok(backedAway && sailedClear);
});
