import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {
    Box3, CanvasTexture, GLTFLoader, Group, Mesh, MeshStandardMaterial, PlaneGeometry, ShaderChunk, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {createWingBreak} from '../lib/fleet-wing-break.mjs';
import {FLEETS, MODELS} from '../lib/fleet-game.mjs';
import {mockImages} from './fleet-images.mjs';

function compile(material, depth = false) {
    const shader = {uniforms:{}, vertexShader:depth ? ShaderChunk.depth_vert : ShaderChunk.meshphysical_vert,
        fragmentShader:depth ? ShaderChunk.depth_frag : ShaderChunk.meshphysical_frag};
    material.onBeforeCompile(shader);
    return shader;
}

test('the wingtip reuses its own airframe finish, texture and geometry in the color and shadow passes', () => {
    const root = new Group(), model = new Group();
    root.position.set(217,31,112);
    root.scale.setScalar(.33);
    root.rotation.set(.2,1.3,-.21);
    model.scale.setScalar(.25);
    const finish = new MeshStandardMaterial({map:new CanvasTexture(), transparent:true});
    finish.onBeforeCompile = shader=>{shader.uniforms.paint={value:1};};
    const wing = new Mesh(new PlaneGeometry(2,16).rotateX(Math.PI/2),finish);
    wing.castShadow = wing.receiveShadow = true;
    wing.position.set(.4,-.1,0);
    model.add(wing,new Mesh(new PlaneGeometry(5,.7),finish));
    root.add(model);
    const reserve = model.clone(), damage = createWingBreak(root,model);
    damage.update(0,3);
    damage.update(1,-.1);
    assert.deepEqual(root.children,[model]);
    assert.equal(damage.uniforms.wingCut.value.x,0);

    // The body may have received a separate bullet-hole shader after createWingBreak.
    wing.material = finish.clone();
    damage.update(1,0);
    root.updateMatrixWorld(true);
    const tip = root.getObjectByName('Detached wingtip'), [piece] = tip.children;
    assert.equal(tip.children.length,1);
    assert.equal(piece.geometry,wing.geometry);
    assert.ok(piece.matrixWorld.elements.every((value,i)=>Math.abs(value-wing.matrixWorld.elements[i])<1e-8));
    assert.notEqual(piece.material,finish);
    assert.equal(piece.material.map,finish.map);
    assert.ok(piece.material.transparent && piece.castShadow && piece.receiveShadow);
    assert.equal(compile(piece.material).uniforms.paint.value,1);
    assert.match(damage.clip,/split > 0\.\) discard/);
    for (const shader of [compile(piece.material),compile(piece.customDepthMaterial,true)]) {
        assert.equal(shader.uniforms.wingCut,damage.uniforms.wingCut);
        assert.deepEqual(shader.uniforms.wingFrame.value,piece.matrix);
        assert.match(shader.vertexShader,/wingFrame \* vec4\(transformed/);
        assert.match(shader.fragmentShader,/split <= 0\.\) discard/);
    }
    assert.ok(Math.abs(damage.uniforms.wingCut.value.y-1.4)<1e-8);
    assert.equal(reserve.children[0].material,finish);
    assert.ok(!compile(finish).uniforms.wingCut);

    let released = 0;
    for (const mat of [piece.material,piece.customDepthMaterial]) mat.addEventListener('dispose',()=>released++);
    wing.geometry.addEventListener('dispose',()=>assert.fail('disposed shared geometry'));
    finish.addEventListener('dispose',()=>assert.fail('disposed shared paint'));
    damage.dispose();
    assert.equal(released,2);
    assert.deepEqual(root.children,[model]);
});

test('a detached panel tumbles aft and away, rewinds and can break off on the other side', () => {
    const root = new Group(), model = new Mesh(new PlaneGeometry(1,4).rotateX(Math.PI/2),new MeshStandardMaterial());
    root.add(model);
    const damage = createWingBreak(root,model);
    const pose = (side,age) => {
        damage.update(side,age);
        const piece = root.getObjectByName('Detached wingtip');
        piece.updateMatrix();
        return piece.matrix.clone();
    };
    const at = pose(1,.8), tip = root.children[1];
    const center = new Vector3(0,0,1.7).applyMatrix4(at);
    assert.ok(center.x<0 && center.y<0 && center.z>2);
    assert.deepEqual(pose(1,.8),at);
    assert.notDeepEqual(pose(1,1.3),at);
    pose(1,-.1);
    assert.ok(!tip.visible);
    assert.deepEqual(pose(1,.8),at);
    const mirrored = new Vector3(0,0,-1.7).applyMatrix4(pose(-1,.8));
    assert.ok(mirrored.z<-2 && tip.visible);
    assert.equal(damage.uniforms.wingCut.value.x,-1);
    const release = root.quaternion.clone();
    root.rotation.set(2.2,0,-1,'YZX');
    damage.update(1,.8,release);
    root.updateMatrixWorld(true);
    assert.ok(tip.matrixWorld.elements.every((value,i)=>Math.abs(value-at.elements[i])<1e-8));
    pose(0,1);
    assert.equal(damage.uniforms.wingCut.value.x,0);
    assert.ok(!tip.visible && root.children.length===2);
    damage.dispose();
});

test('all five quantized aircraft keep their actual outer wing meshes and insignia', async t => {
    mockImages(t);
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    for (const key of new Set(Object.values(FLEETS).flatMap(side=>side[2]))) {
        const file = await readFile(new URL('../runtime/fleet/'+key+'.glb',import.meta.url));
        const {scene} = await loader.parseAsync(file.buffer.slice(file.byteOffset,file.byteOffset+file.byteLength),'');
        const root = new Group();
        scene.scale.setScalar(3.9/MODELS[key][2]);
        root.add(scene);
        const damage = createWingBreak(root,scene);
        damage.update(1,0);
        const tip = root.getObjectByName('Detached wingtip');
        const outer = new Box3().setFromObject(scene,true);
        const span = Math.max(-outer.min.z,outer.max.z);
        assert.ok(Math.abs(damage.uniforms.wingCut.value.y/span-.70)<.001,key);
        const geometries = new Set(tip.children.map(part=>part.geometry));
        scene.traverse(node=>{
            if (!node.isMesh) return;
            const bounds = new Box3().setFromObject(node,true);
            if (Math.max(-bounds.min.z,bounds.max.z)>.70*span) assert.ok(geometries.has(node.geometry),key);
        });
        damage.dispose();
    }
});
