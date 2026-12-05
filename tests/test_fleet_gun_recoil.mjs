import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {GLTFLoader, Matrix4, Scene, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {barrelMounts} from '../lib/fleet-barrel-view.mjs';
import {bindFittings} from '../lib/fleet-fitting-view.mjs';
import {GUN_SMOKE_END} from '../lib/fleet-gun-cues.mjs';
import {createExchange, exchangeFrame} from '../lib/fleet-effects.mjs';
import {SHIP_GUNS} from '../lib/fleet-mounts.mjs';
import {createExchangePainter} from '../lib/fleet-scene-effects.mjs';

function temporaryGlobal(t, name, value) {
    const previous = Object.getOwnPropertyDescriptor(globalThis,name);
    Object.defineProperty(globalThis,name,{value,configurable:true});
    t.after(()=>previous ? Object.defineProperty(globalThis,name,previous) : delete globalThis[name]);
}

test('each modeled naval barrel has an independently addressable sleeve and matching shadow', async t => {
    temporaryGlobal(t,'self',globalThis);
    temporaryGlobal(t,'createImageBitmap',async ()=>({width:1,height:1,close(){}}));
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    for (const model of Object.keys(SHIP_GUNS)) {
        const file = await readFile(new URL('../runtime/fleet/'+model+'.glb',import.meta.url));
        const {scene:template} = await loader.parseAsync(file.buffer.slice(file.byteOffset,file.byteOffset+file.byteLength),'');
        const copy = template.clone(true), fittings = bindFittings(copy,model), mounts = barrelMounts(model);
        const contacts = mounts.map(mount=>mount.barrels.map(()=>Infinity));
        const fromMesh = new Matrix4(), point = new Vector3();
        const inverse = copy.matrixWorld.clone().invert();
        let movingMesh;
        copy.traverse(mesh => {
            const offsets = mesh.geometry?.attributes._barrelRecoil;
            if (!offsets) return;
            movingMesh ??= mesh;
            fromMesh.multiplyMatrices(inverse,mesh.matrixWorld);
            for (let i=0; i<offsets.count; i++) {
                const index = offsets.getW(i)-1;
                if (index < 0) continue;
                point.fromBufferAttribute(mesh.geometry.attributes.position,i).applyMatrix4(fromMesh);
                for (const [j,{tip}] of mounts[index].barrels.entries()) {
                    contacts[index][j] = Math.min(contacts[index][j],point.distanceTo(tip));
                }
            }
        });
        assert.ok(contacts.every(barrels=>barrels.every(gap=>gap<.28)),model);
        template.traverse(node=>assert.ok(!node.geometry?.attributes._barrelRecoil));
        const unit = {id:'red2'};
        const game = {hits:[{from:unit.id,model,gunIndex:0,time:1},{from:unit.id,model,gunIndex:1,time:1}]};
        for (const material of [movingMesh.material,movingMesh.customDepthMaterial]) {
            const shader = {uniforms:{},vertexShader:'#include <beginnormal_vertex>\n#include <begin_vertex>'};
            material.onBeforeCompile(shader);
            const stroke = shader.uniforms.barrelStroke.value;
            assert.match(shader.vertexShader,/_barrelRecoil\.xyz\*barrelStroke/);
            fittings.update(unit,game,.9,1);
            assert.ok(stroke.every(value=>value===0));
            fittings.update(unit,game,1,1);
            assert.deepEqual([...stroke].slice(0,4),[0,1,1,0]);
            fittings.update(unit,game,1.19,1);
            assert.ok(Math.abs(stroke[1]-.25)<1e-7);
            fittings.update(unit,game,1.4,1);
            assert.ok(stroke.every(value=>value===0));
        }
        fittings.dispose();
    }
});

test('muzzle smoke outlives the impact, then expires and reproduces on rewind', t => {
    const gradient = {addColorStop(){}}, context = {createRadialGradient:()=>gradient,fillRect(){}};
    temporaryGlobal(t,'document',{createElement:()=>({getContext:()=>context})});
    const scene = new Scene(), paint = createExchangePainter(scene);
    const ship = {id:'red2',slot:2,model:'haruna',x:20,y:32,heading:0};
    const target = {id:'blue0',slot:0,model:'yorktown',x:41,y:32,heading:Math.PI};
    const shot = createExchange(ship,target,1,2,{kind:'shell',mount:SHIP_GUNS.haruna[0],index:0});
    assert.equal(shot.gunIndex,0);
    assert.equal(shot.muzzles.length,2);
    assert.equal(shot.duration,GUN_SMOKE_END);
    assert.equal(exchangeFrame(shot,shot.time+1.3).impact,0);
    function visibleSmoke(age) {
        paint([shot],shot.time+age,new Float32Array(0),[]);
        return scene.children.filter(node=>node.visible && node.name==='Gun muzzle smoke')
            .map(node=>node.position.toArray());
    }
    assert.deepEqual(visibleSmoke(-.1),[]);
    const launchSmoke = visibleSmoke(.2);
    assert.equal(launchSmoke.length,8);
    assert.equal(visibleSmoke(1.3).length,8);
    assert.deepEqual(visibleSmoke(2.3),[]);
    assert.deepEqual(visibleSmoke(.2),launchSmoke);
});
