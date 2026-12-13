import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import test from 'node:test';
import {GLTFLoader,Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {repairSbdBadges,restoreWingRoundels} from '../lib/fleet-exhibit/sbd_badge.js';
import {mockImages} from './fleet-images.mjs';

async function readAirframe(name) {
    const bytes = await readFile(new URL('../runtime/fleet/'+name+'.glb', import.meta.url));
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    return (await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength), '')).scene;
}

// The new SBD and F4F markings are already conformed to the artist's skin.
// Measure the six painted faces in world space, including quantized transforms.
for (const key of ['dauntless','wildcat']) {
    test(key+' preserves three mirrored pairs of stars and does not overlay legacy decals', async t=>{
        mockImages(t);
        const model=await readAirframe(key);
        model.updateMatrixWorld(true);
        const nodes=[];
        model.traverse(mesh=>{if(mesh.isMesh)nodes.push(mesh);});
        for (let i=0;i<2;i++){
            repairSbdBadges(key,model);
            restoreWingRoundels(key,model);
        }
        const after=[];
        model.traverse(mesh=>{if(mesh.isMesh)after.push(mesh);});
        assert.ok(after.length===nodes.length&&after.every((mesh,i)=>mesh===nodes[i]));
        for (const color of ['US stencil white','Insignia blue']) {
            const mesh=nodes.find(n=>n.material.name===color);
            assert.ok(mesh);
            assert.equal(mesh.material.color.r>.5,color==='US stencil white');
            const {geometry}=mesh,p=new Vector3();
            const faces={side:[[],[]],upper:[[],[]],lower:[[],[]]};
            const vertices=Array.from({length:geometry.index.count},(_,i)=>
                p.fromBufferAttribute(geometry.attributes.position,geometry.index.getX(i)).applyMatrix4(mesh.matrixWorld).clone());
            const wing=vertices.filter(p=>p.x>0);
            const mid=wing.reduce((sum,p)=>sum+p.y,0)/wing.length;
            for (const {x,y,z} of vertices) {
                const surface=x<0?'side':y>mid?'upper':'lower';
                faces[surface][Number(z>0)].push([x, Math.abs(z)]);
            }
            for (const [face,[left,right]] of Object.entries(faces)) {
                assert.ok(left.length>100,face);
                assert.equal(left.length,right.length);
                for (const points of [left,right]) points.sort(([x,a],[y,b])=>x-y||a-b);
                assert.ok(left.every(([x,z],i)=>Math.abs(x-right[i][0])<.002 &&
                    Math.abs(z-right[i][1])<(face==='side'?.055:.002)),face);
            }
        }
    });
}

test('TBD retains the artist’s mapped paint on both wing faces and fuselage sides',async t=>{
    mockImages(t);
    const model=await readAirframe('devastator');
    restoreWingRoundels('devastator',model);
    model.updateMatrixWorld(true);
    for (const name of ['tbd_paint_top','tbd_paint_bottom','tbd_paint_side']) {
        const sides=new Set(), point=new Vector3();
        model.traverse(node=>{
            if(!node.isMesh || node.material.name!==name)return;
            assert.ok(node.material.map && node.geometry.attributes.uv);
            const {attributes,index}=node.geometry;
            for (let i=0;i<index.count;i++) {
                point.fromBufferAttribute(attributes.position,index.getX(i)).applyMatrix4(node.matrixWorld);
                if (name.endsWith('side') ? point.x < -1 && Math.abs(point.z)>.2 : Math.abs(point.z)>4.5)
                    sides.add(Math.sign(point.z));
            }
        });
        assert.deepEqual(sides,new Set([-1,1]),name);
    }
});
