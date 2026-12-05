import * as T from '../../runtime/vendor/fleet-three.mjs';
let tile;
export function attachExhaust(ship,id,library,onLoad) {
  const plumes=library?.ships?.[id==='ship'?'carrier':id];
  if(!plumes)return null;
  tile??=new T.TextureLoader().load(library.tile,onLoad);
  tile.wrapS=tile.wrapT=T.RepeatWrapping;
  const clock={value:0},density={value:1},meshes=[];
  const material=new T.ShaderMaterial({uniforms:{t:{value:tile},flow:clock,density},side:T.DoubleSide,
    transparent:true,depthWrite:false,forceSinglePass:true,
    vertexShader:`attribute float dilution; varying vec2 st; varying float strength;
      void main(){st=uv;strength=dilution;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`uniform sampler2D t; uniform float flow,density; varying vec2 st; varying float strength;
      void main(){
        float n1=texture2D(t,st-vec2(flow*.042,0.)).r;
        float n2=texture2D(t,st*vec2(1.85,1.45)-vec2(flow*.078,flow*.014)+vec2(0.,.31)).r;
        float billow=n1*.64+n2*.36;
        float a=billow*strength*density;
        if(a<.004)discard;
        // Dense bunker-oil core near the funnel lip softening to lit maritime haze downwind.
        float disperse=clamp(1.-strength*density*.85+.25*n2,0.,1.);
        vec3 core=vec3(.028,.031,.035);
        vec3 mist=vec3(.24,.255,.265);
        vec3 color=mix(core,mist,smoothstep(.15,.92,disperse))*(.82+.34*n1);
        gl_FragColor=vec4(color,a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`});
  for(const plume of plumes){
    const g=new T.BufferGeometry(),pos=plume.pos.flatMap(([x,y,z])=>[x,z,-y]);
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
    g.setAttribute('uv',new T.Float32BufferAttribute(plume.uv.flat(),2));
    g.setAttribute('dilution',new T.Float32BufferAttribute(plume.alpha,1));
    g.setIndex(plume.quads.flatMap(([a,b,c,d])=>[a,b,c,a,c,d]));
    const mesh=new T.Mesh(g,material);mesh.name=id+' underway exhaust';ship.add(mesh);meshes.push(mesh);
  }
  return {
    update(t,strength=1){
      clock.value=t;density.value=strength;
      for(const mesh of meshes)mesh.visible=strength>.005;
    },
    dispose(){
      for(const mesh of meshes){mesh.removeFromParent();mesh.geometry.dispose();}
      material.dispose();
    }
  };
}

