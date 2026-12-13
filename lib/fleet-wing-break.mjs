import {
    Box3, Group, Matrix4, Mesh, MeshDepthMaterial, Quaternion, RGBADepthPacking, Vector2, Vector3,
} from '../runtime/vendor/fleet-three.mjs';

// Both halves of a torn wing use the same fracture in the aircraft's original frame.
// Keep triangles which cross the tear, including the painted markings and their UVs.
function clipWing(point, detached) {
    return `
        if (wingCut.x != 0.) {
            vec3 wingP = ${point} / wingCut.y;
            float split = wingP.z * wingCut.x - 1.;
            if (abs(split) < .11) {
                split += .032*sin(wingP.x*34.+wingP.y*9.)
                       + .021*sin(wingP.x*77.-wingP.y*21.)
                       + .014*sin(wingP.x*155.+wingP.y*38.);
                diffuseColor.rgb *= mix(vec3(.12,.082,.058),vec3(1.),smoothstep(.002,.032,abs(split)));
            }
            if (split ${detached ? '<=' : '>'} 0.) discard;
        }
    `;
}

export function createWingBreak(root, model) {
    const wingCut = {value:new Vector2()};
    const surfaces = [], materials = [];
    let tip, span;
    const pivot = new Vector3(), rotated = new Vector3(), release = new Quaternion();

    // Retain the GLB finishes before the fuselage receives its own damage shader.
    model.traverse(mesh => {
        if (!mesh.isMesh || mesh.isSkinnedMesh || mesh.isInstancedMesh) return;
        surfaces.push({mesh,finish:mesh.material,depth:mesh.customDepthMaterial});
    });

    function clipped(source, frame) {
        const material = source ? source.clone() : new MeshDepthMaterial({depthPacking:RGBADepthPacking});
        materials.push(material);
        material.customProgramCacheKey = () => (source?.customProgramCacheKey() || 'depth')+'/wingtip';
        material.onBeforeCompile = (shader, renderer) => {
            source?.onBeforeCompile(shader,renderer);
            Object.assign(shader.uniforms,{wingCut,wingFrame:{value:frame}});
            shader.vertexShader = `uniform mat4 wingFrame;
                varying vec3 wingPoint;
            ` + shader.vertexShader.replace('#include <project_vertex>', `
                wingPoint = (wingFrame * vec4(transformed,1.)).xyz;
                #include <project_vertex>
            `);
            shader.fragmentShader = `uniform vec2 wingCut;
                varying vec3 wingPoint;
            ` + shader.fragmentShader.replace('#include <clipping_planes_fragment>',
                clipWing('wingPoint',true)+'\n#include <clipping_planes_fragment>');
        };
        return material;
    }

    function build() {
        model.updateWorldMatrix(true,true);
        const inverse = new Matrix4().copy(root.matrixWorld).invert();
        span = 0;
        for (const surface of surfaces) {
            const {mesh} = surface;
            const frame = surface.frame = new Matrix4().multiplyMatrices(inverse,mesh.matrixWorld);
            const geometry = mesh.geometry;
            const bounds = geometry.boundingBox?.clone() ?? new Box3().setFromBufferAttribute(geometry.attributes.position);
            bounds.applyMatrix4(frame);
            surface.reach = Math.max(-bounds.min.z,bounds.max.z);
            span = Math.max(span,surface.reach);
        }
        tip = new Group();
        tip.name = 'Detached wingtip';
        // Reuse the original vertex/index buffers. Only batches reaching either tip need a second draw.
        for (const {mesh,finish,depth,reach,frame} of surfaces) {
            if (reach < span*.65) continue;
            const material = Array.isArray(finish) ? finish.map(m=>clipped(m,frame)) : clipped(finish,frame);
            const piece = new Mesh(mesh.geometry,material);
            piece.matrixAutoUpdate = false;
            piece.matrix.copy(frame);
            piece.castShadow = mesh.castShadow;
            piece.receiveShadow = mesh.receiveShadow;
            if (piece.castShadow) piece.customDepthMaterial = clipped(depth,frame);
            tip.add(piece);
        }
        root.add(tip);
    }

    return {
        clip:clipWing('hullPoint',false), uniforms:{wingCut},
        update(side, age, initialQuaternion) {
            if (!side || age<0) {
                wingCut.value.set(0,0);
                if (tip) tip.visible = false;
                return;
            }
            if (!tip) build();
            tip.visible = true;
            wingCut.value.set(side,.70*span);
            // Rotate around the outboard panel's center, then let it peel off and tumble aft.
            pivot.set(0,0,side*span*.85);
            tip.rotation.set(-side*age*5.7,side*age*1.3,age*2.8,'YXZ');
            tip.position.copy(pivot).sub(rotated.copy(pivot).applyQuaternion(tip.quaternion));
            tip.position.x -= span*age*(.36+.92*age);
            tip.position.y += span*age*(.34-1.16*age);
            tip.position.z += side*span*age*(1.18-.18*age);
            if (initialQuaternion) {
                // The loose wing retains its release attitude as the fuselage rolls into the sea.
                release.copy(root.quaternion).invert().multiply(initialQuaternion);
                tip.position.applyQuaternion(release);
                tip.quaternion.premultiply(release);
            }
        },
        dispose() {
            wingCut.value.set(0,0);
            tip?.removeFromParent();
            for (const material of materials) material.dispose();
        },
    };
}
