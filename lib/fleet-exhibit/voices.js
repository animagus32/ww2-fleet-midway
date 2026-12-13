import {decodeFleetAudio} from '../fleet-assets.mjs';
// Switch language with the observed vessel; user gestures unlock offline audio.
export function deckVoices(library,button,caption){
  const Audio=window.AudioContext||window.webkitAudioContext;
  const available=Boolean(Audio&&(library?.jp?.length||library?.us?.length));
  let context,output,panner,source,resuming,generation=0,enabled=available,last=-1,language='',lastCue='';
  const cache=new Map();
  function stop(){
    generation++;
    if(source){try{source.stop();}catch{}source=null;}
    caption.hidden=true;
  }
  async function speak(which,index,near){
    stop();const token=generation,line=library[which][index],key=which+index;
    if(!cache.has(key)){
      cache.set(key,decodeFleetAudio(context,line.audio).catch(error=>{cache.delete(key);throw error;}));
    }
    let buffer;
    try{buffer=await cache.get(key);}catch{if(token===generation)disable();return;}
    if(token!==generation||!enabled||context.state!=='running')return;
    source=context.createBufferSource();source.buffer=buffer;source.connect(panner);
    panner.pan.value=line.pan;output.gain.value=near?.90:.63;
    caption.textContent=(which==='jp'?'日语':'英语')+' · '+line.caption;caption.hidden=false;
    source.onended=()=>{if(generation===token){caption.hidden=true;source=null;}};source.start();
  }
  function tick(t,ship,near,active,prime=false){
    if(!enabled||context?.state!=='running')return;
    if(!ship||!active){if(language||source)stop();language='';last=-1;return;}
    const which=['hammann','northampton','sub','yorktown'].includes(ship)?'us':'jp',phase=t%54;
    const rows=library[which];
    if(!rows?.length)return;
    if(which!==language||t<last||prime||last>=0&&t-last>1.1){
      stop();language=which;last=t;
      if(prime){let index=0;for(let i=0;i<rows.length;i+=2)if(phase>=rows[i].at-.99)index=i;
        lastCue=which+Math.floor(t/54)+'/'+index;speak(which,index,near).catch(disable);}
      return;
    }
    const prev=last%54;
    const i=rows.findIndex(line=>prev>phase?line.at>prev||line.at<=phase:line.at>prev&&line.at<=phase);
    last=t;const cue=which+Math.floor(t/54)+'/'+i;
    if(i>=0&&cue!==lastCue){lastCue=cue;speak(which,i,near).catch(disable);}
  }
  function label(){button.setAttribute('aria-pressed',String(enabled));button.textContent=enabled?'关闭人声':'开启人声';}
  function disable(){enabled=false;stop();label();}
  function toggle(){
    if(enabled){disable();return false;}
    enabled=available;label();return enabled;
  }
  function unlock(){
    if(!enabled||resuming||context?.state==='running')return;
    try{
      context??=new Audio();
      if(!output){output=context.createGain();panner=context.createStereoPanner();panner.connect(output);output.connect(context.destination);}
      resuming=context.resume().then(()=>context.state==='running',()=>false).finally(()=>{resuming=null;});
      return resuming;
    }catch{return;}
  }
  label();
  return {available,tick,toggle,stop,unlock};
}
