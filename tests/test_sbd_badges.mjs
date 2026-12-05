import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import test from 'node:test';
import {GLTFLoader,Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {repairSbdBadges,restoreWingRoundels} from '../lib/fleet-exhibit/sbd_badge.js';

async function readAirframe(name) {
    const bytes = await readFile(new URL('../runtime/fleet/'+name+'.glb', import.meta.url));
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    return (await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength), '')).scene;
}

test('the standalone SBD carries mirror-matched stars on both wing faces and fuselage sides', async () => {
    const scene = await readAirframe('dauntless');
    repairSbdBadges('dauntless', scene);
    repairSbdBadges('dauntless', scene);
    const decals = scene.children.filter(node => node.name === 'SBD wing and fuselage roundels');
    assert.equal(decals.length, 1);

    const geometry = decals[0].geometry;
    const position = geometry.getAttribute('position'), normal = geometry.getAttribute('normal');
    const white = geometry.groups[0];
    const faces = {hull:[[], []], upper:[[], []], lower:[[], []]};
    for (let i = white.start; i < white.start + white.count; i++) {
        const vertex = geometry.index.getX(i);
        const x = position.getX(vertex), y = position.getY(vertex), z = position.getZ(vertex);
        const surface = x < 0 ? 'hull' : y > 0 ? 'upper' : 'lower';
        const side = z < 0 ? 0 : 1;
        faces[surface][side].push([x, y, Math.abs(z)].join(','));
        const outward = surface === 'hull' ? Math.sign(z)*normal.getZ(vertex)
            : (surface === 'upper' ? 1 : -1)*normal.getY(vertex);
        assert(outward > 0);
    }
    for (const [surface, [left, right]] of Object.entries(faces)) {
        assert(left.length > 100, surface + ' has no star');
        assert.deepEqual(left.sort(), right.sort(), surface + ' star is not mirrored');
    }
});

function whitePaintStations(scene,span,midHeight,rise) {
    const stations=new Map();
    const point=new Vector3(),center=new Vector3();
    scene.updateMatrixWorld(true);
    scene.traverse(node=>{
        if(!node.isMesh)return;
        const {geometry}=node;
        const pos=geometry.attributes.position,index=geometry.index;
        const mats=[].concat(node.material);
        const groups=geometry.groups.length?geometry.groups:[{start:0,count:index?index.count:pos.count,materialIndex:0}];
        for(const {start,count,materialIndex} of groups){
            if(!mats[materialIndex]?.name.includes('US stencil white'))continue;
            for(let i=start;i<start+count;i+=3){
                center.set(0,0,0);
                for(let j=0;j<3;j++){
                    point.fromBufferAttribute(pos,index?index.getX(i+j):i+j).applyMatrix4(node.matrixWorld);
                    center.add(point);
                }
                center.multiplyScalar(1/3);
                const v=Math.abs(center.z)/span;
                const face=v<.20?'side':center.y>midHeight+rise*Math.max(0,(v-.18)/.82)+.018?'top':'bottom';
                const key=face+':'+Math.sign(center.z);
                if(!stations.has(key))stations.set(key,[]);
                stations.get(key).push([center.x,center.y,Math.abs(center.z)]);
            }
        }
    });
    return stations;
}

for(const [key,span,mid,rise] of [['wildcat',5.79,.03,.40],['devastator',7.62,-.34,.80]]){
    test(key+' keeps both fuselage stars and mirrors the top and bottom wing stars',async()=>{
        const model=await readAirframe(key);
        const original=whitePaintStations(model,span,mid,rise);
        restoreWingRoundels(key,model);restoreWingRoundels(key,model);
        const amended=whitePaintStations(model,span,mid,rise);
        for(const side of [-1,1]){
            assert(original.get('side:'+side).length>30);
            assert.deepEqual(amended.get('side:'+side),original.get('side:'+side));
        }
        for(const face of ['top','bottom']){
            const left=amended.get(face+':-1'),right=amended.get(face+':1');
            assert(left.length>30);
            assert.equal(right.length,left.length);
            for(let i=0;i<left.length;i++){
                for(let j=0;j<3;j++)assert(Math.abs(left[i][j]-right[i][j])<.00001);
            }
        }
    });
}
