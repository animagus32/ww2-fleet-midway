import test from 'node:test';
import assert from 'node:assert/strict';
import {Group, Mesh, MeshStandardMaterial, PlaneGeometry, ShaderChunk} from '../runtime/vendor/fleet-three.mjs';
import {AIR_SPLASH_TIME, defaultLayout, startGame, stepGame, STEP} from '../lib/fleet-game.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';
import {visitFleetCues} from '../lib/fleet-audio.mjs';
import {createAirframeDamage, SPLASH_PARTICLES, visitAirSplash} from '../lib/fleet-airframe-view.mjs';
import {WORLD_SCALE} from '../lib/fleet-motion.mjs';
import {english} from '../lib/i18n/translate.mjs';

function encounter() {
    const game = startGame(defaultLayout());
    for (const u of game.units) u.cooldown = 500;
    const plane = game.units.find(u=>u.id==='blue3');
    Object.assign(plane,{phase:'cruise',launch:null,flightMix:1,altitude:3,x:63,y:25,entry:null});
    const hit = (id,impactDelay,power) => ({id,kind:'burst',time:0,impactDelay,power,
        duration:impactDelay+.18,outcome:'pending',surfaceTarget:false,to:plane.id,
        fromPoint:{x:62,y:25,z:3},contactOffset:{x:0,y:.07,z:0}});
    game.hits.push({...hit(1,.12,5),fixedGun:true,toPoint:{x:10,y:20,z:3}},
        hit(2,.37,12),hit(3,.82,4),hit(4,1.24,10),hit(5,1.25,10));
    const history = new FleetReplay(game);
    return {game,plane,history,advance(n) {
        for(let i=0;i<n;i++) {stepGame(game,STEP); history.record(game);}
    }};
}

test('only resolved aircraft hits create local scars and sounds, with separate fall and splash times', () => {
    const {game,plane,history,advance} = encounter();
    advance(2);
    assert.equal(game.hits[0].outcome,'miss');
    assert.ok(!plane.airDamage);
    const hits = game.hits.slice();
    advance(2);
    assert.equal(plane.hp,8);
    assert.equal(plane.airDamage.marks[0].at,.37);
    assert.equal(plane.airDamage.marks[0].level,2);
    const first = structuredClone(plane.airDamage);
    advance(9);
    assert.equal(plane.hp,0);
    assert.deepEqual(plane.airDamage.marks.map(m=>m.level),[2,3,3]);
    assert.equal(hits[4].outcome,'cancelled');
    const cues = [];
    for (const [a,b] of [[0,.37],[.37,.37],[.37,1.3]]) {
        visitFleetCues(hits,a,b,(kind,at)=>{if (kind==='impact') cues.push(at);});
    }
    assert.deepEqual(cues,[.37,.82,1.24]);
    assert.ok(plane.airDamage.fallAt===1.24 && plane.submergedAt>1.24);
    const moments = history.moments.filter(m=>m.aircraft);
    assert.deepEqual(moments.map(m=>m.time),[.37,1.24]);
    assert.match(english(moments[1].label),/Wildcat fighter 1 starts falling/);
    assert.equal(moments[1].aircraft.fatal,true);
    const read = t=>history.seek(t).units.find(u=>u.id===plane.id).airDamage;
    assert.deepEqual(read(1.3),plane.airDamage);
    assert.equal(read(.2),undefined);
    assert.deepEqual(read(.4),first);
    assert.deepEqual(read(1.3),plane.airDamage);
    game.winner = 'red'; history.record(game);
    assert.ok(history.duration>=plane.submergedAt+AIR_SPLASH_TIME);
});

test('only wing separation clips the airframe and its shadow, with reversible smoke, debris and spray', () => {
    const {plane,advance} = encounter();
    advance(13);
    const saved = structuredClone(plane), root = new Group();
    const material = new MeshStandardMaterial({transparent:true});
    const mesh = new Mesh(new PlaneGeometry(3.9,5).rotateX(-Math.PI/2),material);
    mesh.castShadow = true;
    const second = mesh.clone();
    root.add(mesh);
    const view = createAirframeDamage(root,mesh);
    const uniforms = [mesh.material,mesh.customDepthMaterial].map((material,i)=>{
        const shader = {uniforms:{},vertexShader:i ? ShaderChunk.depth_vert : ShaderChunk.meshphysical_vert,
            fragmentShader:i ? ShaderChunk.depth_frag : ShaderChunk.meshphysical_frag};
        material.onBeforeCompile(shader);
        assert.match(shader.fragmentShader,/uniform vec2 wingCut/);
        assert.deepEqual(shader.fragmentShader.match(/[^\n]*discard;/g)?.map(line=>line.trim()),['if (split > 0.) discard;']);
        if (i) assert.doesNotMatch(shader.fragmentShader,/nearestCut/);
        else assert.match(shader.fragmentShader,/mix\(charred,outgoingLight/);
        return shader.uniforms;
    });
    function draw(t) {
        root.visible = t<plane.submergedAt;
        const impacts = [], puffs = [], drops = [];
        if (view.update(plane,t)) {
            view.paint(plane,t,impacts,(...args)=>puffs.push(args));
            visitAirSplash(plane,t,(...args)=>drops.push(args));
        }
        root.updateMatrixWorld(true);
        const tip = root.getObjectByName('Detached wingtip');
        return {impacts,puffs,drops,tip:tip?.visible && tip.matrixWorld.toArray(),position:root.position.toArray()};
    }
    assert.equal(draw(.369).impacts.length,0);
    const early = draw(.39);
    assert.equal(early.impacts.length,1);
    assert.ok(early.impacts[0].velocity.length()>0);
    assert.ok(uniforms.every(u=>u.hullCutCount.value===1 && !u.wingCut.value.x));
    const tumbling = draw(1.67);
    assert.ok(tumbling.tip && tumbling.puffs.some(([kind])=>kind==='glow'));
    assert.ok(uniforms.every(u=>u.hullCutCount.value===3 && Math.abs(u.wingCut.value.x)===1));
    assert.equal(second.material,material);
    assert.notDeepEqual(draw(1.81).tip,tumbling.tip);
    const water = draw(plane.submergedAt+.3);
    assert.ok(water.drops.length>0 && water.drops.length<=SPLASH_PARTICLES && !water.tip);
    assert.ok(Math.abs(water.position[0]/WORLD_SCALE-plane.airDamage.splash.x)<1e-7);
    assert.ok(Math.abs(water.position[2]/WORLD_SCALE-plane.airDamage.splash.y)<1e-7);
    assert.equal(water.position[1],0);
    assert.equal(draw(plane.submergedAt+AIR_SPLASH_TIME+.01).drops.length,0);
    assert.ok(!draw(.3).tip && uniforms.every(u=>!u.hullCutCount.value && !u.wingCut.value.x));
    assert.deepEqual(draw(1.67),tumbling);
    assert.deepEqual(draw(plane.submergedAt+.3),water);
    view.update({},0);
    assert.ok(root.children.every(child=>child===mesh || !child.visible));
    assert.deepEqual(plane,saved);
    view.dispose();
    assert.deepEqual(root.children,[mesh]);
    assert.equal(mesh.material,material);
    mesh.geometry.dispose(); material.dispose();
});

test('air strike replays keep the actual strike type and do not replace a shell replay', () => {
    const game = startGame(defaultLayout());
    for (const u of game.units) u.cooldown = 500;
    const ship = game.units.find(u=>u.id==='red0');
    for (const [i,kind] of ['bomb','torpedo','burst','shell','bomb'].entries()) {
        game.hits.push({id:i+1,time:0,impactDelay:.05+.1*i,duration:1,kind,to:ship.id,model:'devastator',
            fixedGun:kind==='burst',surfaceTarget:true,toPoint:{x:ship.x,y:ship.y-.14,z:.04},outcome:'pending',power:2});
    }
    const history = new FleetReplay(game);
    for(let i=0;i<7;i++) {stepGame(game,STEP); history.record(game);}
    const entries = history.moments.filter(m=>m.breach);
    assert.deepEqual(entries.map(m=>m.breach.airStrike),['bomb','torpedo','burst',undefined]);
    assert.deepEqual(entries.map(m=>english(m.label)),['Akagi hit by an aerial bomb','Akagi hit by an aerial torpedo',
        'Akagi strafed by aircraft','Akagi hit by shellfire']);
});
