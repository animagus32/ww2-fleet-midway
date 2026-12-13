import {mockImages} from './fleet-images.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {GLTFLoader, Group, PerspectiveCamera, Raycaster, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {SHIP_MOUNTS} from '../lib/fleet-mounts.mjs';
import {clearYorktownPark} from '../lib/fleet-deck-view.mjs';
import {gunDeck} from '../lib/fleet-exhibit/gun_deck.js';
import {bindAirDrive} from '../lib/fleet-exhibit/air_drive.js';

async function template(key) {
  const data = await readFile(new URL('../runtime/fleet/'+key+'.glb',import.meta.url));
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  return (await loader.parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'')).scene;
}

test('formation watch batches retain every face, its material and its position when zooming', async t => {
  mockImages(t);
  const {addWatch}=await import('../lib/fleet-exhibit/playback.js');
  const [watch,portraits,distant,stations]=await Promise.all(
    ['watch','portrait','exhibit/watch-distance','exhibit/watch-stations'].map(template));
  const {watchRoster}=JSON.parse(await readFile(new URL('../runtime/fleet/exhibit.json',import.meta.url)));
  const carrier=new Group(), escort=new Group(), lens=new PerspectiveCamera(36,1.5,.05,30000);
  const crew=watchRoster.carrier;
  const arms=addWatch(carrier,'carrier',watch,crew,portraits,distant,stations);
  addWatch(escort,'haruna',watch,watchRoster.haruna,portraits,distant,stations);
  escort.position.z=-600;escort.updateMatrixWorld(true);
  const focus=carrier.getObjectByName('portrait__senior');
  assert.equal(carrier.getObjectByName('portrait__eyes').count,crew.length);
  assert.equal(focus.count+carrier.getObjectByName('portrait__junior').count,crew.length);
  const matrices=focus.instanceMatrix.array.slice();
  const full=portraits.getObjectByName(focus.name),low=distant.getObjectByName(focus.name);
  lens.position.z=350;lens.updateMatrixWorld(true);
  assert.ok(carrier.userData.updateWatchDetail(lens,740));
  assert.equal(focus.geometry,low.geometry);
  assert.ok(low.geometry.index.count < full.geometry.index.count*.05);
  assert.equal(focus.material,full.material);
  const fixed=carrier.getObjectByName('jp_radio').parent,merged=carrier.getObjectByName('station__carrier');
  assert.ok(merged.visible&&!fixed.visible);
  assert.ok(arms.length&&arms.every(({hinge})=>hinge.parent.parent===carrier));
  for(const ship of ['arashi','nowaki','haruna','carrier']){
    const mesh=stations.getObjectByName('station__'+ship);
    assert.ok(mesh.isMesh&&mesh.geometry.attributes.color&&mesh.geometry.index.count>0,ship);
  }
  const row=crew.find(p=>p.role.endsWith('_radio'));
  lens.position.set(row.x,row.z+1.5,-row.y+1);lens.updateMatrixWorld(true);
  carrier.userData.updateWatchDetail(lens,740);
  escort.userData.updateWatchDetail(lens,740);
  assert.equal(focus.geometry,full.geometry);
  assert.ok(fixed.visible&&!merged.visible);
  assert.equal(escort.getObjectByName(focus.name).geometry,low.geometry);
  assert.deepEqual(focus.instanceMatrix.array,matrices);
  assert.equal(carrier.userData.updateWatchDetail(lens,740),false);

  // US watch stations share the reduced portraits but have no merged kit.
  const hammann=new Group();
  addWatch(hammann,'hammann',watch,watchRoster.hammann,portraits,distant);
  const sailor=hammann.getObjectByName(focus.name);
  lens.position.z=400;lens.updateMatrixWorld(true);
  assert.equal(hammann.userData.updateWatchDetail(lens,740),true);
  assert.equal(sailor.geometry,low.geometry);
  const post=watchRoster.hammann[0];
  lens.position.set(post.x,post.z+1.5,-post.y+1);lens.updateMatrixWorld(true);
  assert.equal(hammann.userData.updateWatchDetail(lens,740),true);
  assert.equal(sailor.geometry,full.geometry);
});

test('the distant lookout keeps its deck contact and outline without loading portrait textures', async t=>{
  mockImages(t);
  const {Box3}=await import('../runtime/vendor/fleet-three.mjs');
  const [full,far]=await Promise.all(['lookout','exhibit/lookout-distance'].map(template));
  const box=model=>new Box3().setFromObject(model,true);
  const source=box(full),distant=box(far);
  assert.ok(source.min.distanceTo(distant.min)<.012&&source.max.distanceTo(distant.max)<.012);
  let count=0;
  far.traverse(n=>{
    if(!n.isMesh)return;
    assert.ok(!n.material.map&&n.geometry.attributes.color);
    count+=n.geometry.index.count/3;
  });
  assert.ok(count>0&&count<10000);
});

test('the game Yorktown strips both layers of the exhibit deck park from its own copy', async t => {
  mockImages(t);
  const source = await template('yorktown');
  const fittings = await template('exhibit/airframe-details/yorktown');
  fittings.name = 'Airframe exterior fittings';
  source.add(fittings);
  const gameHull = source.clone(true);
  const bodyCount = hull => {
    let count = 0;
    hull.traverse(node => {if (/^CV-5 \| (?:SBD-3|TBD-1) deck aircraft/.test(node.userData.name)) count++;});
    return count;
  };
  assert.equal(bodyCount(gameHull),14);
  clearYorktownPark(gameHull);
  assert.equal(bodyCount(gameHull),0);
  assert.ok(!gameHull.getObjectByName(fittings.name),'parked airframe fittings must leave with their bodies');
  assert.equal(bodyCount(source),14);
  assert.ok(source.getObjectByName(fittings.name)===fittings);
});

test('featured turret resolves separate barrel mouths on a heaving, rotated exhibit copy', async () => {
  for (const [id,count] of [['haruna',2],['northampton',3],['arashi',2],['hammann',1]]) {
    const source = await template(id), hull = new Group();
    hull.add(source.clone(true));
    hull.position.set(-18,3,-39);
    hull.rotation.set(.02,.26,-.07);
    const deck = gunDeck(hull,id), gun = deck.featured;
    assert.equal(gun.tips.length,count,id);
    for (const [x,port,height] of SHIP_MOUNTS[id].shell.tips) {
      assert.ok(gun.tips.some(p => p.distanceTo(new Vector3(x,height,-port))<.05),id);
    }
    assert.equal(gunDeck(hull,id),deck);
    const emptyHit = {object:{geometry:{attributes:{}}},face:{a:0}};
    assert.equal(deck.hit(emptyHit),undefined);
    const originalMaterials = new Set();
    source.traverse(object => {if (object.isMesh) originalMaterials.add(object.material);});
    let animated = 0;
    hull.traverse(object => {
      if (object.customDepthMaterial) {
        assert.equal(originalMaterials.has(object.material),false);
        animated++;
      }
    });
    assert.ok(animated>0);
  }
});

test('exhibit guns can be picked at their moving barrels and reproduce the pose on seek', async t => {
  mockImages(t);
  for (const id of ['haruna','northampton','arashi','nowaki','hammann','ship','yorktown']) {
    const templateHull=await template(id), hull=new Group();
    const templateIndices=[];
    templateHull.traverse(mesh=>{if(mesh.isMesh) templateIndices.push([mesh.geometry,mesh.geometry.index]);});
    hull.add(templateHull.clone(true));
    hull.rotation.set(.03,.61,-.12);
    hull.position.set(21,4,-15);
    const deck=gunDeck(hull,id), gun=deck.featured;
    const rest=gun.tips[0].clone(), length=rest.distanceTo(gun.center);
    deck.update(4);
    const posed=gun.tips[0].clone(), direction=gun.direction.clone();
    deck.update(17);
    assert.ok(posed.distanceTo(gun.tips[0])>.02,id);
    deck.update(4);
    assert.deepEqual(gun.tips[0],posed,id);
    assert.deepEqual(gun.direction,direction,id);
    assert.ok(Math.abs(posed.distanceTo(gun.center)-length)<1e-8,id);

    hull.updateMatrixWorld(true);
    const point=hull.localToWorld(posed.clone().addScaledVector(direction,-.10));
    const up=new Vector3(0,1,0).transformDirection(hull.matrixWorld);
    const ray=new Raycaster(point.clone().addScaledVector(up,1),up.negate(),0,2);
    const meshes=[];
    hull.traverseVisible(node=>{if(node.isMesh) meshes.push(node);});
    assert.equal(deck.hit(ray.intersectObjects(meshes,false)[0]),gun,id);
    for (const [geometry,index] of templateIndices) assert.equal(geometry.index,index,id);
  }
});

test('stopping the propeller restores opaque blades without changing other instances', async t => {
  mockImages(t);
  const aircraft = await template('devastator');
  const running = aircraft.clone(true), stopped = aircraft.clone(true);
  const turn = bindAirDrive(stopped);
  bindAirDrive(running)(1,true);
  turn(1,false);
  const disk = 'Shutter exposure';
  assert.equal(stopped.getObjectByName(disk).visible,false);
  assert.equal(running.getObjectByName(disk).visible,true);
  const blades = [];
  stopped.getObjectByName('Propeller').traverse(object => {
    if (object.isMesh && object.material.name.includes('blade enamel')) blades.push(object);
  });
  assert.ok(blades.length);
  assert.ok(blades.every(mesh => !mesh.material.transparent && mesh.material.depthWrite));
  turn(2,true);
  assert.equal(stopped.getObjectByName(disk).visible,true);
  assert.ok(blades.every(mesh => mesh.material.transparent && !mesh.material.depthWrite));
});

test('every deck slot owns its fittings and launches independently on a moving carrier', async t => {
  const {installDeckLaunch} = await import('../lib/fleet-exhibit/deck_launch.js');
  const {Matrix4} = await import('../runtime/vendor/fleet-three.mjs');
  mockImages(t);
  for (const key of ['park','yorktown']) {
    const ship = new Group(), stage = new Group();
    ship.name = key === 'park' ? 'carrier' : key;
    const source = await template(key), park = source.clone(true);
    const fittings = await template('exhibit/airframe-details/'+key);
    fittings.name = 'Airframe exterior fittings';
    park.add(fittings);ship.add(park);stage.add(ship);
    ship.position.set(-16,.25,7);ship.rotation.set(.01,.2,.03);
    const deck = await installDeckLaunch(stage,ship,park,template,5.9);
    assert.equal(deck.slots.length,14);
    assert.equal(new Set(deck.slots.map(s => s.label)).size,14);
    const first=deck.slots[0], next=deck.slots[1];
    const bow=key==='park'?123:119;
    assert.ok(deck.slots.every(s=>Math.sign(s.home.z)===Math.sign(first.home.z)));
    for (const slot of deck.slots) {
      assert.ok(slot.pieces.length>=4);
      for (const {mesh,index} of slot.pieces)
        assert.equal(deck.hit({object:mesh,instanceId:index}),slot);
    }
    const {mesh,index,original}=first.pieces[0];
    const pick={object:mesh,instanceId:index}, matrix=new Matrix4();
    assert.ok(deck.launch(first));assert.equal(deck.launch(first),false);
    assert.equal(deck.hit(pick),null);
    mesh.getMatrixAt(index,matrix);assert.equal(matrix.determinant(),0);
    const adjacent=next.pieces[0];
    assert.equal(deck.hit({object:adjacent.mesh,instanceId:adjacent.index}),next);
    assert.ok(deck.launch(next));
    const [lead,queued]=deck.active, nose=lead.model.getObjectByName('Propeller');
    const still=nose.quaternion.clone();
    for(let i=0;i<40;i++){stage.userData.oceanOrigin=(i+1)*.05*5.9;deck.step(.05);}
    assert.ok(still.angleTo(nose.quaternion)>.01);
    assert.equal(lead.phase,'taxi');assert.ok(Math.abs(lead.model.position.z)<Math.abs(first.home.z));
    assert.equal(queued.phase,'wait');assert.deepEqual(queued.model.position.toArray(),next.home.toArray());
    let frames=0;
    function tick(){
      frames++;
      stage.userData.oceanOrigin+=.05*5.9;
      ship.position.y=.25+.3*Math.sin(frames*.013);
      ship.rotation.z=.02*Math.cos(frames*.021);
      ship.rotation.y=.20+.03*Math.sin(frames*.017);
      deck.step(.05);
    }
    function until(predicate){for(let i=0;i<5000&&!predicate();i++)tick();assert.ok(predicate());}
    until(()=>lead.phase==='lineup');
    assert.ok(lead.model.position.x<first.home.x-30,'forward stand must back-taxi');
    assert.ok(Math.cos(lead.model.rotation.y)>.999);
    const lane=lead.model.position.z;
    await t.test(key+' rolls in a clear lane and rotates at the bow',()=>{
      let dx=0,lastX=lead.model.position.x;
      for(let i=0;i<1400&&!lead.airborne;i++){
        tick();if(lead.airborne)break;
        assert.equal(lead.model.position.z,lane);
        const distance=lead.model.position.x-lastX;
        assert.ok(distance>=dx-1e-7);
        if(lead.phase==='rotate')assert.ok(lead.model.position.x>=bow-16);
        dx=distance;lastX=lead.model.position.x;
        assert.ok(!queued.clock);
      }
      assert.ok(lastX>bow-2.1&&lastX<=bow);
      assert.equal(lead.model.parent,stage);
    });
    const rotor=lead.model.getObjectByName('Propeller');
    let blade;rotor.traverse(node=>{if(node.isMesh)blade=node;});
    assert.equal(deck.flightHit({object:blade}),lead);
    until(()=>queued.airborne);
    for(const slot of deck.slots.slice(2,5))assert.ok(deck.launch(slot));
    let held=false;
    const offRunway=new Set(['spin','wait','climb','orbit','hold']);
    for(let i=0;i<22000&&deck.active.length;i++){
      tick();
      assert.ok(deck.active.filter(f=>!offRunway.has(f.phase)).length<=1);
      held||=deck.active.some(f=>f.phase==='hold');
    }
    assert.ok(held);assert.equal(deck.active.length,0);
    assert.ok(deck.slots.every(s=>!s.used));assert.equal(deck.voices.length,0);
    deck.reset();assert.equal(deck.active.length,0);assert.equal(deck.voices.length,0);
    assert.equal(deck.hit(pick),first);mesh.getMatrixAt(index,matrix);assert.deepEqual(matrix,original);
    if(first.owner)assert.equal(first.owner.visible,true);
    const last=deck.slots.at(-1);assert.ok(deck.launch(last));
    const rear=deck.active[0];
    until(()=>rear.phase==='taxi');
    const wing=rear.wings[0];
    if(wing)assert.ok(wing.morphTargetInfluences[1]>.9);
    until(()=>rear.phase==='roll');
    if(wing)assert.deepEqual(wing.morphTargetInfluences.slice(0,2),[0,0]);
    assert.ok(rear.model.position.x<last.home.x+8);
    assert.ok(Math.abs(rear.model.position.z-last.home.z)>10);
    until(()=>rear.phase==='rotate');assert.ok(rear.model.position.x>=bow-16);
    until(()=>rear.phase==='orbit');
    const bearings=[];
    while(rear.phase==='orbit'){
      const p=ship.worldToLocal(rear.model.getWorldPosition(new Vector3()));
      bearings.push(Math.atan2(p.z,p.x));tick();
    }
    const sweep=bearings.slice(1).reduce((sum,a,i)=>sum+Math.atan2(Math.sin(a-bearings[i]),Math.cos(a-bearings[i])),0);
    assert.ok(Math.abs(Math.abs(sweep)-2*Math.PI)<.05);
    assert.equal(rear.phase,'approach');
    until(()=>rear.phaseTime>16);
    assert.ok(ship.worldToLocal(rear.model.getWorldPosition(new Vector3())).x < -200);
    if(rear.gear)assert.ok(rear.gear.visible&&rear.gear.scale.y===1);
    until(()=>rear.phase==='touchdown');
    assert.equal(rear.model.parent,ship);assert.ok(rear.model.position.x < -90);
    until(()=>rear.phase==='arrest');
    let previousX=rear.model.position.x,previousStep=Infinity;
    while(rear.phase==='arrest'){
      const hook=ship.worldToLocal(rear.hook.tip.getWorldPosition(new Vector3()));
      assert.ok(hook.distanceTo(deck.wire.point)<.001);
      tick();
      const dx=rear.model.position.x-previousX;
      // The first frame includes the fractional timestep left from the catch.
      if(rear.phaseTime>.11)assert.ok(dx<=previousStep+1e-8);
      previousStep=dx;previousX=rear.model.position.x;
    }
    assert.equal(rear.phase,'release');assert.ok(deck.wire.point.x-deck.wire.rest.x>22);
    until(()=>rear.phase==='parking');assert.ok(deck.wire.point.equals(deck.wire.rest));
    until(()=>rear.phase==='parked');assert.ok(last.used);
    assert.ok(last.home.distanceTo(rear.model.position)<1e-7);
    assert.ok(Math.cos(rear.model.rotation.y-last.yaw)>.99999);
    if(wing)assert.ok(wing.morphTargetInfluences[1]>.9);
    until(()=>!deck.active.length);
    assert.ok(!last.used);assert.equal(deck.voices.length,0);
    const repeat=deck.launch(last);assert.ok(repeat);
    until(()=>repeat.phase==='arrest'&&repeat.phaseTime>1);
    deck.reset();assert.ok(deck.wire.point.equals(deck.wire.rest));
    assert.ok(!last.used);assert.ok(!repeat.model.parent);assert.equal(deck.voices.length,0);
  }
});

test('a staged splash stays in the same patch of ocean as the exhibition origin advances', async t => {
  const {makeImpact,splashMark}=await import('../lib/fleet-exhibit/water_impact.js');
  const {EXHIBIT_SCALE}=await import('../lib/fleet-ocean.mjs');
  const {waterHeightAt}=await import('../lib/fleet-bow-spray.mjs');
  const gradient={addColorStop(){}};
  const canvas={getContext:()=>({createRadialGradient:()=>gradient,fillRect(){}})};
  const old=Object.getOwnPropertyDescriptor(globalThis,'document');
  Object.defineProperty(globalThis,'document',{configurable:true,value:{createElement:()=>canvas}});
  t.after(()=>old?Object.defineProperty(globalThis,'document',old):delete globalThis.document);
  const ship=new Group();ship.name='haruna';ship.rotation.y=.3;
  const muzzle=new Vector3(61,10,0),target=splashMark(ship,muzzle,new Vector3(1,0,0));
  const {hullLength}=await import('../lib/fleet-exhibit/playback.js');
  const length=hullLength(ship.name);
  assert.ok(ship.worldToLocal(target.clone()).x>3*length);
  const side=splashMark(ship,muzzle,new Vector3(0,.8,-.6));
  assert.ok(ship.worldToLocal(side).z < -2.6*length,'elevated broadside displays also reach distant water');
  const impact=makeImpact(new Group()),start=ship.localToWorld(muzzle);
  impact.begin(start,target,100,1);impact.update(0,0,3,true);
  const [shell,plume]=impact.root.children;
  assert.ok(shell.position.distanceTo(start)<1e-8);assert.ok(!plume.visible);
  const arrival=impact.arrival;
  assert.ok(arrival>2);
  impact.update(arrival*.5,4,3.5,true);assert.ok(shell.visible&&!plume.visible&&!impact.previewReady);
  assert.ok(shell.position.y>start.y&&shell.children[1].scale.y>5);
  impact.update(arrival-.12,6,4,true);assert.ok(impact.previewReady&&!plume.visible);
  impact.update(arrival+.3,8,4,true);assert.ok(!shell.visible&&plume.visible);
  assert.equal(plume.position.x,target.x-8);
  const elevation=waterHeightAt((target.x+100)/EXHIBIT_SCALE,target.z/EXHIBIT_SCALE,4);
  assert.equal(plume.position.y,elevation*EXHIBIT_SCALE);
  impact.update(arrival+.4,12,4,true);assert.equal(plume.position.x,target.x-12);
  impact.update(arrival+.5,12,4,false);assert.ok(!impact.root.visible&&!impact.previewReady);
  impact.update(impact.duration,12,4,true);assert.equal(impact.root.visible,false);
});

test('shell follow frames the streak and the splash without changing the visitor’s orbit',async()=>{
  const {PerspectiveCamera}=await import('../runtime/vendor/fleet-three.mjs');
  const {shellCamera}=await import('../lib/fleet-exhibit/shell_camera.js');
  for(const reduced of [false,true])for(const aspect of [1.8,.6]){
    const base=new PerspectiveCamera(34,aspect,.1,30000),target=new Vector3(48,10,1);
    base.position.set(55,18,29);base.zoom=1.12;base.lookAt(target);base.updateMatrixWorld();
    const camera=shellCamera(reduced),origin=new Vector3(61,11,0);
    const impact={root:{visible:true},scale:1.8,projectile:origin.clone(),position:new Vector3(650,1,0),arrival:2.5,duration:5.25};
    const shot={impact,age:0,origin,direction:new Vector3(1,.1,0)};
    camera.follow(shot,base);assert.ok(camera.frame(base,target));
    assert.ok(camera.camera.position.distanceTo(base.position)<1e-9);
    const startEye=base.position.clone();
    for(const t of [.6,1.3,2.4,2.5,3.1,4.5]){
      shot.age=t;
      impact.projectile.lerpVectors(origin,impact.position,Math.min(t/impact.arrival,1));
      assert.ok(camera.frame(base,target));
      const mark=impact.projectile.clone();
      if(t>=impact.arrival)mark.y+=5*impact.scale;
      mark.project(camera.camera);
      assert.ok(Math.abs(mark.x)<.9&&Math.abs(mark.y)<.9&&Math.abs(mark.z)<1);
      assert.ok(camera.camera.position.y>impact.position.y);
    }
    shot.age=impact.duration;
    assert.equal(camera.frame(base,target),false);assert.equal(camera.shot,null);
    assert.deepEqual(base.position,startEye);assert.equal(base.fov,34);assert.equal(base.zoom,1.12);
  }
});

test('taxi paths for all stands steer along their tangent and line up with a full bow run', async () => {
  const {deckLayout,standPosition,taxiRoute,parkingRoute}=await import('../lib/fleet-exhibit/deck_route.js');
  for(const id of ['carrier','yorktown']){
    const layout=deckLayout(id);
    for(const i of layout.stands.keys()){
      const home=standPosition(layout,i),route=taxiRoute(layout,home);
      const stopX=layout.wireX+31;
      const {lane,stand}=parkingRoute(layout,home,stopX);
      const abeam=lane.at(lane.length),reverse=stand.at(stand.length);
      assert.ok(Math.hypot(abeam.x-reverse.x,abeam.z-reverse.z)<1e-7);
      assert.ok(Math.cos(abeam.yaw-reverse.yaw)>.99999);
      assert.equal(stand.at(0).x,home.x);assert.equal(stand.at(0).z,home.z);
      const start=route.at(0),end=route.at(route.length);
      assert.equal(start.x,home.x);assert.equal(start.z,home.z);
      assert.ok(Math.cos(start.yaw-home.yaw)>.99999);
      assert.ok(Math.abs(end.z-layout.lane*layout.side)<1e-5);
      assert.ok(Math.cos(end.yaw)>.99999);
      assert.ok(layout.bow-end.x>60);
      for(let s=.25;s+.01<=route.length;s+=.25){
        const a=route.at(s-.01),b=route.at(s+.01),pose=route.at(s);
        const dx=b.x-a.x,dz=b.z-a.z;
        assert.ok(Math.abs(Math.hypot(dx,dz)-.02)<1e-5);
        assert.ok(dx*Math.cos(pose.yaw)-dz*Math.sin(pose.yaw)>.01999);
      }
    }
  }
});
