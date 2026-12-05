"""Encode the Blender frames with an original stereo sea and aircraft soundscape.

python finish_launch_film.py /path/to/frames akagi-1942-launch.mp4
Frames must be named 0001.jpg through 0288.jpg. Requires NumPy and ffmpeg.
"""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

import numpy as np

FPS=24
COUNT=288
RATE=48000
SECONDS=COUNT/FPS
TAU=2*np.pi


def filtered_noise(rng,n,low,high):
    spectrum=np.fft.rfft(rng.standard_normal(n))
    frequencies=np.fft.rfftfreq(n,1/RATE)
    band=np.exp(-(frequencies/high)**3)
    band*=1-np.exp(-(frequencies/low)**3)
    out=np.fft.irfft(spectrum*band,n)
    return out/max(.001,np.std(out))


def soundscape(path):
    n=round(RATE*SECONDS);t=np.arange(n)/RATE
    rng=np.random.default_rng(194204)
    def ramp(x):
        x=np.clip(x,0,1)
        return x*x*(3-2*x)
    def envelope(knots):
        xp,yp=zip(*knots)
        return np.interp(t,xp,yp)
    sea=filtered_noise(rng,n,60,1600)
    breath=.78+.16*np.sin(.86*t+.7)+.09*np.sin(2.16*t)
    surf=np.maximum(0,np.sin(1.82*t+.38*np.sin(1.2*t)))**1.7
    # Viewpoints change from the air, to the starboard deck, then to the bow-side chase.
    deck=ramp((t-3.64)/.22)*(1-ramp((t-7.3)/.27))
    chase=ramp((t-7.32)/.29)
    engine_level=envelope([(0,.11),(2.25,.12),(3.62,.16),(3.93,.73),(4.45,.92),
                           (5.15,.65),(6.30,.40),(7.31,.29),(7.70,.48),(9.00,.54),(12,.41)])
    frequency=envelope([(0,35),(3.3,46),(3.82,55.5),(4.20,54),(4.92,48),
                         (6.15,45),(7.4,46),(7.72,48),(12,45)])
    phi=TAU*np.cumsum(frequency*(1+.008*np.sin(4.3*t)+.003*np.sin(13.2*t)))/RATE
    motor=np.zeros(n)
    partials=[(1,.43),(2,.39),(3,.27),(4,.20),(5,.18),(6,.13),(7,.12),
              (9,.084),(11,.056),(13,.042),(17,.031),(21,.022)]
    for h,a in partials:
        motor+=a*np.sin(h*phi+.22*h+.12*np.sin(phi*.5+h))
    motor=motor*(.80+.19*np.sin(phi*.5))+.23*filtered_noise(rng,n,80,1000)*(.48+.47*np.cos(phi)**4)
    # Slight position change across the deck accompanies the plane as the camera pans.
    pan=-.18+.35*ramp((t-3.8)/1.8)-.1*chase
    power=.37*engine_level
    ship=(.025*np.sin(TAU*41*t+.3*np.sin(1.4*t))+
          .014*np.sin(TAU*82.1*t)+.024*filtered_noise(rng,n,25,160))
    stereo=[]
    for side in (-1,1):
        air=filtered_noise(rng,n,185,3200)
        spray=filtered_noise(rng,n,480,4900)
        water=(.038*sea+.025*air)*breath+(.012+.041*surf)*spray
        water*=.76+.30*deck-.20*chase
        perspective=np.sqrt(1+side*pan)
        waves=water+ship*(1-.48*chase)+motor*power*perspective
        stereo.append(waves)
    mix=np.stack(stereo,axis=1)
    mix*=ramp(t/.12)[:,None]*ramp((SECONDS-t)/.30)[:,None]
    mix=np.tanh(mix*1.23)
    mix*=.82/max(.001,np.abs(mix).max())
    pcm=np.asarray(np.rint(mix*32767),dtype='<i2')
    with wave.open(str(path),'wb') as out:
        out.setnchannels(2);out.setsampwidth(2);out.setframerate(RATE)
        out.writeframes(pcm.tobytes())


def encode(frames,output):
    for i in range(1,COUNT+1):
        if not (frames/f'{i:04}.jpg').is_file():
            raise ValueError(f'Missing frame {i}')
    with TemporaryDirectory(dir=output.parent) as work:
        audio=Path(work)/'sea-and-radial.wav';soundscape(audio)
        movie=Path(work)/'launch.mp4'
        subprocess.run([
            'ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(FPS),
            '-start_number','1','-i',str(frames/'%04d.jpg'),'-i',str(audio),
            '-map','0:v:0','-map','1:a:0','-t',str(SECONDS),
            '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=out:st=11.75:d=0.25',
            '-c:v','libx264','-preset','slow','-crf','17','-colorspace','bt709',
            '-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k',
            '-movflags','+faststart','-metadata','title=Akagi | Indian Ocean, 1942',str(movie)
        ],check=True)
        movie.replace(output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frames',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();encode(args.frames,args.output)
