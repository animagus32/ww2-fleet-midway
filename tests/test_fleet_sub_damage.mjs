import test from 'node:test';
import assert from 'node:assert/strict';
import {Group, Mesh, MeshStandardMaterial, PlaneGeometry, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {waterHeightAt} from '../lib/fleet-bow-spray.mjs';
import {SHIP_SINK_TIME, shipDamageAt} from '../lib/fleet-damage.mjs';
import {createHullScars} from '../lib/fleet-scene-effects.mjs';
import {sinkingSurface, visitSinkingParticles} from '../lib/fleet-sink-effects.mjs';
import {SUB_BUBBLE_TAIL, subLeak, visitSubLeakParticles} from '../lib/fleet-sub-leaks.mjs';

const born = 1, sink = 12, under = sink+SHIP_SINK_TIME;
const sub = {
    model:'sub', side:'blue', slot:2, heading:.7, x:11, y:18, submergedAt:under,
    damage:{marks:[{shell:true,times:[born]}], smokeAt:2, listAt:7, listSide:-1, sinkAt:sink},
};

function leakAt(time, offset) {
    const x = 51, z = 24, y = waterHeightAt(x,z,time)+offset;
    return subLeak({x,y,z},{x:0,y:0,z:1},.4,2,born,time,under);
}

function particles(visit, source, time) {
    const samples = [];
    visit(source,time,(x,y,z,size,opacity,kind) => {
        assert.ok([x,y,z,size,opacity].every(Number.isFinite));
        assert.ok(size>0 && opacity>=0 && opacity<=1);
        if (kind===1 || kind===4) assert.ok(y>=waterHeightAt(x,z,time));
        samples.push({x,y,z,size,opacity,kind});
    });
    return samples;
}

test('a breach transitions from mist through mixed spray to surface bubbles at the local wave', () => {
    const time = born+.8;
    assert.equal(leakAt(born-.01,1),null);
    const dry = leakAt(time,1), mixed = leakAt(time,.2), wet = leakAt(time,-1);
    assert.ok(dry.air>mixed.air && mixed.air>0 && wet.air===0);
    assert.ok(wet.bubbles>mixed.bubbles && mixed.bubbles>0 && dry.bubbles===0);
    assert.ok(leakAt(time+5,1).air<dry.air);
    const kinds = leak => new Set(particles(visitSubLeakParticles,leak,time).map(p=>p.kind));
    assert.deepEqual(kinds(dry),new Set([3]));
    assert.deepEqual(kinds(mixed),new Set([1,3,4]));
    assert.deepEqual(kinds(wet),new Set([1,4]));
});

test('submerged breaches fade within 2.5 seconds and reproduce the same particles on rewind', () => {
    const sample = time => particles(visitSubLeakParticles,leakAt(time,-1),time);
    const before = sample(under);
    assert.ok(before.some(p=>p.opacity>.5));
    const tail = sample(under+SUB_BUBBLE_TAIL/2);
    assert.ok(tail.some(p=>p.opacity>0) && tail.every(p=>p.opacity<=.5));
    assert.equal(leakAt(under+2.5,-1),null);
    assert.deepEqual(sample(under),before);
    assert.deepEqual(sample(under+SUB_BUBBLE_TAIL/2),tail);
});

test('a damaged sub settles, lists toward the damaged side and pitches down early in descent', () => {
    const pose = time => shipDamageAt(sub,time);
    const initial = pose(born-.01), light = pose(born), settled = pose(6), listed = pose(sink);
    assert.deepEqual([initial.level,light.level,settled.level,listed.level],[0,1,2,3]);
    assert.equal(light.drop,0);
    assert.ok(settled.drop>0 && listed.drop>settled.drop);
    assert.equal(Math.abs(settled.roll),0);
    assert.ok(listed.roll<0 && listed.pitch<0);
    const early = pose(sink+1), end = pose(under);
    assert.ok(early.sinking && early.descent>0 && early.flooding>0);
    assert.ok(early.pitch<listed.pitch && early.roll<listed.roll);
    assert.ok(early.drop>listed.drop && end.drop>early.drop);
    assert.equal(end.flooding,0);
    assert.deepEqual(pose(under+1),end);
    assert.deepEqual(pose(sink+1),early);
    assert.deepEqual(pose(born-.01),initial);
});

test('a sinking sub leaves only bubbles and rings, without floating debris', () => {
    const sample = time => {
        const surface = sinkingSurface(sub,time);
        assert.deepEqual(surface.debris,[]);
        const points = particles(visitSinkingParticles,surface,time);
        assert.deepEqual(new Set(points.map(p=>p.kind)),new Set([1,4]));
        assert.ok(points.some(p=>p.opacity>0));
        return points;
    };
    assert.equal(sinkingSurface(sub,sink),null);
    sample(sink+1);
    const before = sample(under);
    sample(under+2);
    assert.ok(sinkingSurface(sub,under+2).foam<sinkingSurface(sub,under).foam);
    assert.equal(sinkingSurface(sub,under+2.5),null);
    assert.deepEqual(sample(under),before);
});

test('projected leaks follow the hull transform and restart only at recorded contacts', () => {
    const root = new Group(), model = new Group();
    const plate = new Mesh(new PlaneGeometry(24,2),new MeshStandardMaterial());
    plate.position.set(0,.6,1.3);
    model.add(plate);
    root.add(model);
    const scars = createHullScars(root,model,'sub');
    const marks = [{shell:true,along:1.7,across:1.5,height:.55,times:[4,6]}];
    const show = time => {
        const leaks = [];
        scars.update(marks,time,28,leaks,under);
        return leaks;
    };
    root.position.set(10,1,20);
    assert.deepEqual(show(3),[]);
    const [dry] = show(5);
    assert.ok(dry.point.distanceTo(new Vector3(11.7,1.55,21.3))<1e-6);
    assert.ok(dry.air>0 && dry.bubbles===0);
    root.position.set(12,-2,23);
    root.rotation.y = Math.PI/2;
    const [wet] = show(6);
    assert.ok(wet.point.distanceTo(new Vector3(13.3,-1.45,21.3))<1e-6);
    assert.ok(wet.normal.distanceTo(new Vector3(1,0,0))<1e-6);
    assert.ok(wet.bubbles>0 && wet.air===0);
    assert.ok(wet.age===0 && wet.radius>dry.radius);
    assert.deepEqual(show(under+2.5),[]);
    root.position.set(10,1,20);
    root.rotation.y = 0;
    assert.deepEqual(show(5),[dry]);
    scars.dispose();
    plate.geometry.dispose();
    plate.material.dispose();
});
