import waves from './swell.json';

// World coordinates in metres; z is the horizontal Three.js axis.
export function waveHeight(x,z,t){
  return waves.reduce((h,w)=>{
    const bend=.21*(-w.z*x+w.x*z)+w.phase;
    return h+w.amplitude*Math.sin(w.x*x+w.z*z-w.speed*t+w.phase+1.15*Math.sin(bend));
  },0);
}

// Generate both shader stages from the same components used to float the ships.
export const swellShader = `
vec3 swellAt(vec2 p,float t){
  vec3 wave=vec3(0.);
  ${waves.map(w=>`{
    vec2 k=vec2(${w.x},${w.z});
    vec2 crossK=.21*vec2(-k.y,k.x);
    float bend=dot(crossK,p)+${w.phase};
    float phase=dot(k,p)-${w.speed}*t+${w.phase}+1.15*sin(bend);
    wave+=${w.amplitude}*vec3(sin(phase),(k+1.15*cos(bend)*crossK)*cos(phase));
  }`).join('\n')}
  return wave;
}
`;

// Across the wind the atlas encodes the age of foam left on the water. Along
// the windward ridge its strands have different ends, lengths and lifetimes.
export const breakerShader = `
uniform sampler2D breakerMap;
float crestBand(vec2 p,float t,vec2 k,float speed,float phase0,float repeatLength){
  vec2 tangent=vec2(-k.y,k.x);
  float along=dot(normalize(tangent),p);
  float phase=dot(k,p)-speed*t+phase0+1.15*sin(.21*dot(tangent,p)+phase0);
  float cycles=(1.5707963-phase)/6.2831853+.11;
  float waveNumber=floor(cycles),age=fract(cycles);
  float birth=t-(age-.11)*6.2831853/speed;
  float gust=.50+.26*sin(along*.036+birth*.48+waveNumber*2.37)
                +.24*sin(along*.081-birth*.27+waveNumber*1.71);
  float u=along/repeatLength+.382*waveNumber+.012*sin(phase0+along*.047)+.003*t;
  return texture2D(breakerMap,vec2(u,age)).r*smoothstep(.17,.78,gust);
}
float windFoam(vec2 p,float t){
  ${waves.slice(1,3).map((w,i)=>`float band${i}=crestBand(p,t,vec2(${w.x},${w.z}),${w.speed},${w.phase},${i===0?'295.':'191.'});`).join('\n')}
  return max(.94*band0,.57*band1);
}
`;
