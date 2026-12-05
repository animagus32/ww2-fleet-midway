uniform sampler2D wakeMap;
uniform float time;
uniform float withWake;
uniform vec2 vesselScale;
uniform float showEscorts;
uniform vec3 wakeOrigins[4];

// Red is broken bow wash, green is displaced water, blue is propeller foam.
vec3 shipWake(vec2 p,vec3 origin,vec2 scale){
 vec2 offset=p-origin.xy;
 float c=cos(origin.z),s=sin(origin.z);
 vec2 local=vec2(c*offset.x+s*offset.y,-s*offset.x+c*offset.y)*scale;
 if(local.x < -415. || local.x > 137. || abs(local.y)>120.)return vec3(0.);
 // Distort the two flanks independently. Turbulence is carried astern
 // through the widening wake while its source stays at the waterline.
 float aft=1.-smoothstep(-235.,113.,local.x);
 float stream=local.x+5.9*time*scale.x;
 vec2 eddy=vec2(sin(stream*.16+local.y*.23)+.6*sin(stream*.31-local.y*.08),
                sin(stream*.085+local.y*.13)+.5*sin(stream*.26-local.y*.20));
 vec2 uv=(local+vec2(415.,160.)+eddy*(.24+2.7*aft))/vec2(640.,320.);
 vec3 wash=texture2D(wakeMap,uv).rgb;
 wash.g*=.98/sqrt(scale.x);
 return wash;
}
vec3 fleetWake(vec2 p){
 if(withWake<.5)return vec3(0.);
 vec2 xy=vec2(p.x,-p.y);
 vec3 wash=shipWake(xy,wakeOrigins[0],vesselScale);
 if(showEscorts>1.5){
   wash=max(wash,shipWake(xy,wakeOrigins[1],vec2(2.46,2.86)));
 }else if(showEscorts>.5){
   wash=max(wash,shipWake(xy,wakeOrigins[1],vec2(2.20,2.92)));
   wash=max(wash,shipWake(xy,wakeOrigins[2],vec2(2.20,2.92)));
   wash=max(wash,shipWake(xy,wakeOrigins[3],vec2(1.19,1.035)));
 }
 return wash;
}
