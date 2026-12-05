uniform sampler2D cloudMap;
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
 vec3 sampled=disc?texture2D(cloudMap,uv).rgb:textureLod(cloudMap,uv,4.3).rgb;
 float l=dot(sampled,vec3(.26,.57,.17));
 float cloud=smoothstep(.36,.77,l+1.22*(sampled.r-sampled.b));
 float dotS=max(0.,dot(dir,sunDir));
 float halo=pow(dotS,7.);
 vec3 grad=mix(horizonColor,zenithColor,pow(h,.37));
 grad+=lightColor*.19*halo*(1.-.44*h);
 vec3 shade=mix(horizonColor*.30,zenithColor*.42,smoothstep(.0,.32,h));
 vec3 shade2=mix(shade,mix(horizonColor,lightColor,.50)*(1.02+halo*.5),smoothstep(.58,.90,l));
 float cloudContrast=disc?.94:mix(.60,.19,smoothstep(.10,.57,h));
 grad=mix(grad,shade2,cloud*smoothstep(.0,.055,h)*cloudContrast);
 grad+=lightColor*(.27*pow(dotS,55.) + .42*pow(dotS,420.));
 if(disc)grad+=lightColor*(3.5*smoothstep(.99993,.999975,dotS))*(1.-cloud*.55);
 return grad;
}
