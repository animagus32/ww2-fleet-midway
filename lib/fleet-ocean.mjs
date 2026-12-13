import {
    ACESFilmicToneMapping, BackSide, BufferGeometry, Color, EquirectangularReflectionMapping, SRGBColorSpace, Float32BufferAttribute, Mesh, PlaneGeometry, Points,
    RepeatWrapping, ShaderMaterial, SphereGeometry, TextureLoader, Vector2, Vector3,
} from '../runtime/vendor/fleet-three.mjs';
import {SWELLS} from './fleet-bow-spray.mjs';
import {readFleetData} from './fleet-assets.mjs';

const SURFACE_SHIPS = 6;
const MAX_AIR_SHADOWS = 12;
const MAX_WATER_TRACKS = 18;
export const sunlight = new Vector3(-.70, .27, -.65).normalize();

export function lightFleetMaterials(scene, renderer, ocean) {
    const environment = ocean.cloud.clone();
    environment.mapping = EquirectangularReflectionMapping;
    environment.colorSpace = SRGBColorSpace;
    environment.needsUpdate = true;
    scene.environment = environment;
    scene.environmentIntensity = .42;
    renderer.toneMapping = ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.02;
}

// Both scenes use the same sea coordinates. The exhibit displays full-size artwork.
export const EXHIBIT_SCALE = 261 / 46;
export async function loadOcean(unitsPerWave = 1) {
    const {maps, shipWash, breakerRibbons} = await readFleetData('catalog');
    const loader = new TextureLoader();
    const urls = [maps.sky, maps.ripples, shipWash, breakerRibbons];
    if (maps.windSea) urls.push(maps.windSea);
    const textures = await Promise.all(urls.map(url => loader.loadAsync(url)));
    for (const map of textures) {
        map.wrapS = map.wrapT = RepeatWrapping;
        map.anisotropy = 4;
    }
    return createSea(textures, unitsPerWave);
}

// The grid concentrates its vertices near the tracked object, while the outer rings reach the horizon.
const swellShader = `
    uniform float clock;
    uniform float units, origin;
    uniform vec4 swells[${SWELLS.length}];
    vec3 surfaceSwell(vec2 p){
        vec3 result=vec3(0.);
        for(int i=0;i<${SWELLS.length};i++){
            vec4 w=swells[i];
            float phase=dot(w.xy,p)-w.z*clock;
            result+=vec3(sin(phase),w.xy*cos(phase))*w.w;
        }
        return result;
    }`;

const exhibitWindWaves = `
    uniform sampler2D windSea;
    vec3 windBand(vec2 ocean,vec2 axis,float tile,float speed,vec2 offset,float footprint){
        vec2 across=vec2(-axis.y,axis.x);
        vec2 p=vec2(dot(ocean,axis)-clock*speed,dot(ocean,across));
        vec3 field=texture2D(windSea,p/tile+offset).rgb;
        // At grazing angles a pixel spans several crests along its long axis.
        float resolved=1.-smoothstep(.0055,.028,footprint/tile);
        vec2 slope=(field.rg-.5)*(7.*resolved);
        float variance=max(0.,16.*field.b-dot(slope,slope));
        return vec3(axis*slope.x+across*slope.y,variance);
    }
    float breakingCrest(vec4 wind, vec2 p, float bend, float offset, vec2 dx, vec2 dy){
        float cycle=(1.5707963-dot(p,wind.xy)+wind.z*clock)/6.2831853+.11+bend;
        vec2 edge=normalize(vec2(-wind.y,wind.x))*.034;
        vec2 gradient=-wind.xy/6.2831853;
        float age=fract(cycle);
        vec2 atlas=vec2(dot(edge,p)+.382*floor(cycle)+offset,age);
        // Different texture segments belong to different crests. Filter
        // within the segment to avoid a stripe across the phase boundary.
        float ribbon=textureGrad(ribbons,atlas,vec2(dot(edge,dx),dot(gradient,dx)),
            vec2(dot(edge,dy),dot(gradient,dy))).r;
        return ribbon*smoothstep(.01,.052,age)*(1.-smoothstep(.66,.92,age));
    }
`;

const exhibitSkyClouds = `
    uniform float clock, cloudCover;

    // Sample the photographed upper sky at different elevations for a low
    // bank and a thinner layer of broken cloud. The azimuth wraps seamlessly.
    float photographedCloud(vec2 uv){
        vec3 photo=texture2D(cloudMap,uv,.25).rgb;
        return dot(photo,vec3(.26,.57,.17))+1.05*(photo.r-photo.b);
    }

    vec3 layeredSky(vec3 dir){
        vec3 sky=skyAt(dir,true);
        if(undersea>.5 || cloudCover<=0. || dir.y<=.006)return sky;
        float elevation=clamp(dir.y,0.,1.);
        float azimuth=atan(dir.z,dir.x)/(2.*PI);
        float glow=pow(max(0.,dot(dir,sunDir)),5.);
        float sunForward=pow(max(0.,dot(dir,sunDir)),18.);

        vec2 highUV=vec2(azimuth+.115-clock*.0007,.612+.29*pow(elevation,.63));
        float high=smoothstep(.34,.73,photographedCloud(highUV));
        vec3 highColor=mix(zenithColor*.56+horizonColor*.24,horizonColor*.62+lightColor*.42,.20+.62*glow);
        sky=mix(sky,highColor,.50*high*smoothstep(.018,.11,elevation)*cloudCover);

        vec2 bankUV=vec2(azimuth-.041-clock*.0014,.539+.32*smoothstep(.006,.44,elevation));
        float density=photographedCloud(bankUV);
        float bank=smoothstep(.32,.69,density);
        float rim=max(0.,bank-smoothstep(.32,.69,photographedCloud(bankUV+vec2(.0035,-.004))));
        vec3 base=mix(horizonColor*.27,zenithColor*.42,.56);
        vec3 lit=horizonColor*.66+lightColor*(.25+.24*glow+.16*sunForward);
        vec3 bankColor=mix(base,lit,clamp(.14+.42*smoothstep(.44,.82,density)+rim*(.46+.34*glow),0.,1.));
        // Dissolve low cloud banks smoothly into the marine horizon layer.
        float marineFade=smoothstep(.008,.095,elevation);
        bankColor=mix(horizonColor*.88,bankColor,marineFade);
        return mix(sky,bankColor,.82*bank*smoothstep(.006,.055,elevation)*cloudCover);
    }
`;

function createSea([sky, waves, foam, ribbons, windSea = waves], unitsPerWave) {
    const exhibit = unitsPerWave === EXHIBIT_SCALE;
    const hulls = new Float32Array(SURFACE_SHIPS * 4);
    const beamScale = new Float32Array(SURFACE_SHIPS).fill(1);
    const styles = new Float32Array(SURFACE_SHIPS * 4);
    const wreckWash = new Float32Array(SURFACE_SHIPS * 4);
    const waterTracks = new Float32Array(MAX_WATER_TRACKS * 4);
    const airShadows = new Float32Array(MAX_AIR_SHADOWS*4);
    const uniforms = {
        swells: {value: new Float32Array(SWELLS.flatMap(w => [w.kx,w.kz,w.frequency,w.height]))},
        airShadows:{value:airShadows}, shadowCount:{value:0},
        cloudMap:{value:sky}, sunDir:{value:sunlight.clone()},
        horizonColor:{value:new Color(0xdac1a1)}, zenithColor:{value:new Color(0x789fbb)},
        lightColor:{value:new Color(0xffdfaf)},
        waterColor:{value:new Color(0x092431)}, scatterColor:{value:new Color(0x134a54)},
        hazeDensity:{value:exhibit ? .00044 : .0013}, seaChop:{value:1.0},
        undersea:{value:0},
        origin:{value:0}, units:{value:unitsPerWave}, shoreCenter:{value:new Vector2(90000,90000)},
        ribbons:{value:ribbons}, windSea:{value:windSea}, waves: {value: waves}, foam: {value: foam}, clock: {value: 0},
        waterTracks: {value: waterTracks}, trackCount: {value: 0},
        hulls: {value: hulls}, styles: {value: styles},
        ...(exhibit ? {cloudCover:{value:1}} : {wreckWash:{value:wreckWash},beamScale:{value:beamScale}}),
    };
    const atmosphere = `uniform sampler2D cloudMap;
uniform vec3 sunDir;
uniform vec3 horizonColor;
uniform vec3 zenithColor;
uniform vec3 lightColor;
uniform float undersea;
const float PI = 3.14159265;
vec3 skyAt(vec3 dir, bool disc){
 float h=clamp(dir.y,0.,1.);
 if(undersea>.5) {
  float up=clamp(.34+.67*dir.y,0.,1.);
  float bands=.5+.5*sin(8.0*dir.x+3.7*dir.z+2.8*dir.y)+.23*sin(19.*dir.x+7.*dir.z);
  vec3 water=mix(vec3(.006,.034,.059),vec3(.13,.38,.40),pow(up,1.45));
  water+=mix(lightColor,vec3(.37,.67,.71),.77)*smoothstep(.39,1.6,bands)*pow(up,2.1)*.10;return water;
 }
 vec3 q=normalize(vec3(dir.x,.11+1.6*pow(h,.72),dir.z));
 vec2 uv=vec2(atan(q.z,q.x)/(2.*PI)+.67,asin(q.y)/PI+.5);
 // A choppy surface reflects a cone of sky directions. Prefilter the clouds
 // for water so a cloud edge cannot paint a hard, pale island on the sea.
 vec3 sampled=disc?texture2D(cloudMap,uv).rgb:textureLod(cloudMap,uv,4.6).rgb;
 float l=dot(sampled,vec3(.26,.57,.17));
 float cloud=smoothstep(.36,.77,l+1.22*(sampled.r-sampled.b));
 float dotS=max(0.,dot(dir,sunDir));
 float halo=pow(dotS,6.);
 vec3 grad=mix(horizonColor,zenithColor,pow(h,.40));
 // Subtle marine boundary-layer haze softens the lowest few degrees of sky.
 float mistBand=exp(-h*15.);
 grad=mix(grad,horizonColor*(.94+.08*halo),mistBand*.38);
 grad+=lightColor*.18*halo*(1.-.46*h);
 vec3 shade=mix(horizonColor*.30,zenithColor*.42,smoothstep(.0,.32,h));
 vec3 shade2=mix(shade,mix(horizonColor,lightColor,.48)*(1.02+halo*.45),smoothstep(.58,.90,l));
 float cloudContrast=disc?.92:mix(.56,.16,smoothstep(.10,.57,h));
 grad=mix(grad,shade2,cloud*smoothstep(.0,.065,h)*cloudContrast);
 grad+=lightColor*(.24*pow(dotS,52.) + .38*pow(dotS,380.));
 if(disc)grad+=lightColor*(3.2*smoothstep(.99993,.999975,dotS))*(1.-cloud*.58);
 return grad;
}
`;
    const dome = new Mesh(new SphereGeometry(6000,32,18),new ShaderMaterial({
        uniforms, side: BackSide, depthWrite: false, depthTest: false,
        vertexShader: `varying vec3 ray;
void main(){ray=position;vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position=p.xyww;}
`,
        fragmentShader: atmosphere + (exhibit ? exhibitSkyClouds : '') + `varying vec3 ray;
void main(){gl_FragColor=vec4(${exhibit ? 'layeredSky(normalize(ray))' : 'skyAt(normalize(ray),true)'},1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}
`,
    }));
    dome.renderOrder = -5; dome.frustumCulled = false;
    const lagoonShader = `
        float lagoonSwell(vec2 point){
            vec2 lagoon=(point-shoreCenter)/vec2(367.,209.);
            return mix(.04,1.,smoothstep(.42,1.05,length(lagoon)));
        }
    `;
    const surface = new Mesh(new PlaneGeometry(2,2,112,112),new ShaderMaterial({
        uniforms,
        vertexShader: swellShader + (exhibit ? 'uniform vec2 shoreCenter;' + lagoonShader : '') + `
            varying vec3 pos;
            void main(){
                vec2 domain=position.xy*(vec2(115.)+5900.*pow(abs(position.xy),vec2(5.)));
                pos=(modelMatrix*vec4(domain*units,0.,1.)).xyz;
                pos.y+=units*surfaceSwell((pos.xz+vec2(origin,0.))/units).x*(1.-smoothstep(180.,400.,length(domain)))${exhibit ? '*lagoonSwell(pos.xz)' : ''};
                gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
            }`,
        fragmentShader: swellShader + atmosphere + `
            uniform sampler2D waves, foam, ribbons;
            uniform vec3 waterColor, scatterColor;
            uniform float hazeDensity, seaChop;
            uniform vec2 shoreCenter;
            uniform int trackCount;
            uniform vec4 waterTracks[${MAX_WATER_TRACKS}];
            uniform vec4 airShadows[${MAX_AIR_SHADOWS}];
            uniform int shadowCount;
            uniform vec4 hulls[${SURFACE_SHIPS}];
            uniform vec4 styles[${SURFACE_SHIPS}];
            ${exhibit ? lagoonShader : `uniform vec4 wreckWash[${SURFACE_SHIPS}];
                uniform float beamScale[${SURFACE_SHIPS}];`}
            ${exhibitWindWaves}
            varying vec3 pos;
            void main(){
                vec3 toPos=pos-cameraPosition;
                float camDist=length(toPos);
                vec3 dir=toPos/max(camDist,.0001);
                vec2 ocean=(pos.xz+vec2(origin,0.))/units;
                vec2 dx=dFdx(ocean),dy=dFdy(ocean);
                float footprint=max(length(dx),length(dy));
                float detail=smoothstep(.02,.36,abs(dir.y));
                float farSmooth=1.-smoothstep(1.1,8.5,footprint);
                float swellVis=1.-smoothstep(.45,3.2,footprint);
                vec2 uv=ocean*.009;
                vec2 slow=texture2D(waves,uv*.34+vec2(clock*.00055,0.),1.4).rg-.5;
                vec2 slow2=texture2D(waves,uv.yx*.49+vec2(-.00042*clock,.00038*clock)+vec2(.37,.61),1.5).rg-.5;
                vec2 fine=texture2D(waves,uv-vec2(0.,clock*.00075),1.3).gr-.5;
                vec3 sw=surfaceSwell(ocean);
                ${exhibit ? 'float swellStrength=lagoonSwell(pos.xz);' : 'float swellStrength=1.;'}
                float fineVis=1.-smoothstep(2.2,11.5,footprint);
                vec2 slope=((slow*.058+slow2*.044)*farSmooth+fine*(.032*detail*fineVis))*seaChop
                    -sw.yz*swellVis*(detail*swellStrength);
                float lostVar=(1.-fineVis*fineVis)*.0020*seaChop*seaChop+(1.-swellVis*swellVis)*.0012;

                // The two directional bands travel at different speeds in world space.
                // Their mipmaps carry both the resolved slope and subpixel roughness.
                vec2 strewn=vec2(dot(ocean,vec2(.9,-.43)),dot(ocean,vec2(.43,.9)));
                vec3 gust=texture2D(waves,strewn*vec2(.043,.083)-vec2(.013,.018)*clock,.7).rgb;
                vec2 gustDx=dFdx(gust.rg),gustDy=dFdy(gust.rg);
                float wind=(.62+.74*smoothstep(.18,.74,gust.b))*seaChop;
                vec3 rollers=windBand(ocean,vec2(-.92,.392),112.,2.25,vec2(.31,.17),footprint);
                vec3 chop=windBand(ocean,vec2(-.756,.655),37.,1.28,vec2(.07,.68),footprint);
                vec2 shortWaves=(.066*rollers.xy+.037*chop.xy)*wind;
                lostVar+=(.066*.066*rollers.z+.037*.037*chop.z)*wind*wind;
                float medVis=1.-smoothstep(.85,4.2,footprint);
                float ripples=1.-smoothstep(.22,1.35,footprint);
                vec3 grain=texture2D(waves,strewn*vec2(.19,.36)-vec2(.058,.031)*clock,.5).rgb;
                vec3 grain2=texture2D(waves,strewn.yx*vec2(.34,.27)+vec2(.044,-.039)*clock,.6).rgb;
                slope+=shortWaves+wind*(.066*(gust.rg-.5)*medVis+(.095*(grain.rg-.5)+.062*(grain2.rg-.5))*ripples);
                lostVar+=(1.-medVis*medVis)*.0028*wind*wind+(1.-ripples*ripples)*.0095*wind*wind;
                float foamTexture=mix(1.,.55+.58*smoothstep(.18,.78,mix(grain.b,grain2.r,.45)),ripples);

                // Ship wakes, Kelvin wave ridges, aerated prop wash and hull contact shadows.
                float shade=0., wake=0., aerated=0.;
                float bend=(gust.r-.5)*.058+(gust.g-.5)*.032;
                float cap=breakingCrest(swells[1],ocean,bend,.06,dx,dy);
                float crossCap=breakingCrest(swells[0],ocean,-.47*bend,.58,dx,dy);
                float blown=smoothstep(.26,.76,mix(gust.r,gust.b,.60));
                float patchMask=smoothstep(.24,.74,texture2D(waves,uv*.85+vec2(.17,-.23)-vec2(clock*.0012),1.4).b);
                float capFade=1.-smoothstep(.55,3.2,footprint);
                wake=(.22*cap+.11*crossCap)*(.18+.82*blown*patchMask)*capFade*swellStrength*min(1.4,seaChop);
                // Subtle wind-aligned Langmuir foam streaks in heavier chop.
                float langmuir=smoothstep(.66,.92,texture2D(waves,strewn*vec2(.014,.145)-vec2(.006,.004)*clock,1.1).b);
                wake=max(wake,langmuir*.11*smoothstep(.88,1.35,seaChop)*blown*capFade*swellStrength);

                vec2 wakeSlope=vec2(0.);
                for(int i=0;i<${SURFACE_SHIPS};i++){
                    vec4 style=styles[i]; // length, wake opacity, visible hull fraction, bow spray
                    ${exhibit ? 'if(style.z<=0.) continue;' : `
                    vec4 wreck=wreckWash[i];
                    if(style.z<=0. && wreck.x<=0.) continue;
                    `}
                    vec2 delta=(pos.xz-hulls[i].xy)/style.x;
                    if(dot(delta,delta)>10.5) continue;
                    vec2 bow=hulls[i].zw, port=vec2(bow.y,-bow.x);
                    ${exhibit ? '' : 'port /= beamScale[i];'}
                    vec2 local=vec2(dot(delta,bow),dot(delta,port));
                    ${exhibit ? '' : `
                    if(wreck.x>0. && beamScale[i]<.9){
                        // Broken patches of foam close over the low hull from bow to stern.
                        float curl=.019*sin(local.x*26.+clock*1.3)+.015*sin(local.x*47.-clock*.91);
                        vec2 center=vec2(.23-.30*wreck.y,curl);
                        vec2 q=(local-center)/vec2(.41,.082+.062*wreck.y+.026*wreck.w);
                        vec2 eddy=texture2D(waves,local*vec2(.14,.23)+clock*vec2(.002,-.003)).rg-.5;
                        q+=eddy*vec2(.24,.62);
                        float churn=texture2D(waves,local*vec2(2.3,2.7)+vec2(-clock*.06,clock*.09)).r;
                        float froth=texture2D(foam,local*vec2(.88,.63)+vec2(.56,.47)-clock*.023).r;
                        float streaks=smoothstep(.21,.72,.48+eddy.x+.24*sin(local.x*34.+q.y*4.-clock));
                        float boil=wreck.x*(1.-smoothstep(.03,1.22,dot(q,q)));
                        aerated=max(aerated,boil*(.54+.45*streaks));
                        wake=max(wake,boil*(.2+.68*streaks)*smoothstep(.26,.79,churn*.68+froth*.58));
                    }else if(wreck.x>0.){
                        float offSide=.079+.12*wreck.y+.027*wreck.w;
                        float phase=clock*1.5+local.x*27.+local.y*7.;
                        float curl=.022*sin(phase)+.013*sin(local.x*49.-clock*1.1);
                        float width=.025+.060*wreck.y;
                        float beside=1.-smoothstep(width*.19,width,abs(abs(local.y)-offSide+curl));
                        float aft=1.-smoothstep(.30,.56,abs(local.x+.045*wreck.y));
                        float churn=texture2D(waves,local*vec2(6.3,9.7)+vec2(-clock*.13,clock*.19)).r;
                        float eddies=texture2D(foam,local*vec2(2.1,3.2)+vec2(.51,.44)-clock*.023).r;
                        float breaks=.19+.81*smoothstep(-.64,.46,sin(phase)+.42*sin(local.x*61.+clock*.8));
                        float froth=clamp(.08+.81*smoothstep(.23,.72,churn)+.25*eddies,0.,1.)*breaks;
                        float low=mix(.43,1.,smoothstep(-.047,.047,local.y*wreck.z));
                        wake=max(wake,wreck.x*beside*aft*froth*low);
                    }
                    if(style.z<=0.) continue;
                    `}
                    // Waterline contact ambient occlusion + directional hull shadow.
                    float halfBeam=mix(.016,.070,smoothstep(.49,.16,local.x))*(1.-.32*smoothstep(-.22,-.51,local.x));
                    float alongHull=smoothstep(.52,.46,local.x)*smoothstep(-.54,-.45,local.x);
                    float hullRim=1.-smoothstep(halfBeam*.75,halfBeam+.048,abs(local.y));
                    shade=max(shade,hullRim*alongHull*.68*style.z);
                    vec2 shifted=delta+sunDir.xz*.115;
                    vec2 shadow=vec2(dot(shifted,bow)/.54,dot(shifted,port)/.105);
                    shade=max(shade,(1.-smoothstep(.46,1.10,length(shadow)))*style.z);

                    // Bow-wave & lively shoulder foam collar hugging the waterline.
                    float aft=clamp((.488-local.x)/.18,0.,1.);
                    float lip=abs(local.y)-(.008+.062*aft);
                    float foamWidth=.011+.026*aft;
                    float edge=1.-smoothstep(0.,foamWidth,abs(lip));
                    float grainW=texture2D(waves,local*6.2+vec2(clock*.058,0.),.7).r;
                    float bowDrive=max(style.w,.42*style.y);
                    float bowCollar=edge*pow(max(0.,sin(3.14159*aft)),.75)*bowDrive*(.62+.65*grainW)*style.z*1.35;
                    // Thin frothy waterline ribbon trailing back along both flanks.
                    float sideLap=(1.-smoothstep(.003,.022,abs(abs(local.y)-halfBeam-.004)))*alongHull;
                    float flankFoam=sideLap*smoothstep(.25,.75,grainW)*style.y*style.z*.55;
                    wake=max(wake,max(bowCollar,flankFoam));
                    aerated=max(aerated,max(bowCollar*.85,flankFoam*.90));

                    // Near-hull shipWash artwork.
                    const vec2 washSize=vec2(640.,320.), drift=vec2(3.0,2.2);
                    vec2 wakeUV=(local*261.+vec2(415.,160.)+(gust.rg-.5)*drift)/washSize;
                    if(all(greaterThan(wakeUV,vec2(0.))) && all(lessThan(wakeUV,vec2(1.)))){
                        // A pixel quad can straddle the footprint. Supply its derivatives
                        // explicitly so the border never samples the average of the atlas.
                        float unitScale=261.*units/style.x;
                        vec2 wx=vec2(dot(dx,bow),dot(dx,port))*unitScale+gustDx*drift;
                        vec2 wy=vec2(dot(dy,bow),dot(dy,port))*unitScale+gustDy*drift;
                        vec2 margin=min(wakeUV,1.-wakeUV);
                        vec3 wash=textureGrad(foam,wakeUV,1.74*wx/washSize,1.74*wy/washSize).rgb
                            *smoothstep(0.,.012,min(margin.x,margin.y));
                        float nearWash=(wash.r+wash.b*(1.-wash.r))*style.y*style.z*1.28;
                        wake=max(wake,nearWash*foamTexture*(.85+.25*grainW));
                        aerated=max(aerated,nearWash*.92);
                    }

                    // Extended churning stern prop wash & diverging Kelvin V-arms.
                    float speedFactor=style.y*style.z;
                    if(speedFactor>.01 && local.x<.46 && local.x>-3.05 && abs(local.y)<1.15){
                        float astern=max(0.,-.42-local.x);
                        if(astern>0. && astern<2.65){
                            float washHalf=.044+.076*sqrt(astern);
                            float across=abs(local.y)/washHalf;
                            float coreMask=(1.-smoothstep(.28,1.08,across))*exp(-astern*.72)*smoothstep(0.,.07,astern);
                            vec2 eddyUV=vec2(local.x*3.6-clock*.14,local.y*10.5)+(gust.rg-.5)*.22;
                            float eddy1=texture2D(waves,eddyUV,.8).r;
                            float eddy2=texture2D(waves,eddyUV*2.3-vec2(clock*.18,-.09*clock),1.0).g;
                            float boil=smoothstep(.24,.76,eddy1*.62+eddy2*.38);
                            float lace=smoothstep(.38,.80,eddy1*.48+eddy2*.52)*foamTexture;
                            aerated=max(aerated,coreMask*(.58+.42*boil)*speedFactor*1.05);
                            wake=max(wake,coreMask*lace*speedFactor*.92);
                        }
                        // Diverging Kelvin wake arms (~19.5 deg half-angle) with wave ridges & feathered foam.
                        float kDist=max(0.,.46-local.x);
                        float kFade=exp(-kDist*.70)*smoothstep(.02,.16,kDist)*speedFactor;
                        float arm1=(abs(local.y)-(.022+kDist*.332))/(.020+.024*kDist);
                        float arm2=(abs(local.y)-(.016+kDist*.220))/(.016+.020*kDist);
                        float kBand1=exp(-arm1*arm1);
                        float kBand2=exp(-arm2*arm2);
                        float echelon=sin(kDist*26.-abs(local.y)*16.-clock*2.4);
                        float kWave=(kBand1*.82+kBand2*.48)*kFade*(1.-smoothstep(.65,3.2,footprint));
                        float sgnY=local.y>=0.?1.:-1.;
                        wakeSlope+=(port*sgnY*.85-bow*.52)*(kWave*echelon*.14);
                        float kFoam=(kBand1*.62+kBand2*.34)*kFade*(.44+.56*smoothstep(.30,.78,grainW+.25*echelon))*foamTexture;
                        wake=max(wake,kFoam*.75);
                        aerated=max(aerated,kFoam*.92);
                    }
                }
                // Narrow white wakes are painted onto the same surface as the ship foam.
                for(int i=0; i<${MAX_WATER_TRACKS}; i++){
                    if(i>=trackCount) break;
                    vec2 head=waterTracks[i].xy, path=waterTracks[i].zw-head;
                    vec2 rel=pos.xz-head;
                    float t=dot(rel,path)/max(dot(path,path),.0001);
                    if(t<0. || t>1.) continue;
                    float across=length(rel-path*t);
                    float width=.13+t*.52;
                    float crest=1.-smoothstep(.02,.18,abs(across-width*.68));
                    float center=1.-smoothstep(.02,width,across);
                    float trackFoam=(crest*.52+center*.30)*(1.-t)*min(1.,length(path));
                    wake=max(wake,trackFoam);
                    aerated=max(aerated,trackFoam*.7);
                }
                // A low plane casts a soft patch; its separation from the model reads as height.
                for(int i=0;i<${MAX_AIR_SHADOWS};i++){
                    if(i>=shadowCount) break;
                    vec4 p=airShadows[i];
                    vec2 d=pos.xz-p.xy;
                    if(dot(d,d)>36.) continue;
                    vec2 bow=vec2(cos(p.w),sin(p.w));
                    vec2 local=vec2(dot(d,bow),dot(d,vec2(-bow.y,bow.x)));
                    float wing=length(local/vec2(.83,2.05)), body=length(local/vec2(1.65,.42));
                    shade=max(shade,(1.-smoothstep(.3,1.55,min(wing,body)))*p.z);
                }

                slope+=wakeSlope;
                vec3 normal=normalize(vec3(slope.x,1.,slope.y));
                vec3 ray=reflect(dir,normal);
                ray.y=max(ray.y,.002);
                // Smooth far-field reflection direction so distant horizon never sparkles.
                vec3 flatRay=vec3(dir.x,max(abs(dir.y),.002),dir.z);
                ray=normalize(mix(ray,flatRay,smoothstep(1.8,10.0,footprint)*.65));

                // Physically grounded Schlick Fresnel (F0 = 0.02 for seawater), keeping
                // deep dark wave troughs readable at medium/steep camera angles.
                float NdotV=clamp(dot(-dir,normal),.001,1.);
                float fres=.02+.90*pow(1.-NdotV,4.8);
                vec3 skyRefl=skyAt(ray,false)*(.74+.26*smoothstep(.08,.65,fres));
                // Deep water volume + wave-crest subsurface translucency.
                float sunUp=clamp(sunDir.y*3.2+.18,.15,1.);
                float backScatter=pow(max(0.,dot(dir,sunDir)),4.)*.65+.35;
                float crestFactor=clamp(sw.x*1.15*swellStrength+dot(shortWaves,normalize(sunDir.xz+.0001))*6.0+.24,0.,1.);
                vec3 deepSea=waterColor*(.75+.45*sunUp)+vec3(.004,.012,.015)*slow.x;
                vec3 sss=scatterColor*(.32+.68*backScatter)*crestFactor*(.50+.50*sunUp);
                vec3 sea=mix(deepSea+sss,skyRefl,clamp(fres*.88+.02,0.,1.));

                // Energy-conserving GGX sun glitter with variance-folded roughness.
                float baseRough=mix(.052,.135,smoothstep(.08,2.2,footprint))+.018*min(wind,1.4);
                float rough=clamp(sqrt(baseRough*baseRough+lostVar*1.55),.052,.44);
                vec3 halfVec=normalize(sunDir-dir+vec3(0.,.0001,0.));
                float NdotH=max(0.,dot(normal,halfVec));
                float a2=rough*rough;
                float denom=NdotH*NdotH*(a2*a2-1.)+1.;
                float ggx=(a2*a2)/(PI*max(.0001,denom*denom));
                float sunGrazing=smoothstep(0.,.028,abs(dir.y))*smoothstep(-.02,.08,sunDir.y);
                vec3 glitter=min(vec3(2.1),lightColor*ggx*.048*(.38+.62*fres)*sunGrazing);
                sea+=glitter;

                vec2 lagoon=(pos.xz-shoreCenter)/vec2(367.,209.);
                sea=mix(sea,vec3(.022,.105,.098),.52*(1.-smoothstep(.73,1.02,length(lagoon))));

                // Hull shadows & waterline AO darken water and aerated wash before crisp white surface foam.
                sea*=1.-.38*shade;
                vec3 foamLum=mix(horizonColor*.56+zenithColor*.34+vec3(.14),vec3(.88,.91,.92),.46);
                vec3 skyAmb=foamLum+lightColor*(.26+.42*max(0.,dot(normal,sunDir)))*(.42+.58*sunUp);
                vec3 subWashColor=mix(scatterColor*2.1+skyAmb*.22,skyAmb*.74,.44)*(1.-.28*shade);
                sea=mix(sea,subWashColor,clamp(aerated*.58,0.,.68));
                vec3 litFoam=clamp(skyAmb*(1.-.26*shade),vec3(.08),vec3(1.85));
                sea=mix(sea,litFoam,clamp(wake*.96,0.,.96));

                // Seamless atmospheric perspective & horizon haze dissolving into skyAt()
                // while keeping foreground water around the hero vessel crisp and clear.
                float aerial=1.-exp(-max(0.,camDist-110.*units/5.67)*hazeDensity);
                float horizonDissolve=smoothstep(.032,0.,abs(dir.y));
                float hazeMix=clamp(max(aerial*.88,horizonDissolve*.98),0.,1.);
                vec3 horizonSky=skyAt(normalize(vec3(dir.x,max(.002,abs(dir.y)*.22),dir.z)),false);
                sea=mix(sea,horizonSky,hazeMix);

                gl_FragColor=vec4(sea,1.);
                #include <tonemapping_fragment>
                #include <colorspace_fragment>
            }`,
    }));
    surface.rotation.x = -Math.PI / 2;
    surface.frustumCulled = false;
    return {dome, surface, uniforms, cloud:sky, time: uniforms.clock, hulls, styles, wreckWash, beamScale,
        waterTracks, trackCount:uniforms.trackCount, airShadows, shadowCount:uniforms.shadowCount};
}

// Reuse one fixed cloud across all hulls. The shader fans droplets out and aft
// from both shoulders and fades them where they return to the water.
export function createBowSpray(bufferHeight, oceanUniforms = null) {
    const seeds = [];
    for (let i=0;i<220;i++) {
        const side = i%2 ? 1 : -1;
        seeds.push(side*(.05+.94*((i*.618034)%1)), (i*.754878+.17)%1, (i*.56984+.23)%1);
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position',new Float32BufferAttribute(seeds,3));
    const horizonColor = oceanUniforms?.horizonColor ?? {value: new Color(0xc8d2d6)};
    const lightColor = oceanUniforms?.lightColor ?? {value: new Color(0xf0e4d2)};
    return function forHull(length) {
        const power = {value:0}, clock = {value:0};
        const spray = new Points(geometry,new ShaderMaterial({
            transparent:true, depthWrite:false,
            uniforms:{power,clock,span:{value:length},bufferHeight,horizonColor,lightColor},
            vertexShader:`
                uniform float power, clock, span, bufferHeight;
                varying float alpha;
                varying float vSeed;
                varying float vLife;
                void main(){
                    float life=fract(position.z+clock*(1.08+.72*position.y));
                    float arch=4.*life*(1.-life);
                    float spread=abs(position.x);
                    float mist=step(.58,position.y);
                    vec3 p=vec3(.478-.022*position.y-life*(.048+.052*spread+.025*mist),
                        arch*(.006+.052*power)*(.42+.62*spread)-.005*life*life,
                        sign(position.x)*(.008+.016*position.y+life*(.024+.062*spread)*(.54+.48*power)));
                    vec4 mv=modelViewMatrix*vec4(p*span,1.);
                    gl_Position=projectionMatrix*mv;
                    float diameter=span*(.0024+.0056*position.y)*(.52+.62*arch)*(1.+.45*mist*life);
                    gl_PointSize=clamp(diameter*bufferHeight*projectionMatrix[1][1]/max(.1,-2.*mv.z),1.,34.);
                    alpha=power*arch*(.32+.44*spread)*(mist>.5 ? .58 : .86);
                    vSeed=position.y*17.3+spread*9.7;
                    vLife=life;
                }`,
            fragmentShader:`
                uniform vec3 horizonColor, lightColor;
                varying float alpha;
                varying float vSeed;
                varying float vLife;
                void main(){
                    vec2 q=gl_PointCoord*2.-1.;
                    float angle=atan(q.y,q.x)+vSeed;
                    float warp=.16*sin(angle*3.+vLife*4.)+.10*cos(angle*5.-vSeed);
                    float radius=length(q)+warp;
                    float soft=1.-smoothstep(.16,1.,radius);
                    if(soft<.01)discard;
                    vec3 tint=mix(horizonColor*.68+vec3(.18),lightColor*.62+horizonColor*.38,.45+.25*(1.-q.y));
                    gl_FragColor=vec4(tint,alpha*soft);
                    #include <tonemapping_fragment>
                    #include <colorspace_fragment>
                }`,
        }));
        spray.frustumCulled=false;
        return {spray,power,clock};
    };
}
