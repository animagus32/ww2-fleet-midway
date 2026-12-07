// Carrier-relative choreography for the miniature exhibit. Tangents are shared
// at each join so heading and speed carry through the circuit and the flare.
import * as T from '../../runtime/vendor/fleet-three.mjs';
import {deckHeight} from './deck_route.js';

const smooth=T.MathUtils.smoothstep,lerp=T.MathUtils.lerp;
export const lapTime=32,climbTime=13,approachTime=23,touchSpeed=23;
const radius=225,width=146,omega=2*Math.PI/lapTime;
const gateSpeed=radius*omega;
const vec=(x,y,z)=>new T.Vector3(x,y,z);
function leg(out,a,b,va,vb,duration,t){
  const u=T.MathUtils.clamp(t/duration,0,1),u2=u*u;
  out.point.copy(a).multiplyScalar(1-3*u2+2*u2*u).addScaledVector(b,3*u2-2*u2*u)
    .addScaledVector(va,duration*u*(1-u)**2).addScaledVector(vb,duration*u2*(u-1));
  out.velocity.copy(a).multiplyScalar((6*u2-6*u)/duration).addScaledVector(b,(6*u-6*u2)/duration)
    .addScaledVector(va,1-4*u+3*u2).addScaledVector(vb,3*u2-2*u);
}
export function carrierCircuit(layout,liftY,touchY,parkPitch,index){
  const side=-layout.side,lane=layout.lane*layout.side,base=deckHeight(layout,0);
  const touchX=layout.wireX-10;
  const bow=vec(layout.bow,liftY,lane),crosswind=vec(239,base+27,side*85);
  const gate=vec(0,base+49,side*width),corner=vec(-224,base+39,side*126);
  const final=vec(-279,base+19,lane),touch=vec(touchX,touchY,lane);
  const startV=vec(40,2.1,0),crossV=vec(0,4,side*28),gateV=vec(-gateSpeed,0,0);
  const cornerV=vec(-22,-2,-side*18),finalV=vec(25,-2.5,0),touchV=vec(touchSpeed,0,0);
  const out={point:vec(),velocity:vec(),yaw:0,pitch:0,bank:0,deckMix:0,gear:0,hook:0};
  const holdTime=12+index*.42,holdR=gateSpeed*holdTime/(2*Math.PI);
  function sample(phase,t){
    const {point,velocity}=out;
    let bank=0,deckMix=0,gear=0,hook=0,pitch;
    if(phase==='climb'){
      if(t<5)leg(out,bow,crosswind,startV,crossV,5,t);
      else leg(out,crosswind,gate,crossV,gateV,climbTime-5,t-5);
      bank=side*.36*smooth(t,0,3)*(1-smooth(t,10,climbTime));
      deckMix=1-smooth(t,0,3);gear=1-smooth(t,.65,1.65);
      pitch=lerp(.17,Math.atan2(velocity.y,Math.hypot(velocity.x,velocity.z))+.04,smooth(t,0,2));
    }else if(phase==='orbit'||phase==='hold'){
      const hold=phase==='hold',period=hold?holdTime:lapTime;
      const angle=2*Math.PI*t/period,c=Math.cos(angle),s=Math.sin(angle);
      if(hold){
        point.set(-holdR*s,gate.y+(9+index)*.5*(1-c),side*(width+holdR*(1-c)));
        velocity.set(-gateSpeed*c,(9+index)*Math.PI/period*s,side*gateSpeed*s);
      }else{
        point.set(-radius*s,gate.y,side*width*c);
        velocity.set(-gateSpeed*c,0,-side*width*omega*s);
      }
      bank=side*(hold?-.32:.33)*smooth(t,0,2)*(1-smooth(t,period-2,period));
    }else{
      if(t<8)leg(out,gate,corner,gateV,cornerV,8,t);
      else if(t<15)leg(out,corner,final,cornerV,finalV,7,t-8);
      else leg(out,final,touch,finalV,touchV,approachTime-15,t-15);
      bank=side*.35*smooth(t,1,6)*(1-smooth(t,12,15));
      gear=smooth(t,9,12);hook=smooth(t,11,14);
      deckMix=smooth(t,16,approachTime);
      const slope=Math.atan2(velocity.y,Math.hypot(velocity.x,velocity.z));
      pitch=lerp(slope+.04,parkPitch,smooth(t,approachTime-2.4,approachTime));
    }
    out.yaw=Math.atan2(-velocity.z,velocity.x);
    out.pitch=pitch??Math.atan2(velocity.y,Math.hypot(velocity.x,velocity.z))+.04;
    Object.assign(out,{bank,deckMix,gear,hook});return out;
  }
  return {sample,holdTime,touchX};
}
