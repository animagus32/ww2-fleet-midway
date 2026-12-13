// The hit is resolved on the visible model. All positions below are local to the
// exhibited hull, so the sockets follow its pitch and heave at any playback time.
import {Box3, BufferGeometry, Group, Matrix4, MeshDepthMaterial, RGBADepthPacking, Vector3} from '../../runtime/vendor/fleet-three.mjs';
import {SWIVELS,idleSwivel} from '../fleet-swivels.mjs';
import {BARREL_CONTACT,barrelTravel} from '../fleet-gun-cues.mjs';

const decks = new WeakMap();
const v = (x, y, z) => new Vector3(x, y, z);
const names = {turret:'主炮塔', casemate:'舷侧炮廓', sponson:'舷侧炮座', gallery:'舷侧机炮', light:'甲板机炮'};

function readTaggedGuns(hull, model, rigs, pieces) {
  const inverse = hull.matrixWorld.clone().invert(), frame = new Matrix4();
  const groups = rigs.map(() => []);
  hull.traverse(mesh => {
    const labels = mesh.geometry?.attributes._swivel;
    if (!labels) return;
    const position = mesh.geometry.attributes.position;
    frame.multiplyMatrices(inverse, mesh.matrixWorld);
    let moves = false;
    for (let i = 0; i < labels.count; i++) {
      const index = labels.getX(i) - 1;
      if (index >= 0 && rigs[index].name !== 'bank') {
        groups[index].push(new Vector3().fromBufferAttribute(position, i).applyMatrix4(frame));
        moves = true;
      }
    }
    if (moves) pieces.push(mesh);
  });
  return groups.map((points, index) => {
    if (!points.length) return null;
    const rig = rigs[index], forward = v(Math.cos(rig.rest), 0, -Math.sin(rig.rest));
    const across = v(-forward.z, 0, forward.x);
    const end = points.reduce((max, p) => Math.max(max, p.dot(forward)), -Infinity);
    // End rings from adjacent barrels are separated across the face of the turret.
    const rim = points.filter(p => end - p.dot(forward) < .075).sort((a,b) => a.dot(across) - b.dot(across));
    const rings = [];
    for (const point of rim) {
      const last = rings.at(-1);
      if (!last || point.dot(across) - last.edge > .14) rings.push({sum:new Vector3(), count:0});
      const ring = rings.at(-1);
      ring.sum.add(point); ring.count++; ring.edge = point.dot(across);
    }
    const tips = rings.map(r => r.sum.divideScalar(r.count));
    const bounds = new Box3().setFromPoints(points);
    const center = v(rig.x, (bounds.min.y + bounds.max.y) / 2, -rig.port);
    const lift = {light:.74, gallery:.23, sponson:.32, casemate:.05, turret:model==='haruna'?.053:.17};
    const direction = forward.clone(); direction.y = lift[rig.name]; direction.normalize();
    const size = Math.max(.7, Math.min(4.8, (end - center.dot(forward)) * .32));
    return {name:names[rig.name], center, tips, direction, size, rig};
  });
}

// Only the sleeve along the selected barrel slides back. Work in each
// compressed primitive's native coordinates and keep the cached GLB untouched.
function barrelStroke(hull, pieces) {
  const stroke = {value:0};
  const frames = pieces.map(mesh => {
    const frame = mesh.matrixWorld.clone().invert().multiply(hull.matrixWorld);
    const tip = {value:new Vector3()}, axis = {value:new Vector3()}, extent = {value:new Vector3()};
    function bind(source) {
      const material = source.clone();
      material.customProgramCacheKey = () => source.customProgramCacheKey()+'/exhibit-sleeve';
      material.onBeforeCompile = (shader, renderer) => {
        source.onBeforeCompile(shader, renderer);
        Object.assign(shader.uniforms,{barrelTip:tip, barrelAxis:axis, barrelExtent:extent, barrelStroke:stroke});
        shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>
uniform vec3 barrelTip, barrelAxis, barrelExtent;
uniform float barrelStroke;`).replace('#include <begin_vertex>', `#include <begin_vertex>
if (barrelStroke > 0.) {
  vec3 rel = position - barrelTip;
  float back = -dot(rel, barrelAxis);
  float radius = length(rel + back*barrelAxis);
  if (back >= -barrelExtent.y && radius < barrelExtent.y) {
    float travel = 1. - smoothstep(${BARREL_CONTACT[0]}*barrelExtent.x,${BARREL_CONTACT[1]}*barrelExtent.x,back);
    transformed -= barrelAxis * (barrelStroke * travel * barrelExtent.z);
  }
}`);
      };
      return material;
    }
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(bind) : bind(mesh.material);
    mesh.customDepthMaterial = bind(new MeshDepthMaterial({depthPacking:RGBADepthPacking}));
    return {frame,tip,axis,extent};
  });
  return (gun, muzzle) => {
    const length = muzzle.distanceTo(gun.center);
    // On a multiple mount, the neighbouring barrel remains at rest.
    const width = Math.min(.15 * gun.size,
      ...gun.tips.filter(p => p!==muzzle).map(other => .43*other.distanceTo(muzzle)));
    for (const {frame,tip,axis,extent} of frames) {
      tip.value.copy(muzzle).applyMatrix4(frame);
      axis.value.copy(muzzle).add(gun.direction).applyMatrix4(frame).sub(tip.value);
      const scale = axis.value.length();
      axis.value.normalize();
      extent.value.set(length,width,barrelTravel(length)).multiplyScalar(scale);
    }
    return stroke;
  };
}

// Carried by a named, merged gallery mesh rather than the vertex labels of
// the other hulls. These rows follow platforms() in tools/blender/akagi/yorktown.py.
function yorktownGuns() {
  const guns = [];
  function station(center, start, tips, halfWidth, size, name, sideShields=false) {
    const bounds = new Box3().setFromPoints([center.clone().sub(v(halfWidth,.65,halfWidth)),
      center.clone().add(v(halfWidth,.4,halfWidth)), ...tips]).expandByScalar(.10);
    const direction = tips[0].clone().sub(start).normalize();
    // The longitudinal mounts sweep towards open water from their stowed position.
    const limit = Math.PI / 6;
    const offset = Math.abs(direction.z)<.01 ? -Math.sign(center.z)*limit*.68 : 0;
    guns.push({center, tips, bounds, size, name, direction, sideShields, rig:{limit,offset}});
  }
  for (const side of [1,-1]) { // glTF +Z is starboard.
    for (const [x, width] of [[85,12.51],[77,12.51],[-91,12.06],[-98,12.06]]) {
      const z = side * width;
      station(v(x,15.52,z), v(x+.39,15.56,z), [v(x+2.55,15.88,z)], .63, 1.28, '舷侧舰炮');
    }
    for (const [x, width] of [[-53,13.095],[-50,13.24],[-47,13.385],[-44,13.53],
                               [56,14.197],[58.8,14.05],[61.6,13.903],[64.4,13.756]]) {
      const z = side * width;
      station(v(x,16.30,z), v(x-.25,16.35,z), [v(x+.52,16.89,z+side*.70)], .36, .72, '舷侧机炮', true);
    }
  }
  for (const x of [-16.92,-11.22,36.55,41.88]) {
    const zs = [-.285,-.095,.095,.285].map(offset => 14.91 + offset);
    station(v(x,17.65,14.91), v(x+.35,17.68,zs[0]), zs.map(z => v(x+1.52,18.27,z)), .55, .87, '舰岛旁机炮');
  }
  return guns;
}

// Split only the triangle indices. Each rigid part keeps the original compressed
// vertices, surface finish and recoil shader, and Three can pick its posed mesh.
function bindGunTurns(hull, guns, pieces, featured, fixedHit) {
  const stroke = barrelStroke(hull,pieces);
  const owners = new Map(), rest = new Map();
  for (const gun of guns) {
    if (!gun) continue;
    const pivot = new Group();
    pivot.position.copy(gun.center);
    hull.add(pivot);
    rest.set(gun,{pivot, tips:gun.tips.map(tip=>tip.clone()), direction:gun.direction.clone(), center:gun.center});
  }
  const inverse = hull.matrixWorld.clone().invert(), point = new Vector3();
  for (const mesh of pieces) {
    const source = mesh.geometry, position = source.attributes.position;
    const frame = new Matrix4().multiplyMatrices(inverse,mesh.matrixWorld);
    const labels = source.attributes._swivel;
    // Yorktown's gallery is one merged mesh. Keep the lockers, platform rails
    // and circular pedestals in place below the moving shields and barrels.
    const stations = labels ? null : Array.from({length:position.count}, (_,i)=>{
      point.fromBufferAttribute(position,i).applyMatrix4(frame);
      return guns.find(gun=>gun.bounds.containsPoint(point) &&
        (mesh.material.name.endsWith('Frame grey') ||
         mesh.material.name.endsWith('Shadow steel') && point.y>gun.center.y-.12 ||
         mesh.material.name.endsWith('Vertical blue') && gun.sideShields));
    });
    const batches = new Map();
    for (let i=0; i<source.index.count; i+=3) {
      const a=source.index.getX(i), b=source.index.getX(i+1), c=source.index.getX(i+2);
      let gun;
      if (labels) gun=guns[labels.getX(a)-1];
      else if (stations[a]===stations[b] && stations[a]===stations[c]) gun=stations[a];
      gun??=null;
      if (!batches.has(gun)) batches.set(gun,[]);
      batches.get(gun).push(a,b,c);
    }
    if (batches.size===1 && batches.has(null)) continue;
    if (!batches.has(null)) mesh.visible=false;
    for (const [gun,indices] of batches) {
      const geometry=new BufferGeometry();
      geometry.attributes={...source.attributes};
      geometry.setIndex(indices);
      if (!gun) {
        geometry.boundingBox=source.boundingBox;
        geometry.boundingSphere=source.boundingSphere;
        mesh.geometry=geometry;
        continue;
      }
      geometry.boundingBox=new Box3();
      for (const index of indices) geometry.boundingBox.expandByPoint(point.fromBufferAttribute(position,index));
      if (!source.boundingSphere) source.computeBoundingSphere();
      geometry.boundingSphere=geometry.boundingBox.getBoundingSphere(source.boundingSphere.clone());
      const part=mesh.clone(false), {pivot}=rest.get(gun);
      part.geometry=geometry;
      part.customDepthMaterial=mesh.customDepthMaterial;
      part.visible=true;
      part.matrix.makeTranslation(-gun.center.x,-gun.center.y,-gun.center.z).multiply(frame);
      part.matrixAutoUpdate=false;
      pivot.add(part);
      owners.set(part,gun);
    }
  }
  return {featured, hit:(hit,local)=>owners.get(hit.object)??fixedHit?.(hit,local),
    update(time) {
      for (const [i,gun] of guns.entries()) {
        if (!gun) continue;
        const {pivot,tips,direction}=rest.get(gun);
        pivot.rotation.y=gun.rig.offset+idleSwivel(gun.rig,i,time);
        gun.direction.copy(direction).applyQuaternion(pivot.quaternion);
        gun.tips.forEach((tip,j)=>tip.copy(tips[j]).sub(gun.center).applyQuaternion(pivot.quaternion).add(gun.center));
      }
    },
    stroke(gun,muzzle) {
      const home=rest.get(gun);
      return stroke(home,home.tips[gun.tips.indexOf(muzzle)]);
    }
  };
}

export function gunDeck(hull, id) {
  if (decks.has(hull)) return decks.get(hull);
  const model = id === 'carrier' ? 'ship' : id;
  const rigs = SWIVELS[model];
  const pieces = [];
  let deck = null;
  if (rigs) {
    hull.updateWorldMatrix(true, true);
    const guns = readTaggedGuns(hull, model, rigs, pieces);
    const preferred = rigs.findIndex(r => model === 'ship' ? r.name === 'casemate' && r.port < 0 : r.name === 'turret');
    if (guns[preferred]) deck = bindGunTurns(hull,guns,pieces,guns[preferred]);
  } else if (id === 'yorktown') {
    let gallery;
    hull.traverse(node => {
      if (node.userData.name?.startsWith('CV-5 | gallery positions')) gallery = node;
    });
    if (gallery) {
      const guns = yorktownGuns();
      hull.updateWorldMatrix(true,true);
      gallery.traverse(node => { if (node.isMesh) pieces.push(node); });
      const fixedHit = (hit,local) => pieces.includes(hit.object) && local
        ? guns.find(gun=>gun.bounds.containsPoint(local)) : undefined;
      deck = bindGunTurns(hull,guns,pieces,guns.at(-1),fixedHit);
    }
  }
  decks.set(hull, deck);
  return deck;
}

export function gunLens(gun) {
  const tip = gun.tips[0], aim = gun.center.clone().lerp(tip,.30);
  const size = Math.max(4.1, gun.center.distanceTo(tip));
  const side = Math.sign(gun.center.z) || 1;
  const eye = aim.clone().add(v(.85*size, .64*size, side*2.28*size));
  return {eye:eye.toArray(), aim:aim.toArray(), fov:37, shadow:size*1.5,
    title:gun.name, desc:'播放时，炮塔会缓慢转向。点击炮座或炮管即可开炮，镜头会跟随炮弹到落水点，再回到这个炮位。'};
}
