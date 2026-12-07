import {bindParts} from './exhibit-parts.mjs';
import {modelLens} from './fleet-lenses.mjs';
import {
    Color, CylinderGeometry, DirectionalLight, FogExp2, Group, HemisphereLight, Mesh,
    MeshStandardMaterial, PCFSoftShadowMap, PerspectiveCamera, Quaternion, Raycaster, Scene, SphereGeometry, TorusGeometry,
    Vector2, Vector3, WebGLRenderer,
} from '../runtime/vendor/fleet-three.mjs';
import {cloneFleetModel, fleetModel, hullDetail, readFleetData} from './fleet-assets.mjs';
import {flagLens, setFlagTime} from './fleet-exhibit/flag_wind.js';
import {attachExhaust} from './fleet-exhibit/exhaust.js';
import {loadOcean, createBowSpray, lightFleetMaterials, sunlight} from './fleet-ocean.mjs';
import {MODELS, clamp} from './fleet-game.mjs';
import {displayLength, displayPose, isAir, WORLD_SCALE} from './fleet-motion.mjs';
import {createExchangePainter, createHullScars} from './fleet-scene-effects.mjs';
import {shipDamageAt} from './fleet-damage.mjs';
import {sinkingSurface} from './fleet-sink-effects.mjs';
import {createSinkingPainter} from './fleet-sink-view.mjs';

import {clearYorktownPark, clearYorktownWheelCrew, deckGearFor} from './fleet-deck-view.mjs';
import {carrierScale, deckPose, isCarrier, onDeck} from './fleet-deck.mjs';
import {PAYLOAD_CENTER, PROPELLER_SPEED} from './fleet-flight.mjs';
import {showsPayload} from './fleet-sortie.mjs';
import {SHIP_MOUNTS, socketRig} from './fleet-mounts.mjs';
import {SWIVELS} from './fleet-swivels.mjs';
import {bindFittings} from './fleet-fitting-view.mjs';
import {hullOnSwell, waterHeightAt} from './fleet-bow-spray.mjs';

function addBowTubes(copy) {
    const wall = new MeshStandardMaterial({color:0x526563, roughness:.78});
    const bore = new MeshStandardMaterial({color:0x172627, roughness:1});
    const pipe = new CylinderGeometry(.46,.50,2.1,16);
    const rim = new TorusGeometry(.37,.09,8,16);
    for (const [x, port, up] of SHIP_MOUNTS.sub.torpedo.tips) {
        const housing = new Mesh(pipe, wall);
        housing.rotation.z = -Math.PI/2;
        housing.position.set(x-1.12,up,-port);
        const mouth = new Mesh(rim, wall);
        mouth.rotation.y = Math.PI/2;
        mouth.position.set(x,up,-port);
        const opening = new Mesh(new CylinderGeometry(.36,.36,.05,16), bore);
        opening.rotation.z = -Math.PI/2;
        opening.position.set(x-.04,up,-port);
        copy.add(housing,mouth,opening);
    }
}

export async function createFleetView(canvas, selectUnit) {
    const exhaustLibrary = readFleetData('exhibit').then(({exhaust}) => exhaust).catch(error => {
        console.warn('烟囱排烟暂未加载',error);
        return null;
    });
    const sea = await loadOcean();
    const renderer = new WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = PCFSoftShadowMap;
    renderer.shadowMap.autoUpdate = false;
    const scene = new Scene(), camera = new PerspectiveCamera(39, 1, .12, 10000);
    lightFleetMaterials(scene, renderer, sea);
    scene.add(sea.surface, sea.dome);
    scene.background = new Color(0x99b7bc); scene.fog = new FogExp2(0xc9b9a6, .00062);
    scene.add(new HemisphereLight(0xdae8f4, 0x3b5360, 1.12));
    const sun = new DirectionalLight(0xffdfb7, 2.38);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024,1024);
    sun.shadow.camera.far = 210;
    sun.shadow.bias = -.00015;
    sun.shadow.intensity = .72;
    const fill = new DirectionalLight(0xa4c3d4, .48);
    fill.position.set(120, 70, 110);
    scene.add(sun,sun.target,fill);
    let lastShadow = -Infinity;
    const holders = new Map();
    const bufferHeight = {value:1}, newPlume = createBowSpray(bufferHeight, sea.uniforms);
    const paintSinking = createSinkingPainter(scene,bufferHeight,sea.hulls.length/4);
    const lateral = new Vector3(), forward = new Vector3(), tilted = new Quaternion(), rolled = new Quaternion();
    const scarPoint = new Vector3();
    const cursor = new Vector3();
    const paintExchanges = createExchangePainter(scene);
    const bombGeometry = new SphereGeometry(1,12,8);
    const bombFinish = new MeshStandardMaterial({color:0x4e5145, roughness:.78});
    let targetId = null, yaw = .42, pitch = .23, zoom = 1;
    const pickable = new Map(), ray = new Raycaster(), ndc = new Vector2(), projected = new Vector3();
    const pickMeshes = [], pickHits = [];

    function hitUnit(x, y, rect) {
        ndc.set(2*x/rect.width-1, 1-2*y/rect.height);
        ray.setFromCamera(ndc,camera);
        ray.near = camera.near;
        ray.far = camera.far;
        let id;
        for (const [unitId, {root, modelRoot, pickRadius}] of pickable) {
            if (ray.ray.distanceSqToPoint(root.position) > (pickRadius*root.scale.x)**2) continue;
            pickMeshes.length = pickHits.length = 0;
            modelRoot.traverseVisible(node => { if (node.isMesh) pickMeshes.push(node); });
            const hit = ray.intersectObjects(pickMeshes,false,pickHits).find(({object,face}) => {
                const material = Array.isArray(object.material) ? object.material[face.materialIndex] : object.material;
                return material.visible && !material.isShaderMaterial;
            });
            if (hit && hit.distance < ray.far) { id = unitId; ray.far = hit.distance; }
        }
        return id;
    }

    function pickUnit(event) {
        const rect = canvas.getBoundingClientRect();
        const x = event.clientX-rect.left, y = event.clientY-rect.top;
        if (x < 0 || y < 0 || x >= rect.width || y >= rect.height) return;
        const direct = hitUnit(x,y,rect);
        if (direct) return direct;
        // Give distant aircraft a little room to tap. The ray through the
        // airframe still has to hit that aircraft before any other unit.
        let nearest = event.pointerType === 'touch' ? 14 : 7, id;
        for (const [unitId, holder] of pickable) {
            if (!holder.air) continue;
            projected.copy(holder.root.position).project(camera);
            if (Math.abs(projected.z) >= 1) continue;
            const px = (1+projected.x)*rect.width/2, py = (1-projected.y)*rect.height/2;
            if (px < 0 || py < 0 || px >= rect.width || py >= rect.height) continue;
            const gap = Math.hypot(x-px,y-py);
            if (gap < nearest && hitUnit(px,py,rect) === unitId) {
                nearest = gap; id = unitId;
            }
        }
        return id;
    }

    let pointer, hoverTimer;
    const input = new AbortController(), {signal} = input;
    const moved = e => Math.hypot(e.clientX-pointer.startX,e.clientY-pointer.startY) > 6;
    function clearHover() {
        clearTimeout(hoverTimer);
        canvas.style.cursor = '';
    }
    function endPointer(e) {
        if (pointer?.id !== e.pointerId) return;
        pointer = null;
        clearHover();
    }
    canvas.addEventListener('pointerdown', e => {
        clearHover();
        if (pointer) { pointer.unit = null; return; }
        if (!e.isPrimary || e.button !== 0) return;
        pointer = {id:e.pointerId, startX:e.clientX, startY:e.clientY, x:e.clientX, y:e.clientY, unit:pickUnit(e)};
        canvas.setPointerCapture(e.pointerId);
    }, {signal});
    canvas.addEventListener('pointermove', e => {
        if (!pointer && e.pointerType === 'mouse' && !e.buttons) {
            clearHover();
            hoverTimer = setTimeout(() => { if (pickUnit(e)) canvas.style.cursor = 'pointer'; },100);
        }
        if (pointer?.id !== e.pointerId || (!pointer.dragging && !moved(e))) return;
        pointer.dragging = true;
        canvas.style.cursor = 'grabbing';
        yaw -= (e.clientX - pointer.x) * .009; pitch = clamp(pitch + (e.clientY - pointer.y) * .006, .09, 1.4);
        pointer.x = e.clientX; pointer.y = e.clientY;
    }, {signal});
    canvas.addEventListener('pointerup', e => {
        if (pointer?.id !== e.pointerId) return;
        const id = !pointer.dragging && !moved(e) && pointer.unit;
        endPointer(e);
        if (pickable.has(id)) selectUnit(id);
    }, {signal});
    canvas.addEventListener('pointercancel', endPointer, {signal});
    canvas.addEventListener('lostpointercapture', endPointer, {signal});
    canvas.addEventListener('pointerleave', () => { if (!pointer) clearHover(); }, {signal});
    canvas.addEventListener('wheel', e => { e.preventDefault(); zoom = clamp(zoom * Math.exp(e.deltaY * .001), .55, 3); }, {signal, passive:false});

    function holderFor(u) {
        const old = holders.get(u.id);
        if (old?.model === u.model) return old;
        if (old) {
            scene.remove(old.root); old.fittings?.dispose();
            old.scars?.dispose();
            old.engine?.dispose();
            if (old.plume) { scene.remove(old.plume.spray); old.plume.spray.material.dispose(); }
        }
        const root = new Group(); scene.add(root);
        const holder = {root, model:u.model, air:isAir(u), pickRadius:displayLength(u)*.75, ready:false, failed:false};
        holders.set(u.id, holder);
        if (!isAir(u)) {
            holder.plume = newPlume(displayLength(u));
            scene.add(holder.plume.spray);
        }
        fleetModel(u.model).then(template => {
            if (holders.get(u.id) !== holder) return;
            const copy = cloneFleetModel(template);
            if (u.model === 'sub') addBowTubes(copy);
            if (u.model === 'yorktown') clearYorktownPark(copy);
            if (!isAir(u)) holder.detail = hullDetail(copy, u.model, u.model === 'yorktown' ? clearYorktownWheelCrew : undefined);
            holder.parts=bindParts(copy);
            holder.fittings = bindFittings(copy,u.model);
            copy.scale.setScalar(displayLength(u) / MODELS[u.model][2]);
            root.add(copy);
            holder.modelRoot = copy;
            if (!isAir(u)) {
                holder.scars = createHullScars(root,copy);
                if (u.model !== 'sub') exhaustLibrary.then(library => {
                    if (holders.get(u.id) !== holder) return;
                    // Use the model scale but keep smoke outside the solid hull used for picking and scars.
                    const funnels = new Group();
                    holder.engine = attachExhaust(funnels,u.model,library);
                    if (!holder.engine) return;
                    funnels.scale.copy(copy.scale);
                    root.add(funnels);
                });
            }
            if (isAir(u)) {
                holder.propeller = copy.getObjectByName('Propeller');
                holder.gear = u.side === 'blue' ? deckGearFor(copy) : copy.getObjectByName('DeckGear');
            }
            if (u.model === 'devastator') {
                holder.payload = copy.getObjectByName('ExternalTorpedo');
            } else if (PAYLOAD_CENTER[u.model]) {
                holder.payload = new Mesh(bombGeometry,bombFinish);
                holder.payload.position.set(...PAYLOAD_CENTER[u.model]);
                holder.payload.scale.set(1.20,.32,.32);
                copy.add(holder.payload);
            }
            holder.ready = true;
        }).catch(() => { holder.failed = true; });
        return holder;
    }

    const fireSources = new Map();
    let lastWaterTime = 0, lastGame;
    function render(units, id, game, time = game?.time || 0, blend = 1, waterTime = time, detail = null, timeline = game) {
        const waterDt = clamp(waterTime - lastWaterTime, 0, .15);
        const wakeBlend = lastGame === timeline ? 1-Math.exp(-waterDt/.85) : 1;
        lastWaterTime = waterTime; lastGame = timeline;
        let hullIndex = 0, shadowIndex = 0;
        const lead = units.find(u => u.id === id);
        const swellFor = (u,pose) => hullOnSwell(pose.x*WORLD_SCALE,pose.y*WORLD_SCALE,pose.heading,
            displayLength(u),Math.max(0,u.sailSpeed || 0)*WORLD_SCALE,waterTime);
        const damage = new Map(units.filter(u => !isAir(u)).map(u => [u.id,shipDamageAt(u,time)]));
        const damagedHulls = [];
        const wrecks = [];
        fireSources.clear();
        pickable.clear();
        const decks = new Map();
        for (const carrier of units.filter(isCarrier)) {
            const pose = displayPose(carrier,blend);
            decks.set(carrier.side,{carrier,pose,swell:swellFor(carrier,pose)});
        }
        for (const u of units) {
            const holder = holderFor(u), {root} = holder;
            const deck = decks.get(u.side), carrier = deck?.carrier;
            holder.fittings?.update(u,game,time,u.hp===0 ? 1 : blend);
            const previewDeck = !game && isAir(u) && carrier;
            const pose = previewDeck ? deckPose(u,carrier) : displayPose(u,blend);
            if (isAir(u)) {
                const deckRatio = carrier ? carrierScale(carrier)*MODELS[u.model][2]/displayLength(u) : 1;
                root.scale.setScalar(deckRatio+(1-deckRatio)*pose.flightMix);
                if (holder.gear) {
                    const extension = pose.landingGear ?? 1-clamp(pose.flightMix*2,0,1);
                    holder.gear.visible = extension>0;
                    holder.gear.scale.y = Math.max(.001,extension);
                }
            }
            holder.parts?.update(time,{turn:isAir(u)?(pose.bank||0)*2:Math.sin((u.heading||0)-(u.lastHeading??u.heading??0))*20,
                pitch:(pose.pitch||0)*3,deckBusy:true,cruise:true});
            if (holder.propeller) holder.propeller.rotation.x = game ? pose.propellerAngle : u.slot + time*PROPELLER_SPEED;
            if (holder.payload) holder.payload.visible = showsPayload(u,time);
            const hull = onDeck(u) && carrier ? carrier : u;
            const hullDamage = damage.get(hull.id);
            root.visible = u.phase !== 'offboard' && (hull.hp !== 0 || time < hull.submergedAt);
            if (root.visible && holder.ready) pickable.set(u.id,holder);
            root.position.set(pose.x*WORLD_SCALE, isAir(u) ? pose.altitude*WORLD_SCALE : -.08, pose.y*WORLD_SCALE);
            root.rotation.set(pose.bank || 0, -pose.heading, pose.pitch || 0, 'YZX');
            const swell = isAir(u) ? null : u===carrier ? deck.swell : swellFor(u,pose);
            if (swell) {
                root.position.y += swell.heave-hullDamage.drop;
                root.rotation.z += swell.pitch+hullDamage.pitch;
                root.rotation.x += hullDamage.roll;
                const marks = root.visible ? u.damage?.marks : null;
                const source = holder.scars?.update(marks,time,displayLength(u));
                const mark = hullDamage.level >= 2 ? marks?.find(spot => spot && time >= spot.times[0]) : null;
                if (mark && holder.ready) {
                    // Smoke still starts at the damage if the decal ray misses the hull mesh.
                    if (source) scarPoint.copy(source.position);
                    else scarPoint.set(mark.along,displayLength(u)*.06,mark.across*.55);
                    scarPoint.y += .24;
                    root.localToWorld(scarPoint);
                    const point = {x:scarPoint.x/WORLD_SCALE,y:scarPoint.z/WORLD_SCALE,z:scarPoint.y/WORLD_SCALE};
                    const water = waterHeightAt(scarPoint.x,scarPoint.z,waterTime)/WORLD_SCALE;
                    const exposure = clamp((point.z-water)*9,0,1);
                    damagedHulls.push({ship:u,pose,damage:hullDamage,point,water,exposure});
                    if (hullDamage.level === 3) fireSources.set(u.id,{point,exposure});
                }
                const load = clamp((u.sailSpeed || 0)/(u.speed || 1),0,1);
                const exhaust = hullDamage.sinking ? .34*(1-clamp(hullDamage.progress/.26,0,1)) :
                    game ? .34+.66*load : .70;
                holder.engine?.update(waterTime,exhaust);
            } else if (deck && pose.flightMix<1) {
                const {pose:carrierPose, swell:carrierSwell} = deck;
                const carrierDamage = damage.get(carrier.id);
                // Carry parked aircraft with the pitching deck and ease its influence away on climb-out.
                const weight = 1-clamp(pose.flightMix/.35,0,1);
                const cx=carrierPose.x*WORLD_SCALE, cz=carrierPose.y*WORLD_SCALE;
                lateral.set(-Math.sin(carrierPose.heading),0,Math.cos(carrierPose.heading));
                forward.set(Math.cos(carrierPose.heading),0,Math.sin(carrierPose.heading));
                tilted.setFromAxisAngle(lateral,(carrierSwell.pitch+carrierDamage.pitch)*weight);
                rolled.setFromAxisAngle(forward,carrierDamage.roll*weight);
                tilted.multiply(rolled);
                root.position.x-=cx; root.position.y+=.08; root.position.z-=cz;
                root.position.applyQuaternion(tilted);
                root.position.x+=cx; root.position.y+=(carrierSwell.heave-carrierDamage.drop)*weight-.08; root.position.z+=cz;
                root.quaternion.premultiply(tilted);
            }
            if (isAir(hull) && hull.submergedAt) root.position.y -= Math.max(0,time-(hull.submergedAt-.9))*25;
            if (isAir(u) && pose.flightMix > 0 && root.visible && pose.altitude < 1.6 && shadowIndex * 4 < sea.airShadows.length) {
                const index = shadowIndex++ * 4;
                const drift = Math.max(0,root.position.y)*.9;
                sea.airShadows[index] = root.position.x - sunlight.x*drift;
                sea.airShadows[index+1] = root.position.z - sunlight.z*drift;
                sea.airShadows[index+2] = 1-pose.altitude/1.6;
                sea.airShadows[index+3] = pose.heading;
            }
            if (!isAir(u) && hullIndex * 4 < sea.hulls.length) {
                const opacity = clamp((u.sailSpeed || 0)*1.75,0,.82);
                holder.foam ??= opacity;
                holder.foam += (opacity - holder.foam) * wakeBlend;
                const h = hullIndex*4, f = h;
                const wreck = sinkingSurface(u,time,hullDamage);
                if (wreck) wrecks.push(wreck);
                sea.wreckWash[h] = wreck?.foam || 0;
                sea.wreckWash[h+1] = wreck?.descent || 0;
                sea.wreckWash[h+2] = -(wreck?.side || 0);
                sea.wreckWash[h+3] = wreck?.afterSink || 0;
                sea.hulls[h] = root.position.x; sea.hulls[h+1] = root.position.z;
                sea.hulls[h+2] = Math.cos(pose.heading); sea.hulls[h+3] = Math.sin(pose.heading);
                sea.styles[f] = displayLength(u); sea.styles[f+1] = holder.foam;
                sea.styles[f+2] = 1-hullDamage.progress;
                const {spray,power,clock} = holder.plume;
                power.value = game && !hullDamage.sinking && holder.ready ? swell.spray : 0;
                spray.visible = power.value>.004;
                spray.position.set(root.position.x,swell.stemWater,root.position.z);
                spray.rotation.y = -pose.heading;
                clock.value = waterTime;
                sea.styles[f+3] = power.value;
                hullIndex++;
            }
        }
        sea.shadowCount.value = shadowIndex;
        sea.styles.fill(0,hullIndex*4);
        sea.wreckWash.fill(0,hullIndex*4);
        const tracked = holders.get(id);
        const w = canvas.clientWidth, h = canvas.clientHeight;
        if (w && h && (canvas.width !== Math.floor(w * renderer.getPixelRatio()) || canvas.height !== Math.floor(h * renderer.getPixelRatio()))) {
            renderer.setSize(w, h, false); camera.aspect = w/h; camera.updateProjectionMatrix();
        }
        const viewId = id+(detail || '');
        const lens = detail === 'artwork' ? modelLens(lead.model) : detail === 'flag' ? flagLens(lead.model) : null;
        const modelScale = displayLength(lead)/MODELS[lead.model][2];
        const viewChanged = targetId !== viewId;
        if (viewChanged) {
            targetId = viewId; zoom = 1; pitch = detail ? .40 : .23;
            yaw = detail ? tracked.root.rotation.y+.46 : lead.side === 'red' ? .42 : -2.72;
            if (lens) {
                const [x,y,z] = lens.eye.map((v,i) => v-lens.aim[i]);
                yaw = tracked.root.rotation.y + Math.atan2(x,z);
                pitch = Math.atan2(y,Math.hypot(x,z));
            }
        }
        cursor.copy(tracked.root.position); cursor.y = Math.max(0, cursor.y); cursor.y += isAir(lead) ? 0 : 1.9;
        let span = isAir(lead) ? 16*tracked.root.scale.x : lead.slot ? 39 : 58;
        const recoveryDeck = decks.get(lead.side);
        if (isAir(lead) && !detail && lead.landingGear && recoveryDeck) {
            const dx = recoveryDeck.pose.x*WORLD_SCALE-cursor.x;
            const dz = recoveryDeck.pose.y*WORLD_SCALE-cursor.z;
            const gap = Math.hypot(dx,dz);
            const context = lead.landingGear*clamp((gap-8)/13,0,1);
            cursor.x += dx*.38*context;
            cursor.z += dz*.38*context;
            span += gap*.75*context;
        }
        if (lens) {
            cursor.fromArray(lens.aim).multiplyScalar(modelScale);
            tracked.root.localToWorld(cursor);
            span = Math.hypot(...lens.eye.map((v,i)=>v-lens.aim[i]))*modelScale;
        } else if (detail) {
            const mount = SHIP_MOUNTS[lead.model][detail];
            const [,port,up] = mount.tips.find(t=>t[1]<=0) || mount.tips[0];
            const rig = SWIVELS[lead.model][socketRig(lead.model,mount,port)];
            cursor.set(rig.x+rig.slide,up-.4,-rig.port).multiplyScalar(modelScale);
            tracked.root.localToWorld(cursor);
            const wide = lead.model==='haruna' || lead.model==='northampton';
            span = modelScale*(detail==='shell' ? wide ? 37 : 18 : 12);
        }
        const distance = span * zoom * Math.max(1,1.3/camera.aspect);
        // More depth precision for closely layered deck markings and railings.
        const near = clamp(distance * .025, lens ? .007 : .20, 1.6);
        const fov = lens?.fov || 39;
        if (camera.near !== near || camera.fov !== fov) {
            camera.near = near; camera.fov = fov; camera.updateProjectionMatrix();
        }
        camera.position.set(cursor.x + distance*Math.sin(yaw)*Math.cos(pitch), cursor.y + distance*Math.sin(pitch),
            cursor.z + distance*Math.cos(yaw)*Math.cos(pitch)); camera.lookAt(cursor);
        const now = performance.now();
        if (viewChanged || now-lastShadow >= 65) {
            lastShadow = now;
            const extent = lens?.shadow ? lens.shadow * modelScale : Math.max(12,span*.8);
            const shadow = sun.shadow.camera;
            if (shadow.right !== extent) {
                shadow.top = shadow.right = extent;
                shadow.bottom = shadow.left = -extent;
                sun.shadow.normalBias = Math.max(.002,extent*.0005);
                shadow.updateProjectionMatrix();
            }
            sun.target.position.copy(cursor);
            sun.position.copy(cursor).addScaledVector(sunlight,95);
            renderer.shadowMap.needsUpdate = true;
        }
        for (const unit of units) {
            const holder = holders.get(unit.id);
            holder.detail?.(holder.root.visible ? camera.position.distanceTo(holder.root.position) : Infinity, displayLength(unit));
        }
        setFlagTime(waterTime);
        bufferHeight.value = canvas.height;
        sea.surface.position.set(Math.round(cursor.x/4)*4,0,Math.round(cursor.z/4)*4);
        sea.dome.position.copy(camera.position); sea.time.value = waterTime;
        sea.trackCount.value = paintExchanges(game?.hits || [],time,sea.waterTracks,damagedHulls);
        paintSinking(wrecks,waterTime);
        renderer.render(scene, camera);
        return tracked.failed ? '模型加载失败，可返回海图继续对局。' : tracked.ready ? '' : '正在加载单位模型…';
    }
    return {render,fireSources,stopInput() { input.abort(); clearHover(); },get yaw() { return yaw; }};
}
