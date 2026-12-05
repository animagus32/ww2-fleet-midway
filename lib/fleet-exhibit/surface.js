import * as T from '../../runtime/vendor/fleet-three.mjs';

const loader=new T.TextureLoader();
const textures=new Map();
const fabric=/^(Crew \| (worn ivory cotton|cotton welting|blue work twill|indigo neckerchief|charcoal serge)|Dress \| (faded khaki|cotton drill)|Drill • (blue serge|indigo fatigue|woven webbing|kapok olive)|Fleet \| (dungarees|chambray|kapok)|Sack \| (flax|sun bleached|damp base)|Linen screen|Gear \| canvas olive|CV5 Canvas|CV-5 detail \| (Washed canvas|Faded ticking|Ticking))/;
const labelOf=material=>material.name.replace(/^Web /,'').replace(/(?:\.\d{3})+$/,'');

// Keep the cabins visible through a face-on pane. At grazing angles the same
// pane picks up the sky. Opaque bridge windows retain the painted dark interior.
const glazing = new WeakSet();
export function finishGlazing(material) {
  if (glazing.has(material)) return;
  const label = labelOf(material);
  if (!/^(Air \| canopy|Bridge (glass|• clear marine glass)|CV5 Bridge glass|Haruna \| glass|LST-1 \| windows)$/.test(label)) return;
  glazing.add(material);
  material.metalness = .035;
  material.roughness = material.transparent ? .12 : .21;
  if (!material.transparent) return;
  material.depthWrite = false;
  material.customProgramCacheKey = () => 'exhibit-clear-glazing';
  material.onBeforeCompile = shader => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
float grazing = pow(1. - clamp(dot(normal, geometryViewDir), 0., 1.), 3.);
diffuseColor.a = mix(.18, .76, grazing);
// Alpha compositing would attenuate the reflected light a second time.
outgoingLight += totalSpecular * (1. / diffuseColor.a - 1.) * .72;
#include <opaque_fragment>`);
  };
}

function image(key,url,repeat=false){
  if(!textures.has(key)){
    textures.set(key,loader.loadAsync(url).then(t=>{
      t.colorSpace=T.NoColorSpace;t.anisotropy=4;
      if(repeat)t.wrapS=t.wrapT=T.RepeatWrapping;
      return t;
    }));
  }
  return textures.get(key);
}

export async function applyShipFinish(key,model,config){
  if(!config?.ships[key])return;
  const [atlas,grain]=await Promise.all([image(key,config.images[key]),image('grain',config.grain,true)]);
  model.updateMatrixWorld(true);
  const prepared=new Map();
  function coating(original,matrix){
    const label=labelOf(original);
    const kind=Object.entries(config.kinds).find(([,names])=>names.some(n=>label.startsWith(n)))?.[0];
    if(!kind)return original;
    const cacheKey=original.uuid+'/'+matrix.elements.join(',');
    if(prepared.has(cacheKey))return prepared.get(cacheKey);
    const m=original.clone(),wood=kind==='wood'||kind==='mark';
    const exposed=/edge metal|mast steel|rubbed edges/i.test(label);
    const wetTimber=key==='sub'&&wood;
    m.metalness*=exposed?.83:.22;
    m.bumpMap=grain;m.bumpScale=wood?.0036:.00115;
    const frame=matrix.clone(),normalFrame=new T.Matrix3().getNormalMatrix(frame);
    const spec=new T.Vector4(...config.ships[key]);
    const transverse=wood&&key==='yorktown';
    m.customProgramCacheKey=()=>'ship-finish-5/'+kind+'/'+[transverse,wetTimber,exposed].join('/');
    m.onBeforeCompile=shader=>{
      Object.assign(shader.uniforms,{
        finishFrame:{value:frame}, finishNormalFrame:{value:normalFrame},finishDims:{value:spec},
        finishAtlas:{value:atlas}
      });
      shader.vertexShader=shader.vertexShader.replace('#include <common>',
        '#include <common>\nuniform mat4 finishFrame; uniform mat3 finishNormalFrame; varying vec3 finishP; varying vec3 finishN;');
      shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nvec3 fp=(finishFrame*vec4(position,1.)).xyz; finishP=vec3(fp.x,-fp.z,fp.y); vec3 fn=normalize(finishNormalFrame*normal);finishN=vec3(fn.x,-fn.z,fn.y);');
      const helpers=`
uniform vec4 finishDims;
uniform sampler2D finishAtlas;
varying vec3 finishP;
varying vec3 finishN;
vec4 shipCoordinates(){
  vec3 n=normalize(finishN);
  bool top=${wood||kind==='deck'?'true':kind==='funnel'?'false':'abs(n.z)>.735'};
  float px=finishP.x+((abs(n.x)>.79&&!top)?finishP.y*.83:0.);
  float py=top?finishP.y:finishP.z;
  float band=top?${wood?'3.':'2.'}:step(0.,finishP.y);
  float v=top?(py/finishDims.y+.5):((py-finishDims.z)/(finishDims.w-finishDims.z));
  return vec4(clamp(px/finishDims.x+.5,.0002,.9998),(band+clamp(v,.001,.999))*.25,
              ${transverse?'py/3.67,px/.83':wood?'px/3.67,py/.83':'px/1.31,py/1.09'});
}
`;
      shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\n'+helpers);
      const channel=wood?'r':'g';
      const bump=T.ShaderChunk.bumpmap_pars_fragment.replaceAll('vBumpMapUv','shipCoordinates().zw').replaceAll(').x',').'+channel);
      shader.fragmentShader=shader.fragmentShader.replace('#include <bumpmap_pars_fragment>',bump);
      shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',`
#include <color_fragment>
vec4 coord=shipCoordinates();vec4 surface=texture2D(finishAtlas,coord.xy);
float pore=texture2D(bumpMap,coord.zw).${channel};
diffuseColor.rgb*=surface.rgb*(2.+(pore-.5)*${wood?'.52':'.19'});
${wood?`float wettedWood=clamp((.55-surface.a)*2.8+.22*(.50-pore),0.,1.);
diffuseColor.rgb*=mix(vec3(1.),vec3(.78,.82,.84),wettedWood);`:''}
${kind==='steel'?`
// A patchy damp edge follows the waterline on the upright shell plates,
// paired with subtle waterline contact AO and a faint dry salt line above.
float shellSide = smoothstep(.50,.86,abs(normalize(finishN).y));
float tide = .74 + .26*sin(finishP.x*.14) + .14*cos(finishP.x*.31+1.2) + .46*(surface.g-.5) + .15*(pore-.5);
float wetFilm = shellSide*(1.-smoothstep(tide-.32,tide+.40,finishP.z))*smoothstep(-2.4,-.25,finishP.z);
float waterAO = shellSide*(1.-smoothstep(-.15,.65,finishP.z))*smoothstep(-1.4,-.1,finishP.z);
float saltD = (finishP.z-(tide+.42))*2.2;
float saltLine = shellSide*exp(-saltD*saltD)*.07;
diffuseColor.rgb *= mix(vec3(1.),vec3(.62,.70,.72),wetFilm);
diffuseColor.rgb *= 1.-.15*waterAO;
diffuseColor.rgb = mix(diffuseColor.rgb,vec3(.56,.59,.60),saltLine);`:''}
`);
      shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,surface.a,.86);'+
        (wood?'\nroughnessFactor=mix(roughnessFactor,clamp(.34+.25*pore,.32,.64),'+(wetTimber?'.50+.40*wettedWood':'.47*wettedWood')+');':'')+
        (exposed?'\nroughnessFactor=mix(.32,.50,pore);':kind==='steel'?'\nroughnessFactor=clamp(roughnessFactor,.44,.96);\nroughnessFactor=mix(roughnessFactor,.18+.10*pore,.86*wetFilm);':''));
    };
    prepared.set(cacheKey,m);return m;
  }
  model.traverse(obj=>{
    if(obj.isMesh)obj.material=Array.isArray(obj.material)
      ?obj.material.map(m=>coating(m,obj.matrixWorld)):coating(obj.material,obj.matrixWorld);
  });
}

export async function applyFabricFinish(model, config){
  if(!config?.grain)return;
  const pieces=[];
  model.traverse(object=>{
    if(!object.isMesh)return;
    const materials=[].concat(object.material);
    if(materials.some(m=>fabric.test(labelOf(m))))pieces.push([object,materials]);
  });
  if(!pieces.length)return;
  const grain=await image('grain',config.grain,true);
  model.updateMatrixWorld(true);
  const prepared=new Map();
  function weave(material, matrix){
    if(!fabric.test(labelOf(material)))return material;
    const key=material.uuid+'/'+matrix.elements.join(',');
    if(prepared.has(key))return prepared.get(key);
    const finish=material.clone(), frame=matrix.clone();
    finish.name=material.name;
    finish.bumpMap=grain;finish.bumpScale=.00072;
    finish.customProgramCacheKey=()=>'exhibit-fabric-wear';
    finish.onBeforeCompile=shader=>{
      shader.uniforms.clothFrame={value:frame};
      shader.vertexShader=shader.vertexShader.replace('#include <common>',
        '#include <common>\nuniform mat4 clothFrame; varying vec3 clothPosition;')
        .replace('#include <begin_vertex>',
          '#include <begin_vertex>\nclothPosition=(clothFrame*vec4(position,1.)).xyz;');
      shader.fragmentShader=shader.fragmentShader.replace('#include <common>',
        '#include <common>\nvarying vec3 clothPosition;')
        .replace('#include <bumpmap_pars_fragment>',T.ShaderChunk.bumpmap_pars_fragment
          .replaceAll('vBumpMapUv','(clothPosition.xy+clothPosition.zy*.63)*26.'))
        .replace('#include <color_fragment>',`
#include <color_fragment>
vec2 clothUV=clothPosition.xy+clothPosition.zy*.63;
vec3 weave=texture2D(bumpMap,clothUV*26.).rgb;
float wear=texture2D(bumpMap,clothUV*.46).g;
float wash=smoothstep(.38,.66,wear);
diffuseColor.rgb*=mix(vec3(.83,.80,.74),vec3(1.055,1.035,.99),wash)
                  *(1.+(weave.r-.5)*.15);`);
    };
    prepared.set(key,finish);
    return finish;
  }
  for(const [object,materials] of pieces){
    const coated=materials.map(m=>weave(m,object.matrixWorld));
    object.material=Array.isArray(object.material)?coated:coated[0];
  }
}
