import * as T from '../../runtime/vendor/fleet-three.mjs';

function weather(mesh, frame){
  const m=mesh.material.clone();
  const oldCompile=mesh.material.onBeforeCompile;
  const oldKey=mesh.material.customProgramCacheKey();
  m.customProgramCacheKey=()=>oldKey+'/ss168-service';
  m.onBeforeCompile=(shader,renderer)=>{
    oldCompile.call(m,shader,renderer);
    shader.uniforms.subFrame={value:frame};
    shader.vertexShader=shader.vertexShader
      .replace('#include <common>','#include <common>\nuniform mat4 subFrame;varying vec3 subP;')
      .replace('#include <project_vertex>','subP=(subFrame*vec4(position,1.)).xyz;\n#include <project_vertex>');
    shader.fragmentShader=shader.fragmentShader
      .replace('#include <common>','#include <common>\nvarying vec3 subP;')
      .replace('#include <color_fragment>',`#include <color_fragment>
float sx=subP.x,sz=subP.y;
float patches=.5+.5*sin(sx*.39+sin(sx*.18+sz*1.7)+sz*.65);
float band=exp(-pow(abs(sz-3.04-.13*sin(sx*.65))/.62,2.))*(.28+.72*patches);
float drain=exp(-pow(abs(sz-3.15)/1.1,2.))*pow(max(0.,cos(sx*2.94+.35*sin(sx*.22))),10.);
float scuff=exp(-pow(abs(sx+46.)/9.,2.)-pow(abs(sz+.35)/1.35,2.))*patches;
float steelRun=smoothstep(5.2,6.2,sz)*(1.-smoothstep(9.1,9.6,sz))*pow(max(0.,cos(3.7*sx+.42*sin(sx*1.2))),13.);
diffuseColor.rgb*=1.-.065*steelRun;
diffuseColor.rgb*=vec3(1.)+vec3(.12,.18,.13)*band-vec3(.25,.28,.33)*drain+vec3(-.08,.04,.04)*scuff;
`);
  };
  mesh.material=m;
}

function splitScrews(mesh,ship,frame){
  const src=mesh.geometry,positions=[],normals=[];
  const normalFrame=new T.Matrix3().getNormalMatrix(frame);
  for(let i=0;i<src.attributes.position.count;i++){
    positions.push(new T.Vector3().fromBufferAttribute(src.attributes.position,i).applyMatrix4(frame));
    normals.push(new T.Vector3().fromBufferAttribute(src.attributes.normal,i).applyNormalMatrix(normalFrame));
  }
  const screws=[];
  for(const side of [-1,1]){
    const vertices=positions.filter(p=>p.z*side>0);
    const bounds=new T.Box3().setFromPoints(vertices);
    // The forward and aft tips of the hub ellipsoid sit on the actual shaft
    // axis. Blade tips are clocked independently and give an asymmetric box.
    const hub=vertices.filter(p=>Math.abs(p.x-bounds.min.x)<.012||Math.abs(p.x-bounds.max.x)<.012);
    if(!hub.length)throw Error('The published submarine screw hub could not be located');
    const pivot=new T.Box3().setFromPoints(hub).getCenter(new T.Vector3());
    const coords=[],dirs=[];
    for(let i=0;i<(src.index?.count??positions.length);i+=3){
      const ids=[i,i+1,i+2].map(j=>src.index?src.index.getX(j):j);
      if(positions[ids[0]].z*side<=0)continue;
      for(const j of ids){
        const p=positions[j],n=normals[j];
        coords.push(p.x-pivot.x,p.y-pivot.y,p.z-pivot.z);dirs.push(n.x,n.y,n.z);
      }
    }
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(coords,3));
    geo.setAttribute('normal',new T.Float32BufferAttribute(dirs,3));
    geo.computeBoundingSphere();
    const rotor=new T.Mesh(geo,mesh.material);
    rotor.name=side>0?'SS-168 | starboard screw':'SS-168 | port screw';
    rotor.position.copy(pivot);rotor.castShadow=mesh.castShadow;rotor.receiveShadow=mesh.receiveShadow;
    ship.add(rotor);screws.push({rotor,side});
  }
  mesh.visible=false;
  return screws;
}

function washGeometry(center){
  const positions=[],normals=[],alpha=[],phase=[],indices=[];
  const sign=-Math.sign(center.z);
  const rings=9,steps=16;
  for(let k=0;k<5;k++){
    const seed=k*2.39996,length=8.7+3.9*Math.sin(k*9.1)**2;
    for(let j=0;j<19;j++){
      const u=(j+.35+.23*Math.sin(k*2.1))/19,a=seed+sign*(1.62*u+.15*Math.sin(5*u+seed));
      const radius=(.56+(k%3)*.34)*(1.+.28*u),width=(.20+.23*u)*(1.+.18*Math.sin(10*u+seed));
      const x=center.x-.65-length*u,y=center.y+Math.sin(a)*radius+.25*u*u;
      const z=center.z-Math.cos(a)*radius-.22*u*Math.sin(6*u+seed);
      const extent=1.05+.58*u,first=positions.length/3;
      for(let ring=0;ring<=rings;ring++){
        const lat=Math.PI*ring/rings;
        for(let side=0;side<steps;side++){
          const lon=2*Math.PI*side/steps,vx=Math.cos(lat),vy=Math.sin(lat)*Math.cos(lon),vz=Math.sin(lat)*Math.sin(lon);
          positions.push(x+extent*vx,y+width*vy,z+width*vz);
          normals.push(vx/extent,vy/width,vz/width);
          alpha.push(.57*Math.sin(Math.PI*u)**.85);phase.push(length*u-extent*vx,seed);
        }
      }
      for(let ring=0;ring<rings;ring++){
        for(let side=0;side<steps;side++){
          const a0=first+ring*steps+side,b0=first+ring*steps+(side+1)%steps;
          indices.push(a0,a0+steps,b0+steps,a0,b0+steps,b0);
        }
      }
    }
  }
  const geo=new T.BufferGeometry();geo.setIndex(indices);
  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
  geo.setAttribute('washAlpha',new T.Float32BufferAttribute(alpha,1));
  geo.setAttribute('washPhase',new T.Float32BufferAttribute(phase,2));
  return geo;
}

export function installSubDrive(ship){
  if(ship.userData.updateSubDrive)return ship.userData.updateSubDrive;
  ship.updateMatrixWorld(true);
  const frame=new T.Matrix4().copy(ship.matrixWorld).invert(),paint=[],bronze=[],mounted=[];
  ship.traverse(obj=>{
    if(obj.userData.part==='screws')mounted.push(obj);
    if(!obj.isMesh||!obj.visible)return;
    if(/Propeller bronze/.test(obj.material.name))bronze.push(obj);
    if(/Sub • (graphite shell|casing paint|fairwater)/.test(obj.material.name))paint.push(obj);
  });
  if(!mounted.length&&bronze.length!==1)throw Error('Expected the combined bronze screw mesh from the published SS-168');
  for(const mesh of paint)weather(mesh,frame.clone().multiply(mesh.matrixWorld));
  const source=bronze[0],screws=mounted.length ? [] : splitScrews(source,ship,frame.clone().multiply(source.matrixWorld));
  const material=new T.ShaderMaterial({
    uniforms:{at:{value:0}},transparent:true,depthWrite:false,side:T.FrontSide,
    vertexShader:`attribute float washAlpha;attribute vec2 washPhase;varying float strength;varying vec2 phase;varying vec3 viewN,viewP;
      void main(){strength=washAlpha;phase=washPhase;viewN=normalize(normalMatrix*normal);viewP=(modelViewMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*vec4(viewP,1.);}`,
    fragmentShader:`uniform float at;varying float strength;varying vec2 phase;varying vec3 viewN,viewP;
      void main(){float flow=phase.x-at*2.4;
        float w=.50+.27*sin(flow*1.61+phase.y)+.17*sin(flow*2.19-phase.y*1.3);
        float facing=max(0.,dot(normalize(viewN),-normalize(viewP)));
        gl_FragColor=vec4(.13,.30,.32,.155*strength*w*facing);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  for(const rotor of mounted.length?mounted:screws.map(s=>s.rotor)){
    const pivot=ship.worldToLocal(rotor.getWorldPosition(new T.Vector3()));
    const plume=new T.Mesh(washGeometry(pivot),material);
    plume.name='SS-168 | suspended water';ship.add(plume);
  }
  const update=t=>{
    for(const {rotor,side} of screws)rotor.rotation.x=-side*2.2*t;
    material.uniforms.at.value=t;
  };
  ship.userData.updateSubDrive=update;
  return update;
}
