import {bindParts} from '../exhibit-parts.mjs';
import * as T from '../../runtime/vendor/fleet-three.mjs';

const period=54, radius=505, tau=2*Math.PI;

// A slowly turning scenic pass in Yorktown's floating reference frame. The
// period matches the exhibition loop, including camera following at its seam.
export function bomberPose(seconds){
  const angle=tau*seconds/period;
  const along=Math.sin(angle), across=Math.cos(angle);
  return {
    x:-153+radius*along, y:86+2.5*Math.sin(2*angle), z:359-radius*across,
    yaw:-Math.atan2(along,across),
    dx:radius*tau/period*across, dy:5*tau/period*Math.cos(2*angle), dz:radius*tau/period*along,
    along, across
  };
}

function stowAirbrakeRail(mesh){
  const {geometry}=mesh, {index}=geometry;
  if(!index)return;
  const points=geometry.attributes.position, p=new T.Vector3(), kept=[];
  for(let i=0;i<index.count;i+=3){
    const a=index.getX(i),b=index.getX(i+1),c=index.getX(i+2);
    p.set((points.getX(a)+points.getX(b)+points.getX(c))/3,
      (points.getY(a)+points.getY(b)+points.getY(c))/3,
      (points.getZ(a)+points.getZ(b)+points.getZ(c))/3).applyMatrix4(mesh.matrixWorld);
    const span=Math.abs(p.z), deck=-.37+.59*Math.max(0,(span/6.325-.18)/.82);
    // The display airframe's raised rim shares its upper paint primitive. Its
    // narrow band is above the wing surfaces and outside the fuselage.
    if(span>.92&&span<4.84&&p.x>-.43&&p.x<.63&&p.y>deck+.40&&p.y<deck+.65)continue;
    kept.push(a,b,c);
  }
  if(kept.length!==index.count){
    mesh.geometry=geometry.clone();mesh.geometry.setIndex(kept);
  }
}

export function cruiseAirframe(model,distant=true){
  const airframe=model.clone(true);
  airframe.updateMatrixWorld(true);
  const gear=airframe.getObjectByName('DeckGear');
  if(gear)gear.visible=false;
  let hinged=false;
  airframe.traverse(node=>{if(node.userData.part==='brakes')hinged=true;});
  airframe.traverse(node=>{
    if(!node.isMesh)return;
    const name=node.material?.name||'';
    if(!hinged&&/Brake lacquer|Douglas detail \| muted red lip/i.test(name))node.visible=false;
    if(!hinged&&/Air \| Pacific blue grey(?:\.\d{3})?$/.test(name))stowAirbrakeRail(node);
    // These planes are distant scenery. Avoid rendering their separate shadow
    // draws in the ship's close-up shadow map.
    if(distant)node.castShadow=false;
  });
  return airframe;
}

export function installBomberFormation(stage,model){
  const anchor=new T.Group();anchor.name='Yorktown · airborne SBD-3 tracking point';
  const first=cruiseAirframe(model), second=first.clone(true);
  const bombers=[first,second];
  for(const [index,airframe] of bombers.entries()){
    airframe.name='Yorktown · SBD-3 Dauntless '+(index+1);
    airframe.userData.parts=bindParts(airframe);
    airframe.userData.velocity=new T.Vector3();
    airframe.userData.passGain=.29;
    stage.add(airframe);
  }
  stage.add(anchor);
  stage.userData.bombers=bombers;
  stage.userData.bomberGroup=anchor;
  return (time,ship)=>{
    const {x,y,z,yaw,dx,dy,dz,along,across}=bomberPose(time);
    anchor.position.set(x+ship.position.x,y,z+ship.position.z);
    anchor.updateMatrixWorld();
    for(const [i,airframe] of bombers.entries()){
      const side=i===0?-1:1;
      airframe.position.set(anchor.position.x+side*(16*along+9*across),
        y+side*1.8,anchor.position.z+side*(9*along-16*across));
      airframe.userData.velocity.set(dx,dy,dz);
      airframe.rotation.set(.135+side*.022,yaw,Math.atan2(dy,Math.hypot(dx,dz)),'YXZ');
      airframe.userData.parts.update(time,{turn:airframe.rotation.x*2,pitch:airframe.rotation.z*3,cruise:true});
    }
  };
}
