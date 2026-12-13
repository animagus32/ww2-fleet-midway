import * as T from '../../runtime/vendor/fleet-three.mjs';
import {mistSprite} from './playback.js';
import {gunDeck} from './gun_deck.js';
import {makeImpact,splashMark} from './water_impact.js';
import {GUN_SMOKE_PUFFS,muzzlePuff,recoilAmount} from '../fleet-gun-cues.mjs';

// Feathered pockets of light overlap along the barrel axis. Their projected
// spacing changes with the camera, including a nearly circular end-on flash.
function fireTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 96;
  const ctx = canvas.getContext('2d');
  for (let i=0; i<11; i++) {
    const a = i*2.4, offset = i===0 ? 0 : 11 + 3*Math.sin(i);
    const x = 48 + Math.cos(a)*offset, y = 48 + Math.sin(a)*offset;
    const r = i===0 ? 36 : 17 + 4*Math.cos(3*i);
    const gradient = ctx.createRadialGradient(x,y,0,x,y,r);
    gradient.addColorStop(0, 'rgba(255,248,203,.95)');
    gradient.addColorStop(.30, 'rgba(255,218,118,.86)');
    gradient.addColorStop(.63, 'rgba(255,145,52,.55)');
    gradient.addColorStop(.85, 'rgba(231,83,30,.19)');
    gradient.addColorStop(1, 'rgba(183,64,23,0)');
    ctx.fillStyle = gradient;
    ctx.fillRect(x-r,y-r,2*r,2*r);
  }
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  return map;
}

export function gunDisplay(scene, reduced) {
  const tip = new T.Vector3(), direction = new T.Vector3();
  const pool = [];
  const waterScene = new T.Scene();
  scene.add(waterScene);
  let glowMap;
  const light = new T.PointLight(0xffbd76, 0);
  scene.add(light);
  let last = -Infinity, preview, waterClock=0, seaVisible=true;
  let recoil;

  function createBurst() {
    const group = new T.Group();
    glowMap ??= fireTexture();
    const flame = Array.from({length:6}, () => new T.Sprite(new T.SpriteMaterial({
      map:glowMap, transparent:true, depthWrite:false, toneMapped:false, blending:T.AdditiveBlending
    })));
    const clouds = Array.from({length:GUN_SMOKE_PUFFS}, (_,i) => {
      const puff = mistSprite(i%3 ? 0x827970 : 0x5b5754);
      puff.material.rotation = i*2.40;
      return puff;
    });
    group.add(...flame,...clouds);
    scene.add(group);
    return {group, flame, clouds, impact:makeImpact(waterScene)};
  }

  function tick(now,clock=waterClock,water=seaVisible) {
    waterClock=clock;seaVisible=water;
    const movingBarrel = Boolean(recoil);
    if (recoil) {
      recoil.value = recoilAmount((now-last)/1000);
      if (recoil.value===0) recoil=null;
    }
    light.intensity = 0;
    preview=null;
    let incoming;
    for (const shot of pool) {
      if (!shot.group.visible) continue;
      const {group, flame, clouds, size} = shot;
      const t = shot.age = Math.max(0,(now-shot.started)/1000);
      shot.impact.update(t,shot.travel(),clock,water);
      if (shot.onSplash && t>=shot.impact.arrival) {
        const notify=shot.onSplash;shot.onSplash=null;
        if (water && t<shot.impact.duration) notify(shot.impact.position);
      }
      if (t >= shot.impact.duration) { group.visible = false; continue; }
      if (shot.impact.previewReady) {
        if (t>=shot.impact.arrival) {
          if (!preview||shot.started>preview.started) preview=shot;
        } else if (!incoming||shot.started>incoming.started) incoming=shot;
      }
      // Smoke is released into the scene. The hull slides ahead of its plume.
      group.position.x = shot.origin.x - shot.travel();
      const glow = Math.max(0,1-t/.18);
      for (const [i, ember] of flame.entries()) {
        ember.visible = glow > 0;
        if (!ember.visible) continue;
        const fraction = i/(flame.length-1);
        const length = (.14 + fraction*2.25)*size;
        const spread = Math.sin(fraction*Math.PI);
        ember.position.copy(shot.direction).multiplyScalar(length*(1.23-.23*glow));
        ember.position.y += Math.sin(i*4.7+shot.twist)*spread*.19*size;
        ember.position.z += Math.cos(i*2.4+shot.twist)*spread*.17*size;
        ember.scale.setScalar(size*(.59 + spread*.93 + .17*glow)*(1-.42*fraction));
        ember.material.rotation = shot.twist+i*1.23;
        ember.material.opacity = glow*(reduced?.55:.97)*(1-.55*fraction);
      }
      if (glow > 0) {
        const strength = glow*glow*34*size*size*(reduced?.24:1);
        if (strength > light.intensity) {
          light.position.copy(group.position).addScaledVector(shot.direction,size*.65);
          light.intensity = strength;
          light.distance = 7*size;
        }
      }
      for (const [i,puff] of clouds.entries()) {
        const cloud = muzzlePuff(t,i,size,shot.twist);
        puff.visible=Boolean(cloud);
        if (!cloud) continue;
        puff.position.copy(shot.direction).multiplyScalar(cloud.reach);
        puff.position.x += cloud.x; puff.position.y += cloud.y; puff.position.z += cloud.z;
        puff.scale.set(cloud.diameter*1.25,cloud.diameter,1);
        puff.material.opacity = cloud.opacity;
        puff.material.rotation = cloud.rotation;
      }
    }
    preview??=incoming;
    return movingBarrel;
  }

  function fire(hull, gun, localPoint, origin, onSplash) {
    const now = performance.now();
    if (now-last < 360) return false;
    last = now;
    const muzzle = gun.tips.reduce((best,p) =>
      p.distanceToSquared(localPoint)<best.distanceToSquared(localPoint) ? p : best);
    if (recoil) recoil.value=0;
    recoil=gunDeck(hull,hull.name).stroke(gun,muzzle);
    hull.localToWorld(tip.copy(muzzle));
    direction.copy(gun.direction).transformDirection(hull.matrixWorld);
    let shot=pool.find(s=>!s.group.visible||(now-s.started)/1000>=s.impact.duration);
    if (!shot) { shot=createBurst(); pool.push(shot); }
    shot.size = gun.size; shot.started = now; shot.twist = Math.random()*Math.PI*2;
    shot.hull=hull;shot.gun=gun;shot.onSplash=onSplash;
    shot.origin = tip.clone(); shot.direction = direction.clone();
    const start = origin();
    shot.impact.begin(tip,splashMark(hull,muzzle,gun.direction),start,gun.size);
    shot.travel = () => origin()-start;
    shot.group.position.copy(tip); shot.group.visible = true;
    tick(now);
    return shot;
  }

  function clear() {
    last = -Infinity;
    if (recoil) {recoil.value=0;recoil=null;}
    preview=null;
    for (const shot of pool) { shot.group.visible = shot.impact.root.visible = false; shot.travel = shot.onSplash = null; }
    light.intensity = 0;
  }
  return {tick,fire,clear,waterScene,
    get active(){return pool.some(shot=>shot.group.visible);},
    get preview(){return preview?.impact??null;}};
}
