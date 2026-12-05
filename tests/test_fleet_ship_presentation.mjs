import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Group, TextureLoader} from '../runtime/vendor/fleet-three.mjs';
import {cloneFleetModel} from '../lib/fleet-assets.mjs';
import {applyFlagWind, flagLens, setFlagTime} from '../lib/fleet-exhibit/flag_wind.js';
import {attachExhaust} from '../lib/fleet-exhibit/exhaust.js';

test('cloned ships keep the flag animation and matching animated shadow', t => {
    const context = {
        createImageData: (width,height) => ({data:new Uint8ClampedArray(width*height*4)}),
        putImageData() {},
    };
    const previous = Object.getOwnPropertyDescriptor(globalThis,'document');
    Object.defineProperty(globalThis,'document',{
        configurable:true,value:{createElement:()=>({getContext:()=>context})},
    });
    t.after(() => previous ? Object.defineProperty(globalThis,'document',previous) : delete globalThis.document);
    const original = new Group();
    applyFlagWind('haruna',original);
    const copy = cloneFleetModel(original);
    const flag = copy.getObjectByName('Haruna stern naval ensign | wind');
    assert.ok(flag.castShadow);
    for (const material of [flag.material,flag.customDepthMaterial]) {
        const shader = {uniforms:{},vertexShader:'#include <common>\n#include <begin_vertex>'};
        material.onBeforeCompile(shader);
        assert.match(shader.vertexShader,/transformed=flagPoint\(uv\)/);
        setFlagTime(4.2);
        assert.equal(shader.uniforms.flagTime.value,4.2);
        setFlagTime(1.3);
        assert.equal(shader.uniforms.flagTime.value,1.3);
    }
    assert.deepEqual(flagLens('ship'),flagLens('carrier'));
    assert.equal(flagLens('sub'),null);
});

test('game ships use the exhibit funnel outlets with independently adjustable exhaust', async t => {
    const {exhaust} = JSON.parse(await readFile(new URL('../runtime/fleet/exhibit.json',import.meta.url)));
    t.mock.method(TextureLoader.prototype,'load',() => ({}));
    const hull = new Group(), carrier = new Group();
    const yorktown = attachExhaust(hull,'yorktown',exhaust), akagi = attachExhaust(carrier,'ship',exhaust);
    assert.equal(hull.children.length,3);
    assert.equal(carrier.children.length,1);
    assert.equal(attachExhaust(new Group(),'sub',exhaust),null);
    const [[x,y,z]] = exhaust.ships.yorktown[0].pos;
    const first = hull.children[0], point = first.geometry.attributes.position;
    assert.ok(Math.hypot(point.getX(0)-x,point.getY(0)-z,point.getZ(0)+y)<1e-5);
    yorktown.update(5.2,.45);
    akagi.update(2.6);
    assert.equal(first.material.uniforms.flow.value,5.2);
    assert.equal(first.material.uniforms.density.value,.45);
    assert.equal(carrier.children[0].material.uniforms.density.value,1);
    yorktown.update(1.4,0);
    assert.equal(first.material.uniforms.flow.value,1.4);
    assert.ok(hull.children.every(mesh=>!mesh.visible));
    yorktown.update(2,.6);
    assert.ok(hull.children.every(mesh=>mesh.visible));
    yorktown.dispose();
    assert.equal(hull.children.length,0);
    assert.ok(carrier.children[0].visible);
});
