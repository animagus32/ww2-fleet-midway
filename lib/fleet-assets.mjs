import {GLTFLoader} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {applyFabricFinish, applyShipFinish, finishGlazing, shipFinishMaps} from './fleet-exhibit/surface.js';
import {airWearMask, applyAirWear} from './fleet-exhibit/air_wear.js';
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

const embeddedAssets = new Map();
function readAssetBlock(index) {
    if (!embeddedAssets.has(index)) {
        const block = document.getElementById('fleet-asset-' + index);
        if (!block) throw Error('缺少离线舰队资源 ' + index);
        const asset = block.type === 'application/json' ? JSON.parse(block.textContent) : block.textContent;
        embeddedAssets.set(index, asset);
        block.remove();
    }
    return embeddedAssets.get(index);
}

function readEmbeddedManifest(element) {
    const data = JSON.parse(element.textContent);
    if (!element.hasAttribute('data-asset-blocks')) return data;

    // Preserve ordinary object and array access without reading the model,
    // texture, audio or exhaust block until that particular field is used.
    const {manifest, references} = data;
    for (const [path, index] of references) {
        let parent = manifest;
        for (let i = 0; i < path.length - 1; i++) parent = parent[path[i]];
        Object.defineProperty(parent, path.at(-1), {
            enumerable: true, configurable: true, get: () => readAssetBlock(index),
        });
    }
    return manifest;
}

export async function readFleetData(name) {
    const archive = document.getElementById('resources');
    if (archive) readArchive(archive);
    if (!manifests.has(name)) {
        const embedded = document.getElementById('fleet-' + name);
        const pending = embedded ? Promise.resolve(readEmbeddedManifest(embedded)) :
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
    return loadTemplate(key, false);
}

// These scenes use the old deck aircraft only for their parking transforms.
// Keep the complete template available to viewers that display the static park.
export function sailingModel(key) {
    return loadTemplate(key, key === 'park' || key === 'yorktown');
}

function loadTemplate(key, replacePark) {
    const cacheKey = replacePark ? 'sailing/' + key : key;
    if (!models.has(cacheKey)) {
        const pending = readFleetData('catalog').then(async catalog => {
            const detail = !replacePark && catalog.airframeDetails?.[key];
            const addition = catalog.exhibitAdditions?.[key];
            const wearUrl = !replacePark && (!catalog.airWearModels || catalog.airWearModels.includes(key))
                ? catalog.airWear : null;
            // Texture URLs are already in the catalog. Transfer them alongside the
            // geometry, then apply the finishes in their original layering order.
            const hull = key.replace(/^detail_/, '');
            const [base, fittings, exhibitDetail, layer, finish, wear] = await Promise.all([
                loader.loadAsync(catalog.models[key]),
                detail ? loader.loadAsync(detail) : null,
                addition ? loader.loadAsync(addition) : null,
                catalog.articulation?.[key] ? loader.loadAsync(catalog.articulation[key]) : null,
                shipFinishMaps(hull,catalog.surfaceFinish),
                airWearMask(key,wearUrl),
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
            await applyShipFinish(hull, scene, catalog.surfaceFinish, finish);
            await applyFabricFinish(scene, catalog.surfaceFinish);
            await applyAirWear(key, scene, wearUrl, wear);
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
        models.set(cacheKey, pending.catch(error => { models.delete(cacheKey); throw error; }));
    }
    return models.get(cacheKey);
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
        if (mesh) {
            const changed = mesh.visible !== near;
            mesh.visible = near;
            return changed;
        }
        if (!near || pending || performance.now() < retryAt) return;
        pending = fleetModel(name).then(template => {
            mesh = template.clone(true);
            prepare?.(mesh);
            mesh.name = name;
            // The next frame reveals the layer and invalidates its shadow together.
            mesh.visible = false;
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
