import {Mesh, Object3D, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {angleDelta, WORLD_SCALE} from './fleet-motion.mjs';
import {AIR_SPLASH_TIME, clamp} from './fleet-game.mjs';
import {MAX_HULL_CUTS} from './fleet-damage.mjs';
import {bindHullCuts, createBreach, projectScar} from './fleet-fracture.mjs';
import {createWingBreak} from './fleet-wing-break.mjs';
import {DEBRIS_LIFETIME} from './fleet-debris.mjs';
import {waterHeightAt} from './fleet-bow-spray.mjs';

const front = new Vector3(0,0,1);
const sideOf = mark => Math.sign(mark.across) || (mark.id%2 ? 1 : -1);
const boardPoint = p => ({x:p.x/WORLD_SCALE,y:p.z/WORLD_SCALE,z:p.y/WORLD_SCALE});

function poseAt(frame,pose) {
    frame.position.set(pose.x,pose.altitude,pose.y).multiplyScalar(WORLD_SCALE);
    frame.rotation.set(pose.bank,-pose.heading,pose.pitch,'YZX');
}

// A visual continuation only. The simulation has already retired the aircraft.
function fall(frame,plane,time) {
    const mark = plane.airDamage.marks.at(-1);
    const duration = plane.submergedAt-mark.at;
    const age = clamp(time-mark.at,0,duration), f = age/duration;
    const coast = age*(1-.36*f);
    const altitude = mark.altitude*(1-f*f)+mark.vz*age*(1-f);
    frame.position.set(mark.x+mark.vx*coast,altitude,mark.y+mark.vy*coast).multiplyScalar(WORLD_SCALE);
    frame.rotation.set(mark.bank+sideOf(mark)*3.2*f**1.5,-mark.heading,
        mark.pitch+(-1.12-mark.pitch)*f**1.4,'YZX');
}

function smokeFrame(frame,plane,mark,at) {
    const {fallAt,trail} = plane.airDamage;
    if (at >= fallAt) return fall(frame,plane,at);
    let a = mark, b;
    for (const pose of trail) {
        if (pose.at < mark.at) continue;
        if (pose.at > at) { b = pose; break; }
        a = pose;
    }
    if (!b && fallAt !== undefined) b = plane.airDamage.marks.at(-1);
    if (!b || b.at <= a.at) return poseAt(frame,a);
    const t = (at-a.at)/(b.at-a.at);
    frame.position.set(a.x+(b.x-a.x)*t,a.altitude+(b.altitude-a.altitude)*t,a.y+(b.y-a.y)*t).multiplyScalar(WORLD_SCALE);
    frame.rotation.set(a.bank+(b.bank-a.bank)*t,-a.heading-angleDelta(b.heading-a.heading)*t,
        a.pitch+(b.pitch-a.pitch)*t,'YZX');
}

// Send the expanding surface ring and ballistic droplets to the existing
// sinking particle buffer. All aircraft share a single draw with the ships.
export const SPLASH_PARTICLES = 384;
export function visitAirSplash(plane,time,emit) {
    const age = time-plane.submergedAt;
    if (!(age>=0 && age<AIR_SPLASH_TIME)) return;
    const {splash,marks} = plane.airDamage, mark = marks.at(-1);
    const t = age/AIR_SPLASH_TIME;
    let seed = mark.id;
    const random = () => ((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    for (let i=0;i<SPLASH_PARTICLES;i++) {
        const ring = i<112;
        const a = i*2.4+random()*.16, speed = random();
        const r = ring ? (.4+3.1*Math.sqrt(t))*(.85+.26*speed) : (.2+age*(1.7+4*speed));
        const drift = ring ? .06 : .62;
        const x = splash.x*WORLD_SCALE+Math.cos(a)*r+mark.vx*age*drift;
        const z = splash.y*WORLD_SCALE+Math.sin(a)*r+mark.vy*age*drift;
        const lift = ring ? .065 : age*(6+random()*11-speed*3-19*age);
        const size = ring ? .17+.23*random() : .021+.093*random()**3;
        if (lift<0) continue;
        emit(x,waterHeightAt(x,z,time)+lift,z,size,(ring ? .45 : .85)*(1-t*t),ring ? 3 : 0);
    }
}

export function createAirframeDamage(root,model) {
    const wing = createWingBreak(root,model);
    const cuts = bindHullCuts(root,model,wing);
    const surfaces = [], scars = [], frame = new Object3D(), point = new Vector3();
    model.traverse(mesh => {
        if (mesh.raycast !== Mesh.prototype.raycast) return;
        for (let node=mesh;node && node!==model;node=node.parent) {
            if (/^(Propeller|DeckGear|ExternalStore|ExternalTorpedo)$/.test(node.name)) return;
        }
        surfaces.push(mesh);
    });

    function project(mark,index) {
        const scar = scars[index] ??= createBreach(index);
        const data = scar.userData;
        if (data.along === mark.along && data.across === mark.across) return scar;
        if (!scar.parent) {
            scar.name = 'Torn aircraft skin';
            scar.geometry.scale(1,1,.55);
            root.add(scar);
        }
        data.along = mark.along; data.across = mark.across;
        model.updateWorldMatrix(true,true);
        const side = sideOf(mark);
        // A burst can span the silhouette. Find real skin on the same side,
        // separating successive hits that otherwise share one board contact.
        const x = clamp(mark.along,-1.26,1.18)+.14*Math.sin(index*2.4);
        const z = side*clamp(Math.abs(mark.across)+.29*Math.sin(index*1.8),.04,1.36);
        const cast = (x,z) => projectScar(root,surfaces,new Vector3(x,2,z),new Vector3(0,-1,0),5);
        const hit = cast(x,z) || cast(.25+.12*Math.cos(index*2),z) || cast(0,side*.64) || cast(0,0);
        data.projected = !!hit;
        if (hit) {
            scar.position.copy(hit.point);
            scar.quaternion.setFromUnitVectors(front,hit.normal);
            scar.rotateZ(data.tilt);
        } else scar.position.set(x,0,z);
        return scar;
    }

    function paintTrail(plane,time,billboard) {
        const {marks} = plane.airDamage;
        const end = Math.min(time,plane.submergedAt ?? Infinity);
        // Fixed emission times give the same smoke on a seek as during play.
        // Flame needs denser samples than smoke on a fast dive.
        for (let i=Math.floor(end*132);i/132>time-.72;i--) {
            const at = i/132, age = time-at;
            if (i%3 && age>=.14) continue;
            const index = marks.findLastIndex(m=>m.at<=at);
            if (index < 0) break;
            const mark = marks[index], hot = mark.level===3;
            if (i%3 && !hot) continue;
            if (mark.level===1 && (at-mark.at>.12 || age>.36)) continue;
            const scar = scars[Math.min(index,MAX_HULL_CUTS-1)];
            smokeFrame(frame,plane,mark,at);
            point.copy(scar.position).multiplyScalar(root.scale.x).applyQuaternion(frame.quaternion).add(frame.position);
            point.y += age*(1.15+.37*Math.sin(i));
            point.z += age*.28*Math.cos(i*2.4);
            const p = boardPoint(point);
            const fade = 1-age/.72, spin = i*2.4;
            if (!(i%3)) billboard('cloud',p,(hot ? 1.02 : .86)+age*2.5,hot ? 0x322d29 : 0x67645f,
                (hot ? .79*clamp((age-.058)*14,0,1) : .59)*fade,1.14,spin);
            if (hot && age < .14) {
                const fire = 1-age/.14, flicker = .87+.15*Math.sin(i*1.31);
                billboard('cloud',p,(.42+.4*fire)*flicker,0xf54809,.84*fire,1.39,spin);
                billboard('glow',p,(.72+.28*fire)*flicker,0xff9822,.68*fire,1.36,spin);
            }
        }
    }

    return {
        update(plane,time) {
            const damage = plane.airDamage;
            const falling = time >= damage?.fallAt;
            if (falling) fall(root,plane,time);
            cuts.reset();
            for (const scar of scars) scar.visible = false;
            if (falling && root.visible) {
                const last = damage.marks.at(-1);
                poseAt(frame,last);
                wing.update(sideOf(last),time-last.at,frame.quaternion);
            } else wing.update(0,-1);
            if (!damage || (falling && time >= plane.submergedAt+AIR_SPLASH_TIME)) return false;
            const {marks} = damage;
            for (let i=0;i<Math.min(marks.length,MAX_HULL_CUTS);i++) {
                const mark = marks[i], age = time-mark.at;
                if (age<0) break;
                const scar = project(mark,i);
                const r = mark.at === damage.fallAt ? .135 : .054+.013*mark.level;
                scar.scale.set(r*scar.userData.stretch,r,r);
                scar.material.emissiveIntensity = .95*Math.max(0,1-age*2)**2;
                scar.visible = root.visible && scar.userData.projected && (!falling ||
                    scar.position.z*wing.uniforms.wingCut.value.x < wing.uniforms.wingCut.value.y-r);
                if (scar.visible) cuts.add(scar);
            }
            return true;
        },
        paint(plane,time,impacts,billboard) {
            const {marks,fallAt} = plane.airDamage;
            const last = marks.findLast(m=>m.at<=time);
            if (!last) return;
            for (let i=marks.length-1;i>=0;i--) {
                const mark = marks[i], age = time-mark.at;
                if (age < 0) continue;
                if (age >= DEBRIS_LIFETIME) break;
                const scar = scars[Math.min(i,MAX_HULL_CUTS-1)];
                poseAt(frame,mark);
                const origin = scar.position.clone().multiplyScalar(root.scale.x).applyQuaternion(frame.quaternion).add(frame.position);
                const normal = front.clone().applyQuaternion(scar.quaternion).applyQuaternion(frame.quaternion);
                const velocity = new Vector3(mark.vx,mark.vz,mark.vy).multiplyScalar(WORLD_SCALE);
                const fatal = mark.at===fallAt;
                impacts.push({id:mark.id,point:origin,normal,velocity,time:mark.at,radius:fatal ? .34 : .15});
                if (age < .19) {
                    const flash = boardPoint(point.copy(origin).addScaledVector(velocity,age));
                    billboard('glow',flash,fatal ? 2.8 : 1.35,0xffc973,(1-age/.19)**2);
                }
            }
            if (last.level>=2 || time-last.at < .5) paintTrail(plane,time,billboard);
            if (time>=plane.submergedAt) {
                const {splash} = plane.airDamage, t = (time-plane.submergedAt)/AIR_SPLASH_TIME;
                for (let i=0;i<10;i++) {
                    const a = 2.4*i, r = (.025+.009*(i%4))*(.3+3*t);
                    const p = {x:splash.x+r*Math.cos(a),y:splash.y+r*Math.sin(a),z:.035+.11*Math.sin(Math.PI*t)};
                    billboard('cloud',p,.87+t*1.5,i%3 ? 0xe0eeef : 0x9bc2d1,.51*(1-t),1.7-t,.4*Math.sin(a));
                }
            }
        },
        dispose() {
            cuts.dispose();
            wing.dispose();
            for (const scar of scars) {
                scar.removeFromParent();
                scar.geometry.dispose();
                scar.material.dispose();
            }
        },
    };
}
