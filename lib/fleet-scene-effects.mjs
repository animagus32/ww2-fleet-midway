import {
    AdditiveBlending, CanvasTexture, Mesh, MeshBasicMaterial, MeshStandardMaterial,
    Object3D, PlaneGeometry, SphereGeometry, Sprite, SpriteMaterial, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {exchangeFrame} from './fleet-effects.mjs';
import {SHIP_SINK_TIME, shipDamageAt} from './fleet-damage.mjs';
import {hullOnSwell, waterHeightAt} from './fleet-bow-spray.mjs';
import {bindHullCuts, createBreach, projectScar} from './fleet-fracture.mjs';
import {createDebrisPainter, DEBRIS_LIFETIME} from './fleet-debris.mjs';
import {subLeak} from './fleet-sub-leaks.mjs';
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
const strikeScale = {bomb:1.38,torpedo:.85,burst:.22};
// Broad GLB surfaces, excluding the much denser cables, seams and deck fittings.
const plating = /\b(?:shell|hull|plating|casing paint|vertical blue|boot|deck|hinoki|linoleum|wood|teak)\b|^Haruna \| steel/i;

function tornSurface(index,mark,sub) {
    const scar = createBreach(index);
    if (mark.dent) {
        // Dents have no shader stain, so the whole shallow bowl sits above the plating.
        scar.geometry.scale(1,1,.22).translate(0,0,.037);
        if (mark.airStrike === 'burst') {
            for (const side of [-1,1]) {
                const nick = scar.clone(false);
                nick.position.set(side*2.65,.35,0);
                nick.scale.setScalar(.76);
                scar.add(nick);
            }
        }
    } else if (sub) scar.geometry.scale(1,1,.62);
    return scar;
}

function sizeScar(scar,mark,length,count,sub) {
    let radius = length*(sub ? .009+.0011*count : .0125+.0025*count);
    let stretch = sub ? 1+(scar.userData.stretch-1)*.66 : scar.userData.stretch;
    if (mark.airStrike) {
        const scale = length*(sub ? .66 : 1);
        if (mark.airStrike === 'burst') {
            radius = scale*(.0027+.0003*count);
            stretch = 1.12;
        } else if (mark.waterline) {
            radius = scale*(.015+.0018*count);
            stretch = 1.85;
        } else {
            radius = scale*(.018+.0025*count);
            stretch = 1.13;
        }
    }
    scar.scale.set(radius*stretch,radius,radius);
    return radius;
}

export function createHullScars(root, model, key) {
    const sub = key === 'sub';
    const scars = [], base = [], frame = new Object3D();
    const cuts = bindHullCuts(root,model);
    // Only the base model determines contact. Detail meshes stream in with camera distance.
    model.traverseVisible(mesh => {
        if (mesh.raycast === Mesh.prototype.raycast && !mesh.name.endsWith(' | wind')) base.push(mesh);
    });
    const panels = base.filter(mesh => [].concat(mesh.material).some(m => plating.test(m.name)));
    const surfaces = panels.length ? panels : base;
    function placeScar(scar, mark, length) {
        const side = Math.sign(mark.across) || 1;
        model.updateWorldMatrix(true,true);
        function project(height, across, direction) {
            return projectScar(root,surfaces,new Vector3(mark.along,height,across),direction,2*length);
        }
        const hullSide = mark.waterline || (mark.shell && Math.abs(mark.across) > length*.043 && mark.height < length*.041);
        const flank = hullSide && project(mark.waterline ? .12 : mark.height,side*length,new Vector3(0,0,-side));
        const onSide = flank && (mark.waterline || flank.point.z*side > length*.025);
        const aboveDeck = length*.12;
        const deck = mark.shell ? side*Math.min(Math.abs(mark.across),length*.037) : mark.across;
        const hit = onSide ? flank : project(aboveDeck,deck,new Vector3(0,-1,0)) ||
            project(aboveDeck,mark.across*.55,new Vector3(0,-1,0)) ||
            project(aboveDeck,0,new Vector3(0,-1,0));
        if (!hit) return false;
        scar.position.copy(hit.point);
        scar.quaternion.setFromUnitVectors(planeNormal,hit.normal);
        if (mark.shell || mark.airStrike) scar.rotateZ(scar.userData.tilt);
        else scar.position.addScaledVector(hit.normal,.035);
        return true;
    }
    function release(scar) {
        scar.removeFromParent();
        scar.material.dispose();
        if (scar.geometry !== scarPlane) scar.geometry.dispose();
    }
    return {
        bindDetail:cuts.bind,
        update(marks, time, length, leaks, submergedAt) {
            cuts.reset();
            for (const scar of scars) if (scar) scar.visible = false;
            let smokeSource = null, firstHit = Infinity;
            marks?.forEach((mark, index) => {
                const count = mark.times.findLastIndex(at => time >= at)+1;
                // The final interpolated flight segment can already use the projected point.
                const kind = mark.shell ? 'shell' : mark.airStrike;
                if (!count && !kind) return;
                let scar = scars[index];
                if (!scar || scar.userData.kind !== kind || scar.userData.dent !== mark.dent) {
                    if (scar) release(scar);
                    if (kind) scar = tornSurface(index,mark,sub);
                    else {
                        sootTexture ??= softTexture(true);
                        const material = new MeshBasicMaterial({map:sootTexture, color:0x211b16, transparent:true,
                            depthWrite:false, polygonOffset:true, polygonOffsetFactor:-2, polygonOffsetUnits:-2});
                        scar = new Mesh(scarPlane,material);
                    }
                    scars[index] = scar;
                    scar.userData.kind = kind;
                    scar.userData.dent = mark.dent;
                    scar.visible = false;
                    root.add(scar);
                }
                const key = [mark.along,mark.across,mark.height,mark.waterline].join('/');
                if (scar.userData.mark !== key) {
                    scar.userData.attached = placeScar(scar,mark,length);
                    scar.userData.mark = key;
                }
                if (!count || !scar.userData.attached) return;
                scar.visible = true;
                if (kind) {
                    const radius = sizeScar(scar,mark,length,count,sub);
                    const age = time-mark.times[count-1];
                    scar.material.emissiveIntensity = kind === 'burst' ? .55*Math.exp(-12*age) : 1.35*Math.exp(-2.7*age);
                    if (!mark.dent) cuts.add(scar);
                    if (!mark.dent && sub && leaks) {
                        const point = scar.position.clone().applyMatrix4(root.matrixWorld);
                        const normal = planeNormal.clone().applyQuaternion(scar.quaternion).transformDirection(root.matrixWorld);
                        const leak = subLeak(point,normal,radius,index,mark.times[count-1],time,submergedAt);
                        if (leak) leaks.push(leak);
                    }
                } else {
                    scar.scale.set(length*(.047+count*.009),length*(.029+count*.006),1);
                    scar.material.opacity = .48+count*.105;
                }
                if (mark.times[0] < firstHit) {
                    firstHit = mark.times[0];
                    smokeSource = scar;
                }
            });
            return smokeSource;
        },
        impact(hit,ship,length) {
            const {index,x,y,heading,airStrike} = hit.hullContact, time = hit.time+hit.impactDelay;
            const scar = scars[index];
            const point = new Vector3(hit.toPoint.x,hit.toPoint.z,hit.toPoint.y).multiplyScalar(WORLD_SCALE);
            const normal = new Vector3(0,1,0);
            if (scar?.userData.attached) {
                // Reconstruct the contact pose even when seeking straight into a burst of debris.
                const swell = hullOnSwell(x*WORLD_SCALE,y*WORLD_SCALE,heading,length,0,time);
                const damage = shipDamageAt(ship,time);
                frame.rotation.set(damage.roll,-heading,swell.pitch+damage.pitch,'YZX');
                frame.position.set(x*WORLD_SCALE,swell.heave-.08-damage.drop,y*WORLD_SCALE);
                point.copy(scar.position).applyQuaternion(frame.quaternion).add(frame.position);
                normal.copy(planeNormal).applyQuaternion(scar.quaternion).applyQuaternion(frame.quaternion);
            }
            const scale = strikeScale[airStrike] ?? 1;
            return {id:hit.id,time,point,normal,radius:length*(sub ? .016 : .021)*scale};
        },
        dispose() {
            for (const scar of scars) if (scar) release(scar);
            cuts.dispose();
        },
    };
}

export function createExchangePainter(scene, impactFor) {
    const paintDebris = createDebrisPainter(scene), impacts = [];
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
    function paintShellBurst({id,point,normal,radius},age) {
        const t = age/DEBRIS_LIFETIME;
        const origin = (out,up,dx=0,dz=0) => ({
            x:(point.x+radius*(normal.x*out+dx))/WORLD_SCALE,
            y:(point.z+radius*(normal.z*out+dz))/WORLD_SCALE,
            z:(point.y+radius*(normal.y*out+up))/WORLD_SCALE,
        });
        const flash = Math.max(0,1-age/.32);
        if (flash) {
            const light = origin(.55+.8*(1-flash),.25);
            billboard('glow',light,radius*(7-2*flash),0xff8632,flash);
            billboard('glow',light,radius*3.4,0xffedac,flash**2);
        }
        for (let i=0; i<6; i++) {
            const angle = id+2.4*i, spread = Math.sqrt(t)*(1.4+i*.21);
            const p = origin(.35+spread*.66,(2.6+.56*i)*t,Math.cos(angle)*spread,Math.sin(angle)*spread);
            billboard('cloud',p,radius*(1.1+3.3*Math.sqrt(t)),i%2 ? 0x392f29 : 0x887665,
                .89*(1-t)**1.7*Math.min(1,age*6),1.23,angle+.6*t);
        }
    }
    function paintDeckSparks({id,point,normal,radius},t) {
        const flash = {x:point.x/WORLD_SCALE,y:point.z/WORLD_SCALE,z:point.y/WORLD_SCALE};
        billboard('glow',flash,radius*6,0xffdf92,(1-t)**3);
        for (let i=0;i<6;i++) {
            const angle = id+i*2.4, travel = radius*(.5+t*(3+i));
            direction.set(Math.cos(angle),.45+.16*i,Math.sin(angle)).add(normal).normalize();
            const spark = pooled('spark',()=>new Mesh(round,light));
            spark.position.copy(point).addScaledVector(direction,travel);
            spark.quaternion.setFromUnitVectors(up,direction);
            const width = radius*.14*(1-t);
            spark.scale.set(width,width*(5+i),width);
        }
    }
    function paintWaterBurst({id,point,normal,radius},time,t) {
        // A fan of spray expands away from the opening and collapses onto the moving wave.
        for (let i=0;i<7;i++) {
            const angle = id+i*2.4, reach = radius*(.65+3*t);
            const x = point.x+reach*(normal.x+Math.cos(angle));
            const z = point.z+reach*(normal.z+Math.sin(angle));
            const crest = waterHeightAt(x,z,time)+radius*(.35+(3+i*.56)*4*t*(1-t));
            const p = {x:x/WORLD_SCALE,y:z/WORLD_SCALE,z:crest/WORLD_SCALE};
            billboard('cloud',p,radius*(1.35+t*2),i%2 ? 0xe0f0ed : 0xa4ccd2,
                .86*(1-t),2.6-1.5*t,Math.cos(angle)*.28);
        }
    }
    function paintFire({point, ship, pose, damage, water, exposure}, time) {
        const {smokeAt, listAt, sinkAt} = ship.damage;
        const sub = ship.model === 'sub';
        const heavy = damage.level === 3;
        if (heavy && exposure > 0) {
            const pulse = (.84+.11*Math.sin(time*19+ship.slot)+.05*Math.cos(time*31))*(sub ? .6 : 1);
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
            billboard('cloud',pointInAir,((dark ? 1.45 : 1.1)+phase*3.6)*(sub ? .72 : 1),dark ? 0x312c29 : 0x6b6965,
                opacity*fade*(sub ? exposure : Math.max(exposure,phase)),1.15,local);
        }
    }
    return function paint(hits, time, waterTracks, damagedHulls, airEffects) {
        for (const bucket of buckets.values()) bucket.count = 0;
        impacts.length = 0;
        airEffects?.(impacts,billboard);
        let tracks = 0;
        const atSea = point => ({...point, z:point.z+waterHeightAt(point.x*WORLD_SCALE,point.y*WORLD_SCALE,time)/WORLD_SCALE});
        for (const hit of hits) {
            const age = time-(hit.time+hit.impactDelay);
            const strike = hit.hullContact?.airStrike;
            const lifetime = strike ? hit.duration-hit.impactDelay : DEBRIS_LIFETIME;
            const impact = hit.hullContact && age < lifetime && impactFor?.(hit);
            const contact = impact && age < 0 ? {x:impact.point.x/WORLD_SCALE,y:impact.point.z/WORLD_SCALE,
                z:impact.point.y/WORLD_SCALE} : null;
            const frame = exchangeFrame(contact ? {...hit,toPoint:contact} : hit,time);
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
            if (impact && age >= 0) {
                if (strike === 'burst') paintDeckSparks(impact,age/lifetime);
                else {
                    // Fit the seeded fragment animation inside the existing hit's short visual tail.
                    const elapsed = strike ? age/lifetime*DEBRIS_LIFETIME : age;
                    impacts.push(strike ? {...impact,time:time-elapsed} : impact);
                    if (strike === 'torpedo') paintWaterBurst(impact,time,age/lifetime);
                    else paintShellBurst(impact,elapsed);
                }
                continue;
            }
            if (frame.missSplash) {
                const t = frame.impactAge, p = atSea(frame.missSplash);
                const crest = {...p,z:p.z+.11*Math.sin(Math.PI*t)};
                billboard('cloud',crest,1.3+t,0xb8dbdc,.8*(1-t),1.7-.8*t);
            }
            if (frame.impact <= 0 || (hit.airContact && hit.surfaceTarget === false)) continue;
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
        paintDebris(impacts,time);
        for (const source of damagedHulls) paintFire(source,time);
        for (const bucket of buckets.values()) {
            for (let i=bucket.count; i<bucket.items.length; i++) bucket.items[i].visible = false;
        }
        return tracks;
    };
}
