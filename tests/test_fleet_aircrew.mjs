import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {inflateSync} from 'node:zlib';
import {Box3, GLTFLoader, Raycaster, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {mockImages} from './fleet-images.mjs';

// Cockpit stations in the level flight model, in metres (+X forward, +Y up).
const stations = {
    zero: {pilot: [.65, .94]},
    wildcat: {pilot: [.39, 1.14]},
    val: {pilot: [1.38, .92], observer: [.35, .85]},
    dauntless: {pilot: [1.5, 1.08], observer: [-.06, 1]},
    devastator: {pilot: [1.53, 1.15], observer: [-.67, .86]},
};

// The two tandem aircraft store their window opacity in a single RGBA palette
// texel. Read its actual alpha because the Node image mocks carry no pixels.
function paletteAlpha(png, u, v) {
    const w = png.readUInt32BE(16), h = png.readUInt32BE(20);
    assert.equal(png[24], 8); // 8-bit RGBA, non-interlaced
    assert.equal(png[25], 6);
    assert.equal(png[28], 0);
    const blocks = [];
    for (let i = 8; i + 12 <= png.length;) {
        const end = i + 8 + png.readUInt32BE(i);
        if (png.toString('ascii', i + 4, i + 8) === 'IDAT') blocks.push(png.subarray(i + 8, end));
        i = end + 4;
    }
    const raw = inflateSync(Buffer.concat(blocks));
    const alpha = new Uint8Array(w);
    for (let row = 0; row <= Math.floor((v - Math.floor(v)) * h); row++) {
        const offset = row * (1 + 4 * w), filter = raw[offset];
        let left = 0, upperLeft = 0;
        for (let x = 0; x < w; x++) {
            const up = alpha[x];
            const p = left + up - upperLeft;
            const a = Math.abs(p - left), b = Math.abs(p - up), c = Math.abs(p - upperLeft);
            const paeth = a <= b && a <= c ? left : b <= c ? up : upperLeft;
            const predictor = [0, left, up, (left + up) >> 1, paeth][filter];
            alpha[x] = raw[offset + 4 * x + 4] + predictor;
            upperLeft = up;
            left = alpha[x];
        }
    }
    return alpha[Math.floor((u - Math.floor(u)) * w)] / 255;
}

async function paletteOpacities(parser) {
    const opacity = new Map();
    for (const [i, mat] of parser.json.materials.entries()) {
        const tex = mat.pbrMetallicRoughness?.baseColorTexture;
        const uv = tex?.extensions?.KHR_texture_transform;
        if (mat.alphaMode !== 'BLEND' || uv?.scale?.[0] !== 0 || uv.scale[1] !== 0) continue;
        const image = parser.json.images[parser.json.textures[tex.index].source];
        if (image?.mimeType !== 'image/png') continue;
        const png = Buffer.from(await parser.getDependency('bufferView', image.bufferView));
        opacity.set(i, paletteAlpha(png, ...uv.offset));
    }
    return opacity;
}

function visibleFromOutside(meshes, person, face, transmits) {
    const occupant = new Set();
    person.traverse(node => {if (node.isMesh) occupant.add(node);});
    const ray = new Raycaster();
    // A canopy bow can interrupt one sightline. Try both sides and oblique views
    // through the next pane or through the opening beside the Wildcat windscreen.
    for (const side of [-1, 1]) {
        for (const x of [0, .4, -.4]) {
            const outward = new Vector3(x, .2, side).normalize();
            ray.set(face.clone().addScaledVector(outward, 2), outward.negate());
            ray.far = 2.25;
            for (const hit of ray.intersectObjects(meshes, false)) {
                const material = Array.isArray(hit.object.material) ? hit.object.material[hit.face.materialIndex] : hit.object.material;
                if (!material.visible) continue;
                if (occupant.has(hit.object)) return true;
                if (!transmits(material)) break;
            }
        }
    }
    return false;
}

for (const [aircraft, seats] of Object.entries(stations)) {
    test(`${aircraft} has its seated crew visible from outside the cockpit`, async t => {
        mockImages(t);
        const file = await readFile(new URL(`../runtime/fleet/${aircraft}.glb`, import.meta.url));
        const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
        const {scene, parser} = await loader.parseAsync(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength), '');
        const palette = await paletteOpacities(parser);
        const transmits = material => material.transparent &&
            material.opacity * (palette.get(parser.associations.get(material)?.materials) ?? 1) < .85;
        scene.updateMatrixWorld(true);
        const crew = [], meshes = [];
        scene.traverseVisible(node => {
            if (node.userData.crewRole) crew.push(node);
            if (node.isMesh) meshes.push(node);
        });
        assert.deepEqual(crew.map(node => node.userData.crewRole).sort(), Object.keys(seats).sort());
        for (const person of crew) {
            const role = person.userData.crewRole;
            const [x, top] = seats[role];
            const bounds = new Box3().setFromObject(person, true);
            const neck = person.getWorldPosition(new Vector3());
            assert.ok(Math.abs(bounds.max.y - top) < .09, `${role} helmet height ${bounds.max.y}`);
            assert.ok(Math.abs(neck.x - x) < .12 && Math.abs(neck.z) < .10, `${role} station ${neck.toArray()}`);
            assert.ok(bounds.min.y < neck.y && neck.y < bounds.max.y, `${role} upper body`);
            const face = neck.clone().add(new Vector3(0, .125, 0));
            assert.ok(visibleFromOutside(meshes, person, face, transmits), `${role} head is hidden`);
        }
    });
}
