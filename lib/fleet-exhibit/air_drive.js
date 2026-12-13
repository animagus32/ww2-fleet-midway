import * as T from '../../runtime/vendor/fleet-three.mjs';

const axis = new T.Vector3(1, 0, 0);
const rotation = new T.Quaternion();
const bladeMaterials = new WeakMap();
const diskMaterials = new Map();
let diskGeometry;

function bladeMaterial(source, deck) {
  const key = deck ? 'deck' : 'flight';
  if (!bladeMaterials.has(source)) bladeMaterials.set(source, {});
  const cache = bladeMaterials.get(source);
  if (!cache[key]) {
    const material = source.clone();
    material.transparent = true;
    material.opacity = deck ? .60 : .46;
    material.depthWrite = false;
    material.side = T.DoubleSide;
    material.forceSinglePass = true;
    material.roughness = .56;
    cache[key] = material;
  }
  return cache[key];
}

function stoppedBlade(source) {
  if (!source.transparent) return source;
  const cache = bladeMaterials.get(source);
  if (!cache.stopped) {
    cache.stopped = source.clone();
    cache.stopped.transparent = false;
    cache.stopped.opacity = 1;
    cache.stopped.depthWrite = true;
  }
  return cache.stopped;
}

function exposureDisk(japanese, deck) {
  if (!diskGeometry) {
    const radius = [.235,.40,.65,1.04,1.28,1.415,1.495];
    const alpha = [.016,.056,.084,.088,.070,.040,.005];
    const positions = [], colors = [], indices = [];
    for (let row=0; row<radius.length; row++) {
      for (let i=0; i<96; i++) {
        const angle = i*2*Math.PI/96;
        positions.push(-.010, radius[row]*Math.cos(angle), radius[row]*Math.sin(angle));
        colors.push(1, 1, 1, alpha[row]);
        if (!row) continue;
        const a = (row-1)*96+i, b = (row-1)*96+(i+1)%96;
        indices.push(a,a+96,b+96, a,b+96,b);
      }
    }
    for (let blade=0; blade<3; blade++) {
      const offset = positions.length/3;
      const r = [.27,.64,1.15,1.43,1.485];
      const skew = [0,.035,.064,.058,.029];
      const strength = [.008,.035,.070,.105,.12,.13,.13];
      for (let row=0; row<r.length; row++) {
        for (let j=0; j<7; j++) {
          // Blender Z-up becomes glTF Y-up. A local shaft-frame angle a
          // transforms from (r*cos(a),r*sin(a)) into (r*sin(a),-r*cos(a)).
          const a = .19+blade*2*Math.PI/3-.43+skew[row]+j*.065;
          positions.push(-.013,r[row]*Math.sin(a),-r[row]*Math.cos(a));
          colors.push(1,1,1,strength[j]);
          if (row && j) {
            const i=offset+row*7+j;
            indices.push(i-8,i-1,i,i-8,i,i-7);
          }
        }
      }
    }
    diskGeometry = new T.BufferGeometry();
    diskGeometry.setAttribute('position', new T.Float32BufferAttribute(positions,3));
    diskGeometry.setAttribute('color', new T.Float32BufferAttribute(colors,4));
    diskGeometry.setIndex(indices);
  }
  const key = (japanese?'jp':'us') + (deck?'idle':'flight');
  if (!diskMaterials.has(key)) {
    diskMaterials.set(key, new T.MeshBasicMaterial({
      color: japanese ? 0x877b6b : 0x393b3c, side: T.DoubleSide, vertexColors:true,
      transparent:true, opacity: deck ? .7 : 1, depthWrite:false, forceSinglePass:true
    }));
  }
  const disk = new T.Mesh(diskGeometry, diskMaterials.get(key));
  disk.name = 'Shutter exposure';
  disk.renderOrder = 1;
  return disk;
}

function detachParkedBlades(stage, shafts) {
  const branch = stage.getObjectByName('deck_park_original_three_blade_batch');
  if (!branch || branch.userData.detachedBlades) return;
  let batch;
  branch.traverse(o => { if (o.isInstancedMesh && o.count===14) batch=o; });
  if (!batch) throw new Error('Missing the original fourteen parked propellers');
  stage.updateWorldMatrix(true,true);
  batch.geometry.computeBoundingBox();
  const middle=batch.geometry.boundingBox.getCenter(new T.Vector3());
  const local=new T.Matrix4(), world=new T.Matrix4(), indices=new Set();
  for (const shaft of shafts.filter(s=>s.name.startsWith('air_drive_deck_jp'))) {
    const pivot=shaft.getWorldPosition(new T.Vector3());
    let best=-1, distance=Infinity;
    for (let i=0; i<batch.count; i++) {
      batch.getMatrixAt(i,local);
      world.multiplyMatrices(batch.matrixWorld,local);
      const d=middle.clone().applyMatrix4(world).distanceTo(pivot);
      if (d<distance) { best=i;distance=d; }
    }
    if (best<0 || distance>1.3 || indices.has(best)) throw new Error('Parked rotor is off its shaft');
    indices.add(best);
    batch.getMatrixAt(best,local);
    const blade=new T.Mesh(batch.geometry,batch.material);
    blade.matrixAutoUpdate=false;
    blade.matrix.copy(shaft.matrixWorld).invert().multiply(batch.matrixWorld).multiply(local);
    shaft.add(blade);
  }
  let next=0;
  for (let i=0; i<batch.count; i++) {
    if (indices.has(i)) continue;
    if (next!==i) {
      batch.getMatrixAt(i,local);
      batch.setMatrixAt(next,local);
    }
    next++;
  }
  batch.count=next;
  batch.instanceMatrix.needsUpdate=true;
  branch.userData.detachedBlades=true;
}

// Call once per finished stage, after model cloning. Time is absolute seconds;
// calling with the same time leaves the aircraft stationary, including after a scrub.
export function bindAirDrive(stage, {includeDeck=true} = {}) {
  const shafts = [];
  stage.traverse(node => {
    if (!includeDeck && node.name.startsWith('air_drive_deck')) return;
    if (node.name === 'Propeller' || node.name.startsWith('air_drive_')) shafts.push(node);
  });
  if (includeDeck) detachParkedBlades(stage,shafts);
  const parts = shafts.map((shaft,i) => {
    const deck = shaft.name.startsWith('air_drive_deck');
    const japanese = shaft.name.includes('_jp_');
    const blades = [];
    shaft.traverse(item => {
      if (!item.isMesh || item.name==='Shutter exposure') return;
      const source = item.material;
      if (/shutter exposure/i.test(source.name)) {
        item.visible = false;
      } else if (/blade enamel|safety yellow|warm metal/.test(source.name)) {
        const moving = bladeMaterial(source, deck);
        blades.push({item, moving, still:stoppedBlade(source)});
        item.material = moving;
        item.castShadow = false;
        item.renderOrder = 2;
      }
    });
    const disk = shaft.getObjectByName('Shutter exposure') || exposureDisk(japanese,deck);
    if (!disk.parent) shaft.add(disk);
    const variation = [...shaft.name].reduce((n,c) => n + c.charCodeAt(0),0)%19/45;
    return {shaft, disk, blades, base:shaft.quaternion.clone(), speed:(deck ? 4.45 : 2.42)+variation, phase:i*.51};
  });
  let previousMotion = true;
  return (seconds, moving = true) => {
    for (const part of parts) {
      if (moving !== previousMotion) {
        part.disk.visible = moving;
        for (const blade of part.blades) {
          blade.item.material = moving ? blade.moving : blade.still;
          blade.item.renderOrder = moving ? 2 : 0;
          blade.item.castShadow = !moving;
        }
      }
      rotation.setFromAxisAngle(axis, part.phase + part.speed*seconds);
      part.shaft.quaternion.copy(part.base).multiply(rotation);
    }
    previousMotion = moving;
  };
}

