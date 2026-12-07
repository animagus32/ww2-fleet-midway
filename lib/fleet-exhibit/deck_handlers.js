// The two deckhands wait beside the empty bay, meet the stopped aircraft and
// push on either side of the nose, clear of the propeller.
import * as T from '../../runtime/vendor/fleet-three.mjs';
import {deckHeight} from './deck_route.js';

export function handlerTemplate(watch,portraits,japanese){
  watch.updateWorldMatrix(true,true);portraits.updateWorldMatrix(true,true);
  const source=watch.getObjectByName('display__'+(japanese?'jp':'us')+'_carry');
  let body;source.traverse(n=>{if(n.isMesh)body=n;});
  const geometry=body.geometry.clone(),points=geometry.attributes.position;
  const coords=new Float32Array(3*points.count),stride=new Float32Array(coords.length),reach=new Float32Array(coords.length);
  const p=new T.Vector3(),boxCorner=new Uint8Array(points.count);
  for(let i=0;i<points.count;i++){
    p.fromBufferAttribute(points,i).applyMatrix4(body.matrixWorld);p.toArray(coords,i*3);
    // Remove the three rectangular crate pieces from the author's carry pose.
    boxCorner[i]=Math.abs(Math.abs(p.x-.337)-.167)<.012&&
      p.y>.85&&p.y<1.18&&Math.abs(p.z)<.233;
    if(p.y>.92&&p.y<1.44){
      const arm=T.MathUtils.smoothstep(p.x,.09,.34)*T.MathUtils.smoothstep(Math.abs(p.z),.15,.217);
      reach[i*3]=.12*arm;reach[i*3+1]=.65*arm;
    }
    stride[i*3]=Math.sign(p.z)*.25*(1-T.MathUtils.smoothstep(p.y,.06,.89));
  }
  const kept=[],index=geometry.index;
  for(let i=0;i<index.count;i+=3){
    const a=index.getX(i),b=index.getX(i+1),c=index.getX(i+2);
    if(!(boxCorner[a]&&boxCorner[b]&&boxCorner[c]))kept.push(a,b,c);
  }
  geometry.setIndex(kept);geometry.setAttribute('position',new T.Float32BufferAttribute(coords,3));
  geometry.morphTargetsRelative=true;geometry.morphAttributes.position=[stride,reach].map(a=>new T.Float32BufferAttribute(a,3));
  geometry.computeBoundingSphere();
  const person=new T.Group(),figure=new T.Mesh(geometry,body.material);
  figure.name='Walking body';figure.castShadow=true;person.add(figure);
  for(const part of ['junior','eyes']){
    const head=portraits.getObjectByName('portrait__'+part).clone(true);
    head.position.add(new T.Vector3(.053,1.39,0));person.add(head);
  }
  return person;
}

export function deckHandlers(hull,template,layout,f){
  const pair=[-1,1].map(side=>{
    const person=template.clone(true);person.visible=false;person.rotation.order='YXZ';hull.add(person);
    const home=f.slot.home;
    const waiting=new T.Vector3(home.x+3.7*side,0,home.z+layout.side*1.9);
    return {side,person,waiting,body:person.getObjectByName('Walking body')};
  });
  const contact=new T.Vector3(),direction=new T.Vector3();
  const stand=f.parking.stand,join=stand.at(stand.length),rest=stand.at(0);
  function shoulder(p,side){
    const ahead=({zero:2.14,val:2.68,dauntless:2.62,devastator:2.8})[f.slot.kind]+.59,across=side*2.04,c=Math.cos(p.yaw),s=Math.sin(p.yaw);
    return contact.set(p.x+ahead*c+across*s,0,p.z-ahead*s+across*c);
  }
  return {update(){
    const {phase,phaseTime:t}=f;
    if(!['approach','touchdown','arrest','release','parking','spotting','parked'].includes(phase))return;
    const spotting=phase==='spotting',parked=phase==='parked',taxi=phase==='parking';
    const progress=taxi?T.MathUtils.smoothstep(t,f.laneTiming.end-8,f.laneTiming.end):spotting||parked?1:0;
    for(const {person,side,waiting,body} of pair){
      const pose=spotting?{x:f.model.position.x,z:f.model.position.z,yaw:f.model.rotation.y}:parked?rest:join;
      shoulder(pose,side);
      person.visible=true;
      person.position.lerpVectors(waiting,contact,progress);
      const stepAside=parked?T.MathUtils.smoothstep(t,0,1.5):0;
      person.position.lerp(waiting,stepAside);
      person.position.y=deckHeight(layout,person.position.x)+.014;
      direction.subVectors(contact,waiting);
      const walkingYaw=Math.atan2(-direction.z,direction.x);
      const pushYaw=pose.yaw+Math.PI;
      const turn=T.MathUtils.smoothstep(progress,.78,1);
      person.rotation.y=walkingYaw+Math.atan2(Math.sin(pushYaw-walkingYaw),Math.cos(pushYaw-walkingYaw))*turn;
      const walk=spotting?1:parked?Math.sin(stepAside*Math.PI):Math.sin(progress*Math.PI);
      const beat=Math.sin(f.age*7.7+side);
      body.morphTargetInfluences[0]=walk*beat;body.morphTargetInfluences[1]=turn*(1-stepAside);
      person.position.y+=walk*Math.abs(beat)*.027;
      person.rotation.z=-.11*turn*(1-stepAside);
    }
  },remove(){for(const {person} of pair)person.removeFromParent();}};
}
