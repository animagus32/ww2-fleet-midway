import test from 'node:test';
import assert from 'node:assert/strict';
import {
  Group, InstancedMesh, Matrix4, MeshBasicMaterial, OrthographicCamera,
  PerspectiveCamera, PlaneGeometry, Raycaster, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {parkedDetail} from '../lib/fleet-exhibit/deck_park_detail.js';

test('distant parked geometry keeps the painted edges, morphs and selectable instances', () => {
  const hull = new Group(), original = new PlaneGeometry(6,4,96,64);
  original.morphAttributes.position = [original.attributes.position.clone()];
  const mesh = new InstancedMesh(original,new MeshBasicMaterial(),2);
  const positions = original.attributes.position;
  const slots = [-5,5].map(x => ({home:new Vector3(x,0,0)}));
  slots.forEach((slot,i) => mesh.setMatrixAt(i,new Matrix4().makeTranslation(slot.home.x,0,0)));
  const matrices = mesh.instanceMatrix.array.slice();
  hull.add(mesh);
  const update = parkedDetail(hull,slots,[{mesh,original,frame:new Matrix4()}]);
  const lens = new PerspectiveCamera(36,1,.1,5000);
  lens.position.z = 500;
  for (let i = 0; i < 500 && mesh.geometry === original; i++) update(lens,740);
  const far = mesh.geometry;
  assert.ok(far.index.count < original.index.count * .5);
  assert.equal(far.attributes,original.attributes);
  assert.equal(far.morphAttributes,original.morphAttributes);
  const retained = new Set(far.index.array);
  for (let i = 0; i < positions.count; i++) {
    if (Math.abs(positions.getX(i)) === 3 || Math.abs(positions.getY(i)) === 2) assert.ok(retained.has(i));
  }
  const ray = new Raycaster(new Vector3(5.13,.12,12),new Vector3(0,0,-1));
  assert.equal(ray.intersectObject(mesh)[0].instanceId,1);
  assert.equal(update(lens,740),false);
  lens.position.z = 6;
  assert.ok(update(lens,740));
  assert.equal(mesh.geometry,original);
  assert.deepEqual(mesh.instanceMatrix.array,matrices);
  const ortho = new OrthographicCamera(-200,200,200,-200,.1,1000);
  assert.ok(update(ortho,740));
  assert.equal(mesh.geometry,far);
  ortho.zoom = 10;
  ortho.updateProjectionMatrix();
  assert.ok(update(ortho,740));
  assert.equal(mesh.geometry,original);
});
