import {bindParts} from './exhibit-parts.mjs';
import {modelLens} from './fleet-lenses.mjs';
import {
    Color, CylinderGeometry, DirectionalLight, FogExp2, Group, HemisphereLight, Mesh,
    MeshStandardMaterial, PCFSoftShadowMap, PerspectiveCamera, Quaternion, Raycaster, Scene, SphereGeometry, TorusGeometry,
    Vector2, Vector3, WebGLRenderer,
} from '../runtime/vendor/fleet-three.mjs';
import {cloneFleetModel, sailingModel, hullDetail, readFleetData} from './fleet-assets.mjs';
import {flagLens, setFlagTime} from './fleet-exhibit/flag_wind.js';
import {attachExhaust} from './fleet-exhibit/exhaust.js';
import {loadOcean, createBowSpray, lightFleetMaterials, sunlight} from './fleet-ocean.mjs';
import {MODELS, clamp} from './fleet-game.mjs';
import {displayLength, displayPose, isAir, WORLD_SCALE} from './fleet-motion.mjs';
import {createExchangePainter, createHullScars} from './fleet-scene-effects.mjs';
import {createAirframeDamage} from './fleet-airframe-view.mjs';
import {prepareAirframeMaterials} from './fleet-airframe-materials.mjs';
import {shipDamageAt} from './fleet-damage.mjs';
import {sinkingSurface} from './fleet-sink-effects.mjs';
import {createSinkingPainter} from './fleet-sink-view.mjs';
import {SUB_BUBBLE_TAIL} from './fleet-sub-leaks.mjs';

import {clearYorktownPark, clearYorktownWheelCrew, deckGearFor, deckPose as stance, wheelHeight} from './fleet-deck-view.mjs';
import {carrierScale, deckClearance, deckPose, isCarrier, onDeck} from './fleet-deck.mjs';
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

function prepareFocus(units, id) {
    const lead = units.find(u => u.id === id);
    if (!lead) return;
    const models = new Set([lead.model]);
    const parked = u => isAir(u) && (!u.phase || onDeck(u));
    if (isCarrier(lead) || parked(lead)) {
        for (const u of units) {
            if (u.side === lead.side && (isCarrier(u) || parked(u))) models.add(u.model);
        }
    }
    // holderFor reuses the pending templates, and handles retries and errors
    // for the selection that is actually visible when the renderer is ready.
    return Promise.allSettled([...models].map(sailingModel));
}

export async function createFleetView(canvas, selectUnit, initialUnits = [], initialId, takeControl = () => {}) {
    const ocean = loadOcean();
    prepareFocus(initialUnits, initialId);
    const exhaustLibrary = readFleetData('exhibit').then(({exhaust}) => exhaust).catch(error => {
        console.warn('烟囱排烟暂未加载',error);
        return null;
    });
    const sea = await ocean;
    const renderer = new WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = PCFSoftShadowMap;
    renderer.shadowMap.autoUpdate = false;
    const scene = new Scene(), camera = new PerspectiveCamera(39, 1, .12, 10000);
    lightFleetMaterials(scene, renderer, sea);
    scene.add(sea.surface, sea.dome);
    scene.background = new Color(0x99b7bc); scene.fog = new FogExp2(0xc9b9a6, .00062);
    scene.add(new HemisphereLight(0xdae8f4, 0x7798ac, 1.22));
    const sun = new DirectionalLight(0xffdfb7, 2.38);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024,1024);
    sun.shadow.camera.far = 210;
    sun.shadow.bias = -.00015;
    sun.shadow.intensity = .72;
    // Broad skylight on the camera side keeps dark paint readable against the sunset.
    const fill = new DirectionalLight(0xc2def4, .86);
    scene.add(sun,sun.target,fill);
    let lastShadow = -Infinity;
    const holders = new Map();
    const bufferHeight = {value:1}, newPlume = createBowSpray(bufferHeight, sea.uniforms);
    const paintSinking = createSinkingPainter(scene,bufferHeight,sea.hulls.length/4);
    const lateral = new Vector3(), forward = new Vector3(), tilted = new Quaternion(), rolled = new Quaternion();
    const scarPoint = new Vector3();
    const cursor = new Vector3();
    const paintExchanges = createExchangePainter(scene, hit => {
        const holder = holders.get(hit.to);
        return holder?.scars?.impact(hit,holder.unit,displayLength(holder.unit));
    });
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

    let pointer, second, hoverTimer, lastRender = -Infinity;
    const input = new AbortController(), {signal} = input;
    const moved = e => Math.hypot(e.clientX-pointer.startX,e.clientY-pointer.startY) > 6;
    const pinchSpan = () => Math.max(20,Math.hypot(pointer.x-second.x,pointer.y-second.y));
    function scaleView(factor) {
        zoom = clamp(zoom*factor,.55,3);
        lastRender = -Infinity;
    }
    function clearHover() {
        clearTimeout(hoverTimer);
        canvas.style.cursor = '';
    }
    function endPointer(e) {
        // Keep the surviving finger's last position and drag state, even if
        // the browser cancelled the primary contact or revoked its capture.
        if (pointer?.id === e.pointerId) pointer = second;
        else if (second?.id !== e.pointerId) return;
        second = null;
        if (!pointer) clearHover();
    }
    canvas.addEventListener('pointerdown', e => {
        if (e.button !== 0 || second) return;
        const touch = e.pointerType === 'touch';
        if (touch && e.cancelable) e.preventDefault();
        if (pointer) {
            pointer.unit = null;
            if (!touch || !pointer.touch || pointer.id === e.pointerId) return;
            if (!pointer.dragging) takeControl();
            pointer.dragging = true;
            second = {id:e.pointerId, touch, x:e.clientX, y:e.clientY, dragging:true};
            canvas.style.cursor = 'grabbing';
        } else {
            if (!e.isPrimary) return;
            clearHover();
            pointer = {id:e.pointerId, touch, startX:e.clientX, startY:e.clientY, x:e.clientX, y:e.clientY, unit:pickUnit(e)};
        }
        canvas.setPointerCapture(e.pointerId);
    }, {signal});
    canvas.addEventListener('pointermove', e => {
        if (!pointer && e.pointerType === 'mouse' && !e.buttons) {
            clearHover();
            hoverTimer = setTimeout(() => { if (pickUnit(e)) canvas.style.cursor = 'pointer'; },100);
        }
        const point = pointer?.id === e.pointerId ? pointer : second;
        if (point?.id !== e.pointerId) return;
        if (point.touch && e.cancelable) e.preventDefault();
        const x = point.x, y = point.y, span = second && pinchSpan();
        point.x = e.clientX; point.y = e.clientY;
        if (second) {
            scaleView(span/pinchSpan());
        } else if (point.dragging || moved(e)) {
            if (!point.dragging) takeControl();
            point.dragging = true;
            canvas.style.cursor = 'grabbing';
            yaw -= (point.x-x)*.009;
            pitch = clamp(pitch+(point.y-y)*.006,.09,1.4);
            lastRender = -Infinity;
        }
    }, {signal});
    canvas.addEventListener('pointerup', e => {
        const id = pointer?.id === e.pointerId && !pointer.dragging && !moved(e) && pointer.unit;
        endPointer(e);
        if (pickable.has(id)) selectUnit(id);
    }, {signal});
    canvas.addEventListener('pointercancel', endPointer, {signal});
    canvas.addEventListener('lostpointercapture', endPointer, {signal});
    canvas.addEventListener('pointerleave', () => { if (!pointer) clearHover(); }, {signal});
    function resetPointers() {
        pointer = second = null;
        clearHover();
    }
    window.addEventListener('blur',resetPointers,{signal});
    document.addEventListener('visibilitychange',resetPointers,{signal});
    canvas.addEventListener('wheel', e => {
        e.preventDefault();
        const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? canvas.clientHeight : 1;
        if (!e.deltaY) return;
        takeControl();
        // Trackpad pinches arrive as small Ctrl-wheel deltas. Limit a single
        // coarse wheel notch without quantizing high-resolution input.
        scaleView(Math.exp(clamp(e.deltaY*unit*(e.ctrlKey ? .008 : .0012),-.20,.20)));
    }, {signal, passive:false});

    function holderFor(u) {
        const old = holders.get(u.id);
        if (old?.model === u.model) return old;
        if (old) {
            scene.remove(old.root); old.fittings?.dispose();
            old.scars?.dispose();
            old.airframe?.dispose();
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
        sailingModel(u.model).then(template => {
            if (holders.get(u.id) !== holder) return;
            const copy = cloneFleetModel(template);
            if (holder.air) prepareAirframeMaterials(copy,u.model);
            if (u.model === 'sub') addBowTubes(copy);
            if (u.model === 'yorktown') clearYorktownPark(copy);
            holder.parts=bindParts(copy);
            holder.fittings = bindFittings(copy,u.model);
            copy.scale.setScalar(displayLength(u) / MODELS[u.model][2]);
            root.add(copy);
            holder.modelRoot = copy;
            if (!isAir(u)) {
                holder.scars = createHullScars(root,copy,u.model);
                holder.detail = hullDetail(copy,u.model,detail => {
                    if (u.model === 'yorktown') clearYorktownWheelCrew(detail);
                    if (holders.get(u.id) === holder) holder.scars.bindDetail(detail);
                });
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
            } else if (copy.getObjectByName('ExternalStore')) {
                holder.payload = copy.getObjectByName('ExternalStore');
            } else if (PAYLOAD_CENTER[u.model]) {
                holder.payload = new Mesh(bombGeometry,bombFinish);
                holder.payload.position.set(...PAYLOAD_CENTER[u.model]);
                holder.payload.scale.set(1.20,.32,.32);
                copy.add(holder.payload);
            }
            holder.ready = true;
            lastRender = -Infinity;
        }).catch(() => { holder.failed = true; });
        return holder;
    }

    const fireSources = new Map();
    let lastWaterTime = 0, lastGame;
    const separation = new Vector3(), orbitCenter = new Vector3(), handoff = new Vector3();
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
    let lastDirected = false, handoffStart = -Infinity, handoffScale = 1;
    function render(units, id, game, time = game?.time || 0, blend = 1, waterTime = time, detail = null, timeline = game, shot = null) {
        const now = performance.now(), viewId = id+(detail || '');
        const w = canvas.clientWidth, h = canvas.clientHeight;
        const resized = w && h && (canvas.width !== Math.floor(w * renderer.getPixelRatio()) ||
            canvas.height !== Math.floor(h * renderer.getPixelRatio()));
        // Reuse a frozen frame until the user moves the camera. Still poll for
        // asynchronously loaded detail layers and viewport changes while paused.
        if (game && !resized && lastGame === timeline && lastWaterTime === waterTime && targetId === viewId &&
            lastDirected === Boolean(shot) && now-handoffStart > 360 && now-lastRender < 500 && holders.get(id)?.ready) return '';
        lastRender = now;
        const waterDt = clamp(waterTime - lastWaterTime, 0, .15);
        const closeup = lastGame !== timeline && timeline?.closeup;
        const wakeBlend = lastGame === timeline ? 1-Math.exp(-waterDt/.85) : 1;
        lastWaterTime = waterTime; lastGame = timeline;
        let hullIndex = 0, shadowIndex = 0;
        const lead = units.find(u => u.id === id);
        const swellFor = (u,pose) => hullOnSwell(pose.x*WORLD_SCALE,pose.y*WORLD_SCALE,pose.heading,
            displayLength(u),Math.max(0,u.sailSpeed || 0)*WORLD_SCALE,waterTime);
        const damage = new Map(units.filter(u => !isAir(u)).map(u => [u.id,shipDamageAt(u,time)]));
        const damagedHulls = [], damagedPlanes = [];
        const wrecks = [], leaks = [], crashes = [];
        fireSources.clear();
        pickable.clear();
        const decks = new Map();
        for (const carrier of units.filter(isCarrier)) {
            const pose = displayPose(carrier,blend);
            decks.set(carrier.side,{carrier,pose,swell:swellFor(carrier,pose)});
        }
        for (const u of units) {
            const holder = holderFor(u), {root} = holder;
            holder.unit = u;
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
                const sub = u.model === 'sub', firstLeak = leaks.length;
                const marks = root.visible || (sub && time < u.submergedAt+SUB_BUBBLE_TAIL) ? u.damage?.marks : null;
                const source = holder.scars?.update(marks,time,displayLength(u),leaks,u.submergedAt);
                const mark = sub || hullDamage.level >= 2 ? marks?.find(spot => spot && time >= spot.times[0]) : null;
                if (mark && holder.ready) {
                    // Smoke still starts at the damage if the decal ray misses the hull mesh.
                    if (source) scarPoint.copy(source.position);
                    else scarPoint.set(mark.along,displayLength(u)*.06,mark.across*.55);
                    if (!sub) scarPoint.y += .24;
                    root.localToWorld(scarPoint);
                    const point = {x:scarPoint.x/WORLD_SCALE,y:scarPoint.z/WORLD_SCALE,z:scarPoint.y/WORLD_SCALE};
                    const water = waterHeightAt(scarPoint.x,scarPoint.z,waterTime)/WORLD_SCALE;
                    const exposure = clamp((point.z-water)*(sub ? 18 : 9),0,1);
                    if (hullDamage.level >= 2 && root.visible) damagedHulls.push({ship:u,pose,damage:hullDamage,point,water,exposure});
                    if (sub) {
                        let airLeak = 0, submergedLeak = 0;
                        for (let i=firstLeak;i<leaks.length;i++) {
                            airLeak = Math.max(airLeak,leaks[i].air);
                            submergedLeak = Math.max(submergedLeak,leaks[i].bubbles);
                        }
                        fireSources.set(u.id,{point,exposure,airLeak,submergedLeak});
                    } else if (hullDamage.level === 3) fireSources.set(u.id,{point,exposure});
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
                const angle = (stance[u.model].pitch-.18)*clamp((pose.pitch-.03)/.15,0,1);
                const height = wheelHeight(u.model,pose.pitch+angle)-deckClearance(u,pose.pitch);
                root.rotation.z += angle*weight;
                root.position.y += height*carrierScale(carrier)*weight;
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
            if (u.airDamage && holder.ready) holder.airframe ??= createAirframeDamage(root,holder.modelRoot);
            if (holder.airframe?.update(u,time) && !onDeck(u) && u.phase !== 'offboard') {
                damagedPlanes.push(holder);
                if (time>=u.submergedAt) crashes.push(u);
            }
            const shadowAltitude = u.airDamage?.splash ? Math.max(0,root.position.y/WORLD_SCALE) : pose.altitude;
            if (isAir(u) && pose.flightMix > 0 && root.visible && shadowAltitude < 1.6 && shadowIndex * 4 < sea.airShadows.length) {
                const index = shadowIndex++ * 4;
                const drift = Math.max(0,root.position.y)*.9;
                sea.airShadows[index] = root.position.x - sunlight.x*drift;
                sea.airShadows[index+1] = root.position.z - sunlight.z*drift;
                sea.airShadows[index+2] = 1-shadowAltitude/1.6;
                sea.airShadows[index+3] = pose.heading;
            }
            if (!isAir(u) && hullIndex * 4 < sea.hulls.length) {
                const sub = u.model === 'sub';
                sea.beamScale[hullIndex] = sub ? .60 : 1;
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
                sea.styles[f] = displayLength(u); sea.styles[f+1] = sub ? opacity*.62 : holder.foam;
                sea.styles[f+2] = 1-hullDamage.progress;
                const {spray,power,clock} = holder.plume;
                power.value = game && !hullDamage.sinking && holder.ready ? swell.spray*(sub ? .55 : 1) : 0;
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
        if (resized) {
            renderer.setSize(w, h, false); camera.aspect = w/h; camera.updateProjectionMatrix();
        }
        const lens = detail === 'artwork' ? modelLens(lead.model) : detail === 'flag' ? flagLens(lead.model) : null;
        const modelScale = displayLength(lead)/MODELS[lead.model][2];
        const viewChanged = targetId !== viewId;
        if (viewChanged) {
            targetId = viewId; zoom = 1; pitch = detail ? .40 : .23;
            yaw = detail ? tracked.root.rotation.y+.46 : lead.side === 'red' ? .42 : -2.72;
            if (!detail && isAir(lead) && decks.has(lead.side) && (!game || onDeck(lead))) {
                // Start on the open side of the flight deck, clear of the carrier island.
                yaw = tracked.root.rotation.y + (lead.side === 'blue' ? Math.PI-.55 : .55);
                pitch = .49;
            }
            if (lens) {
                const [x,y,z] = lens.eye.map((v,i) => v-lens.aim[i]);
                yaw = tracked.root.rotation.y + Math.atan2(x,z);
                pitch = Math.atan2(y,Math.hypot(x,z));
            }
        }
        if (closeup?.id === id && !detail && !shot) {
            // Set the orbit once, then leave pan and zoom under player control.
            const side = closeup.across < 0 ? Math.PI : 0;
            if (timeline.aircraft) {
                yaw = -closeup.heading+side+.28;
                pitch = .53;
                zoom = closeup.fatal ? .68 : .55;
            } else {
                yaw = tracked.root.rotation.y+side+.19;
                const pitchByStrike = {bomb:.72,torpedo:.17,burst:.61};
                pitch = timeline.sinking ? .27 : pitchByStrike[closeup.airStrike] ??
                    (closeup.height > displayLength(lead)*.04 ? .57 : .23);
                zoom = timeline.sinking ? .74 : Math.max(.61,2.3*Math.abs(closeup.along)/displayLength(lead));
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
        // Airframes fit a narrower field than ships. Fit a pair in projection
        // once, instead of applying the portrait correction twice in a duel.
        let aspectFit = Math.max(1,(isAir(lead) && !detail ? .88 : 1.3)/camera.aspect);
        const orbitSpan = span * aspectFit;
        if (shot) {
            orbitCenter.copy(cursor);
            const age = time-shot.time, side = shot.across < 0 ? Math.PI : 0;
            const heading = tracked.root.rotation.y;
            zoom = 1;
            if (shot.kind === 'fleet') {
                const escort = holders.get(shot.target);
                if (escort?.root.visible) {
                    // Look along the formation with the flagship in the foreground.
                    separation.subVectors(escort.root.position,cursor);
                    cursor.addScaledVector(separation,Math.min(.18,14/Math.max(1,separation.length())));
                    yaw = -Math.PI/2-shot.bearing+.44-age*.035;
                } else yaw = heading+.6+age*.045;
                pitch = .29; zoom = 1.63;
            } else if (shot.kind === 'launch' || shot.kind === 'landing') {
                const sign = lead.side === 'red' ? 1 : -1;
                yaw = heading + (sign < 0 ? Math.PI : 0) - sign*(.48+age*.055);
                pitch = .35; zoom = .98;
            } else if (shot.kind === 'impact') {
                yaw = heading+side+.28-age*.052;
                pitch = shot.height > displayLength(lead)*.04 ? .53 : .22;
                cursor.set(shot.along*.76,Math.max(1,shot.height || 0),shot.across*.55);
                tracked.root.localToWorld(cursor);
                zoom = .61+age*.035;
            } else if (shot.kind === 'sink' || shot.kind === 'fall') {
                yaw = heading+side+.4-age*.07;
                pitch = shot.kind === 'sink' ? .28 : .42;
                zoom = shot.kind === 'sink' ? 1.15 : .88;
            } else {
                const duel = shot.kind === 'duel';
                yaw = -Math.PI/2-(shot.bearing ?? -heading)+(duel ? .42 : .25);
                pitch = shot.kind === 'dive' ? .41 : .20;
                const other = holders.get(shot.target);
                if (other?.ready && other.root.visible) {
                    separation.subVectors(other.root.position,cursor);
                    if (duel) {
                        // Fit both aircraft in the horizontal and vertical field of view.
                        // Once they separate, ease back onto the original subject.
                        const gap = separation.length(), t = clamp((67-gap)/33,0,1);
                        separation.multiplyScalar(.5*t*t*(3-2*t));
                        cursor.add(separation);
                        const {x,y,z} = separation;
                        const radial = x*Math.sin(yaw)+z*Math.cos(yaw);
                        const right = x*Math.cos(yaw)-z*Math.sin(yaw);
                        const up = y*Math.cos(pitch)-radial*Math.sin(pitch);
                        const depth = y*Math.sin(pitch)+radial*Math.cos(pitch);
                        span = Math.max(13*aspectFit,Math.abs(depth)+3.55*Math.max(
                            (Math.abs(right)+2.5)/camera.aspect, Math.abs(up)+2.5));
                        aspectFit = 1;
                    } else {
                        // Look over the approaching aircraft toward the ship. Keep the
                        // horizon and the aircraft in frame as it pulls away.
                        const gap = Math.hypot(separation.x,separation.z);
                        pitch = clamp(Math.atan2(-separation.y,gap)+.08,.16,.58);
                        const ahead = -separation.x*Math.sin(yaw)-separation.z*Math.cos(yaw);
                        cursor.addScaledVector(separation,clamp(ahead/24,0,1)*Math.min(.17,5/Math.max(1,gap)));
                        span = 18+8*clamp((36-gap)/30,0,1);
                    }
                }
            }
            // A manual takeover should start at the exact directed pose. Decay
            // only its framing offset, leaving the player's new orbit intact.
            handoff.subVectors(cursor,orbitCenter);
            handoffScale = span*aspectFit/orbitSpan;
        } else {
            if (lastDirected) handoffStart = now;
            if (viewChanged || reducedMotion.matches) handoffStart = -Infinity;
            const remaining = Math.max(0,1-(now-handoffStart)/360);
            if (remaining) {
                const weight = remaining*remaining*(3-2*remaining);
                cursor.addScaledVector(handoff,weight);
                span *= 1+(handoffScale-1)*weight;
            }
        }
        lastDirected = Boolean(shot);
        const distance = span * zoom * aspectFit;
        // More depth precision for closely layered deck markings and railings.
        const near = clamp(distance * .025, lens ? .007 : .20, 1.6);
        const fov = lens?.fov || 39;
        if (camera.near !== near || camera.fov !== fov) {
            camera.near = near; camera.fov = fov; camera.updateProjectionMatrix();
        }
        camera.position.set(cursor.x + distance*Math.sin(yaw)*Math.cos(pitch), cursor.y + distance*Math.sin(pitch),
            cursor.z + distance*Math.cos(yaw)*Math.cos(pitch)); camera.lookAt(cursor);
        fill.position.set(Math.sin(yaw+.5),.55,Math.cos(yaw+.5));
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
            if (holder.detail?.(holder.root.visible ? camera.position.distanceTo(holder.root.position) : Infinity, displayLength(unit))) {
                renderer.shadowMap.needsUpdate = true;
            }
        }
        setFlagTime(waterTime);
        bufferHeight.value = canvas.height;
        sea.surface.position.set(Math.round(cursor.x/4)*4,0,Math.round(cursor.z/4)*4);
        sea.dome.position.copy(camera.position); sea.time.value = waterTime;
        sea.trackCount.value = paintExchanges(game?.hits || [],time,sea.waterTracks,damagedHulls,(impacts,billboard) => {
            for (const {airframe,unit} of damagedPlanes) airframe.paint(unit,time,impacts,billboard);
        });
        paintSinking(wrecks,waterTime,leaks,crashes);
        renderer.render(scene, camera);
        return tracked.failed ? '模型加载失败，可返回海图继续对局。' : tracked.ready ? '' : '正在加载单位模型…';
    }
    return {render,fireSources,ready(id) { return holders.get(id)?.ready; },
        settled(id) { const holder = holders.get(id); return holder?.ready || holder?.failed; },
        stopInput() { input.abort(); clearHover(); },get yaw() { return yaw; }};
}
