"""USS Yorktown (CV-5), morning of 4 June 1942. X forward, Y port, metre units.

The deck profile, elevator footprints, stack trunks and silhouette follow the
USN Bureau of Ships, Yorktown Midway War Damage Report, plate I. USN photograph
80-G-21627 guides aircraft distribution. Local finishes and deck spotting are
interpretations; the starboard galleries reflect the early 1942 external fit.
"""
from math import ceil, cos, pi, sin, tau
from random import Random

import bpy
from forms import MeshPart, box, clipped, interp, loft, material, materials, oval, pipe, rod, sheet, slab
from mathutils import Vector

DECK = 16.7
SMOKE_PORTS = ((-1.7,-11.5,31.45),(3.3,-11.5,31.45),(8.3,-11.5,31.45))
# Beam at deck level, read off the 4 June general arrangement.
DECK_EDGE = ((-124,11.55),(-90,11.55),(-68,11.90),(-38,13.35),(-26,14.10),
             (15,15.02),(34,14.88),(67,13.15),(71,12.0),(108,12.0),(120.5,8.35))
FREEBOARD = ((-120.0,7.9),(-110,8),(-90,8.2),(-53,8.5),(0,8.5),(60,8.9),
             (89,9.7),(106,10.9),(123.4,11.7))
BEAM = ((-120,.48),(-117,5.1),(-110,8.5),(-98,10.6),(-77,12.1),
        (-55,12.85),(-29,13.10),(27,13.10),(55,12.4),(76,10.5),
        (91,8.1),(106,5.1),(116,2.6),(123.4,.07))
RNG = Random(19420604)

def palette():
    specs = {
        'Plating':((.075,.112,.145),.68,.33), 'Shell patch':((.082,.116,.145),.72,.31),
        'Boot':((.032,.041,.043),.55,.24), 'Bottom':((.145,.061,.050),.80,.20),
        'Salt':((.13,.155,.162),.87,.15), 'Worn grey':((.19,.212,.214),.78,.22),
        'Shadow steel':((.055,.082,.096),.78,.36), 'Weather deck':((.092,.117,.13),.73,.23),
        'Hangar shade':((.021,.033,.044),.91,.14), 'Hangar interior':((.153,.168,.165),.84,.16),
        'Vertical blue':((.117,.145,.162),.72,.30), 'Upper haze':((.236,.264,.268),.71,.29),
        'Frame grey':((.19,.211,.208),.67,.34), 'Bridge glass':((.036,.076,.093),.25,.45),
        'Soot':((.033,.039,.037),.91,.16), 'Smoke lip':((.057,.063,.062),.71,.38),
        'Canvas':((.26,.246,.196),.90,.04), 'Wood':((.228,.143,.078),.81,.04),
        'Dark line':((.045,.058,.063),.74,.31), 'Worn line':((.294,.286,.231),.84,.05),
        'Rope':((.223,.196,.148),.93,.02), 'Signal red':((.344,.047,.037),.82,.05),
        'Signal white':((.59,.57,.483),.79,.03),'Signal blue':((.043,.083,.147),.78,.06),
    }
    for i in range(9):
        f=(i-4)/4
        specs['Deck '+str(i)]=((.084+f*.016,.106+f*.013,.121+f*.009),.87,.055)
    for key,(rgb,r,m) in specs.items():
        name='CV5 '+key
        if name not in bpy.data.materials: material(name,rgb,r,m)
        materials[name]=bpy.data.materials[name]

def mat(name): return 'CV5 '+name

def deckw(x): return interp(DECK_EDGE,x)

def hullw(x,z):
    h=interp(FREEBOARD,x)
    return interp(BEAM,x)*interp(((-9,.23),(-7.6,.53),(-5.2,.78),(-2.3,.90),(0,.945),
                                (3,.982),(h,1.)),z)

def stem_x(x,z):
    overhang=max(0.,(x-98)/25.4)
    return x-overhang*interp(((-9,5.6),(0,5.5),(2,5.1),(5,3.6),(8,2.05),(11.7,0)),z)

def angular(p,x,y,z,dx,dy,dz,paint,cut=.4):
    slab(p,clipped(x,y,dx,dy,min(dx/2.1,dy/2.1,cut)),z,z+dz,mat(paint))

def ellipse(x,y,z,a,b,n=36):
    return [(x+a*cos(tau*j/n),y+b*sin(tau*j/n),z) for j in range(n)]

def cylinder(p,x,y,z,h,r,paint,n=20):
    rod(p,(x,y,z),(x,y,z+h),r,mat(paint),n=n)

def fence(p,points,height=.85,gap=1.7):
    for a,b in zip(points,points[1:]):
        a,b=Vector(a),Vector(b)
        count=max(1,ceil((a-b).length/gap))
        for j in range(count):
            q=a.lerp(b,j/count)
            rod(p,q,q+Vector((0,0,height)),.036,mat('Frame grey'),n=5)
        for h in (.44*height,height):
            up=Vector((0,0,h));rod(p,a+up,b+up,.027,mat('Frame grey'),n=5)

def hull(col):
    p=MeshPart(col,'CV-5 | flared shell, boot topping and salt streaks')
    xs=sorted({v[0] for v in BEAM}|{x for x in range(-118,123,3)})
    for x,xx in zip(xs,xs[1:]):
        def ribs(k):
            high=interp(FREEBOARD,k)
            depth=interp(((-120,-1.5),(-112,-4.6),(-87,-8.5),(-58,-8.65),(101,-8.65),
                          (116,-8.20),(123.4,-7.42)),k)
            return [depth+(0-depth)*s for s in (0,.24,.58,.80)]+[-.52,.04,.42,2.4,4.7,6.5,high]
        a,b=ribs(x),ribs(xx)
        for sign in (-1,1):
            for j,(lo,hi) in enumerate(zip(a,a[1:])):
                def pt(k,z):return (stem_x(k,z),sign*hullw(k,z),z)
                poly=[pt(x,lo),pt(xx,b[j]),pt(xx,b[j+1]),pt(x,hi)]
                base='Bottom' if j<4 else ('Boot' if j==4 else 'Plating')
                if j>=6 and RNG.random()<.13:base='Shell patch'
                sheet(p,poly if sign<0 else poly[::-1],mat(base))
        sheet(p,[(x,-hullw(x,a[-1]),a[-1]),(xx,-hullw(xx,b[-1]),b[-1]),
                 (xx,hullw(xx,b[-1]),b[-1]),(x,hullw(x,a[-1]),a[-1])],mat('Weather deck'))
    for sign in (-1,1):
        for _ in range(165):
            x=RNG.uniform(-112,110);z=RNG.choice((.35,.54,.74,6.4,7.14));w=RNG.uniform(.045,.20)
            height=RNG.uniform(.21,.91);dx=RNG.uniform(-.17,.13)
            def pt(s,t):return (s,sign*(hullw(s,t)+.021),t)
            sheet(p,[pt(x,z),pt(x+w,z+.03),pt(x+w*.62+dx,z-height*.78),pt(x+dx,z-height)],
                  mat('Salt' if z<1 else 'Worn grey'))
        for x in range(-99,99,3):
            if 64<x<85 or -84<x<-64: continue
            z=6.45+.34*(abs(x)/100)**2;y=hullw(x,z)
            rod(p,(x,sign*(y+.005),z),(x,sign*(y+.055),z),.145,mat('Frame grey'),n=14)
            rod(p,(x,sign*(y+.04),z),(x,sign*(y+.064),z),.108,mat('Hangar shade'),n=14)
        for x in (113.,117.):
            z=8.66+(x-113)*.23;y=hullw(x,z)
            rod(p,(x,sign*(y+.03),z),(x,sign*(y+.13),z),.43,mat('Shadow steel'),n=18)
            rod(p,(x,sign*(y+.13),z),(x,sign*(y+.15),z),.27,mat('Hangar shade'),n=18)
        x=114;z=8.8;y=sign*(hullw(x,z)+.22)
        pipe(p,[(x+.42,y,z+.65),(x,y,z-1.11),(x-.04,y,z-1.38)],.10,mat('Dark line'))
        pipe(p,[(x-1.03,y,z-.58),(x-.78,y,z-1.08),(x,y,z-1.35),
                (x+.73,y,z-1.08),(x+.96,y,z-.55)],.115,mat('Dark line'))
    return p.finish()

def boats(p,x,y,z,scale=1):
    shape=[(-3.75,.025),(-3.23,.68),(-2.1,.97),(.46,1.01),(2.52,.75),(3.41,.36),(3.83,.025)]
    for level,w in ((0,.65),(.32,.94),(.61,1.00)):
        if level==0:continue
        a=.0 if level==.32 else .32;aw=.65 if level==.32 else .94
        for sign in (-1,1):
            for (u,wa),(v,wb) in zip(shape,shape[1:]):
                def pt(h,t,k,off):return (x+h*scale,y+sign*t*k*scale,z+off*scale)
                sheet(p,[pt(u,wa,aw,a),pt(v,wb,aw,a),pt(v,wb,w,level),pt(u,wa,w,level)],mat('Upper haze'))
    xy=[(x+u*scale,y+v*scale) for u,v in shape]+[(x+u*scale,y-v*scale) for u,v in shape[::-1]]
    slab(p,xy,z+.54*scale,z+.59*scale,mat('Wood'))
    angular(p,x-.5*scale,y,z+.59*scale,3.03*scale,1.28*scale,.40*scale,'Canvas',.25)
    for d in (-2.65,1.70):box(p,x+d*scale,y,z+.68*scale,.25*scale,1.28*scale,.13*scale,mat('Worn grey'))
    for dx in (-2.15,2.15):
        pipe(p,[(x+dx*scale,y*.885,z+1.8*scale),(x+dx*scale,y,z+1.96*scale),
                (x+dx*scale,y,z+.84*scale)],.07,mat('Frame grey'),6)

def hull_gallery(col):
    p=MeshPart(col,'CV-5 | open hangar, boat bays, gallery frames and catwalks')
    for s in (-1,1):
        for x,xx in [(-101,-87),(-51,-27),(-18,4),(25,60),(85,106)]:
            y=s*(min(hullw(x,8),hullw(xx,8))-.25)
            box(p,(x+xx)/2,y,11.45,xx-x,.40,6.7,mat('Vertical blue'))
            for u in range(int(x)+1,int(xx),3):
                box(p,u,y+s*.23,11.65,.075,.09,5.4,mat('Frame grey'))
        for x,xx in [(-87,-51),(-27,-18),(4,25),(60,85)]:
            y=s*min(hullw(x,8),hullw(xx,8));inner=y-s*3.1
            box(p,(x+xx)/2,inner,11.55,xx-x,.27,6.3,mat('Hangar shade'))
            box(p,(x+xx)/2,y-s*1.28,9.05,xx-x,2.68,.33,mat('Hangar interior'))
            for u in range(x+2,xx,8):
                box(p,u,y,11.81,.30,.29,5.3,mat('Vertical blue'))
            box(p,(x+xx)/2,y,14.05,xx-x,.25,1.12,mat('Vertical blue'))
        for x,sc in [(-79,1.27),(-63,1.40),(6,1.04),(18,1.02)]:
            y=s*(min(hullw(x,8.5),11.9)-.21)
            boats(p,x,y,9.21,sc)
        for x in range(-118,119,4):
            w=deckw(x)
            inside=max(.55,min(hullw(x,8)-.14,w-1.46))
            rod(p,(x,s*inside,10.40 if abs(x)<105 else 11.1),(x,s*(w-.18),15.87),.15,mat('Shadow steel'),n=6)
            if abs(x)>103:
                rod(p,(x,s*inside,11.10),(x+2.73,s*(deckw(x+2.73)-.3),15.88),.115,mat('Vertical blue'),n=6)
        for j in range(61):
            x=-123+j*4;xx=min(x+4,120)
            if x>119:continue
            y=s*(deckw(x)+.50);yy=s*(deckw(xx)+.50)
            if s<0 and -18<x<38:continue
            sheet(p,[(x,y-s*.67,15.72),(xx,yy-s*.67,15.72),(xx,yy+s*.68,15.72),(x,y+s*.68,15.72)],mat('Weather deck'))
            rod(p,(x,y+s*.63,15.68),(xx,yy+s*.63,15.68),.11,mat('Vertical blue'),n=6)
            fence(p,[(x,y+s*.63,15.74),(xx,yy+s*.63,15.74)],.64)
    # Low gallery aft and the forward exposed forecastle apparatus, seen through the overhang.
    for x,y in ((113,2.2),(113,-2.2),(-113,3.4),(-113,-3.4)):
        z=interp(FREEBOARD,x)
        cylinder(p,x,y,z,.75,.58,'Shadow steel')
        cylinder(p,x,y,z+.60,.26,.75,'Weather deck')
        for j in range(4):
            cylinder(p,x,y,z+.07+.14*j,.07,.60,'Rope')
    return p.finish()

def flightdeck(col):
    p=MeshPart(col,'CV-5 | transverse flight-deck planks and three elevators')
    poly=[(x,-v) for x,v in DECK_EDGE]+[(x,v) for x,v in DECK_EDGE[::-1]]
    slab(p,poly,15.90,DECK-.065,mat('Shadow steel'))
    for i in range(1200):
        x=-124+i*.205
        if x>=120.5: break
        xx=min(120.5,x+.203);w,ww=deckw(x),deckw(xx)
        splits=[-1,-.51+RNG.uniform(-.26,.16),RNG.uniform(-.16,.13),.55+RNG.uniform(-.20,.18),1]
        for a,b in zip(splits,splits[1:]):
            color=max(0,min(8,round(RNG.gauss(3.9,1.27))))
            sheet(p,[(x,a*w,DECK),(xx,a*ww,DECK),(xx,b*ww,DECK),(x,b*w,DECK)],mat('Deck '+str(color)))
    for x,y,l,w in ((-98.4,0,13.9,13.1),(-24.7,-2.4,14.15,13.25),(80.4,0,12.6,14.65)):
        edge=clipped(x,y,l,w,.75)
        for a,b in zip(edge,edge[1:]+edge[:1]):
            rod(p,(*a,DECK+.022),(*b,DECK+.022),.070,mat('Dark line'),n=6)
        for side in (-1,1):
            for k in range(-4,5):
                box(p,x+k*1.18,y+side*(w/2-.25),DECK+.023,.20,.09,.035,mat('Worn grey'))
    # Longitudinal steel tie-down channels crossed the wood planking in USN photograph 80-G-14384.
    for y in (-9.9,-6.6,-3.3,0,3.3,6.6,9.9):
        xmax=119 if abs(y)<8 else 113.5
        box(p,(-122+xmax)*.5,y,DECK+.010,xmax+122,.083,.012,mat('Shadow steel'))
        for j in range(144):
            x=-121+j*1.67
            if x>xmax:break
            box(p,x,y,DECK+.021,.27,.087,.012,mat('Hangar shade'))
    for x in (-90,-86.7,-83.4,-80.1,-76.8,-73.5,-70.2,-66.9):
        w=deckw(x)
        pipe(p,[(x,-w+.21,DECK+.063),(x+.24,-w*.61,DECK+.068),
                (x+.29,w*.61,DECK+.068),(x,w-.21,DECK+.063)],.031,mat('Dark line'),6)
    for side in (-1,1):
        for x in range(-120,120,5):
            if side<0 and -19<x<42:continue
            y=deckw(x)
            box(p,x,side*(y-.26),DECK+.017,.32,.11,.03,mat('Worn line'))
    return p.finish()

def deckhouse(p,x,y,z,l,w,h,paint,overhang=.38):
    angular(p,x,y,z,l,w,h,paint,.66)
    angular(p,x,y,z+h-.09,l+2*overhang,w+2*overhang,.17,'Weather deck',.73)
    for xx in (x-l*.30,x+l*.28):
        box(p,xx,y-w/2-.06,z+h*.40,.70,.11,1.23,mat('Shadow steel'))
        box(p,xx,y-w/2-.135,z+h*.39,.52,.08,.94,mat('Frame grey'))
    for s in (-1,1):
        for j in range(max(1,round(l/2.4))):
            xx=x-l/2+1.04+j*2.35
            if xx>x+l/2-.73:break
            rod(p,(xx,y+s*w/2,z+h*.67),(xx,y+s*(w/2+.08),z+h*.67),.185,mat('Bridge glass'),n=14)

def bridge(p,x,y,z,l,w,h):
    shape=clipped(x,y,l,w,1.09)
    slab(p,shape,z,z+.46,mat('Upper haze'))
    for a,b in zip(shape,shape[1:]+shape[:1]):
        aa,bb=Vector((*a,z+.46)),Vector((*b,z+.46))
        n=max(1,round((aa-bb).length/.99))
        for j in range(n):
            v=aa.lerp(bb,j/n);q=aa.lerp(bb,(j+1)/n)
            top=Vector((0,0,h-.50))
            sheet(p,[v,q,q+top,v+top],mat('Bridge glass'))
            rod(p,v,v+top,.073,mat('Frame grey'),n=5)
    angular(p,x,y,z+h-.04,l+.53,w+.54,.18,'Upper haze',1.08)

def lattice(p,a,b,low,high,steps):
    a,b=Vector(a),Vector(b);u=Vector((0,low/2,0));v=Vector((0,high/2,0))
    for sign in (-1,1):rod(p,a+sign*u,b+sign*v,.070,mat('Frame grey'),n=6)
    for j in range(steps):
        aa=a.lerp(b,j/steps);bb=a.lerp(b,(j+1)/steps)
        w=u.lerp(v,j/steps);ww=u.lerp(v,(j+1)/steps);s=(-1)**j
        rod(p,aa+s*w,bb-s*ww,.049,mat('Frame grey'),n=5)

def island(col):
    p=MeshPart(col,'CV-5 | 1942 starboard island, three stack uptakes and tripod')
    yc=-11.5
    angular(p,5.0,yc,DECK-.12,46.0,6.15,.57,'Weather deck',1.02)
    deckhouse(p,4.2,yc,DECK+.26,37,5.2,3.95,'Vertical blue')
    deckhouse(p,8.8,yc,20.87,42.4,4.86,2.62,'Vertical blue')
    deckhouse(p,13.0,yc,23.62,35.4,4.46,1.47,'Upper haze')
    for x,y,l,w,z in [(11.8,yc,42.3,7.66,23.13),(18.1,yc,24.6,7.23,24.89),
                        (25.7,yc,13.75,6.36,25.64)]:
        edge=clipped(x,y,l,w,.9);slab(p,edge,z,z+.17,mat('Weather deck'))
        fence(p,[(a,b,z+.17) for a,b in edge+edge[:1]],.75,1.45)
        for xx in range(round(x-l/2+1),round(x+l/2),3):
            for s in (-1,1):
                rod(p,(xx,y+s*(w/2-.20),z),(xx,y+s*(w/2-.98),z-.86),.077,mat('Frame grey'),n=6)
    bridge(p,27.1,yc,25.86,8.1,4.89,1.70)
    angular(p,25.9,yc,27.70,5.95,4.09,.63,'Upper haze',.49)
    for x in (22.6,30.6):
        for s in (-1,1):
            cylinder(p,x,yc+1.9*s,27.60,.54,.20,'Shadow steel')
            rod(p,(x-.23,yc+1.9*s,28.15),(x+.25,yc+1.9*s,28.31),.13,mat('Shadow steel'))
    for x in (-8.1,-7.2):
        pipe(p,[(x,yc-2.59,17.51),(x,yc-2.58,21.89),(x+.64,yc-2.56,22.63)],.105,mat('Frame grey'))
    for j in range(7):
        rod(p,(13.8,yc-2.65,17.48+.42*j),(14.38,yc-2.65,17.48+.42*j),.042,mat('Frame grey'),n=6)
    for x in (13.77,14.41):rod(p,(x,yc-2.65,17.37),(x,yc-2.65,20.29),.046,mat('Frame grey'),n=6)
    # Long, straight-sided funnel casing has three circular uptakes on the wartime plate.
    base=clipped(4.75,yc,17.4,4.75,.95);top=clipped(3.30,yc,16.4,4.43,.84)
    for frac,frac2,paint in [(0,.32,'Vertical blue'),(.32,.91,'Upper haze'),(.91,1,'Smoke lip')]:
        def level(t):
            return [(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,24.4+t*6.67) for a,b in zip(base,top)]
        loft(p,[level(frac),level(frac2)],mat(paint),False,False)
    slab(p,top,30.98,31.12,mat('Soot'))
    for x,y,z in SMOKE_PORTS:
        rim=ellipse(x,y,31.14,1.78,1.58)
        loft(p,[rim,ellipse(x,y,z,1.82,1.60)],mat('Smoke lip'),True,False)
        inside=ellipse(x,y,z-.02,1.56,1.36)
        for j,(a,b) in enumerate(zip(ellipse(x,y,z,1.82,1.60),ellipse(x,y,z,1.82,1.60)[1:]+ellipse(x,y,z,1.82,1.60)[:1])):
            sheet(p,[a,b,inside[(j+1)%len(inside)],inside[j]],mat('Smoke lip'))
        sheet(p,ellipse(x,y,31.14,1.58,1.40),mat('Soot'))
        for offset in (-.72,0,.72):
            span=(1-(offset/1.51)**2)**.5
            rod(p,(x-1.50*span,y+offset,z),(x+1.50*span,y+offset,z),.056,mat('Soot'),n=6)
    for x in (-1.5,2.25,7.3,10.7):
        box(p,x,yc-2.41,28.07,.50,.22,.87,mat('Shadow steel'))
        for j in range(4):
            box(p,x,yc-2.54,27.75+.18*j,.46,.11,.06,mat('Frame grey'))
    for side in (-1,1):
        for j in range(24):
            x=RNG.uniform(-3.0,10.7);length=RNG.uniform(.18,.88)
            sheet(p,[(x,yc+side*2.224,30.43),(x+.09,yc+side*2.224,30.43),
                     (x+.03,yc+side*(2.228+length*.03),30.43-length)],mat('Shadow steel'))
    m=(20.9,yc,36.85)
    for foot in [(19.4,yc-1.80,25.04),(19.4,yc+1.80,25.04),(22.0,yc,25.04)]:
        rod(p,foot,m,.205,mat('Frame grey'),.105,10)
    for z,w in ((34.54,5.6),(36.71,4.1)):
        edge=clipped(20.45,yc,3.8,w,.52)
        slab(p,edge,z,z+.21,mat('Frame grey'))
        fence(p,[(x,y,z+.21) for x,y in edge+edge[:1]],.68,1.13)
    rod(p,(20.8,yc,36.7),(20.8,yc,38.17),.19,mat('Shadow steel'),n=9)
    # The mesh radar screen reads as a perforated rectangle in silhouette.
    for j in range(13):
        y=yc-2.55+j*.425
        rod(p,(20.82,y,37.84),(20.66,y,40.16),.034 if j%3 else .065,mat('Shadow steel'),n=5)
    for j in range(8):
        z=37.84+2.32*j/7;x=20.82-.16*j/7
        rod(p,(x,yc-2.55,z),(x,yc+2.55,z),.04 if j%2 else .060,mat('Shadow steel'),n=5)
    for y in (-2.54,2.54):
        rod(p,(19.93,yc,37.48),(20.78,yc+y,39.36),.076,mat('Frame grey'),n=6)
    for x,z0,zh in [(17.38,34.68,46.12),(-5.15,25.20,45.99)]:
        rod(p,(x,yc,z0),(x-.34,yc,zh),.13,mat('Frame grey'),.045,8)
        rod(p,(x-.25,yc-2.65,zh-4.63),(x-.25,yc+2.65,zh-4.63),.073,mat('Frame grey'),n=6)
        for dy in (-2.59,2.59):
            rod(p,(x-.25,yc+dy,zh-4.67),(x-.06,yc+dy*.48,z0+.35),.018,mat('Dark line'),n=4)
    rod(p,(-5.45,yc,44.2),(17.08,yc,43.50),.022,mat('Dark line'),n=5)
    # Ship's boat handling crane, abaft the island.
    cylinder(p,-14.3,yc,DECK+.20,9.16,.28,'Upper haze',12)
    lattice(p,(-14.4,yc,21.15),(-27.05,yc,25.97),1.17,.35,10)
    pipe(p,[(-27.07,yc,25.98),(-14.3,yc,25.87),(-14.15,yc,22.81)],.030,mat('Dark line'),5)
    # Small, hanging national ensign on the aft halyard.
    for j in range(13):
        zz=40.38-j*.081
        for k in range(6):
            def pt(t,h):return(-5.50-t*2.04,yc+.02+.17*sin(t*8),zz+h-.14*t)
            sheet(p,[pt(k/6,0),pt((k+1)/6,0),pt((k+1)/6,-.083),pt(k/6,-.083)],mat('Signal red' if j%2==0 else 'Signal white'))
    sheet(p,[(-5.49,yc-.03,40.39),(-6.32,yc-.03,40.32),(-6.32,yc-.03,39.77),(-5.49,yc-.03,39.83)],mat('Signal blue'))
    return p.finish()

def platforms(col):
    p=MeshPart(col,'CV-5 | gallery positions, lockers and canvas-covered fittings')
    for side in (-1,1):
        for x in (-98,-91,77,85):
            y=side*(deckw(x)+.51);z=14.42
            angular(p,x,y,z,5.9,3.12,.23,'Weather deck',.53)
            cylinder(p,x,y,z+.25,.60,.50,'Vertical blue')
            angular(p,x,y,z+.73,1.27,1.06,.64,'Frame grey',.13)
            rod(p,(x+.39,y,z+1.14),(x+2.55,y,z+1.46),.092,mat('Shadow steel'),.06,8)
            for dx in (-1.95,1.83):
                box(p,x+dx,y+side*.81,z+.55,.62,.51,.62,mat('Vertical blue'))
            fence(p,[(x-2.82,y+side*1.41,z+.26),(x+2.82,y+side*1.41,z+.26)],.7)
        for x in (-53,-50,-47,-44,56,58.8,61.6,64.4):
            y=side*(deckw(x)+.47);z=15.6
            cylinder(p,x,y,z,.14,.94,'Shadow steel',18)
            cylinder(p,x,y,z+.14,.52,.23,'Frame grey',12)
            rod(p,(x-.25,y,z+.75),(x+.52,y+side*.70,z+1.29),.069,mat('Shadow steel'),.04,8)
            for dy in (-.29,.29):
                box(p,x-.04,y+dy,z+.70,.55,.085,.50,mat('Vertical blue'))
        for x in range(-94,106,11):
            if side<0 and -24<x<41:continue
            y=side*(deckw(x)-.04)
            box(p,x,y,15.61,1.21,.40,.48,mat('Vertical blue'))
            box(p,x,y+side*.15,15.88,1.26,.49,.071,mat('Frame grey'))
    for x in (-16.92,-11.22,36.55,41.88):
        y=-14.91;z=DECK+.27
        angular(p,x,y,z-.53,4.27,3.8,.37,'Weather deck',.71)
        ring=ellipse(x,y,z-.18,1.76,1.70,24);top=ellipse(x,y,z+.49,1.76,1.70,24)
        loft(p,[ring,top],mat('Vertical blue'),False,False)
        cylinder(p,x,y,z-.13,.65,.43,'Shadow steel')
        box(p,x,y,z+.63,1.08,.84,.55,mat('Frame grey'))
        for j in range(4):
            yy=y+(j-1.5)*.19
            rod(p,(x+.35,yy,z+.71),(x+1.52,yy,z+1.30),.071,mat('Shadow steel'),.043,8)
    return p.finish()

def surface_plates(col):
    # Clouded paint, run-off and the dark green-blue wet zone share UVs between
    # the editable material and glTF. All image data is generated and packed.
    import numpy as np
    from tempfile import TemporaryDirectory
    from pathlib import Path

    rng=np.random.default_rng(194206)
    width,height=720,144
    xx=np.arange(width)[None,:]; yy=np.arange(height)[:,None]/(height-1)
    columns=rng.standard_normal(width)
    def blurred(values,n):
        radius=3*n
        k=np.arange(-radius,radius+1); weights=np.exp(-.5*(k/n)**2); weights/=weights.sum()
        return np.convolve(np.pad(values,radius,mode='wrap'),weights,mode='valid')
    broad=np.broadcast_to(blurred(columns,16)[None,:],(height,width))
    streak=np.maximum(0,blurred(columns,1)[None,:]-.14)
    bloom=.58+.35*np.sin(xx*.036)+.12*np.sin(xx*.094+1.)
    steel=.99+.34*broad+.07*np.sin(yy*15+xx*.012)+.067*rng.standard_normal((height,width))
    grain_rng=rng.standard_normal((height,width))
    grain=np.stack([blurred(row,4) for row in grain_rng])*.24+grain_rng*.03
    hull_rain=.25*streak*np.exp(-abs(yy-bloom)*3.5)
    wet=np.exp(-((yy-.065)/(.079+.013*np.sin(xx*.045)))**2)*(.12+.18*streak)
    deck=.98+grain+.06*np.sin(yy*46+xx*.009)+.03*np.sin(yy*81+xx*.025)
    mesh_targets=[o for o in col.objects if o.type=='MESH' and 'deck aircraft' not in o.name]
    lookup={}
    with TemporaryDirectory() as temp:
        for name in ('Plating','Shell patch','Vertical blue','Upper haze','Deck 2','Deck 3','Deck 4','Deck 5','Deck 6'):
            painted=materials[mat(name)]
            rgb=np.asarray(painted.diffuse_color[:3],np.float32)
            if 'Deck' in name:
                pixels=deck[:,:,None]*rgb
            elif name in ('Plating','Shell patch'):
                pixels=(steel+hull_rain)[:,:,None]*rgb+wet[:,:,None]*np.array([.10,.115,.115])
            else:
                pixels=(steel+.38*streak*np.exp(-abs(yy-.83)*3.0))[:,:,None]*rgb
            # Write a byte texture in sRGB. Loading it back gives Blender and
            # glTF the same standard base-colour transfer function.
            srgb=np.where(pixels<.0031308,12.92*pixels,1.055*np.power(np.maximum(0.,pixels),1/2.4)-.055)
            rgba=np.ones((height,width,4),dtype=np.float32);rgba[:,:,:3]=np.clip(srgb,0.,1.)
            image=bpy.data.images.new('CV5 weather | '+name,width,height,alpha=False)
            image.colorspace_settings.name='Non-Color';image.pixels.foreach_set(rgba.reshape(-1))
            image.filepath_raw=str(Path(temp)/(name+'.png'));image.file_format='PNG';image.save()
            image.colorspace_settings.name='sRGB';image.pack()
            tree=painted.node_tree;shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
            source=tree.nodes.new('ShaderNodeTexImage');source.image=image;source.name='Paint and salt'
            tree.links.new(source.outputs['Color'],shader.inputs['Base Color'])
            lookup[painted]=name
    for obj in mesh_targets:
        mesh=obj.data
        if not any(m in lookup for m in mesh.materials):continue
        uv=mesh.uv_layers.new(name='External plating')
        for face in mesh.polygons:
            category=lookup.get(mesh.materials[face.material_index])
            if not category:continue
            for index in face.loop_indices:
                x,y,z=mesh.vertices[mesh.loops[index].vertex_index].co
                if 'Deck' in category:
                    coord=(y/6.33,x/4.39)
                elif category in ('Plating','Shell patch'):
                    coord=((x+124)/62.,(z+.38)/9.18)
                else:
                    coord=(x/31. if abs(face.normal.x)<.6 else y/31.,z/6.77)
                uv.data[index].uv=coord

def parked_mesh(col,kind):
    import refit_aircraft as air
    from fleet_action import TBD
    from sortie_aircraft import TAN, HIDE, SKIN

    for key,rgb in {'Cable':(.048,.058,.062),'Insignia blue':(.018,.038,.073),
                    'US stencil white':(.70,.70,.64),TAN:(.25,.184,.106),
                    HIDE:(.103,.073,.044),SKIN:(.40,.23,.14),'Bridge glass':(.05,.087,.10),
                    'Canvas shadow':(.126,.111,.084)}.items():
        if key not in materials:
            material(key,rgb,.69,.12)
    if any(key not in materials for key in ('Air | graphite','Air | blade enamel','Air | safety yellow',
                                            'Air | Pacific blue grey fabric','Air | dull aluminium')):
        air.palette()
    s=air.SHAPES['SBD-3'] if kind=='SBD-3' else TBD
    p=MeshPart(col,'CV-5 | '+kind+' deck aircraft')
    under='Air | naval light grey'
    air.metal_body(p,s,under,False);air.canopy(p,s,True)
    start=len(p.verts)
    at=air.wings(p,s,s.wing,s.span/2,s.root,s.tip_rise,under)
    air.markings(p,s,'SBD-3',at,False)
    for sign in (-1,1):
        if kind=='TBD-1':
            for j in range(35):
                frac=.21+j*.0216
                curve=[]
                for i in range(9):
                    x,y,z=at(frac,.11+i*.088)
                    curve.append((x,sign*y,z+.011))
                pipe(p,curve,.012,s.paint,5)
        else:
            # The perforated dive brakes remain stowed in the deck park.
            for j in range(21):
                frac=.22+j*.027
                for chord in (.816,.912):
                    x,y,z=at(frac,chord)
                    sheet(p,[(x+.036*cos(tau*k/8),sign*y+.036*sin(tau*k/8),z+.008)
                             for k in range(8)],'Air | graphite')
    if kind=='TBD-1':
        # Devastator outboard panels hinge upward. The broad inboard wheel bays remain flat.
        for i in range(start,len(p.verts)):
            x,y,z=p.verts[i];d=abs(y)-2.73
            if d>0:
                angle=1.34;uz=z+.18;sign=1 if y>0 else -1
                p.verts[i]=(x,sign*(2.73+d*cos(angle)-uz*sin(angle)),
                            -.18+d*sin(angle)+uz*cos(angle))
    air.wings(p,s,s.tail,s.tailspan,.17,.12,under,True);air.fin(p,s)
    air.gear(p,s,False)
    start=len(p.verts)
    air.prop(p,s,kind)
    xhub=air.xat(s,.034)
    for i in range(start,len(p.verts)):
        x,y,z=p.verts[i];p.verts[i]=(x+xhub,y,z)
    return p.finish()

def aircraft(col,root):
    # Photo 80-G-21627: a few SBDs amidships and forward, with the main deck
    # park at the stern and the Devastators aft. Individual spotting is staged.
    layout={
        'SBD-3':[(49,4.1,-.008),(36,-3.0,.026),(22.4,4.8,-.033),
                 (-40.9,4.9,.031),(-50.3,-4.4,-.03),(-59.1,4.5,.018),
                 (-68.0,-4.7,-.022),(-76.7,4.7,.04)],
        'TBD-1':[(-85.4,-5.42,-.028),(-89.9,4.89,.018),(-96.3,-5.13,-.013),
                 (-101.4,4.88,.018),(-107.8,-4.9,-.024),(-112.5,4.10,.026)],
    }
    for kind,positions in layout.items():
        base=parked_mesh(col,kind)
        for j,(x,y,heading) in enumerate(positions):
            ob=base if j==0 else bpy.data.objects.new('CV-5 | '+kind+' deck aircraft',base.data)
            if j:col.objects.link(ob)
            ob.parent=root;ob.location=(x,y,DECK+1.61);ob.rotation_euler=(0,-.178,heading)
    p=MeshPart(col,'CV-5 | chocks, tow bars and deck carts')
    for kind,positions in layout.items():
        for x,y,h in positions:
            for sign in (-1,1):
                for dx in (-.39,.39):
                    yy=y+1.70*sign
                    slab(p,clipped(x+dx+.99,yy,.24,.44,.042),DECK+.03,DECK+.18,mat('Wood'))
    for x,y in ((-37,-9.4),(10,-7),(-82,9.2)):
        angular(p,x,y,DECK+.34,1.91,.99,.19,'Shadow steel',.13)
        for s in (-1,1):
            for xx in (-.66,.66):
                rod(p,(x+xx,y+.56*s,DECK+.22),(x+xx,y+.68*s,DECK+.22),.19,mat('Dark line'),n=12)
        angular(p,x-.03,y,DECK+.54,.97,.70,.46,'Canvas',.12)
        rod(p,(x+.89,y,DECK+.44),(x+2.23,y,DECK+.15),.055,mat('Frame grey'),n=6)
    p.finish().parent=root

def install(scene):
    """Build or return this model at local sea level; the caller places the root."""
    existing=next((o for o in scene.objects if o.get('cv5_yorktown_model')),None)
    if existing:return existing
    RNG.seed(19420604)
    materials.update({m.name:m for m in bpy.data.materials})
    palette()
    col=bpy.data.collections.new('USS Yorktown CV-5 | 4 June 1942')
    scene.collection.children.link(col)
    root=bpy.data.objects.new('USS Yorktown (CV-5) | American carrier',None)
    col.objects.link(root);root.empty_display_type='PLAIN_AXES';root.empty_display_size=3.5
    root['cv5_yorktown_model']=True
    root['reference']='BuShips Midway War Damage Report, plate I; US Navy 80-G-21627 and 80-G-14384'
    root['interpretation']='Intact morning silhouette; exact deck parking, surface colours and small fittings approximated.'
    for build in (hull,hull_gallery,flightdeck,island,platforms):
        build(col).parent=root
    aircraft(col,root)
    surface_plates(col)
    return root
