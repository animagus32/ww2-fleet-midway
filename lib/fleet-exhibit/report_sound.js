import {buildFleetSamples} from '../fleet-sound-bank.mjs';

// Combine the fleet's original crack and boom with a lower, wider sea echo.
// Bake the reflections into each stereo sample so overlapping tails can be
// stopped together when the visitor mutes or leaves the exhibit.
function mixReport(context, samples, heavy) {
  const rate=samples.cannon.sampleRate;
  const boom=samples.cannon.getChannelData(0), crack=samples.deckGun.getChannelData(0);
  const buffer=context.createBuffer(2,Math.ceil(rate*(heavy?2.05:1.5)),rate);
  const reflection=new Float32Array(buffer.length);
  const left=buffer.getChannelData(0),right=buffer.getChannelData(1);
  const taps=[.057,.078,.142,.185,.282,.337].map(s=>Math.round(rate*s));
  let low=0,body=0,peak=0;
  for(let i=0;i<left.length;i++){
    const t=i/rate,noise=Math.random()*2-1;
    low+=.027*(noise-low);body+=.12*(noise-body);
    const attack=Math.min(1,t*750);
    const chest=Math.sin(2*Math.PI*(114*t+.73*(1-Math.exp(-22*t))))*Math.exp(-9*t);
    const direct=Math.tanh((boom[i]||0)*(heavy?1.25:.67)+(crack[i]||0)*(heavy?.52:1.12)+.30*chest*attack);
    const wash=(2.3*low+.58*(body-low))*(1-Math.exp(-12*t))*Math.exp(-(heavy?2.6:4)*t);
    // Rounded reflections carry the body of the sound after the sharp front.
    reflection[i]=(reflection[i-1]||0)*.89+.11*(direct+.85*wash);
    const tail=Math.min(1,(left.length-i-1)/(rate*.055));
    left[i]=tail*(direct+.72*wash+.27*(reflection[i-taps[0]]||0)+.19*(reflection[i-taps[3]]||0)+.11*(reflection[i-taps[4]]||0));
    right[i]=tail*(direct+.72*wash+.26*(reflection[i-taps[1]]||0)+.20*(reflection[i-taps[2]]||0)+.12*(reflection[i-taps[5]]||0));
    peak=Math.max(peak,Math.abs(left[i]),Math.abs(right[i]));
  }
  const level=.92/peak;
  for(let i=0;i<left.length;i++){left[i]*=level;right[i]*=level;}
  return buffer;
}

export function exhibitGunSound(context) {
  const samples=buildFleetSamples(context,['deckGun','cannon','splash']);
  const buffers=new Map(),voices=new Set();
  // A soft knee on the effects bus leaves room for the sea and catches
  // overlapping reports without flattening the attack of a single shot.
  const bus=context.createWaveShaper();
  bus.curve=Float32Array.from({length:1025},(_,i)=>{
    const x=i/512-1,a=Math.abs(x);
    return a<=.64?x:Math.sign(x)*(.64+.20*Math.tanh((a-.64)/.20));
  });
  bus.oversample='2x';bus.connect(context.destination);
  function emit(buffer,rate,cutoff,level,pan,delay=0){
    const source=context.createBufferSource(),filter=context.createBiquadFilter();
    const gain=context.createGain(),stereo=context.createStereoPanner();
    source.buffer=buffer;source.playbackRate.value=rate;
    filter.type='lowpass';filter.Q.value=.65;
    filter.frequency.value=Math.min(context.sampleRate*.45,cutoff);
    gain.gain.value=level;
    stereo.pan.value=Math.max(-.80,Math.min(.80,pan));
    source.connect(filter).connect(gain).connect(stereo).connect(bus);
    source.onended=()=>{
      voices.delete(source);source.disconnect();filter.disconnect();gain.disconnect();stereo.disconnect();
    };
    voices.add(source);source.start(context.currentTime+delay);
  }
  function play(size,distance,pan){
    const heavy=size>=2;
    if(!buffers.has(heavy))buffers.set(heavy,mixReport(context,samples,heavy));
    emit(buffers.get(heavy),(1.03+Math.random()*.055)/Math.pow(size,.17),
      1600+9900/(1+.003*distance),(.39+.013*Math.min(size,4))/(1+distance*.0045),pan);
  }
  function splash(distance,pan){
    const far=Math.min(1,distance/850);
    emit(samples.splash,.88,2450-950*far,.28-.075*far,pan*.72,.16+.17*far);
  }
  return {play,splash,stop(){for(const voice of voices)voice.stop();voices.clear();}};
}
