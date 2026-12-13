// Aircraft-local projections follow each GLTF instance independently of its course.
import * as T from '../../runtime/vendor/fleet-three.mjs';
import {repairSbdBadges,restoreWingRoundels} from './sbd_badge.js';

const specs={
  wildcat:[8.76,11.58,.84], dauntless:[10.06,12.65,.95], zero:[9.06,12,.68],
  val:[10.20,14.37,.82], devastator:[10.67,15.24,1]
};
// Cowl station and the appearance of its trailing stain on each model.
// The finish is illustrated wear, rather than a reconstruction of one aircraft's service history.
const exhaustFilm={
  wildcat:[.174,.74,.114,.40], dauntless:[.165,.91,.103,.43],
  zero:[.195,.89,.108,.49], val:[.162,1.01,.100,.49], devastator:[.157,1.10,.121,.38],
};
const paint=/^Air \| (?:Atlantic blue grey|Pacific blue grey|warm ash grey|amber grey|naval light grey|cowl lacquer)(?: fabric)?(?:\.\d+)?$/;
const paintedDetails=/^(?:Aircraft detail \| (?:blue gray|olive gray|cowl lacquer)|Douglas detail \| (?:blue-grey framing|ribbed underside|ribbed blue-grey))(?:\.\d+)?$/;
const clean=m=>m.name.replace(/^Web /,'');
const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
const masks=new Map();

export function airWearMask(key,url){
  if(!url||!(key in specs||key==='park'||key==='yorktown'))return null;
  if(!masks.has(url))masks.set(url,new T.TextureLoader().loadAsync(url).then(texture=>{
    texture.colorSpace=T.NoColorSpace;texture.anisotropy=4;return texture;
  }).catch(error=>{masks.delete(url);throw error;}));
  return masks.get(url);
}

function carrierAircraft(node){
  for(let p=node;p;p=p.parent){
    if(!/deck[\s_]+aircraft/i.test(p.name))continue;
    if(/SBD.?3/i.test(p.name))return [p,'dauntless'];
    if(/TBD.?1/i.test(p.name))return [p,'devastator'];
  }
  return null;
}

function parkedFrames(root){
  // The compressed park uses one quantization frame per geometry batch and
  // carries its deck placement in instance matrices. Register each original
  // paint shell against the measured source-mesh extent before instancing.
  const frames={};
  const anchors={'Air | warm ash grey':['zero',-5.0736,-.735],
                 'Air | amber grey':['val',-5.8809834,.17806888]};
  root.traverse(node=>{
    if(!node.isMesh||Array.isArray(node.material))return;
    const hit=anchors[clean(node.material).replace(/(?:\.\d{3})+$/,'')];
    if(!hit)return;
    const [kind,minX,minUp]=hit,geo=node.geometry,vertices=geo.attributes.position.count;
    if(frames[kind]&&frames[kind].vertices>=vertices)return;
    geo.computeBoundingBox();const bounds=geo.boundingBox,span=specs[kind][1];
    if(bounds.max.z-bounds.min.z<1e-5)return;
    const scale=span/(bounds.max.z-bounds.min.z);
    const frame=new T.Matrix4().makeScale(scale,scale,scale);
    frame.setPosition(minX-scale*bounds.min.x,minUp-scale*bounds.min.y,-span*.5-scale*bounds.min.z);
    frames[kind]={frame,count:node.isInstancedMesh?node.count:1,vertices};
  });
  return frames;
}

function register(geo,kind,frame,stance,folded){
  if(geo.getAttribute('airServicePosition'))return;
  const positions=geo.attributes.position,normals=geo.attributes.normal;
  const normalFrame=new T.Matrix3().getNormalMatrix(frame);
  const point=new T.Vector3(),normal=new T.Vector3();
  const [length,span]=specs[kind];
  const data=new Float32Array(positions.count*4);
  const surface=new Float32Array(positions.count*3);
  const c=Math.cos(1.34),s=Math.sin(1.34);
  for(let i=0;i<positions.count;i++){
    point.fromBufferAttribute(positions,i).applyMatrix4(frame);
    normal.fromBufferAttribute(normals,i).applyNormalMatrix(normalFrame);
    let x=point.x,y=-point.z,z=point.y,ny=-normal.z,nz=normal.y;
    if(stance){
      const xx=x+.2502,zz=z-1.6253;
      x=.9840*xx+.1782*zz;z=-.1782*xx+.9840*zz;
      nz=-.1782*normal.x+.9840*nz;
    }
    if(folded){
      const sign=Math.sign(y),dy=Math.abs(y)-2.73,dz=z+.18;
      if(dy>-.31&&dz>.25&&x>-1.8&&x<3.36&&c*dy+s*dz>0){
        y=sign*(2.73+c*dy+s*dz);z=-.18-s*dy+c*dz;nz=-s*sign*ny+c*nz;
      }
    }
    const u=clamp(.56+x/length,.001,.999),plan=clamp(.5+y/span,.002,.998);
    const profile=clamp((z+1.22)/2.95,.002,.998),exposure=clamp((Math.abs(nz)-.22)/.55,0,1);
    const j=4*i;
    data[j]=u;data[j+1]=(1+profile)/3;data[j+2]=((nz<0?2:0)+plan)/3;
    data[j+3]=exposure*exposure*(3.-2.*exposure);
    surface[3*i]=x;surface[3*i+1]=y;surface[3*i+2]=z;
  }
  geo.setAttribute('airWearUV',new T.BufferAttribute(data,4));
  geo.setAttribute('airServicePosition',new T.BufferAttribute(surface,3));
}

function finish(original,texture,kind,cache){
  const signature=original.uuid+'/'+kind;
  if(cache.has(signature))return cache.get(signature);
  const m=original.clone();m.name=original.name;
  const fabric=/ fabric(?:\.\d+)?$/.test(clean(original));
  // Lacquer and doped fabric reflect as coatings. Bare metal appears only
  // where the mask exposes a chip in a metal panel.
  m.metalness=fabric?0:Math.min(.08,m.metalness);
  const cowling=clean(original).includes('cowl lacquer');
  if(fabric)m.roughness=Math.max(.77,m.roughness);
  else if(cowling)m.roughness=Math.min(.35,m.roughness);
  else m.roughness=clamp(m.roughness*.91,.42,.68);
  const [length,,strength]=specs[kind];
  const [cowl,reach,width,density]=exhaustFilm[kind];
  const profile=new T.Vector4((.44-cowl)*length-.10,reach,width,density);
  m.onBeforeCompile=shader=>{
    original.onBeforeCompile(shader);
    Object.assign(shader.uniforms,{airWearMask:{value:texture},airWearStrength:{value:strength},
      airExhaustFilm:{value:profile}});
    shader.vertexShader=shader.vertexShader.replace('#include <common>',
      '#include <common>\nattribute vec4 airWearUV; attribute vec3 airServicePosition; varying vec4 airFilmUV; varying vec3 airService;')
      .replace('#include <begin_vertex>','#include <begin_vertex>\nairFilmUV=airWearUV; airService=airServicePosition;');
    shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
uniform sampler2D airWearMask;
uniform float airWearStrength;
uniform vec4 airExhaustFilm;
varying vec4 airFilmUV;
varying vec3 airService;

float aircraftExhaustDeposit(vec3 p){
  float fromCowl=airExhaustFilm.x-p.x;
  float aft=max(fromCowl,0.);
  float along=smoothstep(-.03,.26,fromCowl)*exp(-aft/airExhaustFilm.y);
  float height=(p.z+.31+min(aft,1.7)*.046)/(airExhaustFilm.z+aft*.061);
  float across=smoothstep(.29,.49,abs(p.y))*(1.-smoothstep(.85,1.20,abs(p.y)));
  return airExhaustFilm.w*along*exp(-height*height)*across;
}`)
      .replace('#include <color_fragment>',`#include <color_fragment>
vec3 film=mix(texture2D(airWearMask,airFilmUV.xy).rgb,texture2D(airWearMask,airFilmUV.xz).rgb,airFilmUV.w)*airWearStrength;
film.r=clamp(film.r+aircraftExhaustDeposit(airService)*(.82+.32*film.g),0.,1.);
${fabric?'film.g=clamp(film.g+.35*film.b,0.,1.);film.b=0.;':''}
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.41,.425,.404),.36*film.g);
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.036,.032,.026),.80*film.r);
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.45,.46,.425),.68*film.b);`)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+.21*film.r+.16*film.g-.28*film.b,.13,1.);')
      .replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>\nmetalnessFactor=mix(metalnessFactor,.78,clamp(film.b,0.,1.));');
  };
  m.customProgramCacheKey=()=>'airframe-coating-v4/'+(fabric?'fabric':'paint');cache.set(signature,m);return m;
}

export async function applyAirWear(key,root,url,mask=airWearMask(key,url)){
  repairSbdBadges(key,root);
  restoreWingRoundels(key,root);
  if(!mask||root.userData.airWear)return;
  const texture=await mask,prepared=new Map();
  const park=key==='park'?parkedFrames(root):null;
  const shouldCoat=material=>paint.test(clean(material))||(key in specs&&paintedDetails.test(clean(material)));
  const inventory={};root.updateMatrixWorld(true);
  root.traverse(node=>{
    if(!node.isMesh||!node.geometry.attributes.normal)return;
    const list=Array.isArray(node.material)?node.material:[node.material];
    if(!list.some(shouldCoat))return;
    let kind=key,frame=node.matrixWorld,folded=false,stance=false;
    if(key==='yorktown'){
      const subject=carrierAircraft(node);if(!subject)return;
      kind=subject[1];frame=subject[0].matrixWorld.clone().invert().multiply(node.matrixWorld);
      folded=kind==='devastator';
    }else if(key==='park'){
      const label=list.map(clean).join(' ');
      if(label.includes('warm ash'))kind='zero';
      else if(label.includes('amber grey'))kind='val';
      else kind=Object.keys(park).find(k=>park[k].count===(node.isInstancedMesh?node.count:1));
      if(!kind||!park[kind])return;
      frame=park[kind].frame;stance=kind==='val';
    }
    register(node.geometry,kind,frame,stance,folded);
    const coat=m=>shouldCoat(m)?finish(m,texture,kind,prepared):m;
    node.material=Array.isArray(node.material)?list.map(coat):coat(list[0]);
    inventory[kind]=(inventory[kind]||0)+1;
  });
  root.userData.airWear=inventory;
}
