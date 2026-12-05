uniform float oceanOrigin;
varying vec3 seaPoint;
varying float wakeHeight;
void main(){
 vec3 wp=(modelMatrix*vec4(position,1.)).xyz;
 vec2 p=wp.xz+vec2(oceanOrigin,0.);
 float fade=1.-smoothstep(1000.,1750.,max(abs(wp.x),abs(wp.z)));
 wakeHeight=fleetWake(wp.xz).g;
 wp.y+=(swellAt(p,time).x+wakeHeight)*fade;
 seaPoint=wp;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}
