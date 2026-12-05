import * as T from '../../runtime/vendor/fleet-three.mjs';
import stations from './bow_stations.json' with {type:'json'};
import bowLace from './bow_lace.json' with {type:'json'};
import {waterHeightAt} from '../fleet-bow-spray.mjs';
import {EXHIBIT_SCALE} from '../fleet-ocean.mjs';

// Sections measured at the waterline in the finished scene. +X is forward.
export const bowStations=stations;
const dropGeometry=new T.SphereGeometry(1,6,4);
dropGeometry.computeBoundingSphere();
const dynamicDraw=0x88e8; // WebGL DYNAMIC_DRAW for the animated droplet transforms.
const dropMaterial=new T.MeshStandardMaterial({
  color:0xe4eded,emissive:0x96a3a6,emissiveIntensity:.14,
  roughness:.64,metalness:0,transparent:true,opacity:.52,depthWrite:false,
});
const smooth=v=>{const x=Math.max(0,Math.min(1,v));return x*x*(3-2*x);};

// Match the dimensions and floating origin in the rendered sea.
function heightAt(x,z,time){
  return EXHIBIT_SCALE*waterHeightAt(x/EXHIBIT_SCALE,z/EXHIBIT_SCALE,time);
}

function droplets(id,side){
  const hull=stations[id],size=Math.sqrt(hull.span/205),rows=hull.sections;
  let state=197+Array.from(id).reduce((s,c)=>s+c.charCodeAt(0)*13,0)+(side<0?31:0);
  const rnd=()=>{state=(state*48271)%2147483647;return state/2147483647;};
  const points=[];
  for(let family=0;family<34;family++){
    const p=(rnd()**1.35)*2.999,i=Math.floor(p),w=p-i;
    const x=rows[i][0]*(1-w)+rows[i+1][0]*w,b=rows[i][1]*(1-w)+rows[i+1][1]*w;
    const rate=.58+.46*rnd(),phase=rnd(),aft=(1.7+3.5*rnd())*size;
    const reach=(1.25+2.5*rnd())*size+.39*aft,peak=(.65+1.36*rnd())*size,gate=.08+.36*rnd();
    for(let j=0;j<7;j++){
      const v=j/6,sag=(rnd()-.5)*.7;
      const px=x+j*.10*size+.32*sag,pz=side*(b+.20+v*.23+.10*rnd()),py=-.02+.12*rnd();
      const vx=-(aft+.32*sag)*(.83+.43*v),vz=side*reach*(.76+.52*v),height=peak*(.76+.47*v);
      let r=(.018+.024*rnd())*size*(1-.42*v);if(j>=5)r*=.65;
      const sx=r*(2.45+1.15*rnd()),sz=r*(.75+.45*rnd()),sy=r*(.42+.24*rnd());
      points.push({px,py,pz,vx,vz,height,rate,phase:phase-.040*j+.10*rnd(),gate:gate+(j>=5?.12:0),sx,sy,sz});
    }
  }
  return points;
}

let veilMaterial;
const sheetTime={value:0};
function sheet(hull,side){
  if(!veilMaterial){
    const map=new T.TextureLoader().load('data:image/png;base64,'+bowLace);
    map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;
    veilMaterial=new T.MeshStandardMaterial({map,transparent:true,depthWrite:false,side:T.DoubleSide,
      roughness:.68,metalness:0,emissive:0x8a979a,emissiveIntensity:.10});
    veilMaterial.onBeforeCompile=shader=>{
      shader.uniforms.sheetTime=sheetTime;
      shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\nuniform float sheetTime;')
        .replace('#include <map_fragment>',`
          vec2 bowUv=vMapUv+vec2(.022*sin(12.*vMapUv.x+6.*vMapUv.y-.92*sheetTime),
                                   .045*sin(19.*vMapUv.x-4.*vMapUv.y+.74*sheetTime));
          `+T.ShaderChunk.map_fragment.replaceAll('vMapUv','bowUv')+`
          // Keep the bottom waterline collar crisp and feather only the upper/aft edges into mist.
          float uFeather=smoothstep(0.,.07,vMapUv.x)*(1.-smoothstep(.76,1.,vMapUv.x));
          float vFeather=1.-smoothstep(.60,.98,vMapUv.y);
          float breakup=.76+.24*sin(34.*bowUv.x+17.*bowUv.y-2.4*sheetTime)*cos(23.*bowUv.x-29.*bowUv.y+1.8*sheetTime);
          diffuseColor.a*=uFeather*vFeather*breakup*.92;
          `);
    };
  }
  const rows=[[hull.stem,.06],...hull.sections],last=rows.at(-1);
  rows.push([last[0]-.018*hull.span,last[1]+.006*hull.span]);
  const size=Math.sqrt(hull.span/205),base=[],arc=[],uv=[],ix=[];
  for(let i=0;i<=60;i++){
    const u=i/60,k=Math.min(Math.floor(u*5),4),w=u*5-k;
    const x=rows[k][0]*(1-w)+rows[k+1][0]*w,b=rows[k][1]*(1-w)+rows[k+1][1]*w;
    for(let j=0;j<9;j++){
      const v=j/8;
      base.push(x,-.48,side*(b+.15));
      arc.push(-1.25*v*v*size,size*(4.15*v+.38*Math.sin(Math.PI*v)),side*size*(.24+4.4*v**1.44));
      uv.push(u,v);
      if(i&&j){const n=i*9+j;ix.push(n-10,n-1,n,n-10,n,n-9);}
    }
  }
  const geo=new T.BufferGeometry();geo.setIndex(ix);
  geo.setAttribute('position',new T.Float32BufferAttribute(base,3));
  geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  // Relative morphs give the sheet continuous height and outward reach without
  // replacing its mesh on every frame.
  geo.morphTargetsRelative=true;geo.morphAttributes.position=[new T.Float32BufferAttribute(arc,3)];
  const normals=[];
  for(let i=0;i<base.length;i+=3)normals.push(.12,.69,side*.71);
  geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
  geo.computeBoundingSphere();
  return new T.Mesh(geo,veilMaterial);
}

export function installBowSpray(ship,id,cruiseSpeed){
  const hull=stations[id];
  const [x,beam]=hull.sections[1],pose=new T.Object3D(),world=new T.Vector3();
  const flanks=[-1,1].map(side=>{
    const points=droplets(id,side),mesh=new T.InstancedMesh(dropGeometry,dropMaterial,points.length);
    mesh.name='Bow spray | '+id+(side>0?' starboard':' port');
    mesh.instanceMatrix.setUsage(dynamicDraw);
    mesh.boundingSphere=dropGeometry.boundingSphere.clone();
    mesh.boundingSphere.center.set(x,2,side*beam);
    mesh.boundingSphere.radius=.12*hull.span+5;
    const veil=sheet(hull,side);veil.name='Bow sheet | '+id;
    ship.add(mesh,veil);
    return {side,points,mesh,veil,last:null};
  });
  function step(t,oceanOrigin=0){
    sheetTime.value=t;
    let strength=0;
    for(const f of flanks){
      if(f.last?.t===t){strength=Math.max(strength,f.last.entry);continue;}
      world.set(x,0,f.side*beam).applyMatrix4(ship.matrixWorld);
      const wx=world.x+oceanOrigin,wz=world.z;
      const contact=heightAt(wx,wz,t)-world.y;
      const dt=f.last?t-f.last.t:0;
      const rise=dt>.001&&dt<.3?(contact-f.last.contact)/dt:
        (heightAt(wx+.12*cruiseSpeed,wz,t+.12)-heightAt(wx-.12*cruiseSpeed,wz,t-.12))/.24;
      const entry=.055+.945*smooth((.39+.33*contact+.42*rise)/1.44);
      f.last={t,contact,entry};
      strength=Math.max(strength,entry);
      f.mesh.position.y=contact+hull.wakeLift*.83-.08;
      const power=.24+.76*entry;
      f.veil.position.y=f.mesh.position.y;
      f.veil.morphTargetInfluences[0]=power;
      for(const [i,p] of f.points.entries()){
        const age=T.MathUtils.euclideanModulo(t*p.rate+p.phase,1),run=age*power;
        const lift=4*age*(1-age)*p.height*(.15+1.16*entry)-.74*age*age;
        const gate=smooth((entry-p.gate+.18)/.43);
        const scale=gate*Math.sin(Math.PI*age)**.65*(.26+.86*entry);
        pose.position.set(p.px+p.vx*run,p.py+lift,p.pz+p.vz*run);
        pose.scale.set(p.sx*scale,p.sy*scale,p.sz*scale);
        pose.updateMatrix();f.mesh.setMatrixAt(i,pose.matrix);
      }
      f.mesh.instanceMatrix.needsUpdate=true;
    }
    ship.userData.bowSprayStrength=strength;
  }
  return step;
}
