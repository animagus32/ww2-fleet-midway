import test from 'node:test';
import assert from 'node:assert/strict';
import {Scene, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {waterHeightAt} from '../lib/fleet-bow-spray.mjs';
import {createDebrisPainter, DEBRIS_LIFETIME} from '../lib/fleet-debris.mjs';

const hit = {id:17,time:5,point:new Vector3(24,3,16),normal:new Vector3(1,0,0),radius:.85};

test('impact debris is anchored in world space and replays from the contact time', () => {
    const scene = new Scene(), paint = createDebrisPainter(scene);
    const frame = (age, event=hit) => {
        paint([event],event.time+age);
        return scene.children.filter(mesh=>mesh.visible).map(mesh=>({
            name:mesh.name,
            matrices:mesh.instanceMatrix.array.slice(0,mesh.count*16),
            colors:mesh.instanceColor?.array.slice(0,mesh.count*3),
        }));
    };
    assert.deepEqual(frame(-.01),[]);
    const first = frame(.1);
    assert.deepEqual(first.map(batch=>batch.name),['Hull fragments','Impact sparks']);
    assert.deepEqual(frame(.1),first);
    assert.notDeepEqual(frame(.1,{...hit,id:18}),first);
    const later = frame(.2);
    for (let i=0; i<first[0].matrices.length; i+=16) {
        const a = first[0].matrices, b = later[0].matrices;
        assert.ok(a[i+12]>hit.point.x && b[i+12]>a[i+12]);
        assert.ok(b[i+13]-a[i+13] < a[i+13]-hit.point.y);
        assert.notDeepEqual(a.slice(i,i+3),b.slice(i,i+3));
    }
    assert.deepEqual(frame(.55).map(batch=>batch.name),['Hull fragments']);
    assert.deepEqual(frame(DEBRIS_LIFETIME),[]);
    assert.deepEqual(frame(.1),first);
    paint([],hit.time+.1);
    assert.ok(scene.children.every(mesh=>!mesh.visible && !mesh.count));
});

test('salvos reuse bounded instance buffers and debris disappears below the waves', () => {
    const scene = new Scene(), paint = createDebrisPainter(scene);
    const impacts = Array.from({length:200},(_,id)=>({...hit,id,normal:new Vector3(0,1,0)}));
    const buffers = scene.children.map(mesh=>mesh.instanceMatrix);
    paint(impacts,hit.time+.12);
    for (const mesh of scene.children) {
        assert.ok(mesh.count>0 && mesh.count<=mesh.instanceMatrix.count);
        assert.ok(mesh.instanceMatrix.array.every(Number.isFinite));
    }
    const plates = scene.getObjectByName('Hull fragments'), initial = plates.count;
    const time = hit.time+.71;
    paint(impacts.map(event=>({...event,point:new Vector3(1,.2,2),normal:hit.normal})),time);
    assert.equal(scene.children.length,2);
    assert.ok(plates.count>0 && plates.count<initial);
    for (const [index,mesh] of scene.children.entries()) {
        assert.equal(mesh.instanceMatrix,buffers[index]);
        for (let i=0; i<mesh.count; i++) {
            const [x,y,z] = mesh.instanceMatrix.array.subarray(i*16+12,i*16+15);
            assert.ok(y>waterHeightAt(x,z,time));
        }
    }
});
