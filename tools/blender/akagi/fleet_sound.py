"""Build original Midway music, marine foley, browser loops and a dialogue-ducked film mix.

python3 fleet_sound.py /path/to/output /path/to/previous/voices
Needs macOS AVFoundation, Swift, NumPy and FFmpeg. Renders are deterministic.
In Blender, apply(scene, output) installs the same four stems carried by the film.
"""
from pathlib import Path
import base64
import json
import math
import random
import subprocess
import sys
import wave

RATE = 48000
# Horn, trumpets, trombones, strings, cellos, double bass, timpani and percussion.
ORCHESTRA = [(60, .86, -.23), (56, .49, .23), (57, .47, .05),
             (48, .58, -.41), (42, .53, .28), (43, .44, .04),
             (47, .72, -.13), (0, .44, .12), (49, .30, .49)]


def notes_for(seconds, loop):
    """Through-composed D-minor cue: a rising four-note call with a descending answer."""
    rng = random.Random(419 if loop else 417)
    bars = 24 if loop else 18
    beat = seconds / (bars * 4)
    parts = [dict(patch=p, drums=i==7, gain=v, pan=pan)
             for i,(p,v,pan) in enumerate(ORCHESTRA)]
    notes = []

    def note(part, bt, length, pitch, vel, scatter=.012):
        at = max(0, bt*beat + rng.uniform(-scatter, scatter))
        duration = min(length*beat, seconds-at-.012)
        if duration > .015:
            notes.append(dict(at=round(at,5), duration=round(duration,5), part=part,
                              pitch=pitch, velocity=min(122,max(16,round(vel+rng.uniform(-4,4))))))

    # Each chord is voiced explicitly to preserve the brass range and strings' open fifths.
    voicings = [(38,45,53,57), (34,41,50,53), (41,48,53,57), (36,43,52,55),
                (38,45,53,57), (43,50,55,58), (34,41,50,53), (33,40,49,52),
                (38,45,53,57), (41,48,53,57), (36,43,52,55), (43,50,55,58),
                (34,41,50,53), (36,43,52,55), (38,45,53,57), (33,40,49,55)]
    ending = [(34,41,50,53),(36,43,52,55),(41,48,53,57),(43,50,55,58),
              (34,41,50,53),(36,43,52,55),(38,45,53,57),(33,40,49,52)] if loop else [(34,41,50,53),(38,45,53,57)]
    chords = voicings + ending
    call = [
        [(.5,.65,57),(1.25,.40,62),(1.77,.65,65),(2.55,1.28,64)],
        [(0,1.38,62),(1.5,.43,58),(2,.92,60),(3,.82,62)],
        [(0,.86,65),(1.04,.39,64),(1.54,.42,62),(2.04,1.34,69)],
        [(0,1.8,67),(2.23,.41,64),(2.77,.96,60)],
        [(0,.65,62),(.78,.42,65),(1.31,.63,69),(2.06,1.65,72)],
        [(0,.93,70),(1.10,.43,69),(1.62,.76,67),(2.52,1.0,62)],
        [(0,1.46,65),(1.6,.34,62),(2.04,.71,58),(2.87,.78,65)],
        [(0,1.43,64),(1.55,.42,61),(2.05,1.42,57)],
    ]
    for bar,chord in enumerate(chords):
        root,fifth,third,top = chord
        base = bar*4
        swell = ([.47,.56,.65,.66,.77,.73,.82,.88,.88,.91,.85,1,.92,.98,1,.93,.93,.95]
                 if not loop else [.42,.48,.54,.57,.63,.72,.76,.73,.82,.86,.85,.89,.97,.90,1,.94,1,.91,.86,.84,.79,.71,.68,.57])[bar]
        last = bar==bars-1
        release = last and not loop
        # Strings open the first full phrase; the low horns enter as a genuine answer.
        melody=call[bar%8]
        if bar==0:melody=[(1.5,.7,57),(2.35,.48,62),(3.03,.72,65)]
        if release:melody=[(0,2.50,62)]
        if loop and last:melody=[(0,1.32,61),(1.58,.68,64),(2.48,.68,57)]
        for offset,duration,pitch in melody:
            note(0,base+offset,duration,pitch,50+38*swell)
            if 6 <= bar < bars-1 and (duration>.85 or bar in (11,14,16)):
                note(1,base+offset+.035,duration*.90,pitch+(0 if pitch>=67 else 12),45+36*swell)
        if bar>=3 and (bar%4 in (1,3) or release):
            note(2,base,.88 if not release else 2.5,root+12,54+27*swell)
            if not release:note(2,base+2.52,.91,fifth+12,50+25*swell)
        # Quiet sustained inner strings, separate bow attacks in the running figure.
        note(8,base+.04,2.84 if release else 3.76,third+12,45+29*swell)
        if bar>2:note(8,base+.06,2.65 if release else 3.68,top+12,38+24*swell)
        movement=[root+12,fifth+12,third+12,fifth+12,root+12,top+12,third+12,fifth+12]
        for pulse,pitch in enumerate(movement):
            if release and pulse>0:break
            note(3,base+pulse*.5,.42 if pulse%4==0 else .27,pitch,
                 44+24*swell+(10 if pulse%4==0 else 0))
        for bt,n,dur in [(0,root,1.14),(1.52,fifth,.34),(2,root,.76),(3.18,fifth,.53)]:
            if release and bt:continue
            note(4,base+bt,dur if not release else 2.44,n+12,53+24*swell)
        note(5,base,2.62 if release else 1.38,root,57+20*swell)
        if not release:note(5,base+2,.95,root if bar%2 else fifth,49+19*swell)
        if bar==0 or bar>2:
            note(6,base,.95,root if root>=36 else root+12,46+32*swell)
            if not release and bar%2:note(6,base+3.48,.38,fifth,43+26*swell)
        if bar in (3,7,11,15,19):
            for n in range(5):
                note(7,base+3+n*.18,.095,38,40+n*5+12*swell,.01)
        if bar in (4,8,12,16,20) or release:
            note(7,base,.92,49,49+26*swell)
        if bar>3 and not release:
            note(7,base,.31,36,58+14*swell)
            if bar%4==2:note(7,base+2.75,.28,36,46+13*swell)
    return dict(seconds=seconds+(2.3 if loop else 0), instruments=parts, notes=notes)


def read_wave(path):
    import numpy as np
    with wave.open(str(path),'rb') as f:
        if (f.getsampwidth(),f.getnchannels(),f.getframerate()) != (2,2,RATE):
            raise ValueError(f'Expected 48 kHz PCM stereo: {path}')
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2).astype('f')/32768


def write_wave(path,samples):
    import numpy as np
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(RATE)
        f.writeframes(np.rint(np.clip(samples,-.9999,.9999)*32767).astype('<i2').tobytes())


def marine_stereo(seconds,loop):
    """Periodic waves, rolling propeller blade pressure and a paired geared turbine."""
    import numpy as np
    rng=np.random.default_rng(87512 if loop else 95693)
    n=round(seconds*RATE)
    t=np.arange(n,dtype='f')/RATE
    def osc(hz,phase=0):
        return np.sin(t*(2*np.pi*round(hz*seconds)/seconds)+phase)
    def band(lo,hi):
        # Circular, band-limited noise gives the loop a continuous sea surface.
        f=np.fft.rfftfreq(n,1/RATE)
        response=(1-1/(1+(f/lo)**4))/(1+(f/hi)**4)
        spectrum=np.fft.rfft(rng.standard_normal(n,dtype='f'))
        v=np.fft.irfft(spectrum*response,n).astype('f')
        return v/max(.00001,float(np.sqrt(np.mean(v*v))))
    pulse=.76+.18*osc(6.78,.26*osc(.13))+.07*osc(13.57)
    mechanical=(.30*osc(44.7,.58*osc(.14))+.117*osc(89.4,.34*osc(.28))+
                .083*osc(127.1,.25*osc(.18))+.040*osc(253.9,.24*osc(.21))+
                .027*osc(378.5,.16*osc(.19))+.185*band(32,115))*pulse
    wash=band(66,520)
    breeze=.64*band(160,880)+.36*band(440,3100)
    result=[]
    for channel in (0,1):
        surf=band(600,3150)*.78+band(2350,7900)*.22
        env=np.zeros(n,dtype='f')
        for i in range(round(seconds/3.65)+1):
            center=(i*3.65+rng.uniform(-.9,.95))%seconds
            delta=(t-center+seconds/2)%seconds-seconds/2
            width=rng.uniform(.42,1.05)
            shape=np.exp(-np.abs(delta/np.where(delta>0,width*1.52,width*.58))**1.36)
            env+=rng.uniform(.43,1.05)*shape
        haze=(.16+.08*osc(.14,.75+channel*.26)+.04*osc(.23,1.3))
        air=(.13*wash+(.085+.25*env)*surf+.115*breeze*haze)
        cav=(.062+.038*osc(6.78,channel*.27))*band(90,540)
        if not loop:
            # A short underwater cut trades surface foam and wind for hull-borne sound.
            sub=np.clip(np.minimum((t-12.9)/.8,(17.1-t)/.8),0,1)
            air*=1-.87*sub
            rumble=mechanical*(.61+.38*sub)
        else:rumble=mechanical*.72
        result.append(air+rumble+cav)
    out=np.column_stack(result).astype('f')
    return out*(.070/float(np.sqrt(np.mean(out*out))))


def command(args):
    subprocess.run([str(v) for v in args],check=True)


def score(output,seconds,loop):
    import numpy as np
    name='loop' if loop else 'film'
    sheet=output/(name+'-score.json')
    sheet.write_text(json.dumps(notes_for(seconds,loop),separators=(',',':')))
    audio=output/(name+'-score.caf')
    command([output/'render_score',sheet,audio])
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(audio),'-ar',str(RATE),'-ac','2','-f','f32le','-'])
    samples=np.frombuffer(pcm,dtype='<f4').reshape(-1,2).copy()
    frames=int(RATE*seconds)
    if loop:
        tail=samples[frames:]
        samples=samples[:frames]
        samples[:len(tail)]+=tail
    else:
        frames=min(frames,len(samples))
        samples=samples[:frames]
        samples[-int(.65*RATE):]*=np.linspace(1,0,int(.65*RATE),dtype='f')[:,None]
    scale=float(np.sqrt(np.mean(samples*samples)))
    if scale<.0005:raise ValueError('The orchestral render is silent.')
    samples*=.102/scale
    return samples


def speech_envelope(voice):
    import numpy as np
    # A 70 ms look-ahead opens the foreground before plosives; release follows each exchange.
    hop=480
    blocks=np.max(np.sqrt(np.mean(voice.reshape(-1,hop,2)**2,axis=1)),axis=1)
    level=np.clip((20*np.log10(blocks+1e-6)+50)/24,0,1)
    level=np.maximum.reduce([np.r_[level[k:],np.zeros(k)] for k in range(8)])
    smooth=np.empty(len(level),'f');prev=0.
    for i,x in enumerate(level):
        prev+=(x-prev)*(.66 if x>prev else .034)
        smooth[i]=prev
    return np.interp(np.arange(len(voice)),np.arange(len(level))*hop,smooth).astype('f')[:,None]


def render(output,voices):
    import numpy as np
    output.mkdir(parents=True,exist_ok=True)
    command(['swiftc','-O',Path(__file__).with_name('render_score.swift'),'-o',output/'render_score'])
    fx=read_wave(voices/'effects.wav');voice=read_wave(voices/'deck-voices.wav')
    expected=40*RATE
    if len(fx)!=expected or len(voice)!=expected:raise ValueError('Expected two full-length 40-second source stems.')
    env=speech_envelope(voice)
    music=score(output,40,False)*(.76-.40*env)
    sea=marine_stereo(40,False)*(.54-.17*env)
    fade=np.linspace(0,1,int(RATE*.24),dtype='f')[:,None]
    sea[:len(fade)]*=fade;sea[-len(fade):]*=fade[::-1]
    # Keep the acoustic character and timing of original shouts and matched film effects.
    # A single whole-mix gain protects peaks and is mirrored exactly in Blender.
    fg=.96
    effects=.66
    samples=voice*fg+fx*effects+music+sea
    peak=float(np.max(np.abs(samples)))
    gain=min(1.,.89/peak)
    for name,values in [('music-film.wav',music),('sea-film.wav',sea),('film_mix.wav',samples*gain)]:
        write_wave(output/name,values)
    gain_info=dict(main=gain,voices=fg,effects=effects)
    (output/'mix-gains.json').write_text(json.dumps(gain_info))
    web={}
    for key,stem in [('music',score(output,54,True)),('sea',marine_stereo(54,True))]:
        # Narrow, shared boundary fade suppresses encoder-edge discontinuities.
        edge=round(.012*RATE);ramp=np.linspace(.02,1,edge,dtype='f')[:,None]
        stem[:edge]*=ramp;stem[-edge:]*=ramp[::-1]
        path=output/(key+'54.wav');write_wave(path,stem)
        dest=path.with_suffix('.m4a')
        command(['ffmpeg','-nostdin','-v','error','-y','-i',path,'-c:a','aac','-b:a','160k',
                 '-ar',str(RATE),'-movflags','+faststart',dest])
        web[key]='data:audio/mp4;base64,'+base64.b64encode(dest.read_bytes()).decode()
    (output/'scene_audio.json').write_text(json.dumps(dict(seconds=54,**web),separators=(',',':')))
    mask=env[:,0]>.70
    def rms_db(data):return float(20*np.log10(np.sqrt(np.mean(data*data))+1e-9))
    report=dict(seconds=len(samples)/RATE,peak_db=float(20*np.log10(np.max(np.abs(samples*gain)))),
                dialogue_rms_db=rms_db((voice*fg*gain)[mask]),
                new_beds_under_dialogue_db=rms_db(((music+sea)*gain)[mask]),mix_gains=gain_info)
    (output/'mix-report.json').write_text(json.dumps(report,indent=2))


def apply(scene,output):
    """Retain editable original dialogue and action effects; add two packed, ducked stems."""
    import bpy
    output=Path(output);g=json.loads((output/'mix-gains.json').read_text())
    tracks=scene.sequence_editor.strips
    originals=[s for s in tracks if s.type=='SOUND' and 'Original score' not in s.name and 'Sea machinery' not in s.name]
    voices=[s for s in originals if 'MiniMax' in s.name]
    effects=[s for s in originals if s not in voices]
    if len(voices)!=1 or len(effects)!=1:raise ValueError('Expected one MiniMax strip and one action-effects strip.')
    voices[0].volume=g['voices']*g['main'];effects[0].volume=g['effects']*g['main']
    for channel,name,file in [(3,'Sea machinery • wake, hull resonance and wind','sea-film.wav'),
                              (4,'Original score • Below the Flight Deck','music-film.wav')]:
        old=next((v for v in tracks if v.name==name),None)
        if old:
            tracks.remove(old)
        strip=tracks.new_sound(name=name,filepath=str((output/file).resolve()),channel=channel,frame_start=1)
        strip.sound.pack();strip.volume=g['main']
    scene['Soundscape']='Original orchestral cue, ship turbines, propellers, bow wash and wind; original MiniMax JP/EN dialogue and action effects.'


if __name__=='__main__':render(Path(sys.argv[1]),Path(sys.argv[2]))

