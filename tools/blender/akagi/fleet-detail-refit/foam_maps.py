"""Generate linear (non-colour) foam maps for the offline viewer and Blender."""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / 'watch_viewer'


def noise(x, y, seed, period=256):
    table = np.random.default_rng(seed).random((period, period)).astype('f')
    ix, iy = np.floor(x).astype('i'), np.floor(y).astype('i')
    u, v = x - ix, y - iy
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    def row(dy):
        return table[(iy+dy)%period, ix%period]*(1-u) + table[(iy+dy)%period,(ix+1)%period]*u
    return row(0)*(1-v)+row(1)*v


def smooth(lo, hi, x):
    k = np.clip((x-lo)/(hi-lo), 0, 1)
    return k*k*(3-2*k)


def ribbon_map():
    # U runs along a breaking wave. V is the time since its crest passed a
    # particular patch of water. Each strand grows from the middle out, tears,
    # and leaves thinner threads in the water behind it.
    u = (np.arange(1536)[None,:]+.5)/1536
    age = (np.arange(384)[:,None]+.5)/384
    rng = np.random.default_rng(416)
    field = np.zeros((384,1536))
    for i in range(11):
        center = (i+rng.uniform(.12,.83))/11
        dx = (u-center+.5)%1-.5
        spread = rng.uniform(.034,.081)
        # A curling, asymmetric lip with a short upwind face.
        offset = .110 + rng.uniform(-.026,.015) + .026*np.sin(dx*63+i) + .016*np.sin(dx*127-i)
        offset += .012*(noise(dx*260,0,i+6)-.5)
        a = age-offset
        width = spread*(.58+.76*smooth(-.025,.16,a))
        ends = 1-smooth(.64,1.,abs(dx)/width)
        lip = np.exp(-(a/(.009+.014*noise(dx*137,0,i+93)))**2)
        # The wake of each breaker stretches along the ridge. Interior water
        # opens between its seams as the foam ages.
        behind=np.maximum(a,0)
        drift=dx + .015*behind*np.sin(i+24*dx)
        warp=noise(drift*130,age*15,i+37)
        kink=noise(drift*430,age*58,i+118)
        cells=noise(drift*300+2*warp+.8*kink,age*48+1.7*warp-.8*kink,i+102)
        threads=np.exp(-((cells-.51)/(.095-.040*smooth(0,.39,behind)))**2)
        torn=noise(drift*660,age*77,i+50)
        residue=smooth(-.007,.038,a)*np.exp(-behind*(7.8+2*warp))
        broken=.27+.73*smooth(.21,.73,warp+.23*(torn-.5))
        lace_break=smooth(.16,.64,torn+.27*(warp-.5))
        coverage=ends*broken*(lip*(.52+.48*torn)+residue*(.08+.92*threads*lace_break)*(.43+.57*torn))
        field=np.maximum(field,coverage)
    return np.clip(field,0,1)


def ship_wash():
    # All hulls use this reference footprint in ship-local metres, scaled to
    # their own waterline. The centre of the texture is calm outside the wake.
    x=(np.arange(1536)[None,:]+.5)*640/1536-415
    y=(np.arange(768)[:,None]+.5)*320/768-160
    hull=np.interp(x,[-130,-124,-105,-87,-62,-32,5,35,58,78,96,111,122,128,131],
                      [.15,4.9,10.3,12.8,14.7,15.5,15.55,15.25,14.1,12.1,9.1,5.95,3.25,1.05,.09])
    n=noise(x*.049,y*.071,31)
    swirls=noise(x*.12+2.5*n,y*.19+3*n,88)
    fine=noise(x*.51,y*.74,76)
    lace=np.exp(-((swirls-.52)/.13)**2)
    back=np.maximum(130-x,0)
    gate=smooth(-1.5,2.,130-x)
    side=np.abs(y)
    first=hull+1.2+.15*back+.75*np.sin(back*.092+np.sign(y))+(n-.5)*2.7
    delta=side-first
    lip=np.exp(-(delta/(1.38+.014*back))**2)*np.exp(-back/128)*gate
    shoulder=np.exp(-((delta+3.0)/(3.4+.030*back))**2)*np.exp(-back/95)*gate
    second=np.exp(-((delta-4.4-.046*back)/(1.1+.017*back))**2)*np.exp(-back/115)*gate
    wash=np.exp(-((side-hull-1.3)/(2.2+.012*back))**2)*smooth(-137,-122,x)*gate
    aft=np.maximum(-114-x,0)
    astern=smooth(-5,18,-114-x)*(1-smooth(234,301,aft))
    spread=5.2+.093*aft
    twist=1.8*np.sin(aft*.051)+3.4*(n-.5)
    prop_y=np.abs(y-twist)
    corridor=np.exp(-(prop_y/spread)**2)*np.exp(-aft/224)*astern
    lanes=np.exp(-((prop_y-(3.7+.043*aft))/(2.4+.033*aft))**2)
    diverge=np.exp(-((prop_y-9.8-.20*aft)/(1.7+.018*aft))**2)*astern*np.exp(-aft/148)
    # Stretch torn streaks with the current, leaving pockets of clear water
    # between them. The breaking lip is brightest at first contact.
    fibre=noise(x*.22+2.6*swirls,y*.55+2.1*n,94)
    white=smooth(.24,.76,swirls+.29*(fine-.5))
    aeration=(.25+.56*white+.28*lace+.22*fibre)
    bow=(.98*lip+.23*second+.33*shoulder+.44*wash)*aeration
    bow+=.14*lip*np.exp(-back/24)
    prop=corridor*(.16+.55*lanes+.33*lace)*(.36+.54*white+.50*fibre)
    prop+=diverge*(.12+.48*lace+.21*fibre)
    lift=np.clip(.80*lip+.35*shoulder+.22*second+.16*diverge,0,1)
    return np.clip(np.stack([bow,lift,prop],axis=-1),0,1)


def save(name, values):
    Image.fromarray(np.uint8(np.round(values[::-1]*255))).save(OUT/name,optimize=True)


if __name__=='__main__':
    save('breaker-ribbons.png',ribbon_map())
    save('ship-wash.png',ship_wash())
