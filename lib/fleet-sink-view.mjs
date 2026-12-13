import {
    BufferGeometry, CylinderGeometry, Float32BufferAttribute, Mesh, MeshStandardMaterial, Points, ShaderMaterial,
} from '../runtime/vendor/fleet-three.mjs';
import {waterHeightAt} from './fleet-bow-spray.mjs';
import {visitSinkingParticles, WRECK_PARTICLES_PER_SHIP} from './fleet-sink-effects.mjs';
import {LEAK_PARTICLES_PER_SUB, visitSubLeakParticles} from './fleet-sub-leaks.mjs';
import {SPLASH_PARTICLES, visitAirSplash} from './fleet-airframe-view.mjs';

export function createSinkingPainter(scene, bufferHeight, shipCount) {
    const capacity = shipCount*(WRECK_PARTICLES_PER_SHIP+LEAK_PARTICLES_PER_SUB)+12*SPLASH_PARTICLES;
    const geometry = new BufferGeometry();
    const positions = new Float32BufferAttribute(new Float32Array(capacity*3),3);
    const details = new Float32BufferAttribute(new Float32Array(capacity*3),3);
    geometry.setAttribute('position',positions);
    geometry.setAttribute('detail',details);
    const particles = new Points(geometry,new ShaderMaterial({
        transparent:true,depthWrite:false,uniforms:{bufferHeight},
        vertexShader:`
            uniform float bufferHeight;
            attribute vec3 detail;
            varying vec2 style;
            void main(){
                vec4 mv=modelViewMatrix*vec4(position,1.);
                gl_Position=projectionMatrix*mv;
                float maxSize=detail.z==3. ? 54. : 26.;
                gl_PointSize=clamp(detail.x*bufferHeight*projectionMatrix[1][1]/max(.1,-2.*mv.z),1.,maxSize);
                style=detail.yz;
            }`,
        fragmentShader:`
            varying vec2 style;
            void main(){
                vec2 p=2.*gl_PointCoord-1.;
                if(style.y<.5) p.x*=1.46;
                if(style.y>3.5) p.y*=3.;
                else if(style.y>1.5 && style.y<2.5) p.y*=1.62;
                float r=length(p);
                float a=1.-smoothstep(.43,1.,r);
                vec3 color=vec3(.85,.93,.91);
                if(style.y>2.5 && style.y<3.5){
                    a=exp(-4.*r*r)*(1.-smoothstep(.7,1.,r));
                    color=vec3(.76,.85,.85);
                } else if(style.y>.5){
                    float ring=(1.-smoothstep(.04,.35,abs(r-.62)))*(1.-smoothstep(.83,1.,r));
                    float glint=1.-smoothstep(.12,.43,length(p-vec2(-.22,-.26)));
                    a=.67*ring+.30*glint;
                    color=mix(vec3(.58,.76,.75),vec3(.95,1.,.98),max(glint,.54*ring));
                }
                gl_FragColor=vec4(color,style.x*a);
            }`,
    }));
    particles.frustumCulled = false;
    particles.name = 'Sinking spray and bubbles';
    scene.add(particles);

    const plank = new CylinderGeometry(.5,.47,1,5);
    const plate = new CylinderGeometry(.51,.43,1,4);
    const fragments = [];
    return function paint(surfaces, time, leaks = [], crashes = []) {
        let particleCount = 0, fragmentCount = 0;
        const emit = (x,y,z,size,opacity,kind) => {
            positions.setXYZ(particleCount,x,y,z);
            details.setXYZ(particleCount,size,opacity,kind);
            particleCount++;
        };
        for (const leak of leaks) visitSubLeakParticles(leak,time,emit);
        for (const plane of crashes) visitAirSplash(plane,time,emit);
        for (const surface of surfaces) {
            visitSinkingParticles(surface,time,emit);
            for (const piece of surface.debris) {
                let mesh = fragments[fragmentCount++];
                if (!mesh) {
                    mesh = new Mesh(plank,new MeshStandardMaterial({transparent:true,depthWrite:false,roughness:.77}));
                    mesh.name = 'Floating wreckage';
                    fragments.push(mesh);
                    scene.add(mesh);
                }
                const water = waterHeightAt(piece.x,piece.z,time);
                mesh.visible = true;
                mesh.geometry = piece.wood ? plank : plate;
                mesh.material.color.setHex(piece.wood ? 0x958066 : 0x606d6e);
                mesh.material.metalness = piece.wood ? .04 : .52;
                mesh.material.opacity = piece.opacity;
                mesh.position.set(piece.x,water+.027,piece.z);
                mesh.rotation.set(
                    (water-waterHeightAt(piece.x,piece.z+.8,time))/.8+.09*Math.sin(time*2+piece.turn),
                    piece.turn,
                    (waterHeightAt(piece.x+.8,piece.z,time)-water)/.8,
                    'YXZ');
                mesh.scale.set(piece.length, .095, piece.length*piece.width);
            }
        }
        for (let i=fragmentCount;i<fragments.length;i++) fragments[i].visible = false;
        geometry.setDrawRange(0,particleCount);
        particles.visible = particleCount > 0;
        if (particleCount) {
            for (const attr of [positions,details]) {
                attr.clearUpdateRanges();
                attr.addUpdateRange(0,particleCount*3);
            }
            positions.needsUpdate = true;
            details.needsUpdate = true;
        }
    };
}
