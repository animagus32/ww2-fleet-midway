import test from 'node:test';
import assert from 'node:assert/strict';
import {aircraftDoppler, hullDamageSounds, visitFleetCues, soundPosition} from '../lib/fleet-audio.mjs';
import {SHIP_SINK_TIME, shipDamageAt} from '../lib/fleet-damage.mjs';
import {buildFleetSamples} from '../lib/fleet-sound-bank.mjs';
import {createExchange, exchangeFrame} from '../lib/fleet-effects.mjs';
import {defaultLayout, startGame} from '../lib/fleet-game.mjs';

const lineup = defaultLayout();
lineup.find(u => u.id === 'blue0').model = 'northampton';
const units = startGame(lineup).units;
const unit = model => units.find(u=>u.model === model);
function forwardBurstFixture(id,time) {
    const shooter = {...unit('zero'),x:30,y:25,altitude:2.6,heading:0,pitch:0};
    const target = {...unit('wildcat'),x:35,y:25,altitude:2.6,heading:0,pitch:0};
    return createExchange(shooter,target,id,time);
}

test('sound events follow the visual clock once across fast, repeated and split frames', () => {
    const burst = forwardBurstFixture(1,1);
    const shell = createExchange(unit('haruna'),unit('northampton'),2,1.12);
    const fish = createExchange(unit('devastator'),unit('ship'),3,1.52);
    const bomb = createExchange(unit('val'),unit('northampton'),4,2);
    const events = [];
    const frames = [0,1,1,1.22,1.30,1.80,1.90,2.40,2.90,3.40,3.90,fish.time+fish.impactDelay+.05];
    for (let i=1; i<frames.length; i++) {
        visitFleetCues([burst,shell,fish,bomb],frames[i-1],frames[i],(...args)=>events.push(args));
    }
    assert.deepEqual(events.filter(([kind])=>kind==='airCannon'),[1,1.11,1.22].map(t=>['airCannon',t,burst.fromPoint]));
    assert.deepEqual(events.filter(([kind])=>kind==='cannon'),[['cannon',shell.time,shell.fromPoint]]);
    assert.deepEqual(events.filter(([kind])=>kind==='release').map(e=>e[2]),[fish.fromPoint,bomb.fromPoint]);
    assert.deepEqual(events.filter(([kind])=>kind==='splash'),[['splash',fish.time+fish.entryDelay,fish.entryPoint]]);
    const shellPass = shell.time+shell.impactDelay*.52;
    const bombPass = bomb.time+bomb.impactDelay*.42;
    assert.deepEqual(events.filter(([kind])=>kind==='shellFlyby'),
        [['shellFlyby',shellPass,exchangeFrame(shell,shellPass).streaks[0].head]]);
    assert.deepEqual(events.filter(([kind])=>kind==='bombFall'),
        [['bombFall',bombPass,exchangeFrame(bomb,bombPass).drop.head]]);
    assert.deepEqual(events.filter(([kind])=>['impact','blastImpact','waterImpact'].includes(kind)).map(e=>[e[0],e[2]]),
        [['impact',shell.toPoint],['blastImpact',bomb.toPoint],['waterImpact',fish.toPoint]]);

    const resumed = [];
    const contact = fish.time+fish.impactDelay;
    visitFleetCues([fish],contact-.15,contact+.05,kind=>resumed.push(kind));
    assert.deepEqual(resumed,['waterImpact']);
});

test('aircraft and deck guns use different reports without changing the burst cadence', () => {
    const burst = forwardBurstFixture(1,1);
    for (const [source, kind] of [[{model:'zero'},'airCannon'],[{model:'wildcat'},'shot'],
        [{model:'hammann',mount:'舷侧机枪座'},'deckGun']]) {
        const events = [];
        visitFleetCues([{...burst,...source}],0,1.23,(sound,at)=>events.push([sound,at]));
        assert.deepEqual(events,[1,1.11,1.22].map(at=>[kind,at]));
    }
});

test('follow camera attenuates and muffles distant sounds, and turning it reverses stereo', () => {
    const focus = {x:20,y:30,altitude:0};
    const near = soundPosition({x:21,y:30},focus,0), far = soundPosition({x:80,y:30},focus,0);
    assert.ok(near.level>far.level && near.cutoff>far.cutoff);
    assert.ok(far.pan>.5);
    assert.ok(soundPosition({x:80,y:30},focus,Math.PI).pan<-.5);
    assert.equal(soundPosition(focus,focus,1).pan,0);
    assert.ok(soundPosition({x:25},null,0).pan<0 && soundPosition({x:75},null,0).pan>0);
});

test('aircraft approach raises pitch, departure lowers it, and co-motion keeps both neutral', () => {
    const plane = {x:6,y:0,altitude:1,lastX:6.24,lastY:0,lastAltitude:1};
    const listener = {x:0,y:0,altitude:1};
    assert.ok(aircraftDoppler(plane,listener)>1);
    assert.ok(aircraftDoppler({...plane,lastX:5.76},listener)<1);
    assert.ok(Math.abs(aircraftDoppler(plane,{...listener,lastX:.24})-1)<1e-8);
    assert.equal(aircraftDoppler(plane,plane),1);
});
test('the impact picture and sound use the resolved outcome at the arrival time', () => {
    const shell = createExchange(unit('haruna'),unit('northampton'),3,2);
    const arrival = shell.time+shell.impactDelay;
    for (const [outcome,surfaceTarget,expected] of [
        ['pending',true,null],['cancelled',true,null],['hit',true,'impact'],
        ['miss',true,'splash'],['miss',false,null],
    ]) {
        const hit = {...shell,outcome,surfaceTarget};
        const before = exchangeFrame(hit,arrival-.01), landed = exchangeFrame(hit,arrival+.01);
        assert.equal(before.impact,0);
        assert.equal(before.missSplash,null);
        assert.equal(landed.impact>0,expected==='impact');
        assert.equal(Boolean(landed.missSplash),expected==='splash');
        const cues = [];
        for (const [from,to] of [[arrival-.05,arrival],[arrival,arrival+.01]]) {
            visitFleetCues([hit],from,to,(...args)=>cues.push(args));
        }
        assert.deepEqual(cues.map(c=>c[0]), expected ? [expected] : []);
        if (expected==='splash') {
            assert.deepEqual(cues[0][2],landed.missSplash);
            assert.equal(landed.missSplash.x,hit.toPoint.x);
            assert.equal(landed.missSplash.y,hit.toPoint.y);
            assert.ok(landed.missSplash.z<hit.toPoint.z);
        }
    }
});

test('ship sound follows ignition, the sinking pose, and the visible fire at the waterline', () => {
    const ship = {...unit('haruna'),damage:{marks:[{times:[7]}],smokeAt:8,listAt:10,listSide:1,sinkAt:15}};
    const sounds = (time, flame) => hullDamageSounds(ship,time,flame);
    assert.deepEqual(sounds(9.99),[]);
    const [fire] = sounds(10);
    assert.equal(fire.kind,'fire');
    assert.equal(fire.offset,-10);

    const early = 15+.4*SHIP_SINK_TIME, late = 15+.63*SHIP_SINK_TIME;
    assert.equal(shipDamageAt(ship,early).drop,0);
    assert.deepEqual(sounds(early).map(cue=>cue.kind),['fire','hullCreak']);
    assert.ok(shipDamageAt(ship,late).drop>0);
    const point = {x:ship.x+1,y:ship.y,z:.04};
    const [wetFire,creak,water] = sounds(late,{point,exposure:.25});
    assert.equal(wetFire.amount,fire.amount*.25);
    assert.equal(wetFire.point,point);
    assert.equal(creak.offset,-15);
    assert.equal(water.kind,'flooding');
    assert.equal(water.offset,creak.offset);
    assert.deepEqual(sounds(late,{point,exposure:0}).map(cue=>cue.kind),['hullCreak','flooding']);
    assert.deepEqual(sounds(15+SHIP_SINK_TIME),[]);
    assert.deepEqual(sounds(10),[fire]);
});

test('a burst shows a confirmed impact only when the burst has finished arriving', () => {
    const burst = {...forwardBurstFixture(3,1),outcome:'hit'};
    const firstRound = burst.time+.31, arrival = burst.time+burst.impactDelay;
    assert.equal(exchangeFrame(burst,firstRound).impact,0);
    assert.ok(exchangeFrame(burst,arrival).impact>0);
    assert.equal(exchangeFrame({...burst,outcome:'pending'},arrival).impact,0);
});

test('submarine leaks follow the visible breach, including the bubble tail after sinking', () => {
    const ship = {...unit('sub'),damage:{marks:[{times:[1]}, {shell:true,times:[4,7]}],listAt:9,sinkAt:11}};
    const point = {x:ship.x+.2,y:ship.y,z:.03};
    const leak = {point,exposure:0,airLeak:.75,submergedLeak:.25};
    const sounds = time => hullDamageSounds(ship,time,leak);
    assert.deepEqual(sounds(3.99),[]);
    const mixed = sounds(4);
    assert.deepEqual(mixed,[
        {kind:'subHiss',amount:.12*.75,point,offset:-4},
        {kind:'subBubbles',amount:.24*.25,point,offset:-4},
    ]);
    assert.deepEqual(sounds(7.5),mixed);
    assert.deepEqual(sounds(9),mixed);
    const below = 11+SHIP_SINK_TIME;
    assert.deepEqual(sounds(below),[mixed[1]]);
    assert.deepEqual(sounds(below+2.5),[]);
    assert.deepEqual(sounds(4),mixed);
    assert.deepEqual(hullDamageSounds({...ship,model:'hammann'},4,leak),[]);
});

test('chart leak audio uses only past shell marks, fades between hits and stops after surfacing bubbles', () => {
    const ship = {...unit('sub'),damage:{marks:[{shell:true,times:[4,8]}],listAt:10,sinkAt:15}};
    const sounds = time => hullDamageSounds(ship,time);
    const [fresh] = sounds(4);
    assert.equal(fresh.kind,'subHiss');
    assert.ok(fresh.amount>0 && fresh.amount<.12);
    assert.ok(sounds(7.99)[0].amount<fresh.amount*.15);
    assert.deepEqual(sounds(8),[fresh]);
    const end = 15+SHIP_SINK_TIME;
    const [wet] = sounds(end);
    assert.equal(wet.kind,'subBubbles');
    assert.ok(wet.amount>0 && wet.amount<.24);
    assert.ok(!sounds(end-.1).some(cue=>cue.kind==='fire' || cue.kind==='subHiss'));
    const [tail] = sounds(end+1.5);
    assert.ok(tail.amount>0 && tail.amount<wet.amount);
    assert.deepEqual(sounds(end+2.5),[]);
    assert.deepEqual(sounds(3.9),[]);
});

test('submarine sounds are distinct, repeatable synthesized loops without clipped samples', () => {
    const ctx = {createBuffer(channels,length,rate) {
        const pcm = new Float32Array(length);
        return {getChannelData:()=>pcm,duration:length/rate};
    }};
    const names = ['subHiss','subBubbles'];
    const samples = buildFleetSamples(ctx,names), replay = buildFleetSamples(ctx,names);
    for (const name of names) {
        const data = samples[name].getChannelData(0);
        assert.deepEqual(data,replay[name].getChannelData(0));
        assert.ok(data.some(v=>Math.abs(v)>.1) && data.every(v=>Math.abs(v)<1));
    }
    assert.notDeepEqual(samples.subHiss.getChannelData(0),samples.subBubbles.getChannelData(0));
});
