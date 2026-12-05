"""Editable May 26 Midway shoreline display and an atoll-local GLB.

The Kitty Hawk hull, enclosed bridge, side cargo aperture and handling gear
follow 80-G-31899, 80-G-31902, 80-G-16756 and cropped color aerial 80-G-K-1026.
Official DANFS records her May 26 delivery and May 29 departure. The two
generic open boats use period photographs of early wooden personnel craft.
Their presence beside this transport and the positions are exhibit staging.

blender -b --factory-startup --python-exit-code 1 -P midway_reinforcement.py -- /tmp/midway-reinforcement.glb
"""
from math import cos, pi, radians, sin, tan, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from forms import MeshPart, box, loft, material, materials, oval, pipe, rod, sheet, slab

NAME = 'Midway • May 26 shore support'
ORIGIN = (-3, 113, 0)
HEADING = .12
BOATS = ((-51, 83, 0, .22), (-24, 92, 0, -.53))
CAMERA = ((93, 243, 77), (-29, 85, 5), 39)

# Display profile in metres. Values describe only the photographed exterior.
STATIONS = (
    (-72.4,.22,10.7),(-70.8,3.4,10.6),(-66,6.9,10.4),(-58,8.7,10.2),
    (-48,9.5,10.1),(-32,9.67,10.0),(-12,9.67,10.0),(8,9.67,10.1),
    (28,9.62,10.4),(43,8.5,10.9),(54,6.75,11.5),(63,4.5,12.3),
    (69,2.28,13.0),(73,.20,13.7),
)
OPENING = (8., 28., 5.35)
# The bow marking in 80-G-31899 uses a compact, unadorned PV1 stencil.
BOW_MARK = (
    ((0,0),(0,1),(.42,1),(.55,.85),(.55,.62),(.42,.48),(0,.48)),
    ((.70,1),(.97,0),(1.24,1)),
    ((1.43,.81),(1.62,1),(1.62,0)),
)
PALETTE = {
    'hull': ((.097,.139,.168), .69, .30),
    'shell panel': ((.105,.152,.180), .71, .25),
    'shell fade': ((.116,.160,.185), .75, .20),
    'hull stripe': ((.064,.091,.104), .76, .22),
    'boot': ((.022,.031,.033), .76, .17),
    'bottom': ((.139,.070,.051), .83, .20),
    'edge': ((.133,.178,.197), .57, .49),
    'seam': ((.075,.104,.120), .78, .27),
    'house': ((.145,.184,.207), .71, .24),
    'shadow': ((.035,.052,.061), .77, .20),
    'glass': ((.037,.073,.081), .27, .34),
    'steel deck': ((.094,.113,.109), .85, .25),
    'wood': ((.193,.151,.105), .87, .04),
    'worn wood': ((.238,.192,.143), .86, .04),
    'canvas': ((.241,.267,.241), .92, .01),
    'canvas shade': ((.171,.191,.177), .94, .01),
    'salt': ((.170,.209,.216), .89, .09),
    'rust': ((.151,.103,.079), .91, .12),
    'soot': ((.042,.050,.050), .9, .17),
    'marking': ((.678,.692,.640), .81, .04),
    'boat': ((.107,.140,.138), .72, .05),
    'boat edge': ((.152,.184,.173), .73, .05),
}


def m(key):
    return 'May 26 | ' + key


def palette():
    for key, (color, roughness, metal) in PALETTE.items():
        name = m(key)
        if name not in bpy.data.materials:
            material(name, color, roughness, metal)
        materials[name] = bpy.data.materials[name]


def interp(rows, x):
    for a, b in zip(rows, rows[1:]):
        if x <= b[0]:
            t = min(1., max(0., (x-a[0])/(b[0]-a[0])))
            return tuple(u+(v-u)*t for u, v in zip(a[1:], b[1:]))
    return rows[-1][1:]


def half_beam(x, z):
    beam, height = interp(STATIONS, x)
    section = interp(((-6.,.25),(-4.1,.70),(-2.3,.91),(0.,.968),(height*.65,1.),(height,1.)), z)
    return beam * section[0]


def shell_point(x, z, side, lift=0.):
    return x, side*(half_beam(x,z)+lift), z


def deck_patch(p, x0, x1, z0, z1, paint):
    pts = [(x0,-half_beam(x0,z0),z0),(x1,-half_beam(x1,z1),z1),
           (x1,half_beam(x1,z1),z1),(x0,half_beam(x0,z0),z0)]
    sheet(p, pts, m(paint))


def bow_fittings(p, side):
    for stroke in BOW_MARK:
        for (x0,z0),(x1,z1) in zip(stroke,stroke[1:]):
            a=shell_point(60.-side*x0,5.50+z0,side,.049)
            b=shell_point(60.-side*x1,5.50+z1,side,.049)
            rod(p,a,b,.044,m('marking'),n=5)
    for (x0,z0),(x1,z1),width in (
        ((.11,1.08),(.36,-.78),.18),((-.30,.49),(.50,.65),.11),
        ((-.83,-.25),(-.54,-.82),.17),((-.54,-.82),(.36,-.78),.18),
        ((.36,-.78),(.96,-.43),.17),((.96,-.43),(1.02,.06),.16),
    ):
        a=shell_point(67.8+x0,2.83+z0,side,.38)
        b=shell_point(67.8+x1,2.83+z1,side,.38)
        rod(p,a,b,width,m('edge'),n=6)


def hull(col):
    p = MeshPart(col, 'Kitty Hawk APV-1 | merchant hull and side freight opening')
    xs = sorted({row[0] for row in STATIONS} | set(range(-70,73,2)))
    rng = Random(5261942)
    hole0, hole1, sill = OPENING
    for i, (x0, x1) in enumerate(zip(xs,xs[1:])):
        z0, z1 = interp(STATIONS,x0)[1], interp(STATIONS,x1)[1]
        aperture = hole0<=x0 and x1<=hole1
        lower = (-6.,-4.1,-2.3,-.45,.45,2.7,sill,7.7)
        a, b = (*lower,z0), (*lower,z1)
        for side in (-1,1):
            for j in range(len(a)-1):
                if aperture and a[j]>=sill:
                    continue
                pts = [shell_point(x0,a[j],side),shell_point(x1,b[j],side),
                       shell_point(x1,b[j+1],side),shell_point(x0,a[j+1],side)]
                paint = ('bottom' if j<3 else 'boot' if j==3 else
                         'hull stripe' if j in (4,5) else
                         rng.choices(('hull','shell panel','shell fade'),(84,14,2))[0])
                sheet(p, pts if side<0 else pts[::-1], m(paint))
        deck_patch(p,x0,x1,sill+.015 if aperture else z0,sill+.015 if aperture else z1,
                   'shadow' if aperture else 'steel deck')
        if i%2==0 and not aperture:
            for side in (-1,1):
                z=min(z0,z1)-.75
                a0,b0=shell_point(x0+.05,z,side,.011),shell_point(x1-.05,z,side,.011)
                rod(p,a0,b0,.025,m('seam'),n=5)
    for x, side in [(x, side) for x in (hole0,hole1) for side in (-1,1)]:
        broad = half_beam(x,sill)
        deck = interp(STATIONS,x)[1]
        box(p,x,side*(broad-.14),(sill+deck)*.5,.42,.28,deck-sill,m('seam'))
        for z in (sill+.15,deck-.1):
            box(p,x,side*broad,z,.73,.30,.15,m('edge'))
    for side in (-1,1):
        rod(p,shell_point(hole0,sill+.11,side,.10),shell_point(hole1,sill+.11,side,.10),.13,m('edge'),n=7)
        for x in range(10,28,2):
            y=side*7.5
            rod(p,(x,y,sill+.04),(x,y,9.72),.17,m('house'),n=5)
        for _ in range(186):
            x=rng.uniform(-67.8,71.4)
            z0=rng.choices((.62,2.8,5.6,7.5,9.4),(105,20,31,48,36))[0]+rng.uniform(-.32,.34)
            if hole0-.8 < x < hole1+.8 and z0>=sill-.22:
                continue
            width=rng.uniform(.07,.36); fall=rng.uniform(.15,1.28)
            drift=rng.uniform(-.17,.18)
            raw=[(x,z0),(x+width,z0-.04),(x+width*.68+drift,z0-fall),(x+drift,z0-fall*.79)]
            paint='salt' if z0<1.4 or rng.random()>.36 else 'rust'
            pts=[shell_point(u,v,side,.030) for u,v in raw]
            sheet(p,pts if side<0 else pts[::-1],m(paint))
        for x,z in [(x,7.2+(x<-54)*.23) for x in range(-66,-4,3)]+[(x,9.25) for x in range(32,65,4)]:
            y=side*half_beam(x,z)
            rod(p,(x,y+side*.007,z),(x,y+side*.10,z),.134,m('edge'),n=12)
            rod(p,(x,y+side*.102,z),(x,y+side*.124,z),.104,m('shadow'),n=12)
        bow_fittings(p, side)
    return p.finish()


def rail(p, points, strength=.038):
    for a,b in zip(points, points[1:]):
        a,b=Vector(a),Vector(b)
        count=max(1,round((a-b).length/2))
        for i in range(count):
            q=a.lerp(b,i/count)
            rod(p,q,q+Vector((0,0,.89)),strength,m('edge'),n=6)
        for h in (.40,.87):
            off=Vector((0,0,h))
            rod(p,a+off,b+off,strength*.73,m('edge'),n=6)


def deckhouse(p, x, width, half_length, floor, ceiling):
    y=width/2
    corners=[(x-half_length,-y),(x-half_length,y),(x+half_length-.85,y),
             (x+half_length,y-.85),(x+half_length,-y+.85),(x+half_length-.85,-y)]
    slab(p,corners[::-1],floor,ceiling,m('house'))
    roof=[(x+(u-x)*1.018,v*1.043) for u,v in corners]
    slab(p,roof[::-1],ceiling,ceiling+.21,m('edge'))
    return corners


def bridge(col):
    p=MeshPart(col,'Kitty Hawk APV-1 | pilothouse, funnel and fore-and-aft fittings')
    deckhouse(p,45.0,16.7,10.6,11.,15.45)
    bridge_outline=deckhouse(p,44.9,12.8,9.6,15.45,18.47)
    glass_height=17.24
    for side in (-1,1):
        for x in (37.4,39.1,40.8,42.5,44.2,45.9,47.6,49.3,51.):
            box(p,x,side*6.42,glass_height,1.12,.08,.71,m('edge'))
            box(p,x,side*6.48,glass_height,1.00,.03,.59,m('glass'))
    for y in (-4.,-2.4,-.8,.8,2.4,4.):
        box(p,54.52,y,glass_height,.10,1.22,.78,m('edge'))
        box(p,54.59,y,glass_height,.04,1.08,.63,m('glass'))
    for side in (-1,1):
        yi=side*7.96
        box(p,44.10,yi,15.66,20.8,2.84,.24,m('steel deck'))
        rail(p,[(33.8,yi+side*1.27,15.80),(54.5,yi+side*1.27,15.80)])
        rail(p,[(35.7,side*6.35,18.73),(53.5,side*6.35,18.73)])
    rail(p,[(54.4,-5.55,18.73),(54.4,5.55,18.73)])
    for x,y in [(49.35,-3.1),(49.35,3.1),(38.4,0)]:
        rod(p,(x,y,18.70),(x,y,19.34),.30,m('seam'),n=10)
        box(p,x,y,19.35,.47,.43,.24,m('edge'))
    deckhouse(p,-38.1,9.6,8.6,10.0,13.2)
    for x,y,lo,hi,radius in [(56.2,0,11.9,29.7,.19),(27.5,0,10.4,29.05,.20),(-60.5,0,10.3,16.30,.095)]:
        rod(p,(x,y,lo),(x-.5,y,hi),radius,m('edge'),radius*.53,n=8)
        if hi>19:
            rod(p,(x-.4,-3.10,hi-4.),(x-.4,3.10,hi-4.),.064,m('edge'),n=6)
            for side in (-1,1):
                rod(p,(x-.37,0,hi-2.7),(x-.4,side*3.10,hi-4.),.029,m('soot'),n=5)
                rod(p,(x-.42,0,hi-6.25),(x-9.,side*4.8,lo+1.1),.031,m('soot'),n=5)
    rod(p,(55.75,0,27.9),(27.06,0,27.36),.034,m('soot'),n=5)
    rings=[]
    for z,rx,ry,back in [(13.15,2.20,1.7,0),(14.,2.16,1.60,.13),(19.54,2.01,1.42,.68),(20.07,2.06,1.47,.75)]:
        rings.append([(-35.95-back+rx*cos(i*tau/24),ry*sin(i*tau/24),z) for i in range(24)])
    loft(p,rings,m('house'),True,False)
    lip=[(x,y,z+.04) for x,y,z in rings[-1]]
    pipe(p,lip+[lip[0]],.145,m('soot'),n=7)
    sheet(p,[(-36.73+1.80*cos(i*tau/24),1.24*sin(i*tau/24),19.74) for i in range(24)],m('soot'))
    for x in (-31.6,-43.3,-48.0):
        for side in (-1,1):
            y=side*3.9
            pipe(p,[(x,y,10.1),(x,y,12.05),(x-.23,y,12.90),(x-.72,y,13.3)],.34,m('house'),n=12)
            oval(p,x-.72,y,13.30,.25,.29,.22,m('soot'),n=12,layers=4)
    for side in (-1,1):
        points=[(x,side*(beam-.20),z+.05) for x,beam,z in STATIONS if x<8. or x>28.]
        split=sum(x<8. for x,_,_ in points)
        rail(p,points[:split])
        rail(p,points[split:])
        for x in (-55,-46,-34,-27,34,59,65):
            z=interp(STATIONS,x)[1];y=side*half_beam(x,z)
            rod(p,(x,y*.91,z),(x,y*.91,z+.63),.19,m('seam'),n=10)
            rod(p,(x-.27,y*.91,z+.30),(x+.27,y*.91,z+.30),.15,m('edge'),n=8)
        for x in (67.2,69.6):
            z=7.7+(x-67.2)*.12;y=side*half_beam(x,z)
            rod(p,(x,y+side*.040,z),(x,y+side*.195,z),.54,m('edge'),n=14)
            rod(p,(x,y+side*.197,z),(x,y+side*.219,z),.38,m('shadow'),n=14)
        for x in (-55,-43,-29,-23,-14,-5,41):
            y=side*(half_beam(x,9.43)+.13)
            points=[(x+.73*cos(i*tau/24),y,9.37+.55*sin(i*tau/24)) for i in range(25)]
            pipe(p,points,.11,m('edge' if x%3==0 else 'canvas'),n=6)
    return p.finish()


def cargo_truss(p, foot, tip, spread=.94, subdivisions=10):
    foot,tip=Vector(foot),Vector(tip)
    forward=(tip-foot).normalized()
    across=forward.cross(Vector((0,0,1))).normalized()
    depth=across.cross(forward).normalized()
    corners=((-1,-1),(1,-1),(1,1),(-1,1))
    for i in range(subdivisions+1):
        t=i/subdivisions
        center=foot.lerp(tip,t)
        half=spread*(.54-.35*t)
        points=[center+half*(u*across+v*depth) for u,v in corners]
        for j,k in zip(range(4),(1,2,3,0)):
            rod(p,points[j],points[k],.060,m('edge'),n=6)
        if i:
            for j in range(4):
                rod(p,previous[j],points[j],.083,m('edge'),n=6)
                rod(p,previous[j],points[(j+1)%4],.049,m('house'),n=6)
        previous=points


def service_boat(p, x, y, z):
    outline=[(-3.4,-.13),(-3.0,-.78),(-1.63,-1.13),(1.79,-1.04),
             (3.2,-.54),(3.65,0),(3.2,.54),(1.79,1.04),(-1.63,1.13),(-3.0,.78),(-3.4,.13)]
    def ring(level,extent):
        return [(x+u,y+v*extent,z+level) for u,v in outline]
    loft(p,[ring(-.53,.44),ring(-.22,.78),ring(.32,1.)],m('house'),True,False)
    pipe(p,ring(.36,1.)+[ring(.36,1.)[0]],.065,m('edge'),n=6)
    oval(p,x,y,z+.33,2.96,.96,.17,m('canvas'),n=18,layers=5)
    for dx in (-2.51,-1.15,.23,1.70):
        rod(p,(x+dx,y-.82,z+.31),(x+dx,y+.83,z+.31),.057,m('canvas shade'),n=6)


def freight(col):
    p=MeshPart(col,'Kitty Hawk APV-1 | lattice cargo gear, lifeboats and freight')
    for x,y,tip in [(4.25,-2.1,(30.2,-2.1,18.95)),(-19.1,1.85,(11.4,2.1,24.4))]:
        z=interp(STATIONS,x)[1]
        box(p,x,y,z+.4,4.5,3.35,.8,m('shadow'))
        rod(p,(x,y,z+.78),(x,y,z+1.24),1.64,m('edge'),n=24)
        box(p,x-1.17,y,z+2.35,3.65,2.46,2.17,m('house'))
        box(p,x-1.4,y-.03,z+3.06,1.92,2.52,.50,m('glass'))
        foot=(x+.8,y,z+1.96)
        cargo_truss(p,foot,tip,1.47)
        rod(p,(x-2.34,y,z+4.18),tip,.046,m('soot'),n=6)
        # The block and falls are authored separately below so the rope stays taut.
    for x,y in ((38.2,-7.2),(39.5,7.25),(-46.3,-7.22),(-45.55,7.00)):
        z=11.06 if x<0 else 15.72
        service_boat(p,x,y,z)
        side=1 if y>0 else -1
        for dx in (-2.8,2.92):
            pipe(p,[(x+dx,y-side*.9,z-.51),(x+dx,y-side*.9,z+.56),
                    (x+dx,y-side*.52,z+1.07),(x+dx,y+side*.18,z+1.09)],.081,m('edge'),n=7)
            rod(p,(x+dx,y+side*.18,z+1.09),(x+dx,y+side*.15,z+.26),.040,m('seam'),n=6)
    rng=Random(52)
    for x,y,z in [(-54,-4,10.2),(-47,-4,10.2),(-19,-5,10.03),(-11,4.8,10.04),
                  (14,-6.93,5.36),(16,-7.06,5.36),(20,-6.98,5.36),(24,5.62,5.36)]:
        width=rng.uniform(1.14,2.33); depth=rng.uniform(.92,1.79);height=rng.uniform(.59,1.45)
        box(p,x,y,z+height/2,width,depth,height,m('wood' if x%2 else 'canvas'))
        for dx in (-width*.34,width*.34):
            box(p,x+dx,y,z+height+.02,.14,depth+.025,.064,m('worn wood'))
            for side in (-1,1):
                box(p,x+dx,y+side*depth*.505,z+height/2,.14,.064,height,m('worn wood'))
    for x,y,z in [(-58,0,10.28),(-20.4,0,10.11),(-10,-3.6,10.0),(66.3,0,12.67)]:
        rod(p,(x,y,z),(x,y,z+.35),.73,m('seam'),n=14)
        rod(p,(x-.36,y,z+.42),(x+.36,y,z+.42),.31,m('edge'),n=12)
    return p.finish()


def lighter(col, index):
    p=MeshPart(col, f'Midway open wooden lighter {index}')
    outline=((-5.75,-1.07),(-5.52,-1.50),(-3.4,-1.64),(2.72,-1.53),
             (4.42,-1.04),(5.56,-.41),(5.8,0),(5.56,.41),(4.42,1.04),
             (2.72,1.53),(-3.4,1.64),(-5.52,1.50),(-5.75,1.07))
    def ring(level,width,tip=False):
        return [(x,y*width,level+(max(0,x-2.1)*.12 if tip else 0.)) for x,y in outline]
    levels=[ring(-.72,.69),ring(-.38,.91),ring(.08,.97),ring(1.11,1.,True),
            ring(1.055,.91,True),ring(.31,.87),ring(-.12,.83)]
    for i,(a,b) in enumerate(zip(levels,levels[1:])):
        loft(p,[a,b],m(('bottom','boot','boat','boat edge','boat','wood')[i]),True,False)
    sheet(p,levels[-1],m('wood'))
    for side in (-1,1):
        for height in (.36,.72):
            run=[(x,y*(.97+.03*height),height+max(0,x-2.1)*.12)
                 for x,y in outline if y*side>0]
            run.sort()
            pipe(p,run,.011,m('worn wood'),n=5)
    pipe(p,levels[3]+[levels[3][0]],.035,m('worn wood'),n=7)
    for i in range(15):
        x=-3.78+.48*i
        box(p,x,0,.10,.44,2.60-max(0,x)*.14,.10,m('wood' if i%5 else 'worn wood'))
    for y in (-1.25,1.25):
        box(p,.09,y,.66,7.02,.28,.13,m('worn wood'))
    box(p,-4.56,0,.46,1.92,2.5,.86,m('boat'))
    box(p,-3.80,-.69,1.01,.31,.80,1.00,m('boat edge'))
    box(p,-3.64,-.69,1.29,.10,.62,.30,m('shadow'))
    oval(p,4.82,0,.77,.81,.44,.12,m('boat'),n=16,layers=4)
    for x,y in [(-4.92,-1.20),(-4.92,1.20),(4.82,.40),(4.82,-.40)]:
        rod(p,(x,y,1.13),(x,y,1.34),.071,m('edge'),n=8)
        rod(p,(x-.20,y,1.29),(x+.20,y,1.29),.068,m('edge'),n=6)
    if index==2:
        for x,y,w,h in ((-.47,.30,1.19,.60),(-1.81,.45,.89,.63),(1.15,-.27,1.05,.57)):
            box(p,x,y,.15+h/2,w,.88,h,m('canvas' if x>0 else 'wood'))
            for dx in (-.27,.27):
                box(p,x+dx,y,.169+h,.088,.90,.029,m('worn wood'))
    return p.finish()


def build(collection):
    """Construct the set in atoll-local metres with the original water datum."""
    palette()
    craft=[hull(collection),bridge(collection),freight(collection)]
    for obj in craft:
        obj.location=ORIGIN
        obj.rotation_euler.z=HEADING
    # Root the falls at their sheaves, with the tackle block on the free end.
    for i,tip in enumerate(((30.2,-2.1,18.95),(11.4,2.1,24.4))):
        origin=Vector(ORIGIN)+Matrix.Rotation(HEADING,3,'Z')@Vector(tip)
        for cable in (True,False):
            part=MeshPart(collection,'Cargo falls' if cable else 'Cargo hook')
            if cable:
                for y in (-.085,.085):
                    rod(part,(0,y,0),(0,y,-1.24),.029,m('soot'),n=8)
            else:
                oval(part,0,0,0,.20,.16,.25,m('seam'),n=16,layers=8)
                pipe(part,[(0,0,-.19),(-.09,0,-.31),(-.07,0,-.43),(.045,0,-.46),(.12,0,-.34)],.046,m('edge'),8)
            obj=part.finish()
            obj.location=origin if cable else origin+Vector((0,0,-1.24))
            obj.rotation_euler.z=HEADING
            obj['part']='hook';obj['mode']='rope' if cable else 'linear'
            obj['axis']=[0,-1,0];obj['travel']=2.48;obj['view']=[8,3.2,9]
            craft.append(obj)
    for i,(x,y,z,heading) in enumerate(BOATS,1):
        obj=lighter(collection,i)
        obj.location=(x,y,z)
        obj.rotation_euler.z=heading
        obj['part']='lighter';obj['mode']='heave';obj['axis']=[0,1,0];obj['travel']=.18
        obj['view']=[11,4,9];obj['phase']=i*1.7
        craft.append(obj)
    return craft


def lagoon_water(col):
    p=MeshPart(col,'Reinforcement view | calm lagoon surface')
    name=m('lagoon')
    if name not in bpy.data.materials:
        material(name,(.025,.111,.133),.34,.09)
        tree=materials[name].node_tree
        shader=next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
        coords=tree.nodes.new('ShaderNodeTexCoord')
        waves=tree.nodes.new('ShaderNodeTexNoise')
        waves.inputs['Scale'].default_value=.79
        waves.inputs['Detail'].default_value=3.3
        waves.inputs['Roughness'].default_value=.61
        tree.links.new(coords.outputs['Object'],waves.inputs['Vector'])
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.32
        bump.inputs['Strength'].default_value=.41
        tree.links.new(waves.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    materials[name]=bpy.data.materials[name]
    sheet(p,[(-2500,-2500,0),(2500,-2500,0),(2500,2500,0),(-2500,2500,0)],name)
    return p.finish()


def place_camera(collection, label, position, target, field):
    data=bpy.data.cameras.new(label)
    data.type='PERSP'
    data.sensor_fit='VERTICAL'
    data.lens=.5*data.sensor_height/tan(radians(field)*.5)
    data.clip_end=7500
    cam=bpy.data.objects.new(label,data)
    collection.objects.link(cam)
    cam.location=position
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    return cam


def install(source_scene):
    """Create the May scene beside the June exhibit and reuse its atoll mesh."""
    existing=bpy.data.scenes.get(NAME)
    if existing:
        return existing
    island=source_scene.objects.get('midway')
    if island is None:
        raise ValueError('The Midway exhibit must contain its original island mesh')
    scene=bpy.data.scenes.new(NAME)
    coast=island.copy()
    coast.name='Midway atoll | shared terrain, May 26 view'
    coast.parent=None
    coast.animation_data_clear()
    coast.hide_render=False
    scene.collection.objects.link(coast)
    coast.matrix_world=Matrix.Identity(4)
    build(scene.collection)
    lagoon_water(scene.collection)
    scene.camera=place_camera(scene.collection,'Reinforcement • Sand lagoon',*CAMERA)
    place_camera(scene.collection,'Reinforcement • APV-1 alongside profile',(14,258,23),(0,112,8),39)
    place_camera(scene.collection,'Reinforcement • Wooden lighters',(-21,57,22),(-38,94,2),42)
    world=bpy.data.worlds.new('Reinforcement • Marine overcast horizon')
    world.use_nodes=True
    nodes=world.node_tree.nodes
    nodes.clear()
    sky=nodes.new('ShaderNodeTexSky')
    scattering_types=sky.bl_rna.properties['sky_type'].enum_items.keys()
    sky.sky_type='MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in scattering_types else 'NISHITA'
    sky.sun_elevation=radians(19)
    sky.sun_rotation=radians(132)
    sky.sun_intensity=.42
    bg=nodes.new('ShaderNodeBackground')
    output=nodes.new('ShaderNodeOutputWorld')
    world.node_tree.links.new(sky.outputs['Color'],bg.inputs['Color'])
    world.node_tree.links.new(bg.outputs['Background'],output.inputs['Surface'])
    bg.inputs['Strength'].default_value=.38
    scene.world=world
    sunlight=bpy.data.lights.new('Reinforcement • Morning light','SUN')
    sunlight.energy=1.8
    sunlight.angle=radians(6)
    sunlight.color=(1.,.910,.79)
    sun=bpy.data.objects.new(sunlight.name,sunlight)
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((.54,.39,-.75)).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=24
    scene.render.resolution_x=1600
    scene.render.resolution_y=900
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene['Exhibit date']='1942-05-26'
    scene['Historical scope']='Kitty Hawk brought reinforcements before the battle. Boat positions are illustrative.'
    return scene


def export(path):
    """Export the craft only. The web viewer supplies the existing atoll and sea."""
    scene=bpy.context.scene
    col=bpy.data.collections.new('May 26 craft export')
    scene.collection.children.link(col)
    craft=build(col)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in craft:
        obj.select_set(True)
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                              export_extras=True,export_animations=False,export_cameras=False,export_lights=False)


if __name__ == '__main__':
    export(Path(sys.argv[sys.argv.index('--')+1]))
