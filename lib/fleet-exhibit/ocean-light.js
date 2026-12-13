export const atmo={
  dusk:{sun:[-.73,.075,-.68],horizon:0xe39a75,zenith:0x4b6591,light:0xffbb75,key:0xffb874,hemi:0xcad2f0,ground:0x32404a,fill:0xefd3ba,fog:0xc29580,water:0x061f30,scatter:0x134f5e,haze:.00038},
  dawn:{sun:[-.31,.105,-.94],horizon:0xe2c9c8,zenith:0x4e8bb9,light:0xffdea8,key:0xffe0b2,hemi:0xdce6f8,ground:0x384e58,fill:0xc9dcf5,fog:0xc8bfc2,water:0x082638,scatter:0x165a69,haze:.00036}
 };

export function setOceanLight(uniforms,t,under=false){
  uniforms.sunDir.value.fromArray(t.sun).normalize();
  uniforms.horizonColor.value.setHex(t.horizon);uniforms.zenithColor.value.setHex(t.zenith);
  uniforms.lightColor.value.setHex(t.light);uniforms.undersea.value=Number(under);
  uniforms.waterColor.value.setHex(t.water);uniforms.scatterColor.value.setHex(t.scatter);
  uniforms.hazeDensity.value=t.haze;uniforms.seaChop.value=1.0;
}
