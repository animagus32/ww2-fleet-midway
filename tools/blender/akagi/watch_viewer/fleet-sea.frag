uniform sampler2D rippleMap;
uniform float oceanOrigin;
uniform vec2 shoreCenter;
varying vec3 seaPoint;
varying float wakeHeight;

float grainHash(vec2 cell){
 vec3 h=fract(cell.xyx*vec3(.1031,.1030,.0973));
 h+=dot(h,h.yzx+33.33);
 return fract((h.x+h.y)*h.z);
}
float waterGrain(vec2 p){
 vec2 cell=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 return mix(mix(grainHash(cell),grainHash(cell+vec2(1.,0.)),f.x),
            mix(grainHash(cell+vec2(0.,1.)),grainHash(cell+vec2(1.)),f.x),f.y);
}
float wakeFilaments(vec2 p,float footprint){
 vec2 flow=p*vec2(.27,.57)+vec2(.16,-.034)*time;
 float curl=waterGrain(flow*.52);
 flow+=vec2(1.7,-2.2)*curl;
 float pockets=waterGrain(flow);
 float edges=1.-smoothstep(.025,.19,abs(waterGrain(flow*2.3+pockets)-.52));
 float detail=.20+.71*smoothstep(.18,.76,pockets)+.36*edges;
 return mix(detail,.87,smoothstep(.40,2.9,footprint));
}
void main(){
 vec2 p=seaPoint.xz;vec3 view=normalize(cameraPosition-seaPoint);
 float dist=length(cameraPosition-seaPoint);
 vec2 seaUV=p+vec2(oceanOrigin,0.);
 vec3 r1=texture2D(rippleMap,seaUV*.019+vec2(.002,-.0007)*time,1.25).rgb;
 vec3 r2=texture2D(rippleMap,seaUV.yx*.071+vec2(-.0016,.0019)*time,1.5).rgb;
 vec3 longWave=texture2D(rippleMap,seaUV*.0023+vec2(.00025,-.0001)*time).rgb;
 float footprint=max(length(dFdx(p)),length(dFdy(p)));
 float fine=1.-smoothstep(.12,1.3,footprint);
 float middle=1.-.78*smoothstep(.8,6.,footprint);
 // Keep the reflected sky readable in long crests while small facets catch the sun.
 float crests=1.-smoothstep(.8,12.,footprint);
 vec3 swell=swellAt(seaUV,time);
 vec2 broad=-swell.yz*crests+(longWave.rg-.5)*.23;
 // Recover the displaced pressure wave's slope in world coordinates.
 vec2 dx=dFdx(p),dy=dFdy(p),dw=vec2(dFdx(wakeHeight),dFdy(wakeHeight));
 float area=dx.x*dy.y-dx.y*dy.x;
 if(abs(area)>.000001)broad-=vec2(dy.y*dw.x-dx.y*dw.y,dx.x*dw.y-dy.x*dw.x)/area;
 vec2 detail=(r1.rg-.5)*(.28*middle)+(r2.gr-.5)*(.075*fine);
 vec2 slopes=broad+detail;
 
 vec3 n=normalize(vec3(slopes.x,1.,slopes.y));vec3 refl=reflect(-view,n);
 vec2 skySlope=broad+.36*detail;
 vec3 skyRefl=reflect(-view,normalize(vec3(skySlope.x,1.,skySlope.y)));
 vec3 reflected=skyAt(normalize(vec3(skyRefl.x,abs(skyRefl.y),skyRefl.z)),false);
 float f=.105+.59*pow(1.-clamp(dot(view,n),0.,1.),3.);
 vec3 water=mix(vec3(.019,.068,.095)*(1.+(r1.b-.5)*.44),reflected, f);
 // Coral-bottomed shallows remain part of the animated water surface.
 vec2 lagoon=(p-shoreCenter)/vec2(367.,209.);
 float bed=(1.-smoothstep(.73,1.02,length(lagoon)))*smoothstep(-.17,.42,-lagoon.y+.28);
 water=mix(water,mix(vec3(.035,.18,.174),reflected,f*.61),bed*.70);
 float align=max(0.,dot(refl,sunDir));
 water+=lightColor*(.57*pow(align,85.)+(.26+.23*fine)*pow(align,295.));
 vec3 wake=fleetWake(p);
 float churn=texture2D(rippleMap,seaUV*vec2(.10,.18)+vec2(.004,-.01)*time).r;
 float cap=windFoam(seaUV,time)*(1.-smoothstep(1.8,11.,footprint));
 float wakeFoam=(1.-(1.-wake.r)*(1.-wake.b))*(.80+.33*churn);
 if(wakeFoam>.001)wakeFoam*=wakeFilaments(seaUV,footprint);
 // Entrained bubbles linger under the paler surface foam behind the stern.
 water=mix(water,vec3(.11,.26,.30),.65*wake.b);
 vec3 foamColor=mix(vec3(.61,.73,.74),horizonColor,.14);
 water=mix(water,foamColor,clamp(max(.78*cap,1.12*wakeFoam),0.,.94));
 water=mix(water,horizonColor*.76,1.-exp(-dist*.00018));
 gl_FragColor=vec4(water,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}
