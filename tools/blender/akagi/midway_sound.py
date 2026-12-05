"""An original synthesized 48 kHz stereo score of sea, airframes and water percussion."""
from pathlib import Path
import wave
import numpy as np
from finish_launch_film import RATE, TAU, filtered_noise


def mixdown(path):
    t=np.arange(40*RATE)/RATE
    rng=np.random.default_rng(19420604)
    def ease(x):
        v=np.clip(x,0,1);return v*v*(3-2*v)
    def segment(a,b,edge):
        return ease((t-a)/edge)*ease((b-t)/edge)
    deep=segment(12.94,18.12,.27)
    mix=np.zeros((len(t),2))
    def add(sound,pan=0):
        for c,sign in enumerate((-1,1)):mix[:,c]+=sound*np.sqrt(1+sign*pan)
    def noise(a,b):return filtered_noise(rng,len(t),a,b)
    swell=.056+.025*np.sin(t*1.51+.34*np.sin(.86*t))
    add(noise(36,400)*swell*(1-.88*deep))
    for c in range(2): mix[:,c]+=noise(390,5100)*(.014+.022*np.maximum(0,np.sin(1.6*t+c*.31))**2)*(1-deep)
    add(deep*(.082*noise(20,140)+.036*np.sin(TAU*33*t+.6*np.sin(t))+.015*np.sin(TAU*68.2*t)))
    for a,b,level,f0,pan in [(3.2,10.5,.20,48,1),(6.7,12.6,.17,55,-1),(9.7,13.2,.27,66,1),
                                 (17.8,27.4,.19,45,-1),(20.6,30.1,.29,52,1),(25.2,34.9,.26,56,-1),(30.1,39.7,.14,51,1)]:
        u=np.clip((t-a)/(b-a),0,1);gain=np.sin(np.pi*u)**1.7
        hz=f0*(1.19-.36*ease((u-.40)/.37))*(1+.008*np.sin(4.1*t))
        ph=TAU*np.cumsum(hz)/RATE
        eng=sum((1/k**.93)*np.sin(k*ph+.5*k) for k in (1,2,3,4,6,8,10,11,13,17))
        add((eng*(.75+.21*np.sin(ph*.51))+.22*noise(120,1850))*gain*level*(1-deep),pan*(2*u-1)*.8)
    for start,amp,wet in [(8.7,.14,0),(10.4,.17,0),(12.2,.09,0),(15.7,.10,0),(21.6,.17,0),(23.8,.23,0),
                            (26.4,.20,0),(28.74,.84,1),(30.61,1.15,0),(31.22,.70,1),(32.2,.22,0)]:
        u=np.maximum(t-start,0);env=(t>=start)*(1-np.exp(-u*110))*np.exp(-u/(.53 if wet else .35))
        bass=np.sin(TAU*(26*u+(35 if wet else 53)*(1-np.exp(-u*8))/8))
        add(amp*env*(.62*bass+.41*noise(25,530)+.27*noise(430,3500)*np.exp(-u*10)),rng.uniform(-.64,.64))
        if wet:add(.17*env**.37*noise(350,5800),-.34)
    add(.043*noise(100,1400)*segment(30.65,40.5,.7))
    mix*=ease(t/.15)[:,None]*ease((40-t)/.48)[:,None]
    mix=np.tanh(mix*1.06);mix*=.94/max(.001,np.abs(mix).max())
    with wave.open(str(Path(path)),'wb') as wav:
        wav.setnchannels(2);wav.setsampwidth(2);wav.setframerate(RATE)
        wav.writeframes(np.rint(mix*32767).astype('<i2').tobytes())

