"""Visual USS LST-1 based on NH 97857 and NH 91610 (circa December 1942).

USA C-235 and 80-G-17210 inform the alternative open-bow exhibit pose. The
scale and visible fittings describe an interpretation of archival photographs.

blender -b --factory-startup --python-exit-code 1 -P lst_1.py -- /tmp/lst-1.glb
"""
from math import cos, radians, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from forms import MeshPart, box, clipped, collection, loft, material, materials, oval, rod, sheet, slab
from midway_reinforcement import place_camera

NAME = 'Archive • USS LST-1, December 1942'
BOW_CLOSED = 'LST-1 Bow Closed'
BOW_OPEN = 'LST-1 Bow Open'
PHOTO_CAMERA = ((-50, -111, 30), (0, 0, 3), 35)
BOW_CAMERA = ((65, -20, 12), (40, 0, 2.7), 38)
BRIDGE_CAMERA = ((-61, -33, 21), (-33, 0, 5), 36)

# x, main-deck half width, freeboard. X points towards the bow.
PROFILE = (
    (-50.0,2.72,4.77),(-49.5,4.78,4.75),(-47.5,6.22,4.73),
    (-43.5,7.21,4.68),(-38.0,7.53,4.64),(-27.0,7.63,4.52),
    (-10.0,7.63,4.47),(12.0,7.63,4.46),(24.0,7.51,4.55),
    (32.0,7.09,4.79),(38.0,6.48,5.05),(43.5,5.55,5.49),
    (46.0,4.59,5.73),(48.8,3.05,5.95),(50.0,1.15,6.00),(50.2,.10,6.01),
)
PALETTE = {
    'plate':((.155,.191,.205),.67,.28),
    'plate cool':((.142,.178,.195),.73,.24),
    'plate faded':((.168,.201,.209),.74,.25),
    'side seams':((.104,.134,.147),.76,.20),
    'deck':((.102,.130,.137),.82,.20),
    'deck wear':((.116,.145,.150),.81,.20),
    'edge':((.173,.201,.212),.51,.32),
    'house':((.199,.236,.243),.72,.19),
    'windows':((.025,.057,.068),.26,.31),
    'hole':((.024,.035,.040),.83,.05),
    'waterline':((.039,.052,.055),.49,.10),
    'bottom':((.139,.078,.067),.83,.16),
    'salts':((.193,.229,.231),.91,.05),
    'rust':((.175,.114,.097),.87,.12),
    'cable':((.063,.084,.090),.82,.21),
    'wood':((.144,.126,.098),.84,.05),
    'canvas':((.180,.198,.162),.91,.02),
    'ring':((.654,.651,.555),.83,.04),
    'red':((.225,.064,.052),.70,.08)
}


def mat(label):
    name = 'LST-1 | ' + label
    if name not in materials or bpy.data.materials.get(name) != materials[name]:
        color, rough, metallic = PALETTE[label]
        materials[name] = bpy.data.materials.get(name) or bpy.data.materials[material(name, color, rough, metallic)]
    return name


def section(x):
    for a,b in zip(PROFILE,PROFILE[1:]):
        if x <= b[0]:
            t = max(0,min(1,(x-a[0])/(b[0]-a[0])))
            return a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t
    return PROFILE[-1][1:]


def side_point(x,z,side,outset=0):
    beam, deck = section(x)
    factor = .83 if z < -2.6 else .83+.14*(z+2.6)/2.6 if z < 0 else .97+.03*z/deck
    return x,side*(beam*factor+outset),z


def poly(p, points, paint, reverse=False):
    sheet(p, points[::-1] if reverse else points, mat(paint))


def cylinder(p, x,y,z, height,radius, paint, radius2=None):
    rod(p,(x,y,z),(x,y,z+height),radius,mat(paint),radius2,n=12)


def rails(p, points, height=.91, spacing=2.0):
    for a,b in zip(points,points[1:]):
        a,b = Vector(a),Vector(b)
        n = max(1,round((b-a).length/spacing))
        rise = Vector((0,0,height))
        for j in range(n):
            foot = a.lerp(b,j/n)
            rod(p,foot,foot+rise,.035,mat('edge'),n=5)
        for tier in (.46,.93):
            shift = rise*tier
            rod(p,a+shift,b+shift,.026,mat('edge'),n=5)
    pt = Vector(points[-1])
    rod(p,pt,pt+Vector((0,0,height)),.035,mat('edge'),n=5)


def hull(col):
    p = MeshPart(col,'LST-1 | flat-bottom shell and steel deck')
    rng = Random(121942)
    xs = sorted({row[0] for row in PROFILE} | set(range(-49,50)) | {45.0,45.9})
    for i,(x0,x1) in enumerate(zip(xs,xs[1:])):
        w0,z0 = section(x0)
        w1,z1 = section(x1)
        top0,top1 = z0,z1
        levels0 = (-2.62,-.68,.2,1.55,3.0,top0)
        levels1 = (-2.62,-.68,.2,1.55,3.0,top1)
        for side in (-1,1):
            for j in range(5):
                if x0>=45.9 and j>=2:
                    continue
                a,b = levels0[j:j+2]
                c,d = levels1[j:j+2]
                choice = rng.choices(('plate','plate cool','plate faded'),(85,9,6))[0]
                poly(p,[side_point(x0,a,side),side_point(x1,c,side),
                        side_point(x1,d,side),side_point(x0,b,side)],
                     'bottom' if j==0 else 'waterline' if j==1 else choice,side>0)
            if x0>=45.9:
                poly(p,[side_point(x0,z0-.58,side),side_point(x1,z1-.58,side),
                        side_point(x1,z1,side),side_point(x0,z0,side)],'plate',side>0)
            rod(p,side_point(x0,top0,side,-.01),side_point(x1,top1,side,-.01),.047,mat('edge'),n=5)
        poly(p,[(x0,-w0,z0),(x1,-w1,z1),(x1,w1,z1),(x0,w0,z0)],
             'deck wear' if i%13==2 else 'deck')
        poly(p,[side_point(x1,-2.62,-1),side_point(x0,-2.62,-1),
                side_point(x0,-2.62,1),side_point(x1,-2.62,1)],'bottom')
    for side in (-1,1):
        # Compact aft stencil seen in NH 97857.
        strokes=(
            ((0,.62),(0,0),(.28,0)),
            ((.73,.58),(.47,.62),(.41,.54),(.42,.37),(.70,.25),(.74,.15),(.68,.02),(.42,0)),
            ((.84,.62),(1.17,.62)),((1.005,.62),(1.005,0)),
            ((1.30,.46),(1.45,.62),(1.45,0)),
        )
        for stroke in strokes:
            for (a,b),(c,d) in zip(stroke,stroke[1:]):
                offset=-47.2 if side<0 else -45.6
                rod(p,side_point(offset-a*side,3.52+b*.52,side,.018),
                    side_point(offset-c*side,3.52+d*.52,side,.018),.021,mat('ring'),n=4)
        for x in range(-44,44,5):
            for z in (1.53,2.97):
                pts = [side_point(x,z,side,.009),side_point(x+4.97,z,side,.009)]
                rod(p,*pts,.012,mat('side seams'),n=4)
            y = side*(section(x)[0]-.18)
            # Mooring drains and the slight stains below them, broken along the plating.
            if x%3:
                oval(p,x,side_point(x,3.82,side,.015)[1],3.82,.085,.032,.052,mat('hole'),n=8,layers=4)
                for j in range(rng.randrange(1,4)):
                    xx=x+.04*j
                    top=3.78-rng.uniform(0,.32)
                    end=top-rng.uniform(.18,.84)
                    width=rng.uniform(.009,.037)
                    poly(p,[side_point(xx,top,side,.022),side_point(xx+width,top,side,.022),
                            side_point(xx+width*.42,end,side,.022),side_point(xx-.007,end+.1,side,.022)],
                         rng.choice(('plate cool','rust','salts')),side<0)
            if x in (-44,-19,16,36):
                rod(p,(x,y,section(x)[1]+.10),(x,side*(abs(y)+.42),section(x)[1]+.13),.078,mat('edge'),n=7)
        path=[(x,side*(w-.18),z+.06) for x,w,z in PROFILE[:-1]]
        rails(p,path,height=.85,spacing=2.1)
        for xx in (-34,-24,5,26,39):
            for j in range(3):
                z=3.65-.17*j
                rod(p,side_point(xx-.18,z,side,.071),side_point(xx+.18,z,side,.071),.022,mat('edge'),n=5)
    x=-50.0
    poly(p,[(x,-2.72,4.77),(x,2.72,4.77),(x,2.27,-2.62),(x,-2.27,-2.62)],'plate faded')
    rails(p,[(x+.1,-2.55,4.8),(x+.1,0,4.8),(x+.1,2.55,4.8)],spacing=1.6)
    return p.finish()


def deckhouse(p,x, low, high, length, width, paint):
    slab(p,clipped(x,0,length,width,.40),low,high,mat(paint))


def stair(p, a, b, width):
    a,b = Vector(a),Vector(b)
    for side in (-1,1):
        offset=Vector((0,side*width*.46,0))
        rod(p,a+offset,b+offset,.056,mat('edge'),n=6)
        rails(p,[a+offset,b+offset],height=.70,spacing=1.0)
    for i in range(12):
        pt=a.lerp(b,i/11)
        box(p,*pt,.31,width,.075,mat('deck wear'))


def lookout(p):
    x=-45.55
    points=[(x+2.18*cos(a*tau/24),1.91*sin(a*tau/24)) for a in range(24)]
    slab(p,points,6.61,6.78,mat('deck wear'))
    for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
        if 8<=i<10:
            continue
        poly(p,[(*a,6.78),(*b,6.78),(*b,7.59),(*a,7.59)],'house')
        rod(p,(*a,7.59),(*b,7.59),.035,mat('edge'),n=5)
        if i%3==0:
            rod(p,(*a,6.78),(*a,7.59),.027,mat('edge'),n=4)
    for xx in (-47,-44.0):
        for y in (-1.25,1.25):
            rod(p,(xx,y,4.73),(xx,y,6.69),.069,mat('plate cool'),n=6)
    stair(p,(-42.2,.80,4.71),(-44.07,.80,6.72),.76)


def fittings(col):
    p = MeshPart(col,'LST-1 | low stern bridge, windows and wire rigging')
    deckhouse(p,-31.7,4.55,6.96,20.8,10.8,'house')
    deckhouse(p,-31.5,6.95,8.30,10.8,8.6,'house')
    deckhouse(p,-30.9,8.30,10.05,6.4,7.26,'house')
    deckhouse(p,-30.9,10.05,10.25,6.8,7.70,'edge')
    deckhouse(p,-31.2,6.91,7.02,20.2,11.7,'deck wear')
    lookout(p)
    for side in (-1,1):
        y=side*3.646
        for x in (-33.1,-31.95,-30.80,-29.65,-28.55):
            box(p,x,y,9.27,.89,.044,.68,mat('windows'))
            box(p,x,y,8.88,1.03,.064,.077,mat('edge'))
        for x in (-40.4,-37.3,-25.2,-23.2):
            oval(p,x,side*5.40,5.99,.20,.075,.19,mat('hole'),n=12,layers=4)
            oval(p,x,side*5.42,6.02,.128,.075,.124,mat('windows'),n=12,layers=4)
        rails(p,[(-40.75,side*5.78,7.00),(-33.75,side*5.78,7.00),(-21.4,side*5.78,7.00)],spacing=1.8)
        rails(p,[(-36.5,side*4.37,8.34),(-33.0,side*4.37,8.34),(-26.2,side*4.37,8.34)],spacing=1.56)
        stair(p,(-17.0,side*5.38,4.6),(-23.0,side*5.38,7.04),.91)
        stair(p,(-27.0,side*3.01,7.10),(-30.70,side*3.01,8.37),.78)
        x=-21.45
        box(p,x,side*3.45,5.88,.13,.98,1.59,mat('edge'))
        box(p,x+.077,side*3.45,5.88,.045,.80,1.43,mat('plate cool'))
        for t in (.41,.47,.53,.59,.65,.71,.77,.83,.89):
            rod(p,(-41,side*5.49,4.6+t*2.45),(-40.32,side*5.49,4.6+t*2.45),.031,mat('edge'),n=6)
        for x,z in ((-42.8,5.82),(-26.9,5.31),(-20.9,6.12)):
            ring=[(x+.33*cos(j*tau/12),side*6.58,z+.33*sin(j*tau/12)) for j in range(12)]
            for j,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
                rod(p,a,b,.029,mat('red' if j%3==1 else 'ring'),n=5)
    for y in (-2.71,-1.63,-.55,.55,1.63,2.71):
        box(p,-27.675,y,9.27,.050,.91,.70,mat('windows'))
        box(p,-27.646,y,8.875,.067,.96,.070,mat('edge'))
    for side in (-1,1):
        cylinder(p,-38.5,side*3.54,7.0,1.97,.41,'plate cool',.34)
        cylinder(p,-38.5,side*3.54,8.76,.23,.35,'hole')
    base=(-32.36,0,10.24)
    mast=(-33.13,0,15.32)
    yard=(-32.94,0,13.86)
    rod(p,base,mast,.093,mat('edge'),.046,n=8)
    rod(p,(yard[0],-2.50,yard[2]),(yard[0],2.50,yard[2]),.041,mat('edge'),n=7)
    rod(p,(-46.76,0,4.8),(-48.60,0,8.21),.057,mat('edge'),.034,n=7)
    for side in (-1,1):
        for x,y,z in ((-38.2,5.13,7.51),(-25.6,3.85,8.32)):
            rod(p,(mast[0],side*.65,mast[2]-.28),(x,side*y,z),.013,mat('cable'),n=4)
    rod(p,mast,(-48.6,0,8.21),.014,mat('cable'),n=4)
    rod(p,mast,(43.46,-1.18,10.42),.014,mat('cable'),n=4)
    return p.finish()


def boat(p,x,y,z):
    # Open thwarts, a tarpaulin, and the davit falls read in the stern-quarter reference.
    oval(p,x,y,z,2.86,.91,.37,mat('plate cool'),n=18,layers=7)
    box(p,x,y,z+.19,4.52,1.44,.13,mat('wood'))
    for i in (-1,1):
        box(p,x+.52*i,y,z+.36,.23,1.58,.102,mat('house'))
    oval(p,x+.87,y,z+.42,1.55,.77,.36,mat('canvas'),n=16,layers=7)
    for dx in (-1.78,1.83):
        side=1 if y>0 else -1
        root=(x+dx+.60,side*6.15,4.79)
        corner=(x+dx+.58,side*6.14,6.01)
        elbow=(x+dx-.24,side*5.95,z+1.46)
        head=(x+dx-.92,side*6.77,z+2.01)
        rod(p,root,corner,.142,mat('edge'),n=7)
        rod(p,corner,elbow,.14,mat('edge'),.101,n=7)
        rod(p,elbow,head,.101,mat('edge'),.068,n=7)
        cylinder(p,root[0],root[1],root[2]-.10,.39,.29,'deck wear')
        rod(p,head,(x+dx,y,z+.49),.021,mat('cable'),n=5)


def deck_equipment(col):
    p=MeshPart(col,'LST-1 | davits, vents, deck elevator and anchor fittings')
    for side in (-1,1):
        boat(p,-29.60,side*6.25,7.31)
        if side>0:
            boat(p,-39.95,side*5.99,7.31)
        for x in (-44,-37,-22,-9,4,15,26,38):
            w,z=section(x)
            y=side*(w-1.09)
            box(p,x,y,z+.09,.85,.78,.18,mat('deck wear'))
            cylinder(p,x-.19,y,z+.14,.54,.17,'edge')
            cylinder(p,x+.19,y,z+.14,.54,.17,'edge')
            rod(p,(x-.47,y,z+.56),(x+.48,y,z+.56),.12,mat('plate cool'),n=8)
        for x in (-12,1,14,24,34):
            w,z=section(x)
            y=side*(w-1.60)
            box(p,x,y,z+.07,.92,.82,.16,mat('deck wear'))
            cylinder(p,x,y,z+.14,1.02,.23,'house',.29)
            oval(p,x+.18,y,z+1.31,.43,.37,.31,mat('house'),n=13,layers=6)
            rod(p,(x+.42,y,z+1.31),(x+.49,y,z+1.31),.236,mat('hole'),n=12)
        for x in (9.5,21.0,32.1):
            z=section(x)[1]
            box(p,x,side*3.93,z+.39,1.08,1.06,.79,mat('plate cool'))
            box(p,x,side*3.93,z+.82,1.16,1.14,.085,mat('edge'))
    box(p,24.7,0,4.68,11.94,7.14,.24,mat('side seams'))
    box(p,24.7,0,4.81,11.56,6.79,.14,mat('deck wear'))
    for x in (19.5,21.5,23.5,25.5,27.5,29.5):
        rod(p,(x,-3.37,4.89),(x,3.37,4.89),.026,mat('edge'),n=5)
    for x,y in ((-41,-4.0),(-18,3.66),(-6,-2.85),(7,3.6),(17.5,-3.8),(35.2,2.0)):
        z=section(x)[1]
        box(p,x,y,z+.22,1.21,.74,.40,mat('plate cool'))
        box(p,x,y,z+.44,1.24,.76,.075,mat('deck wear'))
        for dx in (-.35,.35):
            box(p,x+dx,y-.385,z+.20,.082,.06,.23,mat('edge'))
    for x,y,top in ((-12.1,-3.3,12.75),(34.5,3.42,10.8)):
        base=(x,y,section(x)[1]+.25)
        head=(x-.30,y,top)
        reach=(x-7.2,y-1.52,top+1.1)
        rod(p,base,head,.097,mat('plate cool'),.045,n=7)
        rod(p,(x-.09,y,base[2]+1.56),reach,.093,mat('edge'),.055,n=7)
        rod(p,head,reach,.016,mat('cable'),n=5)
        rod(p,reach,(reach[0],reach[1],6.23),.018,mat('cable'),n=5)
    for side in (-1,1):
        y=side*2.21
        cylinder(p,43.45,y,5.59,.58,.35,'plate cool')
        rod(p,(42.7,y,6.18),(44.37,y,6.18),.24,mat('edge'),n=10)
        rod(p,(44.37,y,6.18),(46.71,side*2.58,5.91),.059,mat('cable'),n=7)
        for i in range(11):
            x=44.41+i*.2
            oval(p,x,y+(x-44.4)*side*.156,6.16-(x-44.4)*.105,.108,.063,.045,mat('cable'),n=8,layers=4)
        for i in range(6):
            posx=37.8-i*.64
            box(p,posx,side*.65,section(posx)[1]+.13,.42,.56,.22,mat('deck wear'))
    rod(p,(44.5,-1.18,5.79),(43.46,-1.18,10.42),.055,mat('edge'),.033,n=7)
    return p.finish()


def doors(col):
    parts=[]
    for side in (-1,1):
        p=MeshPart(col,'LST-1 bow door '+str(side))
        hinge_x=45.88
        hinge_y=side*section(hinge_x)[0]
        rows=(45.88,47.06,48.41,49.40,50.15)
        upper=[section(x)[1]-.51 for x in rows]
        lower=[.23+.15*((x-hinge_x)/(rows[-1]-hinge_x)) for x in rows]

        def bow_point(i,z,inset=0):
            x=rows[i]
            y=side*(max(.039,section(x)[0]-(.11 if z<1.0 else 0))-inset)
            return x,y,z

        for i in range(len(rows)-1):
            j=i+1
            face=[bow_point(i,lower[i]),bow_point(j,lower[j]),bow_point(j,upper[j]),bow_point(i,upper[i])]
            poly(p,face,'plate faded' if i==0 else 'plate',side>0)
            inside=[bow_point(i,lower[i],.18),bow_point(j,lower[j],.18),bow_point(j,upper[j],.18),
                    bow_point(i,upper[i],.18)]
            poly(p,inside,'deck',side<0)
            poly(p,[face[0],inside[0],inside[1],face[1]],'side seams')
            poly(p,[face[3],face[2],inside[2],inside[3]],'edge')
            for z in (1.14,2.50,3.93):
                rod(p,bow_point(i,z,.21),bow_point(j,z,.21),.054,mat('edge'),n=5)
            rod(p,bow_point(i,lower[i]+.08,-.017),bow_point(j,lower[j]+.08,-.017),.041,mat('side seams'),n=5)
        for i in (0,1,3):
            rod(p,bow_point(i,lower[i]+.05,.25),bow_point(i,upper[i]-.06,.25),.051,mat('edge'),n=5)
        for z in (.76,2.50,4.18):
            cylinder(p,hinge_x,hinge_y,z-.13,.30,.132,'edge')
        rod(p,bow_point(4,lower[-1]-0.018,-.005),bow_point(4,upper[-1],-.005),.039,mat('side seams'),n=6)

        obj=p.finish()
        origin=(hinge_x,hinge_y,0)
        obj.data.transform(Matrix.Translation(-Vector(origin)))
        obj.location=origin
        obj['part']='bowDoors';obj['axis']=[0,side,0];obj['travel']=78
        obj['mode']='door';obj['view']=[13,5,10]
        parts.append(obj)

    # A rigid panel keeps the same length throughout its travel.
    p=MeshPart(col,'LST-1 ramp and tread battens')
    a=(47.13,1.17)
    b=(49.16,4.64)
    for side in (-1,1):
        y=side*2.52
        rod(p,(a[0],y,a[1]),(b[0],y,b[1]),.085,mat('edge'),n=6)
    surface=[(a[0],-2.53,a[1]),(b[0],-2.53,b[1]),(b[0],2.53,b[1]),(a[0],2.53,a[1])]
    back=[(x+.13,y,z-.077) for x,y,z in surface]
    loft(p,[back,surface],mat('deck'))
    for y in (-1.84,-.93,0,.93,1.84):
        rod(p,(a[0]+.13,y,a[1]-.077),(b[0]+.13,y,b[1]-.077),.053,mat('side seams'),n=6)
    for side in (-1,1):
        for i in range(9):
            u=(i+.5)/9
            x=a[0]*(1-u)+b[0]*u
            z=a[1]*(1-u)+b[1]*u
            rod(p,(x-.026,side*2.48,z),(x+.052,side*2.48,z+.032),.031,mat('edge'),n=6)
    for i in range(15):
        t=i/15
        x=a[0]*(1-t)+b[0]*t
        z=a[1]*(1-t)+b[1]*t+.032
        rod(p,(x,-2.36,z),(x,2.36,z),.032,mat('edge'),n=5)
    obj=p.finish()
    origin=(a[0],0,a[1])
    obj.data.transform(Matrix.Translation(-Vector(origin)))
    obj.location=origin
    obj['part']='bowDoors';obj['axis']=[0,0,-1];obj['travel']=66
    obj['mode']='ramp';obj['view']=[13,5,10]
    return [*parts,obj]



def build(col):
    result=[hull(col),fittings(col),deck_equipment(col)]
    p=MeshPart(col,'LST-1 | dark vehicle deck threshold')
    # The sill follows the hull taper; its plating closes the space below the ramp.
    xs=(42.7,44.,45.9,47.13,48.4,49.6,50.12)
    for a,b in zip(xs,xs[1:]):
        outlines=[[(x,side*section(x)[0]*.96,h) for side,h in ((-1,.14),(1,.14),(1,1.13),(-1,1.13))] for x in (a,b)]
        loft(p,outlines,mat('plate cool'))
    box(p,45.1,0,1.125,4.05,5.15,.062,mat('deck'))
    box(p,43.13,0,2.96,.17,8.17,3.81,mat('hole'))
    for side in (-1,1):
        y=side*3.25
        box(p,46.12,y,3.45,1.75,.25,3.51,mat('side seams'))
        rod(p,(46.67,y,1.18),(46.67,y,5.31),.059,mat('edge'),n=6)
    result.extend([p.finish(),*doors(col)])
    return result


def archive_water(scene):
    p=MeshPart(scene.collection,'LST-1 | quiet river water')
    material_name='LST-1 | fresh water'
    if material_name not in bpy.data.materials:
        material(material_name,(.061,.103,.120),.28,.14)
    materials[material_name]=bpy.data.materials[material_name]
    tree=materials[material_name].node_tree
    nodes=tree.nodes
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value=.29
    tex=nodes.new('ShaderNodeTexCoord')
    mapping=nodes.new('ShaderNodeVectorMath')
    mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=(.54,1.15,1.0)
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=.63
    noise.inputs['Detail'].default_value=2.3
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.35
    bump.inputs['Distance'].default_value=.20
    tree.links.new(tex.outputs['Object'],mapping.inputs[0])
    tree.links.new(mapping.outputs['Vector'],noise.inputs['Vector'])
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    sheet(p,[(-3300,-3300,0),(3300,-3300,0),(3300,3300,0),(-3300,3300,0)],material_name)
    return p.finish()


def install(main_scene):
    """Add the archival display without modifying any existing cameras or objects."""
    existing=bpy.data.scenes.get(NAME)
    if existing:
        return existing
    scene=bpy.data.scenes.new(NAME)
    craft=build(collection(scene,'USS LST-1 | archive reconstruction'))
    port, starboard, ramp = craft[-3:]
    scene.camera=place_camera(scene.collection,'LST-1 • archival quarter view',*PHOTO_CAMERA)
    bow_cam=place_camera(scene.collection,'LST-1 • bow doors and ramp',*BOW_CAMERA)
    stern_cam=place_camera(scene.collection,'LST-1 • stern bridge',*BRIDGE_CAMERA)
    scene.frame_end=144
    for frame,camera in ((1,scene.camera),(36,bow_cam),(144,stern_cam)):
        scene.timeline_markers.new(camera.name,frame=frame).camera=camera
    for obj in (port,starboard,ramp):
        is_ramp=obj==ramp
        axis=1 if is_ramp else 2
        sign=1 if is_ramp else obj['axis'][1]
        for frame,portion in ((1,0),(54,0 if is_ramp else 1),(96,1),(115,0 if is_ramp else 1),(144,0)):
            obj.rotation_euler[axis]=radians(obj['travel'])*sign*portion
            obj.keyframe_insert(data_path='rotation_euler',frame=frame)
    scene.frame_set(1)
    archive_water(scene)
    world=bpy.data.worlds.new('LST-1 • overcast Ohio River sky')
    world.use_nodes=True
    background=next(node for node in world.node_tree.nodes if node.type=='BACKGROUND')
    background.inputs['Color'].default_value=(.299,.344,.382,1)
    background.inputs['Strength'].default_value=.91
    scene.world=world
    lamp=bpy.data.lights.new('LST-1 • soft late-year sun','SUN')
    lamp.energy=2.80
    lamp.angle=radians(12)
    lamp.color=(1.0,.925,.823)
    sun=bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((-.44,.84,-.68)).to_track_quat('-Z','Y').to_euler()
    fill_data=bpy.data.lights.new('LST-1 • cool river reflection','AREA')
    fill_data.energy=23000
    fill_data.shape='DISK'
    fill_data.size=90
    fill=bpy.data.objects.new(fill_data.name,fill_data)
    scene.collection.objects.link(fill)
    fill.location=(42,-38,31)
    fill.rotation_euler=(-fill.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=24
    scene.render.resolution_x=1600
    scene.render.resolution_y=900
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene['Exhibit date']='1942-12'
    scene['Historical scope']='Completion-era archive display; the open bow pose is an interpretive alternate view.'
    scene['Photographs']='NH 97857; NH 91610; USA C-235; 80-G-17210 (same class)'
    return scene


def export(path):
    col=collection(bpy.context.scene,'USS LST-1 | archive export')
    objs=build(col)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objs:
        obj.select_set(True)
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                              export_extras=True,export_animations=False,export_cameras=False,export_lights=False)


if __name__ == '__main__':
    export(Path(sys.argv[sys.argv.index('--')+1]))
