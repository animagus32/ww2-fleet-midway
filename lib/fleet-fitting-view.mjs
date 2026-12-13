import {Matrix4, MeshDepthMaterial, RGBADepthPacking} from '../runtime/vendor/fleet-three.mjs';
import {idleSwivel, SWIVELS, swivelAngle} from './fleet-swivels.mjs';
import {barrelGeometry, barrelMounts} from './fleet-barrel-view.mjs';
import {recoilAmount} from './fleet-gun-cues.mjs';

// The barrel sleeve moves in the baked geometry before its assembly turns.
// The same deformation drives both the visible mesh and its shadow.
export function bindFittings(copy, model) {
    const rigs = SWIVELS[model] ?? [], mounts = barrelMounts(model);
    if (!rigs.length && !mounts.length) return null;
    const node = copy.children[0], count = rigs.length+1;
    const palette = new Float32Array(count*4), strokes = new Float32Array(mounts.length+1);
    palette[2] = 1;
    const pivots = rigs.map(rig => [(rig.x-node.position.x)/node.scale.x,(-rig.port-node.position.z)/node.scale.z]);
    const materials = new Map();
    function bind(original, swivels, recoil) {
        const key = '/fleet-fittings-'+(swivels ? count : 0)+'-'+(recoil ? strokes.length : 0);
        if (!materials.has(original)) materials.set(original,new Map());
        const versions = materials.get(original);
        if (versions.has(key)) return versions.get(key);
        const material = original.clone();
        material.customProgramCacheKey = () => original.customProgramCacheKey()+key;
        material.onBeforeCompile = (shader, renderer) => {
            original.onBeforeCompile(shader, renderer);
            let declarations = '', move = '';
            if (recoil) {
                shader.uniforms.barrelStroke = {value:strokes};
                declarations += `attribute vec4 _barrelRecoil;
                    uniform float barrelStroke[${strokes.length}];
                `;
                move += 'transformed -= _barrelRecoil.xyz*barrelStroke[int(_barrelRecoil.w)];\n';
            }
            if (swivels) {
                shader.uniforms.fittingPose = {value:palette};
                declarations += `attribute float _swivel;
                    uniform vec4 fittingPose[${count}];
                    vec2 swivelXZ(vec2 p, vec2 cs) {
                        return vec2(p.x*cs.x+p.y*cs.y, p.y*cs.x-p.x*cs.y);
                    }
                `;
                shader.vertexShader = shader.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
                    objectNormal.xz = swivelXZ(objectNormal.xz,fittingPose[int(_swivel)].zw);`);
                move += `vec4 fitting = fittingPose[int(_swivel)];
                    transformed.xz = fitting.xy+swivelXZ(transformed.xz,fitting.zw);`;
            }
            shader.vertexShader = declarations+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+move);
        };
        versions.set(key,material);
        return material;
    }

    copy.updateWorldMatrix(true,true);
    const inverse = copy.matrixWorld.clone().invert(), frame = new Matrix4();
    const depth = new MeshDepthMaterial({depthPacking:RGBADepthPacking});
    function bindMesh(mesh, swivels) {
        if (!mesh.isMesh) return;
        const geometry = barrelGeometry(mesh,frame.multiplyMatrices(inverse,mesh.matrixWorld),model,mounts);
        if (!geometry && !swivels) return;
        if (geometry) mesh.geometry = geometry;
        const wrap = material => bind(material,swivels,Boolean(geometry));
        mesh.material = Array.isArray(mesh.material) ? mesh.material.map(wrap) : wrap(mesh.material);
        mesh.customDepthMaterial = wrap(depth);
    }
    if (rigs.length) copy.traverse(mesh => {
        if (mesh.geometry?.hasAttribute('_swivel')) bindMesh(mesh,true);
    });
    else if (model === 'yorktown') copy.traverse(node => {
        if (node.userData.name?.startsWith('CV-5 | gallery positions')) node.traverse(mesh=>bindMesh(mesh,false));
    });
    return {
        update(unit, game, time, blend) {
            for (const [i,rig] of rigs.entries()) {
                const angle = rig.offset+(game ? swivelAngle(unit,i,blend) : idleSwivel(rig,i,time));
                const c = Math.cos(angle), s = Math.sin(angle), [x,z] = pivots[i], at = (i+1)*4;
                palette[at] = x*(1-c)-z*s+rig.slide/node.scale.x;
                palette[at+1] = z*(1-c)+x*s;
                palette[at+2] = c; palette[at+3] = s;
            }
            strokes.fill(0);
            for (const hit of game?.hits ?? []) {
                if (hit.from!==unit.id || hit.model!==model || hit.gunIndex===undefined) continue;
                const index = hit.gunIndex+1;
                strokes[index] = Math.max(strokes[index],recoilAmount(time-hit.time));
            }
        },
        dispose() {
            for (const variants of materials.values()) for (const material of variants.values()) material.dispose();
        },
    };
}
