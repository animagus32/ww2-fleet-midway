// A mono piston-engine loop is shared. Each moving aircraft has a separate voice.
export function airborneSound(context, buffer) {
  const voices = new Map();
  function stop(id) {
    const v=voices.get(id);
    if (!v) return;
    v.source.stop();
    for(const node of Object.values(v))node.disconnect();
    voices.delete(id);
  }
  function update(planes,camera,speaking,time) {
    const active=new Set();
    if(camera)for(const f of planes) {
      if(!f.visible)continue;
      active.add(f);
      let v=voices.get(f);
      if(!v){
        const source=context.createBufferSource(), tone=context.createBiquadFilter();
        const pan=context.createStereoPanner(),gain=context.createGain();
        source.loop=true;source.buffer=buffer;tone.type='lowpass';tone.Q.value=.65;
        gain.gain.value=0;
        source.connect(tone).connect(pan).connect(gain).connect(context.destination);
        source.start(0,(time+voices.size*.83)%buffer.duration);
        v={source,tone,pan,gain};voices.set(f,v);
      }
      const dx=f.position.x-camera.position.x,dy=f.position.y-camera.position.y,dz=f.position.z-camera.position.z;
      const dist=Math.max(1,Math.hypot(dx,dy,dz)),right=camera.matrixWorld.elements;
      const side=(right[0]*dx+right[1]*dy+right[2]*dz)/dist;
      const vel=f.userData.velocity;
      const radial=(dx*vel.x+dy*vel.y+dz*vel.z)/dist;
      const now=context.currentTime,near=1/(1+Math.pow(dist/110,1.7));
      v.source.playbackRate.setTargetAtTime((f.userData.engineRate??1)*343/(343+radial),now,.055);
      v.tone.frequency.setTargetAtTime(950+6400*near,now,.08);
      v.pan.pan.setTargetAtTime(Math.max(-1,Math.min(1,side)),now,.05);
      v.gain.gain.setTargetAtTime((speaking?.52:.95)*near*f.userData.passGain,now,.06);
    }
    for(const id of voices.keys())if(!active.has(id))stop(id);
  }
  return {update,stop(){for(const id of voices.keys())stop(id);}};
}
