import * as T from '../../runtime/vendor/fleet-three.mjs';
import {deckHeight} from './deck_route.js';

const shaft=new T.CylinderGeometry(1,1,1,10),up=new T.Vector3(0,1,0);
const metal=new T.MeshStandardMaterial({color:0x52565a,metalness:.56,roughness:.48});
const hookMetal=new T.MeshStandardMaterial({color:0x95968e,metalness:.55,roughness:.44});
const direction=new T.Vector3();
function rod(mesh,a,b,radius){
  direction.subVectors(b,a);mesh.position.copy(a).lerp(b,.5);
  mesh.scale.set(radius,direction.length(),radius);mesh.quaternion.setFromUnitVectors(up,direction.normalize());
}
const hookX=-2.65,hookY=-.48,reach=1.86;
export function tailHook(model,pitch,clearance){
  const pivot=new T.Group(),tip=new T.Object3D();
  const arm=new T.Mesh(shaft,hookMetal),shoe=new T.Mesh(shaft,metal);
  pivot.position.set(hookX,hookY,0);tip.position.set(-reach,0,0);
  rod(arm,new T.Vector3(),tip.position,.065);
  rod(shoe,tip.position,new T.Vector3(-reach-.15,.19,0),.095);
  pivot.add(arm,shoe,tip);model.add(pivot);
  const s=Math.sin(pitch),c=Math.cos(pitch);
  const down=Math.asin(T.MathUtils.clamp((clearance+hookX*s+hookY*c-.16)/reach,-1,1))-pitch;
  const offsetX=hookX*c-hookY*s-reach*Math.cos(pitch+down);
  return {tip,offsetX,set(amount){pivot.rotation.z=T.MathUtils.lerp(-.065,down,amount);}};
}

// A dedicated working pendant sits between two fixed wires in the display mesh.
export function arrestingWire(hull,layout){
  const x=layout.wireX,y=deckHeight(layout,x)+.16;
  const left=new T.Vector3(x,y,-layout.wireHalf),right=new T.Vector3(x,y,layout.wireHalf);
  const rest=new T.Vector3(x,y,layout.lane*layout.side),point=rest.clone(),caught=rest.clone();
  const a=new T.Mesh(shaft,metal),b=new T.Mesh(shaft,metal);
  hull.add(a,b);
  function draw(){rod(a,left,point,.077);rod(b,point,right,.077);}
  draw();
  return {point,rest,engage(tip){
    hull.worldToLocal(tip.getWorldPosition(point));caught.copy(point);draw();
  },release(fraction){point.lerpVectors(caught,rest,fraction);draw();},
  reset(){point.copy(rest);caught.copy(rest);draw();}};
}
