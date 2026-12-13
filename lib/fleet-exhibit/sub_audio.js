const duration = 18;
const sampleRate = 22050;
const tau = 2*Math.PI;

// A sound-design interpretation of an electric submarine under water.
// Generate stereo stems locally so the offline exhibit needs no audio assets.
function buildStems(context) {
  const samples = sampleRate*duration;
  const seam = Math.floor(sampleRate*.30);
  const drive = context.createBuffer(2,samples,sampleRate);
  const current = context.createBuffer(2,samples,sampleRate);
  const creaks = [[2.6,1.15,109,-.65],[8.8,.66,151,.45],[15.2,1.3,92,.7]];
  for (let ch=0;ch<2;ch++) {
    const engine=drive.getChannelData(ch), water=current.getChannelData(ch);
    const side=2*ch-1;
    let seed=77339+ch*7927, slow=0, low=0, hiss=0;
    for (let n=-2000;n<samples+seam;n++) {
      seed=(Math.imul(1664525,seed)+1013904223)>>>0;
      const noise=seed/2147483648-1;
      slow+=.012*(noise-slow);
      low+=.037*(noise-low);
      hiss+=.13*(noise-hiss);
      if(n<0)continue;
      const t=n/sampleRate, phase=tau*t, a=phase*42.5, b=phase*49+side*.7;
      const load=.88+.12*Math.sin(phase/9);
      let motor=load*(.089*Math.sin(a)+.045*Math.sin(b)+.042*Math.sin(2*a)
        +.020*Math.sin(3*b)+.025*Math.sin(5*a))+.16*slow;
      for(const [at,span,pitch,pan] of creaks) {
        const u=(t-at)/span;
        if(u<=0||u>=1)continue;
        const edge=Math.sin(Math.PI*u);
        const sweep=tau*span*(pitch*u-14*u*u);
        motor+=(.73+.27*side*pan)*edge**3*(.060*Math.sin(sweep)+.022*Math.sin(2.4*sweep)+.10*(hiss-low));
      }
      const wash=.68+.17*Math.sin(phase*2.5+side*.96)+.12*Math.sin(phase*17/6-side*.72);
      const undertow=.8+.2*Math.sin(phase*5/18+side*.52);
      const flow=wash*(.46*(low-.55*slow)+.30*(hiss-low))+.20*undertow*slow;
      if(n<samples) {
        engine[n]=motor;water[n]=flow;
      } else {
        // Continue the filtered noise across the wrap and fade into the head.
        const i=n-samples, mix=(1-Math.cos(Math.PI*i/(seam-1)))/2;
        engine[i]=motor*(1-mix)+engine[i]*mix;
        water[i]=flow*(1-mix)+water[i]*mix;
      }
    }
  }
  return {drive,current};
}

export function submarineSound(button) {
  const Audio=window.AudioContext||window.webkitAudioContext;
  let context, stems, voices, resumePending, nextStart=0;
  let enabled=true, active=false, stern=false, sceneTime=0;
  const available=typeof Audio==='function';

  function label() {
    const armed=enabled&&context?.state==='running';
    button.textContent=armed?'关闭潜艇声':'开启潜艇声';
    button.setAttribute('aria-pressed',String(Boolean(armed)));
  }

  function stop() {
    if(!voices)return;
    const {bus, tracks}=voices;
    voices=null;
    const now=context.currentTime;
    nextStart=now+.045;
    bus.gain.cancelScheduledValues(now);
    bus.gain.setTargetAtTime(0,now,.006);
    let remaining=tracks.length;
    for(const {source,gain} of tracks) {
      source.onended=()=>{
        source.disconnect();gain.disconnect();
        if(--remaining===0)bus.disconnect();
      };
      source.stop(nextStart);
    }
  }

  function sync() {
    if(!enabled||!active||document.hidden||context?.state!=='running'){
      stop();
      return;
    }
    const now=context.currentTime;
    if(!voices) {
      stems??=buildStems(context);
      const bus=context.createGain();
      const start=Math.max(now,nextStart);
      bus.gain.setValueAtTime(0,now);
      bus.gain.setTargetAtTime(.78,start,.055);
      bus.connect(context.destination);
      const tracks=[stems.drive,stems.current].map(buffer=>{
        const source=context.createBufferSource(),gain=context.createGain();
        source.buffer=buffer;source.loop=true;
        source.connect(gain);gain.connect(bus);
        source.start(start,((sceneTime%duration)+duration)%duration);
        return {source,gain};
      });
      voices={bus,tracks,stern:null};
    }
    if(stern!==voices.stern) {
      const [drive,water]=voices.tracks;
      drive.gain.gain.setTargetAtTime(stern?.44:.68,now,.19);
      water.gain.gain.setTargetAtTime(stern?.88:.54,now,.19);
      voices.stern=stern;
    }
  }

  function unlock() {
    if(!available||!enabled||resumePending)return;
    try {
      if(!context){
        context=new Audio();
        context.addEventListener('statechange',()=>{label();sync();});
      }
      if(context.state==='running'){label();sync();return;}
      // The browser must receive resume in the initiating click or key event.
      resumePending=Promise.resolve(context.resume()).catch(()=>{}).finally(()=>{
        resumePending=null;label();sync();
      });
    } catch {
      label();
    }
  }

  button.addEventListener('click',()=>{
    if(enabled&&(resumePending||context?.state==='running')){
      enabled=false;label();stop();
    }else{
      enabled=true;unlock();
    }
  });
  document.addEventListener('visibilitychange',sync);
  window.addEventListener('pagehide',stop);
  label();
  return {
    available,unlock,
    tick(time,moving,atStern=false){
      sceneTime=time;active=moving;stern=atStern;sync();
    },
  };
}
