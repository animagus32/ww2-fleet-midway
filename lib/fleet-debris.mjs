import {
    BufferGeometry, Color, CylinderGeometry, Float32BufferAttribute, InstancedMesh,
    MeshBasicMaterial, MeshStandardMaterial, Object3D, Quaternion, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {waterHeightAt} from './fleet-bow-spray.mjs';

export const DEBRIS_LIFETIME = 1.35;
const MAX_IMPACTS = 32, PLATES = 8, SPARKS = 13;

// A bent, torn plate. The rim catches light as it tumbles past the camera.
function tornPlate() {
    const outline = [[-.53,-.24,.14],[.14,-.52,0],[.49,-.17,.19],[.20,.03,.04],[.39,.41,.12],[-.37,.34,0]];
    const back = outline.map(([x,y,z])=>[x,y,z-.13]);
    const vertices = [], colors = [];
    function face(a,b,c,color) {
        vertices.push(...a,...b,...c);
        const rgb = new Color(color).toArray();
        colors.push(...rgb,...rgb,...rgb);
    }
    for (let i=0; i<outline.length; i++) {
        const j = (i+1)%outline.length;
        face([0,0,0],outline[i],outline[j],0x515758);
        face([0,0,-.13],back[j],back[i],0x312d2b);
        face(outline[i],back[i],back[j],0xa7a29a);
        face(outline[i],back[j],outline[j],0xa7a29a);
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position',new Float32BufferAttribute(vertices,3));
    geometry.setAttribute('color',new Float32BufferAttribute(colors,3));
    geometry.computeVertexNormals();
    return geometry;
}

export function createDebrisPainter(scene) {
    function batch(name, geometry, material, count) {
        const mesh = new InstancedMesh(geometry,material,MAX_IMPACTS*count);
        mesh.name = name;
        mesh.frustumCulled = mesh.visible = false;
        scene.add(mesh);
        return mesh;
    }
    const plates = batch('Hull fragments',tornPlate(),
        new MeshStandardMaterial({vertexColors:true,metalness:.38,roughness:.61}),PLATES);
    const sparks = batch('Impact sparks',new CylinderGeometry(.48,.035,1,5),
        new MeshBasicMaterial({transparent:true,depthWrite:false,toneMapped:false}),SPARKS);
    const up = new Vector3(0,1,0), frame = new Quaternion(), velocity = new Vector3();
    const piece = new Object3D(), tint = new Color(), gold = new Color(0xffe09b);
    let seed;
    const random = () => ((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);

    return function paint(impacts, time) {
        plates.count = sparks.count = 0;
        let visible = 0;
        for (const impact of impacts) {
            const age = time-impact.time;
            if (age < 0 || age >= DEBRIS_LIFETIME) continue;
            if (visible++ >= MAX_IMPACTS) break;
            const {point,normal,radius,id=0} = impact;
            frame.setFromUnitVectors(up,normal);
            const scale = Math.sqrt(radius);
            // Restart each piece's sequence so skipping expired pieces never changes a replay.
            for (let i=0; i<PLATES+SPARKS; i++) {
                seed = Math.imul(id,2654435761)+i*1223;
                const hot = i>=PLATES;
                const life = hot ? .23+.22*random() : DEBRIS_LIFETIME*(.6+.4*random());
                if (age >= life) continue;
                const angle = i*2.4+random()*1.5+id;
                const spread = (hot ? 6 : 2)+random()*4;
                velocity.set(spread*Math.cos(angle),3+random()*4,spread*Math.sin(angle)).applyQuaternion(frame);
                velocity.y += 2+random()*2;
                velocity.multiplyScalar(scale);
                piece.position.copy(point).addScaledVector(velocity,age);
                if (impact.velocity) piece.position.addScaledVector(impact.velocity,.42*(1-Math.exp(-2.2*age)));
                piece.position.y -= 9*age*age;
                const {x,y,z} = piece.position;
                if (y <= waterHeightAt(x,z,time)) continue;
                const remaining = 1-age/life;
                if (hot) {
                    velocity.y -= 18*age;
                    piece.quaternion.setFromUnitVectors(up,velocity.normalize());
                    const width = (.055+.062*random())*scale*Math.sqrt(remaining);
                    piece.scale.set(width,(.32+.55*random())*scale*remaining,width);
                    sparks.setColorAt(sparks.count,tint.setHex(0xff651d).lerp(gold,remaining**2));
                } else {
                    const size = (.16+.31*random())*scale*Math.min(1,remaining*4);
                    piece.scale.set(size,size*(.26+.62*random()),size*(.47+.63*random()));
                    piece.rotation.set(angle+age*(6+random()*14),age*(random()*28-14),i+age*9);
                }
                piece.updateMatrix();
                const mesh = hot ? sparks : plates;
                mesh.setMatrixAt(mesh.count++,piece.matrix);
            }
        }
        for (const mesh of [plates,sparks]) {
            mesh.visible = mesh.count>0;
            if (mesh.visible) mesh.instanceMatrix.needsUpdate = true;
        }
        if (sparks.visible) sparks.instanceColor.needsUpdate = true;
    };
}
