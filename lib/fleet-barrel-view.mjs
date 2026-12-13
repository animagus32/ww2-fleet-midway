import {Float32BufferAttribute, Matrix3, Matrix4, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {SHIP_GUNS, socketRig} from './fleet-mounts.mjs';
import {SWIVELS} from './fleet-swivels.mjs';
import {BARREL_CONTACT, barrelTravel} from './fleet-gun-cues.mjs';

const geometryCache = new WeakMap();
const lift = {turret:.17, casemate:.05, sponson:.32};

export function barrelMounts(model) {
    return (SHIP_GUNS[model] ?? []).map((mount,index) => {
        const rigIndex = socketRig(model,mount,mount.tips[0][1]);
        const rig = SWIVELS[model]?.[rigIndex];
        const tips = mount.tips.map(([x,port,y])=>new Vector3(x,y,-port));
        const length = rig ? Math.hypot(tips[0].x-rig.x,tips[0].z+rig.port) : 2.55;
        const direction = rig ? new Vector3(Math.cos(rig.rest),
            model==='haruna' && rig.name==='turret' ? .053 : lift[rig.name],-Math.sin(rig.rest)).normalize() :
            new Vector3(2.16,.32,0).normalize();
        const size = rig ? Math.max(.7,Math.min(4.8,length*.32)) : 1.28;
        const barrels = tips.map(tip => ({
            tip,
            width:Math.min(.15*size,...tips.filter(neighbor=>neighbor!==tip).map(neighbor=>.43*neighbor.distanceTo(tip))),
        }));
        return {index:index+1,rigIndex,direction,length,barrels};
    });
}

export function barrelGeometry(mesh, frame, model, mounts) {
    const source = mesh.geometry;
    let cached = geometryCache.get(source);
    if (!cached) geometryCache.set(source,cached = new Map());
    const key = model+':'+frame.elements.join(',');
    if (cached.has(key)) return cached.get(key);

    const labels = source.attributes._swivel, positions = source.attributes.position;
    const offsets = new Float32Array(positions.count*4);
    const native = new Matrix3().setFromMatrix4(new Matrix4().copy(frame).invert());
    const prepared = mounts.map(mount => ({
        ...mount,delta:mount.direction.clone().applyMatrix3(native).multiplyScalar(barrelTravel(mount.length)),
        start:BARREL_CONTACT[0]*mount.length,end:BARREL_CONTACT[1]*mount.length,
    }));
    const byRig = new Map(prepared.map(mount=>[mount.rigIndex+1,[mount]]));
    const point = new Vector3(), fromTip = new Vector3();
    let found = false;
    for (let i=0; i<positions.count; i++) {
        const candidates = labels ? byRig.get(labels.getX(i)) : prepared;
        if (!candidates) continue;
        point.fromBufferAttribute(positions,i).applyMatrix4(frame);
        for (const mount of candidates) {
            let weight = 0;
            const {start,end} = mount;
            for (const {tip,width} of mount.barrels) {
                fromTip.subVectors(point,tip);
                const back = -fromTip.dot(mount.direction);
                if (back < -width || back >= end || fromTip.lengthSq()-back**2 >= width**2) continue;
                const u = Math.max(0,(back-start)/(end-start));
                weight = Math.max(weight,1-u*u*(3-2*u));
            }
            if (!weight) continue;
            offsets.set([mount.delta.x*weight,mount.delta.y*weight,mount.delta.z*weight,mount.index],i*4);
            found = true;
            break;
        }
    }
    const geometry = found ? source.clone() : null;
    geometry?.setAttribute('_barrelRecoil',new Float32BufferAttribute(offsets,4));
    cached.set(key,geometry);
    return geometry;
}
