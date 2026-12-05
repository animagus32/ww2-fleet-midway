"""Closed, hollow ship's boats and their visible fittings, in the host ship's coordinates."""
from collections import Counter
from math import cos, sin, tau
from forms import box, box_at_angle, interp, loft, material, pipe, rod
from mathutils import Vector

# Full transverse frames; the two ends have separate outer and inner transoms.
STATIONS = [(-.50,.28),(-.47,.52),(-.42,.70),(-.34,.85),(-.22,.955),
            (-.08,1),(.08,.985),(.20,.888),(.30,.75),(.39,.546),
            (.45,.315),(.485,.122),(.50,.023)]
SECTION = [(-1,1),(-.97,.79),(-.87,.54),(-.685,.305),(-.42,.142),
           (0,0),(.42,.142),(.685,.305),(.87,.54),(.97,.79),(1,1)]


PAINT_US='Small craft | haze-grey paint'
PAINT_JP='Small craft | dockyard-grey paint'
LINING='Small craft | weathered buff lining'
TIMBER='Small craft | oiled thwarts'
EDGING='Small craft | rubbing strake'


def palette():
    material(PAINT_US,(.153,.208,.238),.72,.055,(.9,6.3,7.8))
    material(PAINT_JP,(.197,.217,.219),.74,.045,(.95,6.1,7.9))
    material(LINING,(.43,.376,.291),.83,.025,(.38,9,9))
    material(TIMBER,(.23,.142,.077),.68,.025,(.36,16,9))
    material(EDGING,(.115,.081,.053),.71,.025,(.40,18,9))


def sweep(p,points,radius,ink,sides=8):
    # One uninterrupted ring per station avoids the dark joint between capped rods.
    pts=[Vector(v) for v in points]
    hint=Vector((0,0,1)) if abs((pts[-1]-pts[0]).normalized().x)>.4 else Vector((1,0,0))
    rings=[]
    for i,pt in enumerate(pts):
        axis=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=axis.cross(hint).normalized();v=axis.cross(u)
        rings.append([tuple(pt+radius*(u*cos(tau*j/sides)+v*sin(tau*j/sides))) for j in range(sides)])
    loft(p,rings,ink,True)
    p.smooth[-1]=False;p.smooth[-2]=False


def boat(p, xyz, length, beam, bottom, depth, paints, covered=False):
    x,y,z = xyz
    paint, inside, timber, iron, cloth = paints
    def frame(t):
        w = interp(STATIONS,t)*beam/2
        rise = (.15*max(0,2*t)**2 + .085*max(0,-2*t)**2)*length/8
        return w, z+bottom+rise, depth*(1-.17*abs(2*t)**3)
    def point(t, side, h, inner=False):
        w, floor, d = frame(t)
        # Rake the stems and carry thickness across the transoms and the keel.
        xx=x+length*t-(.20 if t>0 else -.13)*abs(2*t)**3*(1-h)
        if inner: xx-=.084*(2*t)**5
        return (xx,y+side*w*(.929 if inner else 1),
                floor+d*h+((.105*(1-h)-.012*h) if inner else 0))

    verts=[]; faces=[]; tags=[]; smooth=[]
    n=len(SECTION); count=len(STATIONS)
    def face(ids,ink,rounding=False):
        faces.append(tuple(ids));tags.append(ink);smooth.append(rounding)
    for inner in (False,True):
        start=len(verts)
        for t,_ in STATIONS:
            verts.extend(point(t,s,h,inner) for s,h in SECTION)
        for j in range(count-1):
            for k in range(n-1):
                a=start+j*n+k
                ids=(a,a+1,a+1+n,a+n)
                face(ids[::-1] if inner else ids,inside if inner else paint,True)
        for j in (0,count-1):
            ids=tuple(start+j*n+k for k in range(n))
            # Shared short top edge closes the flat face across each end.
            face(ids[::-1] if ((j==0) != inner) else ids,inside if inner else paint)
    offset=n*count
    outline=[j*n for j in range(count)]+[j*n+n-1 for j in reversed(range(count))]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        face((a,b,b+offset,a+offset),timber)
    # Consistency check on the actual drafted geometry, before any cosmetic fittings.
    edges=Counter(); directions=Counter()
    for ids in faces:
        for a,b in zip(ids,ids[1:]+ids[:1]):
            edges[tuple(sorted((a,b)))]+=1
            directions[(a,b)]+=1
    assert all(num==2 for num in edges.values())
    assert all(directions[a,b]==directions[b,a] for a,b in edges)
    begin=len(p.faces)
    p.geom(verts,faces,paint)
    for i,(ink,soft) in enumerate(zip(tags,smooth),begin):
        p.ids[i]=p.slots.setdefault(ink,len(p.slots));p.smooth[i]=soft

    for side in (-1,1):
        gunwale=[point(t,side,1) for t,_ in STATIONS]
        sweep(p,gunwale,.033,EDGING)
        sweep(p,[point(t,.969*side,.78) for t,_ in STATIONS],.018,paint)
    sweep(p,[point(t,0,0) for t,_ in STATIONS],.028,EDGING)
    for t in (-.50,.50):
        rod(p,point(t,-1,1),point(t,1,1),.033,EDGING,n=10)
        # Stem and sternpost carry the keel shoe up to the rail across each end.
        a=point(t,0,0);b=point(t,0,1)
        sweep(p,[a,tuple((Vector(a)+Vector(b))*.5),b],.025,EDGING)


    if covered:
        # A continuous peaked canvas with closed hems. Tie-downs below the rub rail.
        rings=[]
        for t,_ in STATIONS[1:-1]:
            l=point(t,-.985,1); r=point(t,.985,1)
            h=depth*.33*(1-abs(2*t)**1.6)
            xx=l[0];zz=l[2]+.028;ww=(r[1]-l[1])/2
            rings.append([(xx,y+ww*v,zz+h*k) for v,k in
                          [(-1,0),(-.58,.64),(0,1),(.58,.64),(1,0),(1,-.08),(-1,-.08)]][::-1])
        loft(p,rings,cloth)
        for t in (-.38,-.20,.0,.20,.37):
            for side in (-1,1):
                rod(p,point(t,side,1),point(t,.973*side,.78),.012,timber,n=6)
    else:
        # Rising floorboards, spaced so the bilge still reads as a hollow space.
        for side in (-2,-1,0,1,2):
            t0=-.39+abs(side)*.031;t1=.386-abs(side)*.042
            yv=side*beam*.077
            ts=[t0,-.19,0,.19,t1]
            for a,b in zip(ts,ts[1:]):
                def end(t):
                    _,floor,d=frame(t)
                    return (x+t*length,y+yv,floor+.13+d*(.18+.027*abs(side)))
                box_at_angle(p,end(a),end(b),beam*.066,.045,timber)
        for t in (-.425,-.275,-.115,.06,.245,.378):
            pts=[point(t,s*.994,h,True) for s,h in SECTION]
            sweep(p,[(a,b,c+.018) for a,b,c in pts],.026,timber)
        for t in (-.315,-.135,.052,.25):
            w,floor,d=frame(t)
            box(p,x+t*length,y,floor+d*.74,.245,2*w*.891,.078,timber)
        for side in (-1,1):
            t=.07
            w,fl,d=frame(t)
            yy=y+side*beam*.18
            # Oars lie on the thwarts; a shaped blade tapers into each loom.
            h=fl+d*.74+.078
            rod(p,(x-length*.295,yy,h),(x+length*.20,yy,h+.013),.027,timber,n=8)
            rings=[]
            for u,ww,th in ((.17,.021,.021),(.22,.058,.019),(.26,.093,.014),(.323,.071,.014),(.337,.035,.014)):
                rings.append([(x+length*u,yy+ww*cos(tau*j/8),h+.013+th*sin(tau*j/8)) for j in range(8)])
            loft(p,rings,timber,True)
    return len(verts),len(faces)


def sling(p,xyz,length,beam,bottom,depth,iron,timber,top,spacing):
    x,y,z=xyz
    for t in (-spacing,spacing):
        xx=x+t*length; w=interp(STATIONS,t)*beam*.5
        lift=(xx,y,top)
        for sign in (-1,1):
            at=(xx,y+sign*.90*w,z+bottom+depth*.93)
            rod(p,at,lift,.018,iron,n=6)
            rod(p,(xx-.09,at[1],at[2]),(xx+.09,at[1],at[2]),.041,timber,n=7)


def davits(p,xyz,length,beam,bottom,depth,base_z,house,metal,dark,wood):
    x,y,z=xyz
    sign=1 if y>0 else -1
    inboard=y-sign*(beam*.5+.38)
    high=z+depth+1.24
    for t in (-.29,.29):
        xx=x+t*length
        box(p,xx,inboard,base_z+.06,.37,.36,.13,house)
        pipe(p,[(xx,inboard,base_z+.08),(xx,inboard,high-.60),
                (xx,inboard+sign*.16,high-.22),(xx,y-sign*.23,high),(xx,y,high)],.078,metal,8)
        rod(p,(xx,y,high),(xx,y,z+bottom+depth+ .55),.021,dark,n=6)
    sling(p,xyz,length,beam,bottom,depth,dark,wood,z+bottom+depth+.55,.29)


def rack(p,x,y,z,length,beam,bottom,depth,base_z,metal,timber):
    for t in (-.245,.245):
        xx=x+t*length
        w=interp(STATIONS,t)*beam*.5
        hub=z+bottom-.03
        box(p,xx,y,base_z+.065,.28,2*w+.15,.13,metal)
        for s in (-1,1):
            yy=y+s*w*.74
            rod(p,(xx,yy,base_z+.10),(xx,yy,hub+.32*depth),.086,metal,n=8)
            box_at_angle(p,(xx,y+s*.18*w,hub+.041),(xx,y+s*.79*w,hub+.41*depth),.225,.095,timber)


def display_bank(p,s,x,z,heading,japanese):
    from fleet_exteriors import DARK, EDGE
    c=cos(heading);sn=sin(heading)
    def pt(a,b,h):return (x+a*c-b*sn,a*sn+b*c,z+h)
    rod(p,pt(0,0,0),pt(0,0,.27),1.14,s.hull,n=32)
    rod(p,pt(0,0,.25),pt(0,0,.49),.94,EDGE,n=32)
    ys=[-.825,-.275,.275,.825]
    for y in ys:
        # Stepped end rims and shallow blind recesses, solely exterior scale-model detail.
        rings=[]
        for a,r in ((-2.12,.245),(-2.05,.263),(1.93,.263),(1.96,.29),(2.16,.29),(2.16,.218),(2.03,.213)):
            rings.append([pt(a,y+r*cos(tau*j/20),.81+r*sin(tau*j/20)) for j in range(20)])
        st=len(p.faces);loft(p,rings,s.house,True)
        for k in range(st+5*20,st+6*20):
            p.ids[k]=p.slots.setdefault(DARK,len(p.slots))
        p.ids[-1]=p.slots[DARK]
    def hood(outline,width,ink):
        rings=[[pt(a,b,h) for a,h in outline] for b in (-width/2,width/2)]
        loft(p,rings,ink)
    for a in (-1.12,.70):
        hood([(a-.12,.47),(a+.12,.47),(a+.12,.71),(a-.12,.71)],2.25,s.hull)
    if japanese:
        hood([(-1.70,.88),(-1.72,1.27),(-1.36,1.54),(.67,1.53),(1.06,1.30),(1.06,.88)],2.19,s.house)
        for b in (-1.102,1.102):
            pipe(p,[pt(-1.42,b,1.29),pt(.76,b,1.29)],.027,EDGE,7)
    else:
        hood([(-.89,.94),(-.89,1.20),(-.72,1.32),(-.22,1.32),(-.12,1.13),(-.12,.94)],.68,s.house)

