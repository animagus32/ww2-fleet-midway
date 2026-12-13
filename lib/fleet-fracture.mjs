import {
    BufferGeometry, Color, DoubleSide, Float32BufferAttribute, Matrix3, Matrix4, Mesh,
    MeshDepthMaterial, MeshStandardMaterial, Raycaster, RGBADepthPacking, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {MAX_HULL_CUTS} from './fleet-damage.mjs';

// Convert a surface hit back to the moving model's own coordinates. GLB
// meshes can have nonuniform transforms, so normals use the normal matrix.
export function projectScar(root,surfaces,origin,direction,range) {
    root.localToWorld(origin);
    direction.transformDirection(root.matrixWorld);
    const hit = new Raycaster(origin,direction,0,range).intersectObjects(surfaces,false)[0];
    if (!hit?.face) return null;
    const normal = hit.face.normal.clone().applyNormalMatrix(new Matrix3().getNormalMatrix(hit.object.matrixWorld));
    if (normal.dot(direction)>0) normal.negate();
    return {point:root.worldToLocal(hit.point),normal:normal.transformDirection(root.matrixWorld.clone().invert())};
}

// Keep the original skin as the opaque floor. The folded rim cannot cover a
// noisy cutout at every grazing angle, especially across curved hull panels.
const scorchFragment = scale => `
    float nearestCut = 9.;
    for (int i=0; i<hullCutCount; ++i) {
        vec3 delta = (hullPoint - hullCuts[i].xyz) * hullCuts[i].w;
        float stretch = dot(delta, hullAxes[i]);
        nearestCut = min(nearestCut, dot(delta,delta)-stretch*stretch);
    }
    if (nearestCut < 5.) {
        vec3 p = hullPoint * ${scale}.;
        float grain = dot(sin(p.xyz + 1.8*sin(p.zxy*.63)), vec3(.18,.22,.17));
        float edge = nearestCut + grain + .10*sin(dot(p,vec3(2.3,-1.7,1.4)));
        float scorch = 1. - smoothstep(.95,4.8,edge + grain*1.8);
        outgoingLight = mix(outgoingLight, outgoingLight*vec3(.092,.059,.044),scorch);
        vec3 charred = vec3(.007,.005,.004)*(1.+.64*grain);
        outgoingLight = mix(charred,outgoingLight,smoothstep(.62,.98,edge));
    }
`;

export function bindHullCuts(root, model, wing = null) {
    const scorch = scorchFragment(wing ? 55 : 13);
    const cuts = new Float32Array(MAX_HULL_CUTS*4);
    const axes = new Float32Array(MAX_HULL_CUTS*3), axis = new Vector3();
    const hullCutCount = {value:0}, hullInverse = {value:new Matrix4()};
    const materials = new Map(), originals = [];
    const depth = wing && new MeshDepthMaterial({depthPacking:RGBADepthPacking});
    function coat(source) {
        if (materials.has(source)) return materials.get(source);
        const material = source.clone();
        material.customProgramCacheKey = () => source.customProgramCacheKey()+(wing ? '/air-cuts' : '/hull-cuts');
        material.onBeforeCompile = (shader, renderer) => {
            source.onBeforeCompile(shader,renderer);
            Object.assign(shader.uniforms,{hullInverse,hullCutCount,hullCuts:{value:cuts},hullAxes:{value:axes}},wing?.uniforms);
            shader.vertexShader = `uniform mat4 hullInverse;
                varying vec3 hullPoint;
            ` + shader.vertexShader.replace('#include <project_vertex>', `
                #include <project_vertex>
                vec4 localPoint = vec4(transformed,1.);
                #ifdef USE_INSTANCING
                    localPoint = instanceMatrix * localPoint;
                #endif
                hullPoint = (hullInverse * (modelMatrix * localPoint)).xyz;
            `);
            shader.fragmentShader = `uniform int hullCutCount;
                ${wing ? 'uniform vec2 wingCut;' : ''}
                uniform vec4 hullCuts[${MAX_HULL_CUTS}];
                uniform vec3 hullAxes[${MAX_HULL_CUTS}];
                varying vec3 hullPoint;
            ` + shader.fragmentShader.replace('#include <clipping_planes_fragment>',(wing?.clip || '')+'\n#include <clipping_planes_fragment>')
                .replace('#include <opaque_fragment>',scorch+'\n#include <opaque_fragment>');
        };
        materials.set(source,material);
        return material;
    }
    // The GLB materials are shared by other ships and by the exhibit.
    function bind(group) {
        group.traverse(mesh => {
            if (!mesh.isMesh || mesh.isSkinnedMesh || mesh.name.endsWith(' | wind')) return;
            if ([].concat(mesh.material).some(m => (!wing && m.transparent) || m.isShaderMaterial)) return;
            originals.push([mesh,mesh.material,mesh.customDepthMaterial]);
            mesh.material = Array.isArray(mesh.material) ? mesh.material.map(coat) : coat(mesh.material);
            // Only a separated wing changes the silhouette in the shadow pass.
            if (wing && mesh.castShadow) mesh.customDepthMaterial = coat(mesh.customDepthMaterial ?? depth);
        });
    }
    bind(model);
    function updateFrame() {
        root.updateWorldMatrix(true,false);
        hullInverse.value.copy(root.matrixWorld).invert();
    }
    return {
        bind,
        reset() {
            hullCutCount.value = 0;
            if (wing) updateFrame();
        },
        add({position,scale,quaternion}) {
            if (!wing && !hullCutCount.value) updateFrame();
            const i = hullCutCount.value++;
            position.toArray(cuts,4*i);
            cuts[4*i+3] = 1/scale.z;
            // Subtract the extra squared distance along the long axis of the torn opening.
            axis.set(Math.sqrt(1-(scale.z/scale.x)**2),0,0).applyQuaternion(quaternion).toArray(axes,3*i);
        },
        dispose() {
            for (const [mesh,material,shadow] of originals) {
                mesh.material = material;
                mesh.customDepthMaterial = shadow;
            }
            for (const material of materials.values()) material.dispose();
            depth?.dispose();
        },
    };
}

// Raise the torn folds above the intact skin, with both edges buried in it.
// Local +Z faces out.
export function createBreach(index) {
    const vertices = [], colors = [], ring = [];
    let seed = 517+index*193;
    const random = () => ((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    function face(a,b,c,tint) {
        vertices.push(...a,...b,...c);
        const rgb = new Color(tint).toArray();
        colors.push(...rgb,...rgb,...rgb);
    }
    const n = 19;
    for (let i=0; i<n; i++) {
        const angle = (i+.38*random())*2*Math.PI/n;
        const point = (r,z) => [r*Math.cos(angle),r*Math.sin(angle),z];
        const bend = random()**3;
        ring.push({
            deep:point(.43+.21*random(),-.06+.08*random()),
            inner:point(.58+.32*random(),.035+.045*random()),
            torn:point(.55+.42*random()+.22*bend,.06+.43*bend),
            edge:point(1.12+.18*random(),-.08),
        });
    }
    for (let i=0; i<n; i++) {
        const a = ring[i], b = ring[(i+1)%n];
        face([0,0,-.12],a.deep,b.deep,0x120f0d);
        face(a.deep,a.inner,b.inner,0x211c19);
        face(a.deep,b.inner,b.deep,0x171614);
        face(a.inner,a.torn,b.torn,0x423933);
        face(a.inner,b.torn,b.inner,0x272320);
        face(a.torn,a.edge,b.edge,random()<.6 ? 0x303235 : 0x5b5c59);
        face(a.torn,b.edge,b.torn,random()<.7 ? 0x494a46 : 0xa39a88);
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position',new Float32BufferAttribute(vertices,3));
    geometry.setAttribute('color',new Float32BufferAttribute(colors,3));
    geometry.computeVertexNormals();
    const mesh = new Mesh(geometry,new MeshStandardMaterial({
        vertexColors:true,side:DoubleSide,roughness:.84,metalness:.28,emissive:0xff600e,
    }));
    mesh.material.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>',`
            #include <emissivemap_fragment>
            totalEmissiveRadiance *= .016+smoothstep(.025,.18,vColor.g);
        `);
    };
    mesh.userData.stretch = 1.22+.57*random();
    mesh.userData.tilt = .8*random()-.4;
    mesh.name = 'Torn hull plating';
    mesh.receiveShadow = mesh.castShadow = true;
    return mesh;
}
