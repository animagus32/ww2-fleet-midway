import {bindParts} from '../exhibit-parts.mjs';
import * as T from '../../runtime/vendor/fleet-three.mjs';
import {cloneFleetModel,hullDetail} from '../fleet-assets.mjs';
import {hullOnSwell} from '../fleet-bow-spray.mjs';
import {EXHIBIT_SCALE} from '../fleet-ocean.mjs';
import {cruiseSpeed,courseFrequency,cruiseTrack,surfacePose} from './voyage.js';
import {MODELS} from '../fleet-models.mjs';

export const hullLength = id => MODELS[id === 'carrier' ? 'ship' : id][2];
import {installSubDrive} from './sub_drive.js';
import {attachExhaust} from './exhaust.js';
import {installBowSpray} from './bow_spray.js';
import {installBomberFormation} from './bomber_formation.js';
import {gunDeck} from './gun_deck.js';
import {deckAircraft,installDeckLaunch} from './deck_launch.js';
import {shadeCrew} from './deck_contacts.js';
import {gunSmokeTexture} from '../fleet-gun-cues.mjs';


export const cycleSeconds=54;
export const chapters=[
  {at:0,name:'编队航行'},
  {at:12,name:'空袭警报'},
  {at:26,name:'甲板损管'},
  {at:40,name:'重新集结'}
];

export const stations={
  carrier:[68,-11.5], haruna:[56,-8.15], arashi:[33,-3.28],
  nowaki:[32.6,3.5], northampton:[55.7,-6.67], hammann:[35,-3.05]
};
const courses={
  // Formation offsets (metres), maximum course change (degrees), swell phase.
  carrier:[0,0,3.5,1], arashi:[112,-171,6.2,1.8], nowaki:[-37,-106,-5.1,-1.5],
  haruna:[-355,-355,-3.1,-.8], yorktown:[0,0,3.2,.4], northampton:[0,0,-3.8,1.1],
  hammann:[-280,-415,5.8,-1.7], sub:[0,0,1.8,.62]
};

const up=new T.Vector3(0,1,0);
const v=(x,y,z)=>new T.Vector3(x,y,z);
const m4=()=>new T.Matrix4();
const dummy=new T.Object3D();
const clamp=T.MathUtils.clamp;
function smooth(t){t=clamp(t,0,1);return t*t*(3-2*t);}
export function chapterAt(t){
  const p=t%cycleSeconds;
  return p<12?0:p<26?1:p<40?2:3;
}
// Integrate lateral velocity along a continuous track. Chapter cuts do not restart the helm.
export function vesselPose(t,id,formation,origin=cruiseSpeed*t){
  const [dx,dz,bend,shift]=courses[id]||courses.carrier;
  const {side,yaw}=cruiseTrack(t,bend);
  const depth=id==='sub'?-1.5-1.8*smooth((t%54-12)/13)+1.8*smooth((t%54-39)/15):0;
  const x=(formation?dx:0)+cruiseSpeed*t,z=(formation?dz:0)+side;
  if(id==='sub')return {x:x-origin,z,y:depth+.065*Math.sin(t*.48+shift),yaw,roll:0,pitch:0};
  return surfacePose(t,x,z,yaw,hullLength(id),origin);
}

function template(library,id){
  const branch=library.getObjectByName('display__'+id);
  if(!branch)throw Error('Missing deck detail '+id);
  let mesh;branch.traverse(o=>{if(o.isMesh)mesh=o;});
  return mesh;
}

// Batch by portrait material across all stations. Each ship keeps its own instances
// so the faces on the ship nearest the lens can switch back to the original mesh.
function installWatchDetail(ship,portraits,distantFaces,placements,station,distantStation){
  portraits.updateMatrixWorld(true);
  const batches=[];
  for(const [key,transforms] of placements){
    if(!transforms.length)continue;
    const name='portrait__'+key,source=portraits.getObjectByName(name);
    let face;source.traverse(o=>{if(o.isMesh)face=o;});
    const batch=new T.InstancedMesh(face.geometry,face.material,transforms.length);
    batch.name=name;batch.castShadow=batch.receiveShadow=true;
    transforms.forEach((pose,i)=>batch.setMatrixAt(i,m4().multiplyMatrices(pose,face.matrixWorld)));
    batch.computeBoundingSphere();ship.add(batch);
    const distant=distantFaces?.getObjectByName(name);
    batches.push({batch,near:face.geometry,far:distant?.geometry??face.geometry});
  }
  if(!batches.length||(!distantFaces&&!distantStation))return;
  const bounds=batches[0].batch.boundingSphere.clone();
  for(const {batch} of batches)bounds.union(batch.boundingSphere);
  if(distantStation){
    distantStation.geometry.computeBoundingSphere();
    bounds.union(distantStation.geometry.boundingSphere);
    distantStation.visible=false;ship.add(distantStation);
  }
  const center=new T.Vector3(),eye=new T.Vector3();
  let detailed=true;
  ship.userData.updateWatchDetail=(lens,pixelHeight)=>{
    const projection=lens.projectionMatrix.elements;
    const focalLength=.5*pixelHeight*projection[5];
    const cornerCosine=1/Math.hypot(1,1/projection[0],1/projection[5]);
    eye.setFromMatrixPosition(lens.matrixWorld);
    center.copy(bounds.center).applyMatrix4(ship.matrixWorld);
    // Bound the projected size of a 30 cm head even at the nearest station
    // and the outer corner of the perspective frustum.
    const depth=lens.isOrthographicCamera?1:Math.max(lens.near,(eye.distanceTo(center)-bounds.radius)*cornerCosine);
    const pixels=.30*focalLength/depth;
    const next=pixels>(detailed?8:10);
    if(next===detailed)return false;
    detailed=next;
    for(const {batch,near,far} of batches)batch.geometry=detailed?near:far;
    if(distantStation){
      station.visible=detailed;distantStation.visible=!detailed;
    }
    return true;
  };
}

export function addWatch(ship,id,library,roster,portraits,distantFaces,stationLibrary){
  library.updateMatrixWorld(true);
  const gear=library.getObjectByName('display__kit_'+id).clone(true);
  const station=new T.Group();station.add(gear);ship.add(station);
  const animations=[];
  const placements=new Map([['senior',[]],['junior',[]],['eyes',[]]]);
  for(const role of new Set(roster.map(row=>row.role))){
    const people=roster.filter(row=>row.role===role);
    const source=template(library,role);
    const crowd=new T.InstancedMesh(source.geometry,source.material,people.length);
    crowd.name=role;crowd.castShadow=true;crowd.receiveShadow=true;
    const age=/_(radio|hose|look)$/.test(role)?'senior':'junior';
    const headOffset=role.endsWith('_kneel')?m4().makeTranslation(.138,1.03,0):m4().makeTranslation(.053,1.39,0);
    for(const [i,p] of people.entries()){
      dummy.position.set(p.x,p.z,-p.y);
      dummy.rotation.set(0,T.MathUtils.degToRad(p.heading),0);dummy.scale.setScalar(p.scale);
      dummy.updateMatrix();crowd.setMatrixAt(i,m4().multiplyMatrices(dummy.matrix,source.matrixWorld));
      const head=m4().multiplyMatrices(dummy.matrix,headOffset);
      placements.get(age).push(head);placements.get('eyes').push(head);
      if(role.endsWith('_signal')){
        const armSource=library.getObjectByName('display__'+role+'_arm').clone(true);
        const hinge=new T.Group();hinge.position.set(.048,1.33,.185);hinge.add(armSource);
        const anchor=new T.Group();anchor.applyMatrix4(dummy.matrix);anchor.add(hinge);ship.add(anchor);
        animations.push({hinge,phase:p.phase});
      }
    }
    crowd.computeBoundingSphere();station.add(crowd);
  }
  const distant=stationLibrary?.getObjectByName('station__'+id)?.clone();
  if(distant)distant.material=template(library,'kit_'+id).material;
  installWatchDetail(ship,portraits,distantFaces,placements,station,distant);
  return animations;
}

export function mistSprite(color){
  const sprite=new T.Sprite(new T.SpriteMaterial({map:gunSmokeTexture(),color,transparent:true,opacity:0,depthWrite:false}));
  return sprite;
}
function makeEffects(parent,roster){
  const cloud=new T.Group(),spray=[],smoke=[];
  for(let i=0;i<16;i++){const s=mistSprite(0xd6e6e9);cloud.add(s);spray.push(s);}
  parent.add(cloud);
  for(let i=0;i<7;i++){const s=mistSprite(0x68716e);parent.add(s);smoke.push(s);}
  const hoseMan=roster.find(s=>s.role.endsWith('_hose'));
  const mist=new T.Group();parent.add(mist);const drops=[];
  if(hoseMan){
    mist.position.set(hoseMan.x,hoseMan.z,-hoseMan.y);mist.rotation.y=T.MathUtils.degToRad(hoseMan.heading);
    // A sunlit stream emerging from the figure's nozzle and breaking into drops.
    const geometry=new T.BufferGeometry();const positions=new Float32Array(128*3);
    geometry.setAttribute('position',new T.BufferAttribute(positions,3));
    const stream=new T.Points(geometry,new T.PointsMaterial({color:0xf2f5e1,size:.065,transparent:true,opacity:.81,depthWrite:false}));
    stream.frustumCulled=false;mist.add(stream);
    for(let i=0;i<128;i++)drops.push({f:i/128,seed:(i*2.39996)%6.2832});
    mist.userData.stream=stream;
  }
  return {cloud,spray,smoke,mist,drops,hoseMan};
}
function showEffects(e,t,deck){
  const phase=t%cycleSeconds;
  const bursts=[14,18.8,23.3];
  const burst=bursts.filter(at=>at<=phase).at(-1);
  const age=phase-(burst??99);
  e.cloud.visible=age>=0&&age<2.5;
  if(e.cloud.visible){
    const j=bursts.indexOf(burst);
    e.cloud.position.set(33+j*19,0,deck==='carrier'?46+j*7:29+j*5);
    for(const [i,s] of e.spray.entries()){
      const u=clamp((age-i*.027)/1.85,0,1),a=i*2.39996;
      const k=Math.sin(Math.PI*u),height=6+(i%6)*1.22;
      s.position.set(Math.cos(a)*(.2+u*(1+i%4)),k*height,Math.sin(a)*(.2+u*3));
      s.scale.set(1.2+u*2.6,(2.6+k*3.3)*(1+.10*(i%3)),1);
      s.material.opacity=k*.65;
    }
  }
  const during=phase>=26&&phase<41;
  for(const [i,s] of e.smoke.entries()){
    s.visible=during;
    if(!during)continue;
    const u=((phase-26)*.19+i/7)%1;
    const x=e.hoseMan?.x??0,y=e.hoseMan?.z??5,z=-(e.hoseMan?.y??0);
    s.position.set(x+3-u*7,y+.6+u*5.4,z+u*2.7);
    s.scale.setScalar(.74+u*4.4);
    s.material.opacity=.29*Math.sin(Math.PI*u)*smooth((phase-26)/2)*(1-smooth((phase-37)/4));
  }
  e.mist.visible=during&&!!e.hoseMan;
  if(e.mist.visible){
    const attr=e.mist.userData.stream.geometry.attributes.position;
    for(const [i,d] of e.drops.entries()){
      const u=(d.f+t*1.13)%1;
      attr.setXYZ(i,.63+u*4.8,1.20+1.46*u-2.40*u*u+.045*Math.cos(d.seed)*u,
                    -.085-.58*u+.20*u*u*Math.sin(d.seed+t));
    }
    attr.needsUpdate=true;
  }
}
// Keep the silhouette on deck while the close-up loads. Project in pixels so
// both a narrow lens and a high-DPI canvas can reveal the original uniform.
function installLookout(ship,template,asset){
  const anchor=new T.Group(),proxy=template.clone(true);
  anchor.position.set(13.8,20.5,9.2);anchor.rotation.y=T.MathUtils.degToRad(-42);
  anchor.add(proxy);ship.add(anchor);
  if(!asset)return;
  let original,pending,retryAt=0;
  const center=v(),eye=v();
  ship.userData.loadLookout=()=>{
    if(!pending&&performance.now()>=retryAt){
      pending=asset('lookout').then(model=>{
        original=model.clone(true);original.visible=false;anchor.add(original);
      }).catch(error=>{
        pending=null;retryAt=performance.now()+5000;
        console.warn('瞭望员特写暂未加载',error);
      });
    }
    return pending;
  };
  ship.userData.updateLookout=(lens,pixelHeight)=>{
    center.set(0,1,0).applyMatrix4(anchor.matrixWorld);
    eye.setFromMatrixPosition(lens.matrixWorld);
    const depth=lens.isOrthographicCamera?1:Math.max(lens.near,eye.distanceTo(center)-1);
    const pixels=.85*pixelHeight*lens.projectionMatrix.elements[5]/depth;
    if(!original){
      if(pixels>21)ship.userData.loadLookout();
      return false;
    }
    const near=pixels>(original.visible?24:30);
    if(near===original.visible)return false;
    original.visible=near;proxy.visible=!near;
    return true;
  };
}

export async function createFleet(key,asset,rosters,exhaust,{underwayEdition=false,models={},onTexture}={}){
  const stage=new T.Group(),vessels=new Map(),motions=[],plumes=[];
  stage.userData.vessels=vessels;stage.userData.primary=key;
  const formation=key==='carrier'?['carrier','arashi','nowaki','haruna']:key==='yorktown'?['yorktown','hammann']:[key];
  const fighter=['hammann','northampton'].includes(key)?'zero':'wildcat';
  const optional=id=>Object.hasOwn(models,id)?asset(id).catch(()=>null):null;
  // Deck assembly consumes these cached promises after the hull is available.
  // A failed aircraft must still leave a usable static park.
  if(underwayEdition)for(const kind of deckAircraft[key]||[])asset(kind).catch(()=>{});
  const [bodies,library,portraits,distantFaces,stationLibrary,escort,bomber,lookout]=await Promise.all([
    Promise.all(formation.map(id=>id==='carrier'?Promise.all(['ship','park','crew'].map(asset)):asset(id))),
    key==='sub'?null:asset('watch'),
    key==='sub'?null:asset('portrait'),
    key==='sub'?null:optional('portrait_distance'),
    ['carrier','arashi','nowaki','haruna'].includes(key)?optional('watch_stations'):null,
    rosters[key]||key==='yorktown'?asset(fighter):null,
    key==='yorktown'?asset('dauntless'):null,
    key==='carrier'?optional('lookout_distance'):null,
  ]);
  let shore,shoreParts;
  if(key==='carrier')stage.userData.loadShore=async()=>{
    if(shore)return;
    const model=await optional('midway')??library.getObjectByName('display__midway');
    if(shore||!model)return;
    shore=model.clone(true);shore.visible=false;stage.add(shore);
    stage.userData.shore=shore;
    stage.userData.shoreSupport=shore.getObjectByName('Midway May 26 support');
    stage.userData.shoreParts=shoreParts=bindParts(shore);
  };
  async function build(id,index){
    const ship=new T.Group();ship.name=id;
    let park;
    if(id==='carrier'){
      const [h,p,c]=bodies[index];
      park=p.clone(true);ship.add(cloneFleetModel(h),park,c.clone(true));
      installLookout(ship,lookout??await asset('lookout'),lookout&&asset);
    }else{
      const body=cloneFleetModel(bodies[index]);ship.add(body);
      if(id==='yorktown')park=body;
    }
    if(underwayEdition&&park){
      stage.userData.deckLaunch=await installDeckLaunch(stage,ship,park,asset,cruiseSpeed)
        .catch(error=>{console.warn('甲板放飞模型暂未加载',id,error);return null;});
    }
    ship.userData.parts=bindParts(ship);
    ship.userData.guns=gunDeck(ship,id);
    ship.userData.updateDetail=hullDetail(ship,id==='carrier'?'ship':id,id==='yorktown'?stage.userData.deckLaunch?.spotCrew:undefined);
    if(underwayEdition&&id==='sub')plumes.push(installSubDrive(ship));
    if(id!=='sub')plumes.push(installBowSpray(ship,id,cruiseSpeed));
    const engine=attachExhaust(ship,id,exhaust,onTexture);
    if(engine)plumes.push(t=>engine.update(t));
    if(library&&rosters[id])motions.push(...addWatch(ship,id,library,rosters[id],portraits,distantFaces,stationLibrary));
    if(id==='carrier'&&rosters[id])shadeCrew(ship,rosters[id].map(p=>v(p.x,p.z,-p.y)));
    vessels.set(id,ship);stage.add(ship);
  }
  await Promise.all(formation.map(build));
  let effects;
  const flyers=[];
  if(rosters[key])effects=makeEffects(vessels.get(key),rosters[key]);
  if(escort){
    for(let i=0;i<(key==='yorktown'?1:2);i++){
      const flyer=escort.clone(true);flyer.userData.velocity=v(0,0,0);
      const extendedGear=flyer.getObjectByName('DeckGear');
      if(extendedGear)extendedGear.visible=false;
      flyer.userData.parts=bindParts(flyer);stage.add(flyer);flyers.push(flyer);
    }
  }
  const updateBombers=bomber?installBomberFormation(stage,bomber):null;
  stage.userData.flyers=[...flyers,...(stage.userData.bombers||[])];
  stage.userData.update=(t)=>{
    const p=t%cycleSeconds;
    // Floating origin keeps orbit precision across long continuous playback.
    const origin=cruiseSpeed*t;
    stage.userData.oceanOrigin=origin;
    shoreParts?.update(t);
    if(shore)shore.position.set(-510-origin,.02,-820);
    for(const [id,ship] of vessels){
      const a=vesselPose(t,id,key==='carrier'||key==='yorktown',origin);
      if(id==='sub'&&stage.userData.surfaced){
        const scale=EXHIBIT_SCALE;
        const swell=hullOnSwell((origin+a.x)/scale,a.z/scale,-a.yaw,hullLength(id)/scale,cruiseSpeed/scale,t);
        a.y=-3.05+swell.heave*scale;a.pitch=swell.pitch;
      }
      ship.position.set(a.x,a.y,a.z);
      ship.userData.guns?.update(t);
      ship.userData.parts.update(t,{turn:-Math.cos(t*courseFrequency)*courses[id][2]/12,
          deckBusy:Boolean(stage.userData.deckLaunch?.active.length)});
      ship.rotation.order='YXZ';ship.rotation.set(a.roll,a.yaw,a.pitch);
      ship.updateMatrixWorld(true);
    }
    const lead=vessels.get(key);
    updateBombers?.(t,lead);
    for(const {hinge,phase} of motions){
      const amplitude=p>=12&&p<26?.72:.13;
      hinge.rotation.x=amplitude*Math.sin(t*(p>=12&&p<26?3.25:1.18)+phase);
    }
    for(const flow of plumes)flow(t,origin);
    if(effects)showEffects(effects,t,key);
    for(const [i,f] of flyers.entries()){
      const patrol=key==='yorktown';
      const duration=patrol?11:16;
      const u=(p-(patrol?.45:10+i*1.7))/duration;
      f.visible=u>=0&&u<=1;
      if(f.visible){
        const run=patrol?680:530;
        f.position.set(-run*.49+u*run-i*24,44+13*Math.sin(u*Math.PI)+i*6,
          (patrol?38:-82)+36*Math.sin(u*3)+i*17).add(lead.position);
        f.userData.velocity.set(run/duration,13*Math.PI*Math.cos(u*Math.PI)/duration,108*Math.cos(u*3)/duration);
        f.userData.passGain=smooth(u*10)*smooth((1-u)*10);
        f.rotation.set(.09*Math.sin(u*5+i),-Math.atan2(f.userData.velocity.z,f.userData.velocity.x),
          Math.atan2(f.userData.velocity.y,f.userData.velocity.x));
        f.userData.parts.update(t,{turn:f.rotation.x*2,pitch:f.rotation.z*3,cruise:true});
      }
    }
    return lead;
  };
  return stage;
}

