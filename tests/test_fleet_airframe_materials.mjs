import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Box3, GLTFLoader, Group, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {prepareAirframeMaterials} from '../lib/fleet-airframe-materials.mjs';
import {createAirframeDamage} from '../lib/fleet-airframe-view.mjs';
import {mockImages} from './fleet-images.mjs';

async function aircraft(key) {
    const data = await readFile(new URL('../runtime/fleet/'+key+'.glb',import.meta.url));
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    return (await loader.parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'')).scene;
}

function meshes(scene) {
    const list = [];
    scene.traverse(node => { if (node.isMesh) list.push(node); });
    return list;
}

test('Wildcat skin and canopy frames occlude the scene while the two panes retain their original glass', async t => {
    mockImages(t);
    const template = await aircraft('wildcat'), copy = template.clone(), second = template.clone();
    prepareAirframeMaterials(copy,'wildcat');
    prepareAirframeMaterials(copy,'wildcat');
    prepareAirframeMaterials(second,'wildcat');
    copy.updateMatrixWorld(true);
    const parts = meshes(copy);
    assert.equal(parts.length,meshes(template).length+2);
    // Check the actual indexed vertices in aircraft coordinates. Repacking the
    // GLB can reorder triangles without changing the overall triangle count.
    const windows = {
        Cabina_MAT:[384,[-.713,.638,-.377,.078,1.233,.374]],
        Chasis_MAT:[1056,[.709,.689,-.361,1.381,1.268,.365]],
    };
    for (const original of meshes(template)) {
        const body = copy.getObjectByName(original.name);
        const window = windows[original.material.name];
        if (!window) {
            assert.equal(body.geometry,original.geometry);
            assert.equal(body.material,original.material);
            continue;
        }
        const [count,expected] = window;
        const pane = parts.find(part => part.material===original.material);
        assert.ok(pane.material.transparent && pane.material.depthTest && !pane.material.depthWrite && !pane.castShadow);
        assert.ok(!body.material.transparent && body.material.depthTest && body.material.depthWrite && body.castShadow);
        assert.equal(body.material.map,original.material.map);
        assert.equal(body.geometry.attributes.position,original.geometry.attributes.position);
        assert.equal(body.geometry,second.getObjectByName(original.name).geometry);
        assert.equal(pane.geometry.index.count,count*3);
        assert.equal(body.geometry.index.count+count*3,original.geometry.index.count);
        const bounds = new Box3(), vertex = new Vector3();
        for (const i of pane.geometry.index.array) {
            bounds.expandByPoint(vertex.fromBufferAttribute(pane.geometry.attributes.position,i).applyMatrix4(pane.matrixWorld));
        }
        const actual = [...bounds.min.toArray(),...bounds.max.toArray()];
        assert.ok(actual.every((v,i)=>Math.abs(v-expected[i])<.001),original.material.name);
    }
    assert.equal(parts.filter(mesh=>mesh.material.transparent).length,2);

    const root = new Group();
    root.add(copy);
    const skin = parts.find(node=>node.material.name==='Chasis_MAT' && node.castShadow);
    const paint = skin.material, damage = createAirframeDamage(root,copy);
    assert.ok(skin.customDepthMaterial && skin.material.depthWrite);
    assert.notEqual(skin.material,paint);
    assert.equal(second.getObjectByName(skin.name).material,paint);
    const mark = {id:1,at:1,x:0,y:0,altitude:2,along:0,across:1,bank:0,pitch:0,heading:0,vx:0,vy:0,vz:0};
    damage.update({airDamage:{fallAt:1,marks:[mark]},submergedAt:3},1.2);
    const tip = root.getObjectByName('Detached wingtip');
    assert.ok(tip.children.some(piece=>piece.geometry===skin.geometry && piece.castShadow && piece.material.depthWrite));
    assert.ok(tip.children.every(piece=>!piece.material.transparent));
    damage.update({},0);
    assert.ok(!tip.visible);
    damage.dispose();
    assert.equal(skin.material,paint);
});

test('other aircraft retain their original surfaces, lights and glazing', async t => {
    mockImages(t);
    for (const key of ['zero','val','dauntless','devastator']) {
        const plane = await aircraft(key);
        const before = meshes(plane).map(mesh=>[mesh.geometry,mesh.material,mesh.castShadow]);
        prepareAirframeMaterials(plane,key);
        const after = meshes(plane);
        assert.equal(after.length,before.length);
        after.forEach((mesh,i)=>{
            assert.equal(mesh.geometry,before[i][0]);
            assert.equal(mesh.material,before[i][1]);
            assert.equal(mesh.castShadow,before[i][2]);
        });
    }
});
