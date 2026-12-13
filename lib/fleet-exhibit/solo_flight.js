import {decodeFleetAudio} from '../fleet-assets.mjs';
// Exhibition passes, in metres and seconds. The observer shares mean forward
// airspeed but keeps a level horizon while the aircraft eases into a gentle turn.
const aircraft = {
  wildcat:    {speed:76, height:56, bank:.14, sound:1.07, shade:4100, seed:.24},
  dauntless:  {speed:65, height:67, bank:.095,sound:.91, shade:3500, seed:.82},
  zero:       {speed:81, height:60, bank:.15, sound:1.16, shade:4650, seed:.52},
  val:        {speed:68, height:57, bank:.105,sound:.97, shade:3950, seed:.39},
  devastator: {speed:58, height:49, bank:.085,sound:.83, shade:3150, seed:1.09}
};

export function flyExhibit(group, key, t) {
  const p = aircraft[key];
  // Altitude, roll and the short lateral drift are continuous at chapter boundaries.
  const omega=.21, bank = p.bank*Math.sin(t*omega+p.seed);
  const yaw=9.81*p.bank/(p.speed*omega)*(Math.cos(t*omega+p.seed)-Math.cos(p.seed));
  const climb=2.4*Math.sin(t*.139+p.seed)+1.1*Math.sin(t*.29-.7);
  const climbRate=2.4*.139*Math.cos(t*.139+p.seed)+1.1*.29*Math.cos(t*.29-.7);
  group.rotation.order='YZX';
  group.rotation.set(bank,yaw,.017+Math.atan2(climbRate,p.speed));
  group.position.set(.62*Math.sin(.22*t),climb*.22,.85*Math.sin(.21*t+p.seed));
  group.userData.oceanOrigin=t*p.speed+1.15*(1-Math.cos(t*.25));
  return {altitude:p.height+climb*.78, power:.94+.027*Math.sin(.25*t+p.seed)+.06*climbRate};
}

export function restExhibit(group) {
  group.position.set(0,0,0);
  group.rotation.set(0,0,0);
  group.userData.oceanOrigin=0;
}

// Sound is decoded once, unlocked by a tap, and owned by whichever card is
// actually on screen. Card loads, visibility changes and audio decoding can race.
export function soloEngine(soundscape) {
  let context, pending, buffer, voice, requested=null;
  function stop() {
    if (!voice) return;
    const {source,tone,pan,gain}=voice;
    source.stop();source.disconnect();tone.disconnect();pan.disconnect();gain.disconnect();
    voice=null;
  }
  function sync() {
    if (!requested || !buffer || context?.state!=='running' || document.hidden) { stop(); return; }
    const {key,power,distance,side,time}=requested, profile=aircraft[key];
    if (voice?.key!==key) stop();
    if (!voice) {
      const source=context.createBufferSource(),tone=context.createBiquadFilter();
      const pan=context.createStereoPanner(),gain=context.createGain();
      source.buffer=buffer;source.loop=true;
      tone.type='lowpass';tone.Q.value=.62;gain.gain.value=0;
      source.connect(tone).connect(pan).connect(gain).connect(context.destination);
      source.start(0,(time+profile.seed)%buffer.duration);
      voice={key,source,tone,pan,gain};
    }
    const now=context.currentTime, near=1/(1+(Math.max(0,distance-8)/50)**1.22);
    voice.source.playbackRate.setTargetAtTime(profile.sound*power,now,.18);
    voice.tone.frequency.setTargetAtTime(1200+profile.shade*near*power,now,.19);
    voice.pan.pan.setTargetAtTime(Math.max(-.55,Math.min(.55,side)),now,.11);
    voice.gain.gain.setTargetAtTime((.31+.49*near)*power,now,.10);
  }
  function unlock() {
    if (!soundscape?.propeller) return;
    try {
      if (!context) {
        const Audio=window.AudioContext||window.webkitAudioContext;
        context=new Audio();
        context.addEventListener('statechange',sync);
      }
      // Call resume in the initiating gesture, before awaiting a model or audio file.
      context.resume().then(sync).catch(stop);
      if (!pending) {
        pending=decodeFleetAudio(context,soundscape.propeller).then(decoded=>{buffer=decoded;sync();})
          .catch(()=>{pending=null;stop();});
      }
    } catch { stop(); }
  }
  function clear() { requested=null;stop(); }
  document.addEventListener('visibilitychange',()=>{if(document.hidden)clear();});
  window.addEventListener('pagehide',clear);
  return {
    unlock,clear,
    tick(key,power,time,camera,plane) {
      const nose=plane.localToWorld(plane.userData.soloNose.set(3.6,0,0));
      const direction=nose.sub(camera.position), distance=direction.length();
      if (distance>.0001) direction.multiplyScalar(1/distance);
      const m=camera.matrixWorld.elements, side=(direction.x*m[0]+direction.y*m[1]+direction.z*m[2])*.72;
      requested={key,power,time,distance,side};sync();
    }
  };
}

