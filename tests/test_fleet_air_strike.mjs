import test from 'node:test';
import assert from 'node:assert/strict';
import {DoubleSide, Group, Mesh, MeshStandardMaterial, PlaneGeometry, Scene, ShaderChunk, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MAX_HULL_CUTS, recordShipDamage} from '../lib/fleet-damage.mjs';
import {WORLD_SCALE} from '../lib/fleet-motion.mjs';
import {createExchangePainter, createHullScars} from '../lib/fleet-scene-effects.mjs';

const ship = () => ({slot:1,x:10,y:14,heading:0,hp:80,maxHp:88});
function hitAt(unit,kind,time,along=0,across=1) {
    const fromPoint = {x:5,y:8,z:2};
    const toPoint = {x:unit.x+along/WORLD_SCALE,y:unit.y+across/WORLD_SCALE,z:kind==='torpedo' ? .012 : .15};
    return {id:time,time:time-1,impactDelay:1,duration:kind==='burst' ? 1.18 : 1.5,
        model:({bomb:'val',burst:'zero',torpedo:'devastator',shell:'haruna'})[kind],
        kind,fromPoint,toPoint,surfaceTarget:true,fixedGun:kind==='burst',outcome:'hit',
        entryPoint:{...fromPoint,z:.012},entryDelay:.3};
}

function miniature(t) {
    const unit = ship(), root = new Group(), hull = new Group();
    const material = new MeshStandardMaterial({side:DoubleSide});
    const deck = new Mesh(new PlaneGeometry(28,3),material), side = new Mesh(new PlaneGeometry(28,2),material);
    deck.rotation.x = -Math.PI/2;
    deck.position.y = 1.5;
    side.position.set(0,.5,-1.5);
    hull.add(deck,side);
    root.add(hull);
    const scars = createHullScars(root,hull);
    t.after(()=>{scars.dispose(); deck.geometry.dispose(); side.geometry.dispose(); material.dispose();});
    const shader = {uniforms:{},vertexShader:ShaderChunk.meshphysical_vert,fragmentShader:ShaderChunk.meshphysical_frag};
    deck.material.onBeforeCompile(shader);
    function contact(kind,time,along,across) {
        const hit = hitAt(unit,kind,time,along,across);
        recordShipDamage(unit,unit,hit,time);
        return hit;
    }
    function show(time) {
        scars.update(unit.damage.marks,time,28);
        return root.children.filter(node=>node!==hull && node.visible);
    }
    return {unit,contact,show,cuts:shader.uniforms.hullCutCount,impact:hit=>scars.impact(hit,unit,28)};
}

test('only confirmed air-to-surface hits acquire strike contacts, separate from ship marks', () => {
    const unit = ship();
    for (const change of [{outcome:'miss'},{outcome:'pending'},{outcome:'cancelled'},{surfaceTarget:false}]) {
        const hit = {...hitAt(unit,'bomb',1),...change};
        recordShipDamage(unit,unit,hit,1);
        assert.equal(hit.hullContact,undefined);
        assert.equal(unit.damage,undefined);
    }
    const surface = {...hitAt(unit,'torpedo',1),model:'arashi'};
    recordShipDamage(unit,unit,surface,1);
    assert.equal(surface.hullContact,undefined);
    assert.equal(unit.damage.marks[0].waterline,true);
    for (const kind of ['torpedo','burst','bomb']) {
        const hit = hitAt(unit,kind,2);
        recordShipDamage(unit,unit,hit,2);
        const {index,airStrike} = hit.hullContact;
        assert.equal(airStrike,kind);
        const mark = unit.damage.marks[index];
        assert.equal(mark.airStrike,kind);
        assert.equal(mark.waterline,kind==='torpedo');
        assert.equal(mark.dent,kind==='burst');
        assert.equal(mark.shell,undefined);
    }
    assert.equal(unit.damage.marks.length,4);
    assert.equal(unit.hp,80);
});

test('deck craters, waterline tears and small dents attach to distinct faces and rewind', t => {
    const {contact,show,cuts,impact} = miniature(t);
    const bomb = contact('bomb',1,-4), torpedo = contact('torpedo',2,2,-1);
    const burst = contact('burst',3,6);
    assert.deepEqual(show(.9),[]);
    const [deck,flank,nicks] = show(3);
    assert.equal(cuts.value,2);
    assert.ok(Math.abs(deck.position.y-1.5)<1e-6);
    assert.ok(flank.position.distanceTo(new Vector3(2,.12,-1.5))<1e-6);
    assert.ok(flank.scale.x/flank.scale.y>deck.scale.x/deck.scale.y);
    assert.ok(nicks.scale.y<deck.scale.y*.25 && nicks.children.length>0);
    assert.ok(impact(bomb).radius>impact(torpedo).radius && impact(torpedo).radius>impact(burst).radius);
    const size = deck.scale.clone();
    assert.equal(contact('bomb',4,-4.02).hullContact.index,bomb.hullContact.index);
    assert.ok(show(4)[0].scale.y>size.y);
    assert.deepEqual(show(1),[deck]);
    assert.deepEqual(deck.scale,size);
    assert.equal(cuts.value,1);
    assert.deepEqual(show(3),[deck,flank,nicks]);
});

test('new strike dents survive a full cut budget without displacing earlier damage', t => {
    const {contact,show,cuts} = miniature(t);
    for (let i=0;i<MAX_HULL_CUTS;i++) contact('shell',i+1,-12+i*2);
    const earlier = show(MAX_HULL_CUTS);
    assert.equal(cuts.value,MAX_HULL_CUTS);
    const kinds = ['bomb','torpedo','burst'];
    for (const [i,kind] of kinds.entries()) {
        const hit = contact(kind,MAX_HULL_CUTS+1+i,i,-1);
        assert.equal(hit.hullContact.index,MAX_HULL_CUTS+i);
    }
    const later = show(MAX_HULL_CUTS+3);
    assert.deepEqual(later.slice(0,MAX_HULL_CUTS),earlier);
    assert.deepEqual(later.slice(MAX_HULL_CUTS).map(s=>s.userData.kind),kinds);
    assert.ok(later.slice(MAX_HULL_CUTS).every(s=>s.userData.dent));
    assert.equal(cuts.value,MAX_HULL_CUTS);
});

test('air strike effects use distinct debris, spray and sparks with no stale or duplicate flashes', t => {
    const previous = Object.getOwnPropertyDescriptor(globalThis,'document');
    const context = {createRadialGradient:()=>({addColorStop(){}}),fillRect(){}};
    Object.defineProperty(globalThis,'document',{value:{createElement:()=>({getContext:()=>context})},configurable:true});
    t.after(()=>previous ? Object.defineProperty(globalThis,'document',previous) : delete globalThis.document);
    const {contact,show,impact} = miniature(t);
    const bomb = contact('bomb',1), water = contact('torpedo',2), burst = contact('burst',3);
    const scene = new Scene(), paint = createExchangePainter(scene,impact);
    function draw(hit,time,airEffects) {
        show(time);
        paint([hit],time,new Float32Array(0),[],airEffects);
        return scene.children.filter(o=>o.visible);
    }
    const blast = draw(bomb,1.06);
    assert.ok(blast.some(o=>o.name==='Hull fragments') && blast.some(o=>o.name==='Impact sparks'));
    const spray = () => draw(water,2.17).filter(o=>o.isSprite).map(o=>[o.material.color.getHex(),...o.position.toArray()]);
    const first = spray();
    assert.ok(first.length && first.every(([color])=>color===0xe0f0ed || color===0xa4ccd2));
    const sparks = draw(burst,3.06);
    assert.ok(sparks.some(o=>o.isMesh) && !sparks.some(o=>o.isInstancedMesh));
    assert.deepEqual(draw(burst,3.2),[]);
    assert.deepEqual(spray(),first);
    const airborne = {...burst,surfaceTarget:false,hullContact:undefined,airContact:{}};
    assert.deepEqual(draw(airborne,3.06),[]);
    const cue = draw(airborne,3.06,(impacts,billboard)=>{
        billboard('glow',{x:1,y:2,z:3},1,0xffdd94,.5);
        impacts.push({...impact(bomb),time:3});
    });
    assert.ok(cue.some(o=>o.name==='Hull fragments'));
    assert.deepEqual(cue.filter(o=>o.isSprite).map(o=>o.position.toArray()),[[10,30,20]]);
    assert.deepEqual(draw(airborne,3.06),[]);
});
