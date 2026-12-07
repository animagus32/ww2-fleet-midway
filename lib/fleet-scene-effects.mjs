import {
    AdditiveBlending, CanvasTexture, Mesh, MeshBasicMaterial, MeshStandardMaterial,
    PlaneGeometry, SphereGeometry, Sprite, SpriteMaterial, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {exchangeFrame} from './fleet-effects.mjs';
import {SHIP_SINK_TIME} from './fleet-damage.mjs';
import {waterHeightAt} from './fleet-bow-spray.mjs';
import {WORLD_SCALE} from './fleet-motion.mjs';
import {GUN_SMOKE_END, GUN_SMOKE_PUFFS, gunSmokeTexture, muzzlePuff} from './fleet-gun-cues.mjs';

function softTexture(cloud) {
    const canvas = document.createElement('canvas'); canvas.width = canvas.height = 64;
    const ctx = canvas.getContext('2d');
    function spot(x, y, radius, alpha) {
        const falloff = ctx.createRadialGradient(x, y, 0, x, y, radius);
        falloff.addColorStop(0, 'rgba(255,255,255,'+alpha+')');
        falloff.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = falloff; ctx.fillRect(0, 0, 64, 64);
    }
    if (cloud) {
        spot(31, 32, 24, .8);
        for (let i=0; i<8; i++) {
            const a = i*2.4;
            spot(32+Math.cos(a)*12, 32+Math.sin(a)*11, 12 + (i%3)*2, .62);
        }
    } else {
        spot(32, 32, 31, .67); spot(32, 32, 12, 1); spot(32, 32, 6, 1);
    }
    return new CanvasTexture(canvas);
}

let sootTexture;
const scarPlane = new PlaneGeometry(1,1);
const planeNormal = new Vector3(0,0,1);

export function createHullScars(root, model) {
    const scars = [];
    function placeScar(scar, mark, length) {
        const side = Math.sign(mark.across) || 1;
        model.updateWorldMatrix(true,true);
        function project(height, across, direction) {
            const origin = root.localToWorld(new Vector3(mark.along,height,across));
            direction.transformDirection(root.matrixWorld);
            const raycaster = {ray:{origin,direction}, near:0, far:2*length};
            const contacts = [];
            model.traverseVisible(mesh => {
                // The hull uses static mesh geometry. Skip instanced deck fittings and rigging.
                if (mesh.raycast === Mesh.prototype.raycast) mesh.raycast(raycaster,contacts);
            });
            return contacts.reduce((closest, next) => !closest || next.distance < closest.distance ? next : closest,null);
        }
        const hullSide = mark.waterline && project(.12,side*length,new Vector3(0,0,-side));
        const aboveDeck = length*.12;
        const hit = hullSide || project(aboveDeck,mark.across,new Vector3(0,-1,0)) ||
            project(aboveDeck,mark.across*.55,new Vector3(0,-1,0));
        if (!hit?.face) return false;
        const tip = hit.face.normal.clone().transformDirection(hit.object.matrixWorld).add(hit.point);
        scar.position.copy(root.worldToLocal(hit.point));
        const normal = root.worldToLocal(tip).sub(scar.position).normalize();
        scar.quaternion.setFromUnitVectors(planeNormal,normal);
        scar.position.addScaledVector(normal,.035);
        return true;
    }
    return {
        update(marks, time, length) {
            for (const scar of scars) if (scar) scar.visible = false;
            let smokeSource = null, firstHit = Infinity;
            marks?.forEach((mark, index) => {
                const count = mark.times.filter(at => time >= at).length;
                if (!count) return;
                let scar = scars[index];
                if (!scar) {
                    sootTexture ??= softTexture(true);
                    const material = new MeshBasicMaterial({map:sootTexture, color:0x211b16, transparent:true,
                        depthWrite:false, polygonOffset:true, polygonOffsetFactor:-2, polygonOffsetUnits:-2});
                    scar = scars[index] = new Mesh(scarPlane,material);
                    root.add(scar);
                }
                const key = [mark.along,mark.across,mark.waterline].join('/');
                if (scar.userData.mark !== key) {
                    scar.userData.attached = placeScar(scar,mark,length);
                    scar.userData.mark = key;
                }
                if (!scar.userData.attached) return;
                scar.visible = true;
                scar.scale.set(length*(.047+count*.009),length*(.029+count*.006),1);
                scar.material.opacity = .48+count*.105;
                if (mark.times[0] < firstHit) {
                    firstHit = mark.times[0];
                    smokeSource = scar;
                }
            });
            return smokeSource;
        },
        dispose() {
            for (const scar of scars) scar?.material.dispose();
        },
    };
}

export function createExchangePainter(scene) {
    const glow = softTexture(false), smoke = softTexture(true);
    const world = (v, p) => v.set(p.x*WORLD_SCALE, p.z*WORLD_SCALE, p.y*WORLD_SCALE);
    const start = new Vector3(), end = new Vector3(), direction = new Vector3(), up = new Vector3(0,1,0);
    const round = new SphereGeometry(1, 8, 6);
    const light = new MeshBasicMaterial({color:0xffdd94});
    const darkMetal = new MeshStandardMaterial({color:0x515750, metalness:.22, roughness:.72});
    const buckets = new Map();
    function pooled(key, build) {
        if (!buckets.has(key)) buckets.set(key,{count:0, items:[]});
        const bucket = buckets.get(key);
        let obj = bucket.items[bucket.count++];
        if (!obj) { obj = build(); bucket.items.push(obj); scene.add(obj); }
        obj.visible = true;
        return obj;
    }
    function billboard(kind, p, size, color, opacity, stretch=1, rotation=0) {
        if (opacity <= .01) return;
        const sprite = pooled(kind, () => {
            const map = kind === 'muzzle' ? gunSmokeTexture() : kind === 'cloud' ? smoke : glow;
            const mat = new SpriteMaterial({map, transparent:true, depthWrite:false});
            if (kind === 'glow') mat.blending = AdditiveBlending;
            const puff = new Sprite(mat);
            if (kind === 'muzzle') puff.name = 'Gun muzzle smoke';
            return puff;
        });
        world(sprite.position, p);
        sprite.scale.set(size, size*stretch, 1);
        sprite.material.color.setHex(color); sprite.material.opacity = opacity; sprite.material.rotation = rotation;
    }
    function paintMuzzleSmoke(hit, time) {
        const age = time-hit.time;
        if (!hit.muzzles || age <= 0 || age >= GUN_SMOKE_END) return;
        for (const [barrel,muzzle] of hit.muzzles.entries()) {
            const dx = hit.toPoint.x-muzzle.x, dy = hit.toPoint.y-muzzle.y;
            const length = Math.hypot(dx,dy) || 1;
            const twist = hit.id*2.40+barrel*1.61;
            // The puffs keep their launch position while the ship carries on.
            for (let i=0; i<GUN_SMOKE_PUFFS; i+=2) {
                const puff = muzzlePuff(age,i,hit.muzzleSize,twist);
                if (!puff) continue;
                const point = {x:muzzle.x+(dx/length*puff.reach+puff.x)/WORLD_SCALE,
                    y:muzzle.y+(dy/length*puff.reach+puff.z)/WORLD_SCALE,
                    z:muzzle.z+(puff.y+puff.reach*.14)/WORLD_SCALE};
                billboard('muzzle',point,puff.diameter*1.25,i%3 ? 0x827970 : 0x5b5754,
                    puff.opacity,.8,puff.rotation);
            }
        }
    }
    function paintFire({point, ship, pose, damage, water, exposure}, time) {
        const {smokeAt, listAt, sinkAt} = ship.damage;
        const heavy = damage.level === 3;
        if (heavy && exposure > 0) {
            const pulse = .84+.11*Math.sin(time*19+ship.slot)+.05*Math.cos(time*31);
            const flame = {...point,z:point.z+.055*pulse};
            billboard('cloud',flame,1.2*pulse,0xec621b,.74*exposure,1.8,.12);
            billboard('glow',flame,.66*pulse,0xffad44,.83*exposure,1.6,-.14);
            billboard('glow',point,.41*pulse,0xffdf9e,.88*exposure);
        }
        const period = .36, last = Math.floor((time+1e-8)/period);
        for (let index = last-9; index <= last; index++) {
            const born = index*period, age = Math.max(0,time-born);
            if (born < smokeAt || age >= 3.5) continue;
            const dark = born >= listAt, phase = age/3.5;
            const local = index*2.4+ship.slot;
            const travel = (ship.sailSpeed || 0)*age;
            const pointInAir = {x:point.x+(age*.065-Math.cos(pose.heading)*travel)+Math.sin(local)*phase*.14,
                y:point.y+(age*.085-Math.sin(pose.heading)*travel)+Math.cos(local)*phase*.18,
                z:Math.max(water,point.z)+age*(dark ? .31 : .23)};
            const opacity = Math.min(1,age*6)*(1-phase)**1.1*(dark ? .79 : .51);
            const fade = sinkAt === undefined ? 1 : Math.max(0,1-(time-sinkAt)/SHIP_SINK_TIME);
            billboard('cloud',pointInAir,(dark ? 1.45 : 1.1)+phase*3.6,dark ? 0x312c29 : 0x6b6965,
                opacity*fade*Math.max(exposure,phase),1.15,local);
        }
    }
    return function paint(hits, time, waterTracks, damagedHulls) {
        for (const bucket of buckets.values()) bucket.count = 0;
        let tracks = 0;
        const atSea = point => ({...point, z:point.z+waterHeightAt(point.x*WORLD_SCALE,point.y*WORLD_SCALE,time)/WORLD_SCALE});
        for (const hit of hits) {
            const frame = exchangeFrame(hit, time);
            if (frame.wake && tracks < waterTracks.length/4) {
                const {head,tail} = frame.wake, offset = tracks++ * 4;
                waterTracks[offset] = head.x*WORLD_SCALE; waterTracks[offset+1] = head.y*WORLD_SCALE;
                waterTracks[offset+2] = tail.x*WORLD_SCALE; waterTracks[offset+3] = tail.y*WORLD_SCALE;
            }
            const shell = hit.kind === 'shell';
            for (const {head,tail} of frame.streaks) {
                world(start,tail); world(end,head); direction.subVectors(end,start);
                const length = direction.length();
                if (length < .001) continue;
                const tracer = pooled('tracer', () => new Mesh(round,light));
                tracer.position.lerpVectors(start,end,.5);
                tracer.quaternion.setFromUnitVectors(up,direction.normalize());
                tracer.scale.set(shell ? .12 : .055, length/2, shell ? .12 : .055);
            }
            if (frame.drop) {
                const body = pooled('drop', () => new Mesh(round,darkMetal));
                world(start,frame.drop.tail); world(body.position,frame.drop.head);
                direction.subVectors(body.position,start);
                if (direction.lengthSq() < .00001) direction.set(0,-1,0);
                body.quaternion.setFromUnitVectors(up,direction.normalize());
                body.scale.set(.21,hit.kind === 'torpedo' ? .82 : .55,.21);
            }
            if (frame.entrySplash > 0) billboard('cloud',atSea(hit.entryPoint),1.6,0xe0ece5,frame.entrySplash,1.5);
            for (const muzzle of hit.muzzles ?? [hit.fromPoint]) {
                billboard('glow',muzzle,hit.muzzles ? 1.65 : shell ? 2.6 : 1.3,0xffca86,frame.flash);
            }
            paintMuzzleSmoke(hit,time);
            if (frame.missSplash) {
                const t = frame.impactAge, p = atSea(frame.missSplash);
                const crest = {...p,z:p.z+.11*Math.sin(Math.PI*t)};
                billboard('cloud',crest,1.3+t,0xb8dbdc,.8*(1-t),1.7-.8*t);
            }
            if (frame.impact <= 0) continue;
            const t = frame.impactAge, water = hit.kind === 'torpedo';
            const p = water ? atSea(hit.toPoint) : hit.toPoint;
            if (!water) billboard('glow',p,(hit.kind === 'burst' ? .95 : 2.3)*(1+t),0xffc98e,frame.impact);
            if (hit.kind === 'burst') continue;
            for (let i=0; i<4; i++) {
                const angle = hit.id + i*2.4;
                const pos = {x:p.x+Math.cos(angle)*t*.15, y:p.y+Math.sin(angle)*t*.15,
                    z:p.z+t*(water ? .65 : .27)};
                billboard('cloud',pos,1+2.4*t,water ? 0xe0ebe5 : 0x958d80,
                    .75*frame.impact,water ? 2.1 : 1.15,Math.cos(angle)*.2);
            }
        }
        for (const source of damagedHulls) paintFire(source,time);
        for (const bucket of buckets.values()) {
            for (let i=bucket.count; i<bucket.items.length; i++) bucket.items[i].visible = false;
        }
        return tracks;
    };
}
