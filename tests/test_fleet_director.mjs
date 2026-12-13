import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultLayout, startGame, STEP, stepGame} from '../lib/fleet-game.mjs';
import {FleetReplay, styleLabel} from '../lib/fleet-replay.mjs';
import {recordShot, SHOT_LABELS, shotAt} from '../lib/fleet-director.mjs';
import {english} from '../lib/i18n/translate.mjs';

test('the live director and replay share fixed cuts, including across pauses and rewinds', () => {
    const game = startGame(defaultLayout(),null,0,'patrol');
    const history = new FleetReplay(game);
    const live = [];
    for (let i=0; i<900; i++) {
        stepGame(game,STEP);
        history.record(game);
        if (i%17 === 0) live.push([game.time, structuredClone(history.shots.at(-1))]);
    }
    const saved = structuredClone(game);
    const cuts = history.shots;
    assert.equal(cuts[0].kind,'launch');
    assert.equal(cuts[0].target,game.units.find(u => u.side === cuts[0].side && !u.slot).id);
    assert.equal(cuts[0].time,0);
    for (const kind of ['fleet','duel','dive','impact','fall']) {
        assert.ok(cuts.some(c => c.kind === kind),kind);
    }
    for (const [i,cut] of cuts.entries()) {
        const before = cuts[i-1];
        assert.equal(shotAt(cuts,cut.time-.001),before);
        if (before && !before.until && !cut.until) {
            assert.ok(cut.time-before.time >= 4-1e-8);
            assert.ok(cut.time-before.time <= 8+1e-8);
        }
        const frame = history.seek(cut.time);
        const unit = frame.units.find(u=>u.id === cut.id);
        assert.ok(unit.hp > 0 || unit.submergedAt > cut.time);
        if (cut.target) assert.ok(Number.isFinite(cut.bearing));
    }
    for (const [time,cut] of live.reverse()) {
        history.seek(time);
        assert.deepEqual(shotAt(cuts,time),cut);
    }
    assert.deepEqual(game,saved);
    game.paused = true;
    stepGame(game,10);
    assert.deepEqual(shotAt(cuts,game.time),cuts.at(-1));
});

test('ship damage is shown on the contact side, sinking takes priority and stays in frame', () => {
    const game = startGame(defaultLayout());
    const ship = game.units[1], shots = [];
    recordShot(shots,game);
    game.time = 5;
    const mark = {times:[5],along:-3,across:-1,height:.4};
    ship.damage = {marks:[mark]};
    game.hits.push({to:ship.id,time:4,impactDelay:1,hullContact:{index:0}});
    recordShot(shots,game);
    assert.equal(shots.at(-1).kind,'impact');
    assert.equal(shots.at(-1).across,-1);
    game.time = 6;
    ship.hp = 0; ship.damage.sinkAt = 6; ship.submergedAt = 12;
    const saved = structuredClone(game);
    recordShot(shots,game);
    assert.deepEqual(game,saved);
    const last = shots.at(-1);
    assert.equal(last.kind,'sink');
    assert.equal(last.id,ship.id);
    game.time = 11.9;
    recordShot(shots,game);
    assert.equal(shots.at(-1),last);
    game.time = 12.7;
    recordShot(shots,game);
    assert.notEqual(shots.at(-1).id,ship.id);
    assert.ok(shots.every(s=>Number.isFinite(s.time)));
});

test('lead changes ignore ties and repeated warnings, and all new captions translate', () => {
    const game = startGame(defaultLayout(),null,1,'push');
    const replay = new FleetReplay(game);
    const [red,blue] = game.units.filter(u=>!u.slot);
    for (const [time,r,b] of [[4,240,210],[6,210,210],[8,200,210],[10,200,200],[15,200,60],[240,199,59],[241,198,58]]) {
        game.time = time; red.hp = r; blue.hp = b;
        replay.record(game);
    }
    assert.equal(replay.leadChanges,2);
    assert.deepEqual(replay.moments.filter(m=>m.label.endsWith('反超')).map(m=>m.time),[8,15]);
    assert.equal(replay.moments.filter(m=>m.label.endsWith('告急')).length,1);
    assert.equal(replay.moments.filter(m=>m.label === '最后一分钟').length,1);
    for (const text of [...Object.values(SHOT_LABELS), ...replay.moments.map(m=>m.label),
        styleLabel(game), '中路巡航 · 领先易手 2 次', '损失 1 艘舰船　3 架飞机','自动导播','停止导播']) {
        assert.doesNotMatch(english(text),/\p{Script=Han}/u,text);
    }
});

import {highlightClips} from '../lib/fleet-replay.mjs';

test('highlights preserve the director cuts, latest lead change, complete falls and finish', () => {
    const shots = [
        [0,'launch'], [7.5,'fleet'], [13.5,'duel'], [18.5,'landing'], [23.5,'fleet'],
        [29.5,'impact'], [34.5,'duel'], [39.5,'fall',41.6], [41.6,'dive'], [46.6,'skim'],
        [51.6,'impact'], [56.6,'fleet'], [62.6,'landing'], [67.6,'fleet'], [73.6,'sink',80.1],
    ].map(([time,kind,until],i) => ({time,kind,until,id:'subject-'+i}));
    const history = new FleetReplay(startGame(defaultLayout()));
    history.shots = shots;
    history.duration = 82.6;
    const game = startGame(defaultLayout());
    const [red,blue] = game.units.filter(u => !u.slot);
    game.time = 10; blue.hp = 220; history.noteIntegrity(game);
    game.time = 64; red.hp = 210; history.noteIntegrity(game);
    const original = structuredClone(history);
    const clips = highlightClips(history);
    assert.deepEqual(highlightClips(history), clips);
    assert.deepEqual(structuredClone(history), original);
    assert.ok(clips.length >= 5 && clips.length <= 8);
    const duration = clips.reduce((total,c) => total + (c.end-c.start),0);
    assert.ok(duration >= 30 && duration <= 55);
    assert.equal(clips[0].kind, 'launch');
    assert.equal(clips.at(-1).end, history.duration);
    assert.ok(clips.some(c => c.start <= 64 && 64 < c.end));
    for (const kind of ['duel','impact','fall','sink']) assert.ok(clips.some(c => c.kind === kind),kind);
    for (const [i,clip] of clips.entries()) {
        const shot = shotAt(shots,clip.start);
        assert.deepEqual(clip, {start:shot.time,end:shots[shots.indexOf(shot)+1]?.time ?? history.duration,
            kind:shot.kind,id:shot.id});
        assert.ok(clip.start >= (clips[i-1]?.end ?? 0) && clip.end > clip.start);
        if (shot.until) assert.ok(clip.end >= shot.until);
    }
});

test('empty and short highlights respect the replay boundary and skip an interrupted splash', () => {
    assert.deepEqual(highlightClips(null),[]);
    assert.deepEqual(highlightClips({duration:5,shots:[]}),[]);
    const shots = [
        {time:0,kind:'launch',id:'red3'},
        {time:4,kind:'fall',id:'blue5',until:6},
        {time:5,kind:'sink',id:'red0',until:11.5},
    ];
    assert.deepEqual(highlightClips({duration:0,shots}),[]);
    assert.deepEqual(highlightClips({duration:2.7,shots}),[{start:0,end:2.7,kind:'launch',id:'red3'}]);
    assert.deepEqual(highlightClips({duration:14,shots}),[
        {start:0,end:4,kind:'launch',id:'red3'},
        {start:5,end:14,kind:'sink',id:'red0'},
    ]);
});
