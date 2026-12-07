import {GLTFLoader} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {applyFabricFinish, applyShipFinish, finishGlazing} from './fleet-exhibit/surface.js';
import {applyAirWear} from './fleet-exhibit/air_wear.js';
import {applyFlagWind} from './fleet-exhibit/flag_wind.js';

import {installPartLayer} from './fleet-exhibit/part-layer.js';

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const manifests = new Map();
const models = new Map();

// Archived single-file editions used one inline payload. Their rebuild command
// can refresh the viewer while preserving the artwork and recordings of that edition.
function readArchive(element) {
    const archive = JSON.parse(element.textContent);
    const {models: packed, maps, shipWash, breakerRibbons, airWear, surfaceFinish, ...exhibit} = archive;
    const paths = Object.fromEntries(Object.entries(packed).map(([key, bytes]) =>
        [key, 'data:model/gltf-binary;base64,' + bytes]));
    manifests.set('catalog', Promise.resolve({models:paths, maps, airWear, surfaceFinish,
        shipWash:shipWash || maps.wake, breakerRibbons:breakerRibbons || maps.ripples}));
    manifests.set('exhibit', Promise.resolve(exhibit));
    element.remove();
}

export async function readFleetData(name) {
    const archive = document.getElementById('resources');
    if (archive) readArchive(archive);
    if (!manifests.has(name)) {
        const embedded = document.getElementById('fleet-' + name);
        const pending = embedded ? Promise.resolve(JSON.parse(embedded.textContent)) :
            fetch('runtime/fleet/' + name + '.json').then(response => {
                if (!response.ok) throw Error('无法加载舰队资料 ' + name);
                return response.json();
            });
        manifests.set(name, pending.catch(error => { manifests.delete(name); throw error; }));
    }
    return manifests.get(name);
}

// Cache templates only. Pose, crew, parked aircraft and animated fittings belong to each instance.
export function fleetModel(key) {
    if (!models.has(key)) {
        const pending = readFleetData('catalog').then(async catalog => {
            const detail = catalog.airframeDetails?.[key];
            const addition = catalog.exhibitAdditions?.[key];
            const [base, fittings, exhibitDetail, layer] = await Promise.all([
                loader.loadAsync(catalog.models[key]),
                detail ? loader.loadAsync(detail) : null,
                addition ? loader.loadAsync(addition) : null,
                catalog.articulation?.[key] ? loader.loadAsync(catalog.articulation[key]) : null,
            ]);
            if (layer) installPartLayer(base,fittings,layer);
            const {scene} = base;
            if (fittings) {
                fittings.scene.name = 'Airframe exterior fittings';
                scene.add(fittings.scene);
            }
            if (exhibitDetail) {
                if (key === 'midway') {
                    exhibitDetail.scene.name = 'Midway May 26 support';
                    exhibitDetail.scene.visible = false;
                }
                scene.add(exhibitDetail.scene);
            }
            applyFlagWind(key, scene);
            await applyShipFinish(key.replace(/^detail_/, ''), scene, catalog.surfaceFinish);
            await applyFabricFinish(scene, catalog.surfaceFinish);
            await applyAirWear(key, scene, catalog.airWear);
            scene.traverse(node => {
                if (!node.isMesh) return;
                const materials = [].concat(node.material);
                node.castShadow = materials.every(material => !material.transparent);
                node.receiveShadow = true;
                for (const material of materials) {
                    finishGlazing(material);
                    if (material.map) material.map.anisotropy = 4;
                    if (material.alphaTest > 0) material.alphaToCoverage = true;
                }
            });
            return scene;
        });
        models.set(key, pending.catch(error => { models.delete(key); throw error; }));
    }
    return models.get(key);
}

export function cloneFleetModel(template) {
    const copy = template.clone(true);
    // Three.js shares the cloth material on clones but drops its custom shadow material.
    for (const [index, part] of template.children.entries()) {
        if (part.customDepthMaterial) copy.children[index].customDepthMaterial = part.customDepthMaterial;
    }
    return copy;
}

export function hullDetail(parent, key, prepare) {
    let mesh, pending, near = false, retryAt = 0;
    const name = 'detail_' + key;
    return function update(distance, length) {
        near = distance < length * (near ? 2.6 : 2.2);
        if (mesh) { mesh.visible = near; return; }
        if (!near || pending || performance.now() < retryAt) return;
        pending = fleetModel(name).then(template => {
            mesh = template.clone(true);
            prepare?.(mesh);
            mesh.name = name;
            mesh.visible = near;
            parent.add(mesh);
        }).catch(error => {
            retryAt = performance.now() + 5000;
            console.warn('舰艇精修件暂未加载', key, error);
        }).finally(() => { pending = null; });
    };
}

export async function decodeFleetAudio(context, url) {
    const response = await fetch(url);
    if (!response.ok) throw Error('无法加载舰队音频');
    return context.decodeAudioData(await response.arrayBuffer());
}
