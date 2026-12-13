import * as T from '../../runtime/vendor/fleet-three.mjs';
import layout from './flag-layout.json' with {type:'json'};

const clock={value:0};
const textures=new Map();

export function setFlagTime(t){
  if(Number.isFinite(t))clock.value=t;
}

export function flagCenter(input){
  const a=layout[input==='carrier'?'ship':input]?.[0];
  if(!a)return null;
  return [a.anchor[0]-.5*a.size[0],a.anchor[2]-.54*a.size[1],-a.anchor[1]];
}

export function flagLens(input){
  const centre=flagCenter(input);
  if(!centre)return null;
  const [x,y,z]=centre;
  return {aim:centre,eye:[x-1.2,y+.45,z+4.8],fov:32,shadow:4.5,
    title:'风中旗帜',desc:'旗绳一侧保持固定，阵风沿旗布传向自由的一边。'};
}

function textile(style){
  if(textures.has(style))return textures.get(style);
  const c=document.createElement('canvas');c.width=760;c.height=400;
  const ctx=c.getContext('2d'),image=ctx.createImageData(c.width,c.height);
  const colors=[[.85,.83,.76],[.64,.198,.147],[.18,.263,.348]],pi=Math.PI;
  for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){
    const u=(x+.5)/c.width,v=(y+.5)/c.height;
    let ink=0;
    if(style==='48 stars'){
      ink=Math.floor(13*v)%2?0:1;
      if(u<.4&&v<7/13){
        const dx=((u%.05)-.025)*1.90,dy=v%(7/78)-7/156;
        const t=(Math.atan2(dx,-dy)+2*pi)%(2*pi),index=Math.floor(t/(pi/5)),a=t-index*pi/5;
        const ra=index%2?.382:1,rb=index%2?1:.382;
        const radius=.0307*ra*rb*Math.sin(pi/5)/(rb*Math.sin(pi/5-a)+ra*Math.sin(a));
        ink=dx*dx+dy*dy<radius*radius?0:2;
      }
    }else if(style==='rays'||style==='akagi'){
      const dx=(u-(style==='akagi'?.36:.385))*(style==='akagi'?1.636:1.847),dy=v-.50;
      ink=dx*dx+dy*dy<.22**2||Math.cos(16*Math.atan2(dy,dx))>0?1:0;
    }else ink=style==='red signal'?(u>.30&&u<.7?1:0):(v<.5?2:0);
    const grain=1+.009*Math.sin(u*351*pi)+.009*Math.sin(v*177*pi)+.005*Math.sin((u+v)*79*pi);
    const i=(y*c.width+x)*4;
    for(let k=0;k<3;k++)image.data[i+k]=Math.round(255*colors[ink][k]*grain);
    image.data[i+3]=255;
  }
  ctx.putImageData(image,0,0);
  const texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace;texture.anisotropy=4;
  textures.set(style,texture);return texture;
}

// Spatial derivatives give the moving cloth the same curved lighting as the
// silhouette. Coordinates are on the hoist, so the ship can turn or pitch.
const waveGLSL=`
uniform float flagTime;
uniform vec4 flagShape;
uniform vec2 flagEdge;
vec3 flagPoint(vec2 actualUV){
 float u=clamp(actualUV.x,0.,1.),v=1.-clamp(actualUV.y,0.,1.);
 float l=flagShape.x,h=flagShape.y,p=flagShape.z;
 float x=flagEdge.x*h*v-l*u;
 float y=flagEdge.y*h*v+u*l*(.034*sin(5.7*u+.65*v+p)-.014);
 float z=-h*v*(1.-flagShape.w*u)-.063*l*pow(u,1.3)+.019*l*u*sin(5.*u+.6*v+p);
 float a=6.18*u+.55*v+p-1.495996502*flagTime;
 float b=12.44*u-.78*v+.69*p-2.473695003*flagTime;
 y+=l*(.091*pow(u,1.12)*sin(a)+.030*pow(u,1.17)*sin(b));
 z+=l*(.023*pow(u,1.12)*cos(a-.58)+.012*pow(u,1.17)*sin(b+.4));
 return vec3(x,z,-y);
}`;

function wavingMaterial(m,a,withNormals){
  const shape=new T.Vector4(...a.size,a.phase,a.style.includes('signal')?.24:.025);
  const edge=new T.Vector2(...a.edge);
  m.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,{flagTime:clock,flagShape:{value:shape},flagEdge:{value:edge}});
    shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\n'+waveGLSL)
      .replace('#include <begin_vertex>','vec3 transformed=flagPoint(uv);');
    if(withNormals)shader.vertexShader=shader.vertexShader.replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>
vec3 du=flagPoint(uv+vec2(.0015,0.))-flagPoint(uv-vec2(.0015,0.));
vec3 dv=flagPoint(uv+vec2(0.,.0015))-flagPoint(uv-vec2(0.,.0015));
objectNormal=normalize(cross(du,-dv));`);
  };
  m.customProgramCacheKey=()=>withNormals?'bunting-surface-1':'bunting-shadow-1';
  return m;
}

export function makeWindFlag(a,map=textile(a.style)){
  const [l,h]=a.size,nx=32,ny=14,p=[],uv=[],ix=[];
  for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){
    const u=i/nx,v=j/ny;
    // The bounding volume includes the moving tips; the shader supplies the soft folds.
    p.push(-l*u+a.edge[0]*h*v,-h*v,-a.edge[1]*h*v);uv.push(u,1-v);
  }
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){
    const k=j*(nx+1)+i;ix.push(k,k+1,k+nx+2,k,k+nx+2,k+nx+1);
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(p,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(ix);
  geo.computeVertexNormals();geo.computeBoundingSphere();geo.boundingSphere.radius+=l*.20;
  const mat=wavingMaterial(new T.MeshStandardMaterial({map,roughness:.88,metalness:0,side:T.DoubleSide}),a,true);
  const flag=new T.Mesh(geo,mat);flag.name=a.name+' | wind';flag.castShadow=true;flag.receiveShadow=true;
  flag.customDepthMaterial=wavingMaterial(new T.MeshDepthMaterial({map,depthPacking:T.RGBADepthPacking,side:T.DoubleSide}),a,false);
  flag.position.set(a.anchor[0],a.anchor[2],-a.anchor[1]);
  return flag;
}

function clothMaterial(style,mat){
  const name=mat?.name.replace(/^Web /,'')||'';
  return (style==='48 stars'&&name.startsWith('CV5 Signal '))||
    /Hinomaru|Flag white|stencil white|Insignia blue/.test(name)||
    (style.includes('signal')&&(/blue serge/.test(name)||/^Canvas(?:\.\d+)?$/.test(name)));
}

function inOld(a,p){
  const [x,y,z]=a.anchor,[l,h]=a.size;
  return p.x>=x-l-.06&&p.x<=x+.07&&Math.abs(-p.z-y)<.68&&p.y>=z-h-.43&&p.y<=z+.065;
}

function hideStaticSheets(root,rows){
  const base=root.matrixWorld.clone().invert(),p=new T.Vector3(),q=new T.Vector3(),r=new T.Vector3();
  const oldBoxes=rows.map(a=>new T.Box3(new T.Vector3(a.anchor[0]-a.size[0]-.09,a.anchor[2]-a.size[1]-.46,-a.anchor[1]-.72),
    new T.Vector3(a.anchor[0]+.09,a.anchor[2]+.09,-a.anchor[1]+.72)));
  let replaced=0;
  root.traverse(node=>{
    if(!node.isMesh)return;
    const source=node.geometry,list=Array.isArray(node.material)?node.material:[node.material];
    if(!rows.some(a=>list.some(m=>clothMaterial(a.style,m))))return;
    const frame=base.clone().multiply(node.matrixWorld);
    source.computeBoundingBox();const bounds=source.boundingBox.clone().applyMatrix4(frame);
    if(!oldBoxes.some(b=>b.intersectsBox(bounds)))return;
    const pos=source.attributes.position,index=source.index;
    const groups=source.groups.length?source.groups:[{start:0,count:index?index.count:pos.count,materialIndex:0}];
    const indices=[],updated=[];let removed=0;
    for(const group of groups){
      const eligible=rows.filter(a=>clothMaterial(a.style,list[group.materialIndex]));
      const start=indices.length;
      for(let i=group.start;i<group.start+group.count;i+=3){
        const a=index?index.getX(i):i,b=index?index.getX(i+1):i+1,c=index?index.getX(i+2):i+2;
        if(eligible.length){
          p.fromBufferAttribute(pos,a);q.fromBufferAttribute(pos,b);r.fromBufferAttribute(pos,c);
          p.add(q).add(r).multiplyScalar(1/3).applyMatrix4(frame);
          if(eligible.some(row=>inOld(row,p))){removed++;continue;}
        }
        indices.push(a,b,c);
      }
      updated.push([start,indices.length-start,group.materialIndex]);
    }
    if(!removed)return;
    replaced+=removed;
    const geo=source.clone();geo.setIndex(indices);
    if(source.groups.length){geo.clearGroups();for(const g of updated)geo.addGroup(...g);}
    node.geometry=geo;
  });
  return replaced;
}

function addStaff(root){
  const mat=new T.MeshStandardMaterial({color:0x88949b,roughness:.70,metalness:.21});
  const line=new T.MeshStandardMaterial({color:0x485358,roughness:.83});
  function spar(a,b,r,r2,m){
    const v=new T.Vector3(a[0],a[2],-a[1]),q=new T.Vector3(b[0],b[2],-b[1]);
    const delta=q.clone().sub(v),o=new T.Mesh(new T.CylinderGeometry(r2,r,delta.length(),9),m);
    o.position.copy(v).lerp(q,.5);o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),delta.normalize());
    o.name='Haruna stern ensign staff';o.castShadow=true;o.receiveShadow=true;root.add(o);
  }
  spar([-108.81,0,5.01],[-109.10,0,10.66],.075,.043,mat);
  spar([-108.82,0,5.03],[-108.86,0,5.74],.126,.093,mat);
  spar([-109.08,0,10.32],[-108.88,0,5.70],.014,.014,line);
}

export function applyFlagWind(input,root){
  const key=input==='carrier'?'ship':input,rows=layout[key];
  if(!rows||root.userData.windHoists)return;
  root.updateMatrixWorld(true);
  const removed=hideStaticSheets(root,rows.filter(a=>a.source));
  if(key==='haruna')addStaff(root);
  for(const a of rows)root.add(makeWindFlag(a));
  root.userData.windHoists={count:rows.length,removed};
}
