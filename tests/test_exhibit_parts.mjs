import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync, readFileSync} from 'node:fs';
import {Group} from '../runtime/vendor/fleet-three.mjs';
import {bindParts} from '../lib/exhibit-parts.mjs';

function glb(path) {
    const bytes=readFileSync(new URL('../'+path,import.meta.url));
    return JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));
}

function check(nodes,keys){
    const joints=nodes.filter(n=>n.extras?.part);
    assert.deepEqual([...new Set(joints.map(n=>n.extras.part))].sort(),keys.sort());
    for(const {extras} of joints){
        assert.ok(Math.abs(Math.hypot(...extras.axis)-1)<1e-5 && Number.isFinite(extras.travel));
        assert.equal(extras.view.length,3);
    }
}

// The fleet catalogue lives in the Midway repository; the Denmark Strait models
// are checked by tests/test_denmark_parts.mjs.
const catalogUrl=new URL('../runtime/fleet/catalog.json',import.meta.url);
const catalog=existsSync(catalogUrl)?JSON.parse(readFileSync(catalogUrl)):null;
const hasFleet=Boolean(catalog?.articulation?.arashi);

function node(group,part,mode,axis,travel) {
    const joint=new Group();
    joint.userData={part,mode,axis,travel,view:[3,2,3]};
    group.add(joint);
    return joint;
}

test('manual handover, opposite shafts and return to the scene clock are instance local',()=>{
    const root=new Group(), a=node(root,'screws','spin',[1,0,0],360), b=node(root,'screws','spin',[-1,0,0],360);
    const copy=root.clone(true), deck=bindParts(copy), rig=bindParts(root);
    for(const t of [0,1.7,28.3]){
        deck.update(t);rig.update(t);
        const before=a.quaternion.clone(), captured=rig.select('screws');
        rig.set(captured);
        assert.ok(a.quaternion.equals(before));
        rig.set(.25);
        assert.ok(Math.abs(a.quaternion.x+b.quaternion.x)<1e-12);
        assert.ok(copy.children[0].quaternion.equals(before));
        rig.update(t+18);rig.select('');rig.update(t);
        assert.ok(a.quaternion.equals(before));
    }
});

test('door opening precedes the ramp and the plated lift returns flush during deck operations',()=>{
    const root=new Group(), door=node(root,'bowDoors','door',[0,1,0],78), ramp=node(root,'bowDoors','ramp',[0,0,-1],66);
    const lift=node(root,'lift','linear',[0,-1,0],3.25);lift.position.y=16.7;
    const rig=bindParts(root);
    rig.select('bowDoors');rig.set(.54);
    const open=door.quaternion.clone();
    assert.ok(Math.abs(open.y)>.5);assert.equal(ramp.quaternion.w,1);
    rig.set(1);assert.ok(door.quaternion.equals(open));assert.ok(Math.abs(ramp.quaternion.z)>.5);
    rig.select('');rig.update(Math.PI/.24);assert.equal(lift.position.y,16.7-3.25);
    rig.update(Math.PI/.24,{deckBusy:true});assert.equal(lift.position.y,16.7);
});

test('both lighters keep their individual wave phase on taking and releasing the slider',()=>{
    const group=new Group();
    for(const phase of [1.7,3.4])node(group,'lighter','heave',[0,1,0],.18).userData.phase=phase;
    const rig=bindParts(group), heights=()=>group.children.map(o=>o.position.y);
    rig.update(2.33);const automatic=heights();
    const v=rig.select('lighter');rig.set(v);assert.deepEqual(heights(),automatic);
    rig.set(1);assert.deepEqual(heights(),[.18,.18]);
    rig.update(5);rig.select('');rig.update(2.33);assert.deepEqual(heights(),automatic);
});

test('published layers expose every expected pivot and address the matching original index buffers',
     {skip: !hasFleet}, ()=>{
    const aircraft=['wildcat','zero','val','dauntless','devastator'];
    const expected={sub:['aftPlanes','bowPlanes','scope','screws','rudder'],ship:['lift'],yorktown:['lift']};
    for(const key of ['arashi','nowaki','northampton','hammann','haruna'])expected[key]=['rudder','screws'];
    for (const key of aircraft) {
        const asset = glb(catalog.models[key]);
        check(asset.nodes,['elevator','rudder',...(key==='dauntless'?['brakes']:[])]);
        assert.equal(catalog.articulation[key], undefined, 'built-in surfaces must not get a second overlay');
        assert.equal(catalog.airframeDetails[key], undefined);
        const credit = asset.nodes.find(node=>node.extras?.source)?.extras;
        assert.match(credit.source,/^https:\/\/sketchfab\.com\/3d-models\//);
        assert.match(credit.license,/^CC(-BY|0)-/);
        assert.ok(credit.author && credit.changes);
        assert.ok(asset.images.length>0 && asset.images.every(img=>img.bufferView!==undefined));
    }
    for(const [key,parts] of Object.entries(expected)){
        const layer=glb(catalog.articulation[key]);check(layer.nodes,parts);
        const cuts=JSON.parse(layer.nodes.find(n=>n.extras?.cuts).extras.cuts);
        const defs={base:glb(catalog.models[key])};
        if(catalog.airframeDetails[key])defs.detail=glb(catalog.airframeDetails[key]);
        for(const [batch,[count,ranges]] of Object.entries(cuts)){
            const [source,mesh,prim]=batch.split('-'), g=defs[source], p=g.meshes[mesh].primitives[prim];
            assert.equal(count*3,g.accessors[p.indices].count);
            assert.ok(ranges.length%2===0 && ranges.at(-1)<=count && ranges.every((n,i)=>Number.isInteger(n)&&n>=0&&(!i||n>ranges[i-1])));
        }
        if(key==='ship'){
            const timber=layer.materials.filter(m=>m.name.includes('Hinoki'));
            assert.ok(timber.length&&timber.every(m=>m.pbrMetallicRoughness.baseColorFactor?.[1]<.4));
        }
    }
    check(glb(catalog.models.lst1).nodes,['bowDoors']);
    check(glb(catalog.exhibitAdditions.midway).nodes,['lighter','hook']);
});
