import {bindParts} from '../exhibit-parts.mjs';
import * as T from '../../runtime/vendor/fleet-three.mjs';
import {addWingFold,clearYorktownPark,deckGearFor,deckPose,wheelHeight} from '../fleet-deck-view.mjs';
import {deckLayout,deckHeight,standPosition,taxiRoute,parkingRoute} from './deck_route.js';
import {carrierCircuit,climbTime,lapTime,approachTime,touchSpeed} from './deck_circuit.js';
import {tailHook,arrestingWire} from './arresting_gear.js';
import {handlerTemplate,deckHandlers} from './deck_handlers.js';
import {bindAirDrive} from './air_drive.js';
import {cruiseAirframe} from './bomber_formation.js';
import {parkedDetail} from './deck_park_detail.js';
import {shadeCrew,shadePark} from './deck_contacts.js';

export const deckAircraft={carrier:['zero','val'],yorktown:['dauntless','devastator']};
const labels={zero:'零式战斗机',val:'九九式舰爆',dauntless:'SBD-3 无畏',devastator:'TBD-1 蹂躏者'};
const smooth=T.MathUtils.smoothstep;
const v=()=>new T.Vector3(), m=()=>new T.Matrix4();
const hiddenMatrix=new T.Matrix4().makeScale(0,0,0);
const forward=new T.Vector3(1,0,0);

function matrixAt(mesh,index,frame){
  const matrix=m();
  mesh.getMatrixAt(index,matrix);
  return matrix.premultiply(mesh.matrixWorld).premultiply(frame);
}
function center(mesh){
  if(!mesh.geometry.boundingBox)mesh.geometry.computeBoundingBox();
  return mesh.geometry.boundingBox.getCenter(v());
}
function closest(point,items,position){
  return items.reduce((a,b)=>point.distanceToSquared(position(a))<point.distanceToSquared(position(b))?a:b);
}

// The deck export batches blades, paint, wheel sets and fittings separately.
// Read the actual hub of the named exemplar in the shared blade geometry's frame.
function akagiSlots(park,templates,frame){
  const blades=park.getObjectByName('deck_park_original_three_blade_batch');
  const shaft=park.getObjectByName('air_drive_deck_jp_zero');
  if(!blades?.isInstancedMesh||!shaft)return [];
  const matrices=Array.from({length:blades.count},(_,i)=>matrixAt(blades,i,frame));
  const middle=center(blades);
  const exemplar=shaft.getWorldPosition(v()).applyMatrix4(frame);
  const nearest=closest(exemplar,matrices,x=>middle.clone().applyMatrix4(x));
  const pivot=exemplar.applyMatrix4(nearest.clone().invert());
  const fuselages=new Map();
  park.traverse(mesh=>{
    if(!mesh.isInstancedMesh)return;
    const paint=mesh.material.name;
    const kind=/warm ash grey$/.test(paint)?'zero':/amber grey$/.test(paint)?'val':null;
    if(!kind)return;
    const previous=fuselages.get(kind);
    if(!previous||mesh.geometry.attributes.position.count>previous.geometry.attributes.position.count)fuselages.set(kind,mesh);
  });
  if(fuselages.size!==2)return [];
  const bodies=[];
  for(const [kind,mesh] of fuselages){
    for(let i=0;i<mesh.count;i++)bodies.push({kind,position:center(mesh).applyMatrix4(matrixAt(mesh,i,frame))});
  }
  return matrices.map(matrix=>{
    const nose=pivot.clone().applyMatrix4(matrix);
    const axis=forward.clone().transformDirection(matrix);
    const kind=closest(nose,bodies,b=>b.position).kind;
    const yaw=Math.atan2(-axis.z,axis.x),pitch=Math.asin(axis.y);
    const home=nose.addScaledVector(axis,-templates[kind].getObjectByName('Propeller').position.x);
    return {kind,home,yaw,pitch};
  });
}

function spotChocks(hull,slots,layout,owners){
  const points=[];
  for(const z of [-.24,.24])points.push(-.14,0,z,.14,0,z,.10,.15,z,-.05,.15,z);
  const geometry=new T.BufferGeometry();
  geometry.setAttribute('position',new T.Float32BufferAttribute(points,3));
  geometry.setIndex([0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,1,2,6,1,6,5,2,3,7,2,7,6,3,0,4,3,4,7]);
  geometry.computeVertexNormals();
  const mesh=new T.InstancedMesh(geometry,new T.MeshStandardMaterial({color:0x937548,roughness:.9}),slots.length*4);
  mesh.castShadow=mesh.receiveShadow=true;hull.add(mesh);
  const chocks=[];owners.set(mesh,chocks);
  let index=0;
  const dummy=new T.Object3D();
  for(const slot of slots){
    const {track,axle}=deckPose[slot.kind];
    for(const across of [-track,track])for(const along of [axle-.34,axle+.34]){
      const x=slot.home.x+across*Math.sin(slot.yaw),z=slot.home.z-along*Math.sin(slot.yaw);
      dummy.position.set(x,deckHeight(layout,x)+.03,z);
      dummy.rotation.y=slot.yaw+(along<axle?Math.PI:0);dummy.updateMatrix();
      mesh.setMatrixAt(index,dummy.matrix);
      const original=m();mesh.getMatrixAt(index,original);chocks.push(slot);
      slot.pieces.push({mesh,index:index++,original});
    }
  }
  mesh.computeBoundingSphere();
}

// Each spot draws instances of the same meshes that taxi and fly. Folding
// the six parked TBDs uses the same morph targets as the launch sequence.
function parkAircraft(hull, slots, templates, owners) {
  const rows = [];
  for (const [kind, template] of Object.entries(templates)) {
    const row = slots.filter(s=>s.kind===kind);
    const parts = [];
    const poses = row.map(slot=>m().makeRotationY(slot.yaw)
      .multiply(m().makeRotationZ(slot.pitch)).setPosition(slot.home));
    template.updateMatrixWorld(true);
    template.traverseVisible(part=>{
      if (!part.isMesh) return;
      const mesh = new T.InstancedMesh(part.geometry,part.material,row.length);
      mesh.name = 'Parked '+kind+' '+part.name;
      mesh.castShadow = part.castShadow;
      mesh.receiveShadow = part.receiveShadow;
      parts.push({mesh,original:part.geometry,frame:part.matrixWorld});
      owners.set(mesh,row);
      hull.add(mesh);
      if (part.userData.deckWing) {
        part.morphTargetInfluences[0] = Math.cos(1.34)-1;
        part.morphTargetInfluences[1] = Math.sin(1.34);
      }
      row.forEach((slot,index)=>{
        mesh.setMatrixAt(index,m().multiplyMatrices(poses[index],part.matrixWorld));
        if (part.userData.deckWing) mesh.setMorphAt(index,part);
        const original = m();
        mesh.getMatrixAt(index,original);
        slot.pieces.push({mesh,index,original});
      });
      mesh.computeBoundingSphere();
    });
    rows.push(parkedDetail(hull,row,parts));
  }
  return (lens,pixelHeight) => {
    let changed = false;
    for (const update of rows) if (update(lens,pixelHeight)) changed = true;
    return changed;
  };
}

export async function installDeckLaunch(stage,hull,park,asset,shipSpeed=0){
  const japanese=hull.name==='carrier';
  const kinds=deckAircraft[hull.name];
  const templates=Object.fromEntries(await Promise.all(kinds.map(async kind=>{
    const model=await asset(kind);
    const template=kind==='dauntless'?cruiseAirframe(model,false):model.clone(true);
    if(kind==='devastator'){
      const store=template.getObjectByName('ExternalTorpedo');
      if(store)store.visible=false;
      addWingFold(template);
    }
    if(kind!=='val')deckGearFor(template).visible=true;
    return [kind,template];
  })));
  park.updateWorldMatrix(true,true);
  const owners=new WeakMap(),frame=hull.matrixWorld.clone().invert();
  const slots=japanese?akagiSlots(park,templates,frame):[];
  if(!japanese)park.traverse(node=>{
    const match=/^CV-5 \| (SBD-3|TBD-1) deck aircraft/.exec(node.userData.name||'');
    if(!match)return;
    const local=m().multiplyMatrices(frame,node.matrixWorld);
    const axis=forward.clone().transformDirection(local);
    const slot={kind:match[1]==='SBD-3'?'dauntless':'devastator',home:v().setFromMatrixPosition(local),
      yaw:Math.atan2(-axis.z,axis.x),pitch:Math.asin(axis.y)};
    slots.push(slot);
  });
  const layout=deckLayout(hull.name);
  if(slots.length!==layout.stands.length)return null;
  slots.sort((a,b)=>b.home.x-a.home.x);
  slots.forEach((slot,i)=>Object.assign(slot,{pieces:[],label:labels[slot.kind]+' · '+(i+1)+' 号机',used:false}));
  // Retain the carrier's original spot transforms for wheel crew and camera
  // placement. Only the new aircraft should be visible and selectable.
  if(japanese)park.visible=false;
  else clearYorktownPark(park);
  const crewTransforms=[];
  function moveNode(node,delta,parent=node.parent.matrixWorld){
    node.applyMatrix4(parent.clone().invert().multiply(delta).multiply(parent));
    node.updateWorldMatrix(false,true);
  }
  for(const [index,slot] of slots.entries()){
    const stand=standPosition(layout,index),old=slot.home.clone();
    const pose=deckPose[slot.kind];
    slot.pitch=pose.pitch;
    slot.home.set(stand.x,pose.height+deckHeight(layout,stand.x),stand.z);
    const delta=m().makeTranslation(...slot.home.toArray())
      .multiply(m().makeRotationY(stand.yaw-slot.yaw)).multiply(m().makeTranslation(-old.x,-old.y,-old.z));
    slot.yaw=stand.yaw;
    if(index<2)crewTransforms.push(delta);
  }
  const updateParkDetail=parkAircraft(hull,slots,templates,owners);
  spotChocks(hull,slots,layout,owners);
  shadePark(hull,slots,layout,owners);
  // Paired wheel attendants are loaded later with Yorktown's close-up fittings.
  function spotCrew(detail){
    detail.updateWorldMatrix(true,true);
    const feet=[];
    for(const node of detail.children){
      const match=/^CV-5 detail \| 0([1-4]) /.exec(node.userData.name||'');
      if(match)moveNode(node,crewTransforms[Number(match[1])<=2?0:1]);
      else if(/^CV-5 detail \| 0[56] /.test(node.userData.name||''))node.position.z+=20;
      if(/^CV-5 detail \| 0[1-6] [^|]+ web$/.test(node.userData.name||''))feet.push(node.position);
    }
    shadeCrew(detail,feet);
  }
  function crewLens(lens){
    const transform=p=>v().fromArray(p).applyMatrix4(crewTransforms[0]).toArray();
    return {...lens,aim:transform(lens.aim),eye:transform(lens.eye)};
  }
  const active=[],arrivals=[],voices=[],moving=new WeakMap();
  const [watch,portraits]=await Promise.all([asset('watch'),asset('portrait')]);
  const handler=handlerTemplate(watch,portraits,japanese),wire=arrestingWire(hull,layout);
  const carrierMatrix=m(),shipPosition=v(),shipScale=v(),shipRotation=new T.Quaternion();
  const flatRotation=new T.Quaternion(),airFrame=new T.Quaternion(),heading=v(),previous=v();
  let runway=null;
  function stance(slot,x,pitch){
    return deckHeight(layout,x)+wheelHeight(slot.kind,pitch);
  }
  function onDeck(f,x,z,yaw,pitch=f.slot.pitch){
    f.model.position.set(x,stance(f.slot,x,pitch),z);
    f.model.rotation.set(0,yaw,pitch,'YXZ');
  }
  function fold(f,angle){
    for(const wing of f.wings){
      wing.morphTargetInfluences[0]=Math.cos(angle)-1;wing.morphTargetInfluences[1]=Math.sin(angle);
    }
  }
  function landingGear(gear,extension){
    if(!gear)return;
    gear.position.y=.32*(1-extension);gear.scale.y=.15+.85*extension;gear.visible=extension>0;
  }
  function setParked(slot,show){
    for(const {mesh,index,original} of slot.pieces){
      mesh.setMatrixAt(index,show?original:hiddenMatrix);
      mesh.instanceMatrix.needsUpdate=true;
    }
    slot.used=!show;
  }
  function launch(slot){
    if(!slots.includes(slot)||slot.used)return false;
    const model=templates[slot.kind].clone(true),wings=[];
    model.traverse(n=>{if(n.userData.deckWing)wings.push(n);});
    const turn=bindAirDrive(model);
    const voice={position:v(),visible:true,userData:{velocity:v(),passGain:0,engineRate:.6}};
    const gear=model.getObjectByName('DeckGear');
    const route=taxiRoute(layout,slot.home),run=layout.bow-route.joinX;
    const clearance=slot.home.y-deckHeight(layout,slot.home.x);
    const hook=tailHook(model,slot.pitch,clearance);
    const circuit=carrierCircuit(layout,stance(slot,layout.bow,.17),stance(slot,layout.wireX-10,slot.pitch),slot.pitch,slots.indexOf(slot));
    const catchX=layout.wireX-hook.offsetX;
    const stopX=catchX+touchSpeed*2.35/2;
    const parking=parkingRoute(layout,slot.home,stopX);
    const groundRoll=(catchX-circuit.touchX)/touchSpeed;
    const flight={slot,model,wings,turn,gear,parts:bindParts(model),route,run,hook,circuit,parking,catchX,stopX,groundRoll,
      age:0,clock:0,travel:0,airborne:false,phaseTime:0,duration:2*run/40,taxiTime:route.length/5.3+1,phase:'spin',voice};
    flight.laneTiming=taxiTiming(parking.lane,5.5);flight.standTiming=taxiTiming(parking.stand,1.55);
    flight.handlers=deckHandlers(hull,handler,layout,flight);
    model.traverse(node=>{if(node.isMesh)moving.set(node,flight);});
    setParked(slot,false);
    hull.add(model);model.position.copy(slot.home);
    model.rotation.set(0,slot.yaw,slot.pitch,'YXZ');
    fold(flight,1.34);hook.set(0);
    turn(0,false);
    model.getWorldPosition(voice.position);voices.push(voice);
    active.push(flight);
    return flight;
  }
  function fly(f){
    const pose=f.circuit.sample(f.phase,f.phaseTime);
    // Keep the horizon level offshore. Blend into the rolling deck frame at
    // both ends, so the wheels meet the same moving planks seen by the camera.
    airFrame.copy(flatRotation).slerp(shipRotation,pose.deckMix);
    f.model.position.copy(pose.point).multiply(shipScale).applyQuaternion(airFrame).add(shipPosition);
    f.model.rotation.set(pose.bank,pose.yaw,pose.pitch,'YZX');
    f.model.quaternion.premultiply(airFrame);
    landingGear(f.gear,pose.gear);f.hook.set(pose.hook);
  }
  function seekApproach(f){
    if(!arrivals.includes(f))arrivals.push(f);
    if(!runway&&arrivals[0]===f){
      arrivals.shift();runway=f;return 'approach';
    }
    return 'hold';
  }
  function taxiTiming(route,speed){
    const ramp=Math.min(1,route.length/speed);
    return {speed,ramp,end:route.length/speed+ramp};
  }
  function taxiDistance(t,{speed,ramp,end}){
    if(!ramp)return 0;
    if(t<ramp)return speed*t*t/(2*ramp);
    if(t>end-ramp)return speed*(end-ramp-(end-t)**2/(2*ramp));
    return speed*(t-ramp/2);
  }
  function arrive(f,dt){
    f.phaseTime+=dt;
    const {model,slot,parking}=f,laneZ=layout.lane*layout.side;
    if(f.airborne){
      const end=({climb:climbTime,orbit:lapTime,hold:f.circuit.holdTime,approach:approachTime})[f.phase];
      if(f.phaseTime<end){fly(f);return;}
      const remaining=f.phaseTime-end;
      if(f.phase==='approach'){
        f.phaseTime=end;fly(f);hull.attach(model);
        f.airborne=false;f.phase='touchdown';
      }else{
        f.phase=f.phase==='climb'?'orbit':seekApproach(f);
      }
      f.phaseTime=remaining;
      if(f.airborne){fly(f);return;}
    }
    const t=f.phaseTime;
    switch(f.phase){
      case 'touchdown':{
        const x=f.circuit.touchX+touchSpeed*Math.min(t,f.groundRoll);
        onDeck(f,x,laneZ,0);
        // The tyres take the weight, then the tail hook passes over the pendant.
        model.position.y-=.09*Math.sin(Math.PI*Math.min(1,t/f.groundRoll));
        if(t>=f.groundRoll){wire.engage(f.hook.tip);f.phaseTime=t-f.groundRoll;f.phase='arrest';}
        break;
      }
      case 'arrest':{
        const u=Math.min(1,t/2.35);
        const x=T.MathUtils.lerp(f.catchX,f.stopX,2*u-u*u);
        onDeck(f,x,laneZ,0,slot.pitch-.035*Math.sin(Math.PI*u));
        wire.engage(f.hook.tip);
        if(u===1){f.phase='release';f.phaseTime=t-2.35;}
        break;
      }
      case 'release':{
        const lift=smooth(t,.25,1.15);f.hook.set(1-lift);
        wire.release(smooth(t,.25,1.25));fold(f,1.34*smooth(t,.4,2.1));
        if(t>=2.2){wire.reset();f.phase='parking';f.phaseTime=t-2.2;}
        break;
      }
      case 'parking':
      case 'spotting':{
        const backing=f.phase==='spotting',path=backing?parking.stand:parking.lane;
        const timing=backing?f.standTiming:f.laneTiming;
        const d=taxiDistance(Math.min(t,timing.end),timing);
        const pose=path.at(backing?path.length-d:d);
        onDeck(f,pose.x,pose.z,pose.yaw);
        if(t>=timing.end){f.phase=backing?'parked':'spotting';f.phaseTime=t-timing.end;}
        break;
      }
      case 'parked':
        if(t>=1.5){
          setParked(slot,true);model.removeFromParent();f.handlers.remove();
          active.splice(active.indexOf(f),1);voices.splice(voices.indexOf(f.voice),1);
          runway=null;
        }
        break;
    }
  }
  function depart(f,dt){
    if(!runway&&!arrivals.length&&f.age>1.6)runway=f;
    if(runway===f)f.clock+=Math.min(dt,f.age-1.6);
    if(!f.clock){f.phase=f.age>=1.6?'wait':'spin';return;}
    const {slot}=f,rollTime=f.clock-f.taxiTime-1.45;
    const taxi=Math.min(f.clock,f.taxiTime);
    const distance=5.3*(taxi<1?taxi*taxi/2:taxi>f.taxiTime-1?
      f.route.length/5.3-(f.taxiTime-taxi)**2/2:taxi-.5);
    const ground=f.route.at(distance);
    const roll=T.MathUtils.clamp(rollTime/f.duration,0,1),x=ground.x+f.run*roll*roll;
    const rotated=smooth(x,layout.bow-16,layout.bow-1),pitch=slot.pitch*(1-smooth(roll,0,.64))+.17*rotated;
    f.phase=f.clock<f.taxiTime?'taxi':rollTime<0?'lineup':rotated>0?'rotate':'roll';
    onDeck(f,x,ground.z,ground.yaw,pitch);fold(f,1.34*(1-smooth(f.clock-f.taxiTime,0,1.4)));
    if(roll<1)return;
    stage.attach(f.model);runway=null;f.airborne=true;f.departed=true;
    f.phase='climb';f.phaseTime=Math.max(0,rollTime-f.duration);fly(f);
  }
  function step(dt){
    if(!active.length||dt<=0)return;
    hull.updateWorldMatrix(true,false);
    carrierMatrix.copy(stage.matrixWorld).invert().multiply(hull.matrixWorld).decompose(shipPosition,shipRotation,shipScale);
    heading.copy(forward).applyQuaternion(shipRotation);
    flatRotation.setFromAxisAngle(T.Object3D.DEFAULT_UP,Math.atan2(-heading.z,heading.x));
    for(const f of [...active]){
      f.age+=dt;previous.copy(f.voice.position);
      if(f.departed)arrive(f,dt);else depart(f,dt);
      if(!f.model.parent)continue;
      f.handlers.update();
      f.parts.update(f.age,{turn:f.airborne?f.model.rotation.x*2:0,pitch:f.airborne?f.model.rotation.z*3:0,cruise:true});
      const rollTime=f.clock-f.taxiTime-1.45;
      let rpm=smooth(f.age,0,1.45)*(.52+.48*smooth(rollTime,-.65,1.1));
      if(f.departed){
        if(f.airborne)rpm=f.phase==='approach'?1-.46*smooth(f.phaseTime,5,approachTime):1;
        else if(f.phase==='parking')rpm=.5*(1-smooth(f.phaseTime,f.laneTiming.end-1.7,f.laneTiming.end));
        else if(f.phase==='spotting'||f.phase==='parked')rpm=0;
        else rpm=.5;
      }
      f.travel+=dt*rpm*12;f.turn(f.travel,rpm>.10);
      f.voice.userData.passGain=.48*rpm;f.voice.userData.engineRate=.55+.45*rpm;
      f.model.getWorldPosition(f.voice.position);
      f.voice.userData.velocity.subVectors(f.voice.position,previous).divideScalar(dt).x+=shipSpeed;
    }
  }
  function reset(){
    for(const f of active){f.model.removeFromParent();f.handlers.remove();setParked(f.slot,true);}
    wire.reset();active.length=arrivals.length=voices.length=0;runway=null;
  }
  return {slots,active,voices,wire,launch,step,reset,spotCrew,crewLens,updateParkDetail,flightHit:hit=>moving.get(hit.object),hit(hit){
    const owner=owners.get(hit.object),slot=Array.isArray(owner)?owner[hit.instanceId]:owner;
    return slot&&!slot.used?slot:null;
  }};
}
