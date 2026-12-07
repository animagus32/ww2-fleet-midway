import * as T from '../../runtime/vendor/fleet-three.mjs';
import {waterHeightAt} from '../fleet-bow-spray.mjs';
import {EXHIBIT_SCALE} from '../fleet-ocean.mjs';
import {hullLength,mistSprite} from './playback.js';

const up=new T.Vector3(0,1,0), sheetNormal=new T.Vector3(0,0,1), direction=new T.Vector3();
const smooth=T.MathUtils.smoothstep;
const bead=new T.SphereGeometry(1,10,8);
const brass=new T.MeshStandardMaterial({color:0xcab28c,roughness:.38,metalness:.36,emissive:0x392614});
const streak=new T.CylinderGeometry(1,.04,1,8,1,true);
const streakLight=new T.ShaderMaterial({
  transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  vertexShader:`varying float along;varying vec3 n,eye;
    void main(){along=uv.y;n=normalMatrix*normal;
      vec4 p=modelViewMatrix*vec4(position,1.);eye=-p.xyz;gl_Position=projectionMatrix*p;}`,
  fragmentShader:`varying float along;varying vec3 n,eye;
    void main(){
      float core=abs(dot(normalize(n),normalize(eye)));
      gl_FragColor=vec4(mix(vec3(1.,.38,.12),vec3(1.,.85,.54),along),along*(.12+.69*core));
      #include <colorspace_fragment>
    }`
});
const sheet=new T.PlaneGeometry(1,1);
const water=new T.MeshBasicMaterial({color:0xc5e4e8,transparent:true,opacity:.82,depthWrite:false});
const impactLife=2.75;

// Place the staged splash on open water beyond the silhouette of the miniature.
export function splashMark(hull, muzzle, facing) {
  const length=hullLength(hull.name), horizontal=Math.hypot(facing.x,facing.z);
  const dx=facing.x/horizontal, dz=facing.z/horizontal;
  function edge(pos,step,extent) {
    return Math.abs(step)<.0001 ? Infinity : (Math.sign(step)*extent-pos)/step;
  }
  const beyond=Math.max(0,Math.min(edge(muzzle.x,dx,length*.52),edge(muzzle.z,dz,length*.10)));
  const span=beyond+length*2.65;
  return hull.localToWorld(new T.Vector3(muzzle.x+dx*span,0,muzzle.z+dz*span));
}

function foamRing() {
  const material=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,
    uniforms:{alpha:{value:0},wash:{value:0}},vertexShader:`
      varying vec2 st;
      void main(){st=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec2 st;uniform float alpha,wash;
      void main(){float a=atan(st.y,st.x);float d=length(st)+.018*sin(11.*a)+.013*cos(23.*a);
        float rim=1.-smoothstep(.012,.115,abs(d-.78));
        float foam=(1.-smoothstep(.12,.78,d))*wash*(.55+.18*sin(13.*a+d*28.)+.14*cos(19.*st.x-11.*st.y));
        gl_FragColor=vec4(.81,.93,.91,alpha*(foam+rim*(.59+.22*cos(17.*a+d*9.)+.18*sin(8.*a))));
        #include <colorspace_fragment>
      }`});
  const mesh=new T.Mesh(sheet,material);
  mesh.rotation.x=-Math.PI/2;
  return mesh;
}

export function makeImpact(parent) {
  const root=new T.Group(), plume=new T.Group();
  const shell=new T.Group(), head=new T.Mesh(bead,brass), trail=new T.Mesh(streak,streakLight), ring=foamRing();
  shell.add(head,trail);
  const jets=Array.from({length:18},(_,i)=>mistSprite(i%3?0xf1f5f0:0xa2c4cc));
  const drops=new T.InstancedMesh(bead,water,32), dummy=new T.Object3D();
  drops.frustumCulled=false;
  plume.add(ring,...jets,drops);root.add(shell,plume);parent.add(root);
  const start=new T.Vector3(), mark=new T.Vector3(), end=new T.Vector3();
  let absoluteX=0, size=1, arc=0, flightTime=0, streakLength=0, ready=false;

  function begin(muzzle,target,origin,scale) {
    start.copy(muzzle); mark.copy(target); absoluteX=mark.x+origin;
    const span=Math.hypot(mark.x-start.x,mark.z-start.z);
    size=.85+.73*Math.sqrt(scale);
    // Art-directed timing gives the viewer a beat to follow the streak out to sea.
    flightTime=1.45+Math.min(1.25,span/600);
    arc=span*.045;streakLength=Math.min(18,span*.036);
    head.scale.set(.16*size,.55*size,.16*size);
    ready=false;
  }

  function update(age,shift,clock,showWater) {
    root.visible=showWater&&age<flightTime+impactLife;
    ready=root.visible&&age>=flightTime-.28;
    if(!root.visible)return;
    end.copy(mark);end.x-=shift;
    const x=absoluteX/EXHIBIT_SCALE,z=end.z/EXHIBIT_SCALE;
    const level=waterHeightAt(x,z,clock);
    end.y=EXHIBIT_SCALE*level;
    const u=T.MathUtils.clamp(age/flightTime,0,1);
    shell.visible=u<1;
    if(shell.visible){
      direction.subVectors(mark,start);direction.y=end.y-start.y+4*arc*(1-2*u);
      shell.quaternion.setFromUnitVectors(up,direction.normalize());
      const length=streakLength*smooth(u,0,.08);
      trail.scale.set(.13*size,length,.13*size);trail.position.y=-length*.5;
      shell.position.lerpVectors(start,end,u);
      shell.position.x-=(1-u)*shift;
      shell.position.y+=4*arc*u*(1-u);
    }
    const t=age-flightTime;
    plume.position.copy(end);plume.visible=t>=0;
    if(!plume.visible)return;
    const fade=1-smooth(t,1.15,impactLife);
    for(const [i,jet] of jets.entries()){
      const a=i*2.4, p=T.MathUtils.clamp((t-(i%4)*.022)/(1.2+(i%3)*.20),0,1);
      const crest=Math.sin(Math.PI*Math.pow(p,.67));
      // Layers overlap from the impact point to the crown. The outer jets
      // flare sideways as the centre collapses and merges with surface foam.
      const column=i<10, tier=column?i/9:(i%3)*.12;
      const height=column?.12+tier*6.5:.25+tier*5.4;
      const reach=column?(.15+.5*tier)*crest:(.48+3.5*p)*crest;
      jet.position.set(Math.cos(a)*reach*size,size*(.12+crest*height),Math.sin(a)*reach*size);
      const width=column?2.65-1.3*tier:1.25+2.4*p;
      jet.scale.set(size*(width+1.65*p),size*(1.15+crest*(column?2.65:2.1)+.75*p),1);
      jet.material.opacity=fade*Math.min(1,t*18)*(column?.82:.69)*(1-.40*p);
      jet.material.rotation=column?.11*Math.sin(a):.53*Math.sin(a)*crest;
    }
    for(let i=0;i<drops.count;i++){
      const p=T.MathUtils.clamp((t-.05*(i%4))/(1.05+.2*(i%5)),0,1), a=i*2.4;
      const reach=size*(.5+(i%9)*.51)*p;
      dummy.position.set(Math.cos(a)*reach,size*(.12+4*p*(1-p)*(2.9+i%7)),Math.sin(a)*reach);
      const r=size*(.065+i%3*.021)*Math.sin(Math.PI*p);
      dummy.scale.set(r,r*2.1,r);dummy.updateMatrix();drops.setMatrixAt(i,dummy.matrix);
    }
    drops.instanceMatrix.needsUpdate=true;
    const dx=(waterHeightAt(x+.1,z,clock)-level)*10,dz=(waterHeightAt(x,z+.1,clock)-level)*10;
    ring.quaternion.setFromUnitVectors(sheetNormal,direction.set(-dx,1,-dz).normalize());
    ring.position.y=.12;ring.scale.setScalar(size*(1.7+6.2*t));
    ring.material.uniforms.alpha.value=.82*fade*Math.min(1,t*12);
    ring.material.uniforms.wash.value=1-smooth(t,.55,1.85);
  }
  return {root,begin,update,position:plume.position,projectile:shell.position,get scale(){return size;},
    get arrival(){return flightTime;},get duration(){return flightTime+impactLife;},get previewReady(){return ready;}};
}
