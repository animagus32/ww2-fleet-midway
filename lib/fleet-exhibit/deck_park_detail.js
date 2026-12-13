import {BufferAttribute, BufferGeometry, Vector3} from '../../runtime/vendor/fleet-three.mjs';

// A grid cell measured in aircraft metres, including quantized GLB node scale.
// Only adjacent vertices may collapse. Keep open edges (including UV islands
// and boundaries between paint primitives) in place so they still meet.
const cellSize = .16;

function* distantGeometry(source, transform) {
  const index = source.index;
  if (!index || index.count < 4500 || source.groups.length ||
      source.drawRange.start || source.drawRange.count < index.count) return source;
  const positions = source.attributes.position, count = positions.count;
  const cells = new Float64Array(count), parents = new Uint32Array(count);
  const rim = new Uint32Array(count);
  if (!source.boundingBox) source.computeBoundingBox();
  const {min, max} = source.boundingBox;
  const e = transform.elements;
  const sx = Math.hypot(e[0], e[1], e[2]) / cellSize;
  const sy = Math.hypot(e[4], e[5], e[6]) / cellSize;
  const sz = Math.hypot(e[8], e[9], e[10]) / cellSize;
  const width = 1 + Math.floor((max.x - min.x) * sx);
  const height = 1 + Math.floor((max.y - min.y) * sy);
  for (let i = 0; i < count; i++) {
    if (i && i % 2048 === 0) yield;
    const x = Math.floor((positions.getX(i) - min.x) * sx);
    const y = Math.floor((positions.getY(i) - min.y) * sy);
    const z = Math.floor((positions.getZ(i) - min.z) * sz);
    cells[i] = x + width * (y + height * z);
    parents[i] = i;
  }
  const indices = index.array;
  // Within a closed fan every neighbour occurs twice and cancels. The two
  // endpoints of an open fan differ, so its central vertex stays fixed.
  for (let i = 0; i < indices.length; i += 3) {
    if (i && i % 6144 === 0) yield;
    const a = indices[i], b = indices[i + 1], c = indices[i + 2];
    rim[a] ^= b ^ c;
    rim[b] ^= c ^ a;
    rim[c] ^= a ^ b;
  }
  function root(i) {
    while (i !== parents[i]) {
      parents[i] = parents[parents[i]];
      i = parents[i];
    }
    return i;
  }
  function join(a, b) {
    if (cells[a] !== cells[b]) return;
    a = root(a);
    b = root(b);
    if (a === b || (rim[a] && rim[b])) return;
    if (rim[b]) parents[a] = b;
    else parents[b] = a;
  }
  for (let i = 0; i < indices.length; i += 3) {
    if (i && i % 6144 === 0) yield;
    const a = indices[i], b = indices[i + 1], c = indices[i + 2];
    join(a,b); join(b,c); join(c,a);
  }
  for (let i = 0; i < count; i++) {
    if (i && i % 2048 === 0) yield;
    parents[i] = root(i);
  }
  const kept = new indices.constructor(indices.length);
  let length = 0;
  for (let i = 0; i < indices.length; i += 3) {
    if (i && i % 6144 === 0) yield;
    const a = parents[indices[i]], b = parents[indices[i + 1]], c = parents[indices[i + 2]];
    if (a === b || a === c || b === c) continue;
    kept[length++] = a;
    kept[length++] = b;
    kept[length++] = c;
  }
  if (!length || length === indices.length) return source;
  const geometry = new BufferGeometry();
  geometry.attributes = source.attributes;
  geometry.morphAttributes = source.morphAttributes;
  geometry.morphTargetsRelative = source.morphTargetsRelative;
  geometry.boundingBox = source.boundingBox;
  geometry.boundingSphere = source.boundingSphere;
  geometry.setIndex(new BufferAttribute(kept.slice(0,length), 1));
  return geometry;
}

export function parkedDetail(hull, slots, parts) {
  const point = new Vector3();
  let full = true, unfinished = 0, building;
  return (lens, pixelHeight) => {
    hull.updateWorldMatrix(true,false);
    lens.updateWorldMatrix(true,false);
    const scale = hull.matrixWorld.getMaxScaleOnAxis(), projection = lens.projectionMatrix.elements;
    let depth = 1;
    if (!lens.isOrthographicCamera) {
      depth = Infinity;
      // A nine-metre sphere contains the full wingspan and tail of every
      // parked type. Offscreen bays need not force the whole row into close-up.
      const radius = 9 * scale;
      const marginX = radius * Math.hypot(projection[0],1 + Math.abs(projection[8]));
      const marginY = radius * Math.hypot(projection[5],1 + Math.abs(projection[9]));
      for (const slot of slots) {
        if (slot.used) continue;
        point.copy(slot.home).applyMatrix4(hull.matrixWorld).applyMatrix4(lens.matrixWorldInverse);
        if (-point.z + radius <= lens.near ||
            Math.abs(projection[0] * point.x + projection[8] * point.z) > -point.z + marginX ||
            Math.abs(projection[5] * point.y + projection[9] * point.z) > -point.z + marginY) continue;
        depth = Math.min(depth, Math.max(lens.near, -point.z - radius));
      }
    }
    const cellPixels = cellSize * scale * pixelHeight * .5 * projection[5] / depth;
    const next = cellPixels > (full ? 1 : 1.3);
    let changed = false;
    if (next !== full) {
      for (const part of parts) {
        const geometry = next ? part.original : part.far || part.original;
        if (geometry !== part.mesh.geometry) {
          part.mesh.geometry = geometry;
          changed = true;
        }
      }
    }
    full = next;
    // Spread initial index construction over distant views. A close-up uses
    // the original geometry immediately, even halfway through processing a row.
    if (!full && unfinished < parts.length) {
      const end = performance.now() + 1.5;
      do {
        const part = parts[unfinished];
        building ??= distantGeometry(part.original,part.frame);
        const step = building.next();
        if (step.done) {
          part.far = step.value;
          if (part.far !== part.original) {
            part.mesh.geometry = part.far;
            changed = true;
          }
          building = null;
          unfinished++;
        }
      } while (unfinished < parts.length && performance.now() < end);
    }
    return changed;
  };
}
