import {Group, Mesh, PlaneGeometry, ShaderMaterial, MathUtils} from '../../runtime/vendor/fleet-three.mjs';

// Centres, dimensions and peak opacity of irregular sea-level fog banks, in metres.
const banks = [
    [118, 11, 46, 180, 25, .63],
    [142, 13, 91, 225, 29, .36],
    [-114, 9, 31, 150, 22, .43],
    [-165, 12, 89, 212, 28, .43],
    [214, 13, -135, 276, 30, .53],
    [-159, 15, -245, 295, 35, .54],
    [-414, 14, -344, 306, 39, .67],
    [-472, 19, -414, 295, 43, .60],
    [126, 21, -556, 382, 45, .55],
    [489, 27, -722, 490, 60, .51],
    [-591, 20, -790, 355, 44, .59],
    [562, 19, 372, 326, 45, .43],
];
const period = 1820;

const fogFragment = `
    uniform float clock, phase, density;
    uniform vec3 horizonColor, zenithColor, lightColor, sunDir;
    varying vec2 vUv;
    varying vec3 world;

    float hash(vec2 p){
        p=fract(p*vec2(.1031,.11369));
        p+=dot(p,p.yx+19.19);
        return fract(p.x*p.y);
    }
    float noise(vec2 p){
        vec2 i=floor(p), f=fract(p);
        f=f*f*(3.-2.*f);
        return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
            mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
    }
    void main(){
        vec2 p=vUv*2.-1.;
        vec2 flow=vec2(phase-clock*.011, phase*.44+clock*.006);
        float rolls=noise(vec2(5.7*vUv.x,2.5*vUv.y)+flow);
        float wisps=noise(vec2(16.2*vUv.x,7.7*vUv.y)+1.8*flow);
        float threads=noise(vec2(32.4*vUv.x,18.3*vUv.y)+3.1*flow);
        p.y+=(rolls-.49)*.50;
        float edge=1.-smoothstep(.27,.97,length(p));
        float baseSoft=smoothstep(0.,.22,vUv.y);
        float pattern=rolls*.62+wisps*.29+threads*.09;
        float opacity=edge*baseSoft*smoothstep(.20,.79,pattern+.20*edge)*density;
        opacity*=smoothstep(14.,52.,distance(cameraPosition,world));
        if(opacity<.004)discard;

        vec3 towardView=normalize(world-cameraPosition);
        float sunward=pow(max(0.,dot(towardView,sunDir)),4.5);
        vec3 fog=mix(horizonColor,vec3(.48,.56,.62),.42);
        vec3 base=mix(zenithColor*.58,fog,.76);
        vec3 color=mix(base,fog,smoothstep(.10,.86,vUv.y)*.65+pattern*.29);
        color=mix(color,lightColor*.84,sunward*(.18+.28*pattern));
        gl_FragColor=vec4(color,opacity);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
    }
`;

export function seaMist(uniforms){
    const group=new Group();
    group.name='Sea mist';
    const plane=new PlaneGeometry(1,1);
    const sheets=banks.map(([x,y,z,width,height,opacity],i)=>{
        const material=new ShaderMaterial({
            uniforms:{clock:uniforms.clock, horizonColor:uniforms.horizonColor, zenithColor:uniforms.zenithColor,
                lightColor:uniforms.lightColor, sunDir:uniforms.sunDir, phase:{value:7.31*i}, density:{value:0}},
            transparent:true, depthTest:true, depthWrite:false,
            vertexShader:`varying vec2 vUv; varying vec3 world;
                void main(){vUv=uv;world=(modelMatrix*vec4(position,1.)).xyz;
                    gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);}`,
            fragmentShader:fogFragment,
        });
        const mesh=new Mesh(plane,material);
        mesh.scale.set(width,height,1);
        group.add(mesh);
        return {mesh,x,y,z,opacity};
    });
    function update(camera,origin,anchor,visibility){
        const time=uniforms.clock.value, ax=anchor?.x??0, az=anchor?.z??0;
        for(const {mesh,x,y,z,opacity} of sheets){
            const u=MathUtils.euclideanModulo(x-origin-2.55*time-ax+period*.5,period)-period*.5;
            const v=MathUtils.euclideanModulo(z+1.65*time-az+period*.5,period)-period*.5;
            const fade=1-MathUtils.smoothstep(Math.max(Math.abs(u),Math.abs(v)),period*.32,period*.49);
            // Keep sea mist banks clear of the hero vessel's bow and hull so distant haze frames the ship cleanly.
            const clearShip=MathUtils.smoothstep(Math.hypot(u,v),185,330);
            mesh.position.set(ax+u,y,az+v);
            mesh.quaternion.copy(camera.quaternion);
            mesh.material.uniforms.density.value=opacity*fade*clearShip*visibility;
        }
    }
    return {group,update};
}
