"""Ten editable D3A1s for the April 1942 scene. X points towards the nose.

The wing and body sections expand the earlier fittings.aircraft drafting geometry.
The light paint, dark cowl, tail stripe and the lead aircraft's visible "207"
are based on the contemporary Akagi deck photograph. Other positions are staged.
"""
import math

import bpy

from forms import MeshPart, collection, interp, loft, material, materials, oval, pipe, rod, sheet
from ship import deckz, LIFTS


# x, y and heading in degrees. Pairs are staggered so wings do not cross.
PARKED = [(-103, 5.9, 1.8), (-96, -5.9, -2.2),
          (-86.5, 6.0, 1.0), (-79, -6.0, -.8),
          (-70.5, 6.1, -1.4), (-62.8, -6.0, 1.3),
          (-54, 5.8, -.7), (-45.5, -5.5, -1.75)]
TAXI = (13.0, -.45, .5)
FLYING = (145.0, -.75, 27.4)
TAU = math.tau
BODY = 'Aviation grey green'
WING = 'D3A • fabric dope'
FRAME = 'D3A • canopy metal'
INTERIOR = 'D3A • cockpit green'
GLASS = 'D3A • clear canopy'
TAN = 'D3A • flight jacket'
HIDE = 'D3A • leather headgear'
SKIN = 'D3A • sunlit faces'
CROWN = 'D3A • dark cowling lip'
SHADOW = 'D3A • recessed seams'
GROMMET = 'D3A • signal red'
PROP = 'D3A • blade face'
WIPE = 'D3A • propeller sweep'
SMEAR = 'D3A • translucent propeller edge'


def paint_set():
    for name, color, rough, metal in [
        (WING,(.462,.48,.398),.67,.11), (FRAME,(.37,.39,.329),.44,.41),
        (INTERIOR,(.075,.097,.064),.86,.08), (GLASS,(.32,.53,.64),.12,.13),
        (TAN,(.29,.164,.070),.88,.02), (HIDE,(.107,.061,.035),.61,.025),
        (SKIN,(.51,.305,.184),.78,0), (CROWN,(.032,.038,.048),.33,.50),
        (SHADOW,(.115,.129,.115),.72,.20), (GROMMET,(.48,.039,.024),.56,.14),
        (PROP,(.248,.213,.17),.40,.57), (WIPE,(.14,.15,.15),.49,.24),
        (SMEAR,(.15,.15,.14),.47,.32), ('D3A • shutter core',(.11,.095,.078),.56,.24)]:
        material(name,color,rough,metal)
    for name,alpha in [(GLASS,.20),(WIPE,.30),(SMEAR,.13),('D3A • shutter core',.52)]:
        mat=materials[name]
        shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Alpha'].default_value=alpha
        mat.diffuse_color=(*mat.diffuse_color[:3],alpha)


def longitudinal(p, profiles, mat, sides=28):
    rings=[]
    for x,ry,rz,zc in profiles:
        rings.append([(x,ry*math.cos(i*TAU/sides),zc+rz*math.sin(i*TAU/sides))
                      for i in range(sides)])
    loft(p,rings,mat,True)
    return rings


FUSE = [(-5.55,.060,.095,.91),(-5.25,.136,.205,.95),(-4.45,.267,.39,1.02),
        (-3.43,.409,.515,1.15),(-2.34,.536,.612,1.27),(-1.75,.592,.654,1.335),
        (-1.0,.642,.677,1.41),(-.15,.682,.696,1.53),(.69,.702,.703,1.64),
        (1.42,.70,.70,1.71),(2.40,.692,.674,1.81),(2.93,.653,.637,1.87)]


def fuselage(p):
    n=32
    rings=[[(x,ry*math.cos(i*TAU/n),zc+rz*math.sin(i*TAU/n)) for i in range(n)]
           for x,ry,rz,zc in FUSE]
    shell_faces=[]
    for k in range(len(rings)-1):
        for i in range(n):
            # The cockpit has an actual opening so the canopy shows the seated crew.
            if 4<=k<=8 and 4<=i<12:
                continue
            j=(i+1)%n
            shell_faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
    p.geom([pt for row in rings for pt in row],shell_faces,BODY,True)
    sheet(p,rings[0][::-1],BODY)
    sheet(p,rings[-1],BODY)
    for s in (-1,1):
        for i in range(4,9):
            a,b=rings[i],rings[i+1]
            idx=4 if s==1 else 12
            near=a[idx]; far=b[idx]
            sheet(p,[near,far,(far[0],far[1]*.72,1.43),(near[0],near[1]*.72,1.43)],INTERIOR)
            rod(p,near,far,.033,FRAME)
    sheet(p,[(-2.37,-.33,1.43),(1.44,-.35,1.43),(1.44,.35,1.43),(-2.37,.33,1.43)],INTERIOR)
    # Paint follows the curved shell; detached decal cylinders are conspicuous broadside.
    for s in (-1,1):
        def side_point(x,z,offset=.012):
            ry,rz,zc=[interp([(row[0],row[j]) for row in FUSE],x) for j in (1,2,3)]
            return x,s*(ry*math.sqrt(max(.01,1-((z-zc)/rz)**2))+offset),z
        def badge(r,a):
            return side_point(-2.79+r*math.cos(a),1.23+r*math.sin(a))
        for i in range(32):
            a=TAU*i/32; b=TAU*(i+1)/32
            sheet(p,[badge(0,0),badge(.08,a),badge(.08,b)],'Hinomaru')
            for ring in range(1,5):
                r=ring*.08; nxt=(ring+1)*.08
                sheet(p,[badge(r,a),badge(nxt,a),badge(nxt,b),badge(r,b)],'Hinomaru')
        for x in [-3.66,2.12]:
            points=[side_point(x,interp([(r[0],r[3]) for r in FUSE],x)+dz,.008)
                    for dz in [-.34,-.18,0,.16,.35]]
            pipe(p,points,.009,FRAME,5)


def radial(p):
    longitudinal(p,[(2.77,.67,.65,1.86),(2.91,.766,.75,1.88),(3.17,.799,.786,1.91),
                    (3.82,.802,.784,1.97),(3.97,.755,.735,1.98)],'Cowling')
    # Deep lip and a separately surfaced front face behind the exposed engine cylinders.
    rings=[]
    for x,w in [(3.92,.748),(4.012,.733),(4.016,.62),(3.90,.589)]:
        rings.append([(x,w*math.cos(i*TAU/44),1.982+w*math.sin(i*TAU/44)) for i in range(44)])
    loft(p,rings,CROWN,True,False)
    rod(p,(3.925,0,1.982),(3.937,0,1.982),.59,'Scuttle',n=38)
    for i in range(12):
        a=TAU*i/12
        y,z=math.cos(a),math.sin(a)
        rod(p,(3.97,.222*y,1.982+.222*z),(3.979,.51*y,1.982+.51*z),.075,FRAME,n=8)
        rod(p,(3.97,.50*y,1.982+.50*z),(3.98,.55*y,1.982+.55*z),.083,SHADOW,n=8)
        for rad in (.35,.39,.43,.47):
            rod(p,(3.976,rad*y,1.982+rad*z),(3.976,(rad+.018)*y,1.982+(rad+.018)*z),.078,SHADOW,n=8)
    rod(p,(3.95,0,1.982),(4.20,0,1.982),.22,'Rolled plate',.142,n=18)
    oval(p,4.202,0,1.982,.17,.153,.153,'Rolled plate',16,8)
    for s in (-1,1):
        rod(p,(2.9,s*.59,1.48),(2.59,s*.65,1.38),.103,'Cowling',.125,n=10)
        rod(p,(2.58,s*.65,1.38),(2.566,s*.654,1.376),.087,'Scuttle',n=10)


# Semi-span stations derived from the base model's elliptical outline. Section layers
# sample the curve so insignia, fabric ribs, panel lines and tip lamps follow the foil.
WINGS=[(.26,-1.51,1.94,1.34),(1.40,-1.50,1.83,1.30),(2.85,-1.39,1.65,1.38),
       (4.3,-1.25,1.43,1.49),(5.45,-1.04,1.15,1.585),(6.30,-.79,.88,1.66),
       (6.80,-.51,.59,1.70),(7.04,-.26,.40,1.715),(7.155,.03,.14,1.72)]


def foil_height(u):
    return .052*math.sin(math.pi*u)+.028*math.sin(math.pi*math.sqrt(max(0,u)))


def wing_point(sign,span,u,lower=False):
    rear,front,axis=[interp([(row[0],row[j]) for row in WINGS],span) for j in (1,2,3)]
    chord=front-rear
    h=foil_height(u)*chord
    return (front-u*chord,sign*span,axis+h*(-.44 if lower else 1.0))


def wing(p,s):
    chord_stations=[0,.08,.20,.35,.55,.76,.92,1]
    span_stations=[row[0] for row in WINGS]
    rings=[]
    for v in span_stations:
        rings.append([wing_point(s,v,u) for u in chord_stations]+
                     [wing_point(s,v,u,True) for u in reversed(chord_stations[1:-1])])
    loft(p,rings,BODY,True)
    for v in (2.80,3.75,4.70,5.55,6.30):
        points=[wing_point(s,v,u) for u in (.06,.20,.35,.55,.75,.91)]
        pipe(p,[(x,y,z+.007) for x,y,z in points],.011,FRAME,5)
    points=[wing_point(s,v,.79) for v in [2.8,3.75,4.7,5.55,6.30,6.77]]
    pipe(p,[(x,y,z+.009) for x,y,z in points],.013,SHADOW,6)
    for t in range(4):
        a=2.85+1.04*t; b=a+.63
        pts=[wing_point(s,v,u) for v,u in [(a,.82),(b,.82),(b,.99),(a,.99)]]
        sheet(p,[(x,y,z+.010) for x,y,z in pts],WING)
    for q in [-1,1]:
        def badge(r,theta):
            x=.14+r*math.cos(theta); y=4.83+r*math.sin(theta)
            rear=interp([(e[0],e[1]) for e in WINGS],y)
            front=interp([(e[0],e[2]) for e in WINGS],y)
            _,_,h=wing_point(s,y,(front-x)/(front-rear),q<0)
            return x,s*y,h+q*.023
        for i in range(36):
            a=TAU*i/36; b=TAU*(i+1)/36
            sheet(p,[badge(0,0),badge(.40,a),badge(.40,b)],'Hinomaru')
            sheet(p,[badge(.4,a),badge(.81,a),badge(.81,b),badge(.4,b)],'Hinomaru')
    oval(p,.11,s*7.10,1.725,.095,.045,.032,GROMMET if s>0 else 'Bridge glass',10,5)


def empennage(p,s,marked):
    tail=[(-4.98,.13),(-5.02,1.13),(-4.96,2.05),(-4.73,2.41),(-4.40,2.52),
          (-4.09,2.43),(-3.57,1.88),(-3.00,.97),(-2.75,.22)]
    edge=[(x,s*y,1.12+.051*y) for x,y in tail]
    loft(p,[edge,[(x,y,z+.068) for x,y,z in edge]],WING,True)
    rod(p,(-4.60,s*.52,1.22),(-4.53,s*2.30,1.30),.012,SHADOW,n=6)
    # Raised air-group marking is restricted to the photographed lead airframe.
    if marked:
        patterns={
            '2':[(0,.83),(.17,1),(.84,1),(1,.80),(.90,.62),(.14,.15),(.01,0),(1,0)],
            '0':[(.14,0),(0,.16),(0,.84),(.15,1),(.84,1),(1,.85),(1,.18),(.84,0),(.14,0)],
            '7':[(0,1),(1,1),(.40,0)]}
        # When viewed from outside, the lettering follows the reading direction.
        start=-4.49 if s>0 else -5.08
        sign=-1 if s>0 else 1
        for k,char in enumerate('207'):
            points=[(start+sign*(k*.20+u*.143),s*.068,1.92+v*.245) for u,v in patterns[char]]
            pipe(p,points,.017,'Cowling',5)
    strip=[(-5.11,s*.067,1.71),(-4.27,s*.067,1.78),(-4.30,s*.067,1.84),(-5.13,s*.067,1.77)]
    sheet(p,strip,GROMMET)


def undercarriage(p,s):
    yy=s*1.65
    oval(p,1.06,yy,.74,.56,.206,.582,BODY,20,10)
    rod(p,(1.07,yy-.141,.34),(1.07,yy+.141,.34),.34,'Rubber',n=24)
    rod(p,(1.07,yy+s*.142,.34),(1.07,yy+s*.149,.34),.164,SHADOW,n=18)
    rod(p,(1.07,yy+s*.149,.34),(1.07,yy+s*.152,.34),.087,'Rolled plate',n=14)
    rod(p,(1.07,yy,.98),(1.16,yy,1.37),.141,BODY,n=12)
    pipe(p,[(.60,yy+s*.12,.79),(.78,yy+s*.175,.66),(1.19,yy+s*.215,.65),
            (1.48,yy+s*.16,.73)],.011,SHADOW,5)


def aviator(p,x,z,forward=True):
    sign=1 if forward else -1
    oval(p,x,0,z-.24,.179,.235,.254,TAN,14,8)
    for side in (-1,1):
        pipe(p,[(x+.04*sign,side*.108,z-.07),(x+.12*sign,side*.146,z-.21),
                (x+.13*sign,side*.111,z-.32)],.030,'Canvas shadow',7)
    oval(p,x,0,z+.022,.134,.128,.154,HIDE,16,9)
    oval(p,x+.076*sign,0,z+.011,.087,.101,.094,SKIN,14,8)
    for s in [-1,1]:
        oval(p,x+.121*sign,s*.055,z+.058,.038,.043,.027,'Bridge glass',12,6)
        oval(p,x-.010*sign,s*.113,z+.012,.063,.024,.070,HIDE,12,6)


def cockpit(p,slid):
    for x,h,forward in [(.61,2.314,True),(-1.25,2.143,False)]:
        aviator(p,x,h,forward)
    canopy=[(-2.34,.386,.17,1.72),(-1.82,.429,.34,1.82),(-1.20,.449,.45,1.91),
            (-.49,.466,.48,2.00),(.17,.48,.47,2.10),(.78,.484,.44,2.18),(1.42,.466,.14,2.21)]
    rows=[]
    for x,w,h,z in canopy:
        row=[(x,w*math.cos(j*math.pi/10),z+h*math.sin(j*math.pi/10)) for j in range(11)]
        rows.append(row)
        pipe(p,row,.023,FRAME,7)
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        for j in range(10):
            if not (slid and i in (1,4)):
                sheet(p,[a[j],b[j],b[j+1],a[j+1]],GLASS)
        for j in (0,3,7,10):
            rod(p,a[j],b[j],.014,FRAME,n=6)
    pipe(p,[(0,.39,2.28),(-.09,.39,2.96),(-.11,.39,3.16)],.027,SHADOW,6)
    rod(p,(-.11,.39,3.14),(-4.78,0,2.86),.009,'Cable',n=4)


def propeller(p,phase,turning):
    def point(r,a,x=4.16):
        return (x,r*math.cos(a),1.982+r*math.sin(a))
    for i in range(3):
        a=phase+i*TAU/3
        if turning:
            outline=[point(r,a+twist,4.171) for r,twist in [(.14,-.14),(.78,-.24),
                     (1.42,-.14),(1.52,-.061),(1.48,.037),(1.24,.069),(.60,.102)]]
            sheet(p,outline,'D3A • shutter core')
            # Vary opacity through each short arc to make the shutter sweep readable.
            for band,mat in [((-.79,-.43),SMEAR),((-.43,-.13),WIPE),((-.13,.02),SMEAR)]:
                for n in range(6):
                    left=band[0]+(band[1]-band[0])*n/6
                    right=band[0]+(band[1]-band[0])*(n+1)/6
                    sheet(p,[point(.36,a+left),point(1.50,a+left),
                             point(1.50,a+right),point(.36,a+right)],mat)
        else:
            outline=[point(r,a+twist) for r,twist in [(.12,-.14),(.64,-.14),(1.28,-.09),
                     (1.53,-.027),(1.55,.026),(1.33,.103),(.55,.18)]]
            loft(p,[outline,[(x+.030,y,z) for x,y,z in outline]],PROP,True)
            for r in (1.29,1.39):
                sheet(p,[point(r,a-.062,4.193),point(r+.035,a-.058,4.193),
                         point(r+.035,a+.060,4.193),point(r,a+.065,4.193)],GROMMET)


def make_airframe(col,label,phase,turning,marked):
    p=MeshPart(col,label)
    fuselage(p)
    radial(p)
    for s in (-1,1):
        wing(p,s)
        empennage(p,s,marked)
        undercarriage(p,s)
    fin=[(-5.16,1.04),(-5.25,1.87),(-5.20,2.42),(-5.02,2.76),(-4.78,2.85),
         (-4.53,2.77),(-4.30,2.60),(-3.56,1.42),(-3.07,1.22)]
    loft(p,[[(x,y,z) for x,z in fin] for y in [-.059,.059]],WING)
    rod(p,(-4.66,0,.82),(-4.86,0,.23),.082,'Shadow steel',n=10)
    rod(p,(-4.87,-.088,.19),(-4.87,.088,.19),.19,'Rubber',n=20)
    cockpit(p,not turning)
    propeller(p,phase,turning)
    return p.finish()


def surface(x,y):
    height=.028
    if any(abs(x-ox)<l/2 and abs(y)<w/2 for ox,l,w in LIFTS):
        height=.075
    return deckz(x)+height


def park(plane,x,y,heading):
    angle=math.radians(heading)
    cs,sn=math.cos(angle),math.sin(angle)
    def deck_at(dx,dy):
        return surface(x+cs*dx-sn*dy,y+sn*dx+cs*dy)
    right,left,tail=deck_at(1.07,-1.65),deck_at(1.07,1.65),deck_at(-4.87,0)
    main=(left+right)/2
    grade=(main-tail)/(1.07+4.87)
    plane.location=(x,y,main-grade*1.07)
    plane.rotation_euler=(math.atan2(left-right,3.30),-math.atan(grade),angle)


def build_airgroup(scene):
    """Creates the aircraft as ten local-origin, transformable mesh objects."""
    paint_set()
    col=collection(scene,'06  |  D3A1 air group • eight waiting, one rolling, one airborne')
    templates=[]
    for i,(x,y,heading) in enumerate(PARKED):
        label='D3A1 %02d  |  spotted aft'%(i+1)
        if i<3:
            plane=make_airframe(col,label,.22+i*.69,False,False)
            templates.append(plane.data)
        else:
            plane=bpy.data.objects.new(label,templates[i%3])
            col.objects.link(plane)
        park(plane,x,y,heading)
        plane['Display state']='Waiting on the after flight deck'
    taxi=make_airframe(col,'D3A1 09  |  leaving the deck group',.18,True,False)
    park(taxi,*TAXI)
    taxi['Display state']='Rolling, propeller turning'
    flying=make_airframe(col,'D3A1 10  |  clear of the bow',.44,True,True)
    flying.location=FLYING
    flying.rotation_euler=tuple(map(math.radians,(-2.5,4.5,-.8)))
    flying['Display state']='Airborne with fixed wheel spats visible'
    return col
