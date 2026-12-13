import test from 'node:test';
import assert from 'node:assert/strict';
import {
    DoubleSide, Group, Mesh, MeshStandardMaterial, PlaneGeometry, Raycaster, ShaderChunk, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {MAX_HULL_CUTS, recordShipDamage} from '../lib/fleet-damage.mjs';
import {defaultLayout, startGame, stepGame, STEP} from '../lib/fleet-game.mjs';
import {displayLength, WORLD_SCALE} from '../lib/fleet-motion.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';
import {createHullScars} from '../lib/fleet-scene-effects.mjs';
import {english} from '../lib/i18n/translate.mjs';

const ship = () => ({id:'red1',slot:1,x:13,y:18,heading:0,hp:70,maxHp:88});
function contact(unit,time,x,z,height=.55) {
    const hit = {kind:'shell',time:time-.6,impactDelay:.6,
        toPoint:{x:unit.x+x/WORLD_SCALE,y:unit.y+z/WORLD_SCALE,z:height/WORLD_SCALE}};
    recordShipDamage(unit,unit,hit,time);
    return hit;
}

test('nearby holes grow, opposite faces stay distinct and new impacts survive the mesh limit', () => {
    const unit = ship();
    const first = contact(unit,1,0,.5);
    for (let i=2;i<8;i++) assert.equal(contact(unit,i,.1,.52).hullContact.index,first.hullContact.index);
    assert.deepEqual(unit.damage.marks[0].times,[1,2,3,4]);
    assert.equal(contact(unit,8,0,-.5).hullContact.index,1);
    assert.equal(contact(unit,9,0,.5,2).hullContact.index,2);
    for (let i=0;i<MAX_HULL_CUTS;i++) contact(unit,10+i,(i+1)*1.5,.5);
    assert.equal(unit.damage.marks.length,MAX_HULL_CUTS);
    assert.equal(contact(unit,30,-8,-.5).hullContact.index,-1);
});

test('a charred hit keeps its opaque floor and shadow at grazing angles, rewinds and preserves the shared finish', () => {
    const root = new Group(), model = new Group(), unit = ship(), length = displayLength(unit);
    const plate = new Mesh(new PlaneGeometry(24,2),new MeshStandardMaterial({side:DoubleSide}));
    plate.castShadow = true;
    plate.position.set(0,.6,1.3);
    plate.material.onBeforeCompile = shader => {shader.uniforms.finish = {value:1};};
    const original = plate.material, adjacent = plate.clone();
    model.add(plate); root.add(model);
    root.position.set(130,0,180); root.rotation.set(.13,-1.8,.07,'YZX');
    const scars = createHullScars(root,model);
    const hit = contact(unit,4,1.7,1.5);
    contact(unit,5,1.8,1.5);
    const inputs = structuredClone(unit);
    const shader = {uniforms:{},vertexShader:ShaderChunk.meshphysical_vert,fragmentShader:ShaderChunk.meshphysical_frag};
    plate.material.onBeforeCompile(shader);
    assert.match(shader.fragmentShader,/mix\(charred,outgoingLight/);
    assert.doesNotMatch(shader.fragmentShader,/discard/);
    assert.match(shader.vertexShader,/hullInverse/);
    assert.ok(!plate.material.transparent && plate.material.depthWrite && plate.material.depthTest);
    assert.equal(plate.customDepthMaterial,undefined);
    const {finish,hullCutCount,hullCuts} = shader.uniforms;
    assert.equal(finish.value,1);
    assert.equal(adjacent.material,original);
    assert.notEqual(plate.material,original);
    const show = t => scars.update(unit.damage.marks,t,length);
    assert.equal(show(3.99),null);
    const before = scars.impact(hit,unit,length);
    const cut = show(4);
    assert.ok(cut.visible && Math.abs(cut.position.x-1.7)<1e-6 && Math.abs(cut.position.z-1.3)<1e-6);
    cut.geometry.computeBoundingBox();
    assert.ok(cut.geometry.boundingBox.min.z<0 && cut.geometry.boundingBox.max.z>0);
    assert.ok(cut.castShadow && cut.receiveShadow && !cut.material.transparent && cut.material.depthWrite);
    root.updateMatrixWorld(true);
    const center = cut.getWorldPosition(new Vector3());
    for (const degrees of [0,75,85]) {
        const a = degrees*Math.PI/180;
        const direction = new Vector3(Math.sin(a),0,-Math.cos(a)).applyQuaternion(root.quaternion);
        const ray = new Raycaster(center.clone().addScaledVector(direction,-10),direction);
        assert.ok(ray.intersectObject(plate,false)[0].point.distanceTo(center)<1e-5);
    }
    const size = cut.scale.clone();
    assert.equal(hullCutCount.value,1);
    assert.ok(Math.abs(hullCuts.value[0]-cut.position.x)<1e-5);
    root.position.x += 30; root.rotation.y += 1;
    assert.ok(show(5.1).scale.x>size.x);
    assert.deepEqual(scars.impact(hit,unit,length),before);
    assert.deepEqual(show(4).scale,size);
    assert.equal(show(3),null);
    assert.ok(!cut.visible);
    assert.equal(hullCutCount.value,0);
    assert.equal(show(4),cut);
    scars.update(null,0,length);
    assert.ok(!cut.visible);
    assert.deepEqual(unit,inputs);
    scars.dispose();
    assert.equal(plate.material,original);
    assert.equal(plate.customDepthMaterial,undefined);
    assert.deepEqual(root.children,[model]);
});

test('a replay highlights the first confirmed shell hit and restores it across checkpoints', () => {
    const game = startGame(defaultLayout()), target = game.units.find(u=>u.id==='blue1');
    for (const unit of game.units) unit.cooldown = 500;
    const shot = {kind:'shell',time:0,impactDelay:.6,duration:2.3,surfaceTarget:true,to:target.id,
        outcome:'pending',power:2,toPoint:{x:target.x,y:target.y-.14,z:.06}};
    const miss = {...shot,id:1,impactDelay:.2,toPoint:{x:target.x+10,y:target.y,z:.06}};
    game.hits.push(miss,{...shot,id:2},{...shot,id:3,impactDelay:.8});
    const history = new FleetReplay(game);
    for (let i=0;i<60;i++) {stepGame(game,STEP); history.record(game);}
    assert.equal(miss.outcome,'miss');
    assert.equal(miss.hullContact,undefined);
    const moments = history.moments.filter(m=>m.breach);
    assert.equal(moments.length,1);
    assert.equal(moments[0].time,.6);
    assert.equal(moments[0].id,target.id);
    assert.equal(english(moments[0].label),'Hammann hit by shellfire');
    const at = time => history.seek(time).units.find(u=>u.id===target.id).damage;
    assert.deepEqual(at(5.2),target.damage);
    assert.equal(at(.3),undefined);
    assert.deepEqual(at(.6).marks[0].times,[.6]);
    assert.equal(moments[0].breach.across,at(.6).marks[0].across);
    assert.deepEqual(at(5.2),target.damage);
});
