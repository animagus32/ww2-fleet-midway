import {Color,InstancedMesh,Matrix4,PlaneGeometry,ShaderMaterial} from '../../runtime/vendor/fleet-three.mjs';
import {deckHeight} from './deck_route.js';
import {deckPose} from '../fleet-deck-view.mjs';

// Ambient occlusion at ground contact remains visible in the lee of a wing,
// where even a high-resolution sun shadow cannot distinguish a shoe or tyre.
// One instanced batch per layer. No extra texture, shadow pass or pick target.
const patch=new PlaneGeometry(2,2).rotateX(-Math.PI/2);
const shade=new ShaderMaterial({
  transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1,
  vertexShader:`
    varying vec3 spot;
    void main(){
      vec4 p=modelViewMatrix*instanceMatrix*vec4(position,1.);
      spot=vec3(uv*2.-1.,instanceColor.r*(1.-smoothstep(42.,110.,-p.z)));
      gl_Position=projectionMatrix*p;
    }`,
  fragmentShader:`
    varying vec3 spot;
    void main(){
      float falloff=max(0.,1.-dot(spot.xy,spot.xy));
      gl_FragColor=vec4(.018,.024,.032,falloff*falloff*spot.z);
    }`
});

function contacts(parent,spots){
  if(!spots.length)return;
  const mesh=new InstancedMesh(patch,shade,spots.length);
  mesh.name='Deck contact shade';
  const tint=new Color();
  spots.forEach(({x,y,z,width,length,slope=0,strength,slot},index)=>{
    const original=new Matrix4().makeScale(width,1,length);
    original.elements[1]=slope*width;
    original.setPosition(x,y+.008,z);
    mesh.setMatrixAt(index,original);
    mesh.setColorAt(index,tint.setRGB(strength,0,0));
    slot?.pieces.push({mesh,index,original});
  });
  mesh.computeBoundingSphere();
  parent.add(mesh);
  return mesh;
}

export function shadePark(hull,slots,layout,owners){
  const spots=[];
  for(const slot of slots){
    const {home,yaw,kind}=slot;
    const side=Math.sin(yaw),{track,axle}=deckPose[kind];
    function ground(x,z,width,length,strength){
      const slope=deckHeight(layout,x+.5)-deckHeight(layout,x-.5);
      spots.push({x,y:deckHeight(layout,x),z,width,length,slope,strength,slot});
    }
    ground(home.x,home.z-.6*side,3.2,3.7,.21);
    for(const offset of [-track,track]){
      ground(home.x+offset,home.z-axle*side,.53,.95,.58);
    }
  }
  const batch=contacts(hull,spots);
  owners.set(batch,spots.map(p=>p.slot));
}

export function shadeCrew(parent,feet){
  contacts(parent,feet.map(({x,y,z})=>({x,y,z,width:.57,length:.57,strength:.49})));
}
