"""Exterior picture models for the Midway fleet cut. All geometry is in ship-local coordinates."""
from dataclasses import dataclass
from math import cos, sin, tau, pi
from forms import (MeshPart, box, clipped, interp, loft, material, oval, pipe, rail, rod, sheet, slab)

STEEL='Fleet | blue-grey hull'
GREY='Fleet | haze-grey verticals'
DECK='Fleet | non-skid deck blue'
JH='Haruna | steel'
JG='Haruna | upperworks'
JD='Haruna | linoleum'
EDGE='Haruna | edge'
DARK='Haruna | shadow'
GLASS='Haruna | glass'
CANVAS='Haruna | canvas'

@dataclass(frozen=True)
class Vessel:
    title: str
    length: float
    beam: float
    aft: float
    bow: float
    step: float
    hull: str
    house: str
    deck: str

KAGERO=Vessel('Kagero class',118.5,10.8,3.30,5.75,.145,JH,JG,JD)
SIMS=Vessel('Sims class',106.15,11.0,3.32,5.72,.105,STEEL,GREY,DECK)
CRUISER=Vessel('Northampton class',182.96,20.14,5.40,8.8,-.14,STEEL,GREY,DECK)

def palette():
    material(STEEL,(.090,.130,.163),.68,.28,(.08,.23,.51))
    material(GREY,(.221,.270,.294),.70,.24,(.14,.37,.75))
    material(DECK,(.089,.115,.122),.83,.13,(.29,.85,.38))
    material('Fleet | dungarees',(.072,.131,.166),.91,.02)
    material('Fleet | chambray',(.167,.257,.296),.91,.02)
    material('Fleet | kapok',(.244,.228,.144),.93,.01)
    material('Fleet | skin',(.50,.306,.185),.82,.02)

def breadth(s,x):
    return s.beam*.5*interp([(-.5,.13),(-.491,.35),(-.468,.54),(-.42,.76),(-.31,.94),(-.14,1),(.075,1),(.21,.946),(.32,.79),(.405,.52),(.467,.22),(.495,.035),(.5,.008)],x/s.length)

def sheer(s,x):
    t=x/s.length
    base=s.aft+.85*(max(t,0)*2)**2
    return base+interp([(s.step-.027,0),(s.step,s.bow-s.aft-.22),(.50,s.bow-s.aft+.38)],t)

def raked_x(s,x,level):
    t=x/s.length
    stem=max(0,(t-.31)/.19)**2
    stern=max(0,(-t-.32)/.18)**2
    return x-(.027*stem-.015*stern)*s.length*level

def shell(p,s):
    ts=sorted(set([-.5,-.491,-.468,-.42,-.31,-.14,.075,.21,.32,.405,.467,.495,.5,s.step,s.step-.027]+[i/100 for i in range(-49,50,2)]))
    xs=[t*s.length for t in ts]
    for side in (-1,1):
        for a,b,mat in [((.055,-.40),(.61,-.35),'Haruna | bottom'),((.61,-.35),(.94,-.12),'Haruna | bottom'),((.94,-.12),(.974,.018),'Haruna | boot'),((.974,.018),(1,None),s.hull)]:
            verts=[]
            for x in xs:
                w=breadth(s,x)
                for k,z in (a,b):
                    h=sheer(s,x) if z is None else z*min(s.beam,w*2+1.3)
                    low=0 if z is None else 1-h/(sheer(s,x)+.1)
                    verts.append((raked_x(s,x,low),w*k*side,h))
            faces=[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)]
            p.geom(verts,faces if side>0 else [v[::-1] for v in faces],mat,True)
        edge=[(x,side*breadth(s,x),sheer(s,x)) for x in xs]
        rail(p,[(x,y*.98,z+.02) for x,y,z in edge if abs(y)>.45],.88,2.15)
        pipe(p,edge,.062,EDGE,6)
        for layer in (.86,1.57):
            pts=[(raked_x(s,x,1-layer/(sheer(s,x)+.1)),side*breadth(s,x)*(.977+.019*layer/sheer(s,x)),layer) for x in xs]
            pipe(p,pts,.035,s.hull,5)
        for i in range(int(-s.length*.45),int(s.length*.46),3):
            x=i+.27
            if abs(x/s.length-s.step)<.03: continue
            y=side*(breadth(s,x)-.015)
            z=sheer(s,x)-.81
            rod(p,(x,y-side*.05,z),(x,y+side*.038,z),.16,EDGE,n=10)
            rod(p,(x,y+side*.037,z),(x,y+side*.061,z),.111,DARK,n=10)
    for a,b in zip(xs,xs[1:]):
        sheet(p,[(a,-breadth(s,a),sheer(s,a)),(b,-breadth(s,b),sheer(s,b)),(b,breadth(s,b),sheer(s,b)),(a,breadth(s,a),sheer(s,a))],s.deck)
        def keel(x,side):
            h=-.40*min(s.beam,breadth(s,x)*2+1.3)
            return (raked_x(s,x,1-h/(sheer(s,x)+.1)),side*breadth(s,x)*.055,h)
        sheet(p,[keel(a,-1),keel(b,-1),keel(b,1),keel(a,1)],'Haruna | bottom')
    for x in (xs[0],xs[-1]):
        w=breadth(s,x);edge=[]
        for side in (-1,1):
            row=[]
            for k,h in [(1,sheer(s,x)),(.974,.018*min(s.beam,2*w+1.3)),(.94,-.12*min(s.beam,2*w+1.3)),(.61,-.35*min(s.beam,2*w+1.3)),(.055,-.40*min(s.beam,2*w+1.3))]:
                shift=0 if k==1 else 1-h/(sheer(s,x)+.1)
                row.append((raked_x(s,x,shift),side*w*k,h))
            edge.extend(row if side<0 else row[::-1])
        sheet(p,edge,s.hull)
    for t in (-.44,-.38,.32,.395,.445):
        x=t*s.length;h=sheer(s,x);y=breadth(s,x)*.66
        for side in (-1,1):
            box(p,x,side*y,h+.11,1.67,.73,.20,s.house)
            for dx in (-.45,.45):
                rod(p,(x+dx,side*y,h+.1),(x+dx,side*y,h+.56),.17,s.hull,n=10)
                rod(p,(x+dx,side*y,h+.49),(x+dx,side*y,h+.61),.22,EDGE,n=12)
    for side in (-1,1):
        for k in range(15):
            x=(.36+.0055*k)*s.length
            oval(p,x,side*(.19+.011*k)*breadth(s,x),sheer(s,x)+.08,.25,.107,.07,DARK,8,4)

def house(p,s,x,z,l,b,h,glazing=False):
    cut=min(l,b)*.17
    rim=clipped(x,0,l,b,cut)
    slab(p,rim,z,z+h,s.house)
    slab(p,clipped(x,0,l+.30,b+.34,cut),z+h,z+h+.16,EDGE)
    if glazing:
        for side in (-1,1):
            for i in range(max(2,int(l*.6))):
                n=max(2,int(l*.6))
                xx=x+(i-(n-1)/2)*(l-2*cut)/n
                box(p,xx,side*(b*.5+.03),z+h*.64,(l-2*cut)/n*.79,.065,min(.65,h*.4),GLASS)
            for i in range(max(2,int(b*.62))):
                n=max(2,int(b*.62));yy=(i-(n-1)/2)*(b-2*cut)/n
                box(p,x+side*(l*.5+.03),yy,z+h*.64,.065,(b-2*cut)/n*.76,min(.65,h*.4),GLASS)
    else:
        for sign in (-1,1):
            box(p,x+l*.22,sign*(b/2+.035),z+h*.45,.63,.09,min(1.53,h*.8),EDGE)
            box(p,x-l*.16,sign*(b/2+.032),z+h*.57,1.13,.067,.63,DARK)
            for j in range(5):box(p,x-l*.16,sign*(b/2+.076),z+h*.57-.25+j*.12,1.07,.05,.033,EDGE)
    return z+h+.16

def gallery(p,x,z,l,b,solid=False):
    xy=clipped(x,0,l,b,min(l,b)*.20)
    slab(p,xy,z-.13,z+.11,EDGE);pts=[(a,y,z+.11) for a,y in xy+[xy[0]]]
    rail(p,pts,.90,1.58)
    if solid:
        for a,b in zip(pts,pts[1:]):sheet(p,[a,b,(b[0],b[1],z+.83),(a[0],a[1],z+.83)],CANVAS)

def funnel(p,s,x,bottom,top,rx,ry,lean):
    def ring(h,a,b,shift):
        return [(x+shift+a*cos(tau*k/32),b*sin(tau*k/32),h) for k in range(32)]
    rows=[ring(bottom,rx*1.10,ry*1.06,0),ring(bottom+1.1,rx,ry,0),ring(top-1.3,rx*.89,ry*.93,lean),ring(top-.37,rx*.9,ry*.94,lean)]
    loft(p,rows,s.house,True,False);loft(p,[rows[-1],ring(top,rx*.94,ry*.98,lean),ring(top+.06,rx*.82,ry*.85,lean),ring(top-.63,rx*.82,ry*.85,lean)],DARK,True,False)
    sheet(p,ring(top-.63,rx*.82,ry*.85,lean),DARK)
    for n in (.21,.48,.72):
        a=ring(bottom+(top-bottom)*n,rx*(1.01-.09*n),ry*(1.016-.05*n),lean*n);pipe(p,a+a[:1],.059,EDGE,6)
    for y in (-.56,0,.56):
        half=rx*.80*(1-y*y)**.5
        pipe(p,[(x+lean-half,y*ry,top),(x+lean,y*ry,top+.27),(x+lean+half,y*ry,top)],.060,EDGE,6)
    for sign in (-1,1):
        pipe(p,[(x+.2,sign*ry, bottom),(x+lean+.2,sign*ry*.95,top-.55)],.09,s.house)

def mast(p,s,x,base,high,spread,tripod=False):
    apex=(x-.77,0,high)
    rod(p,(x,0,base),apex,.205 if tripod else .16,s.house,.053,10)
    for sign in (-1,1):
        rod(p,(x-3.3,sign*spread,base),(x-.45,0,high*.79),.217 if tripod else .104,s.house,.086,9)
        rod(p,(x,sign*spread*1.44,base),(x-.66,0,high*.89),.028,DARK,n=5)
    for k,w in ((.59,spread*2.50),(.79,spread*2.17),(.92,spread*1.16)):
        z=base+(high-base)*k
        rod(p,(x-.6,-w,z),(x-.6,w,z),.09,EDGE,.065,8)
        for sign in (-1,1):rod(p,(x-.6,0,z+1.32),(x-.6,sign*w,z),.034,DARK,n=5)
    if tripod:
        rod(p,(x-.6,0,high-3.4),(x-.6,0,high-2.3),1.22,s.house,n=16)
        for y in (-1,1):rod(p,(x-.6,y,high-2.8),(x-.6,1.5*y,high-2.8),.22,DARK,n=9)
    return apex

def turret(p,s,x,z,b,barrels,heading=0,raised=0):
    """Sculpt the visible shield, blast bags and barrel silhouette as one exterior."""
    ax,ay=cos(heading),sin(heading)
    def xyz(u,v,h):return (x+ax*u-ay*v,ay*u+ax*v,z+raised+h)
    if raised:
        house(p,s,x,z,b*1.56,b*1.19,raised)
    rod(p,xyz(0,0,-.08),xyz(0,0,.55),b*.44,s.hull,n=32)
    rows=[]
    for h,l,w,off in [(.35,1.07,1,0),(.90,1.16,1,.015),(b*.49+.32,.98,.87,-.057),(b*.49+.48,.91,.81,-.066)]:
        rows.append([xyz(a+off*b,v,h) for a,v in clipped(0,0,b*l,b*w,b*.145)])
    loft(p,rows,s.house)
    tips=[]
    for j in range(barrels):
        v=(j-(barrels-1)/2)*b*(.22 if barrels==3 else .27)
        h=b*.28+.44
        oval(p,*xyz(b*.51,v,h),b*.143,b*.09,b*.089,CANVAS,14,6)
        rod(p,xyz(b*.53,v,h),xyz(b*1.02,v,h+b*.08),b*.047,s.hull,b*.04,12)
        tip=xyz(b*1.77,v,h+b*.21)
        rod(p,xyz(b*1.02,v,h+b*.08),tip,b*.04,s.hull,b*.026,12);tips.append(tip)
    for v in (-.27,.27):box(p,*xyz(-.05*b,v*b,b*.49+.53),b*.24,b*.14,.12,EDGE)
    return tips

def light_mount(p,s,x,y,z,heading):
    ax,ay=cos(heading),sin(heading)
    rod(p,(x,y,z),(x,y,z+.36),.48,s.house,n=18)
    rod(p,(x,y,z+.3),(x,y,z+.92),.15,s.hull,n=10)
    tips=[]
    for v in ((0,) if s is SIMS else (-.17,.17)):
        a=(x-ay*v,y+ax*v,z+.84);b=(a[0]+ax*1.84,a[1]+ay*1.84,z+2.20)
        rod(p,a,b,.058,DARK,.033,8);tips.append(b)
    for sign in (-1,1):
        box(p,x-ay*.33*sign,y+ax*.33*sign,z+.78,.43,.26,.41,s.house)
    for side in ((0,) if s is SIMS else (-1,1)):
        # Shield cheeks, seat pans and a helmeted deck figure give the open fitting scale.
        def point(u,v,h):return (x+ax*u-ay*v,y+ay*u+ax*v,z+h)
        for vv in ((-.32,.32) if side==0 else (side*.57,)):
            panel=[point(.43,vv-.15,.60),point(.46,vv+.16,.60),point(.35,vv+.19,1.55),point(.32,vv-.16,1.67)]
            sheet(p,panel,s.house)
        def limb(a,b,r,r2,paint):
            rod(p,point(*a),point(*b),r,paint,r2,10)
        yseat=side*.61
        rod(p,point(0,0,.40),point(-.69,yseat,.65),.072,s.house,n=8)
        box(p,*point(-.69,yseat,.69),.35,.36,.09,s.house)
        def outline(rows,paint):
            loft(p,[[point(u+rx*cos(tau*i/14),yseat+ry*sin(tau*i/14),h) for i in range(14)] for h,rx,ry,u in rows],paint,True)
        outline([(.74,.12,.162,-.72),(.85,.14,.165,-.71),(1.04,.142,.18,-.66),(1.22,.138,.223,-.62),(1.32,.095,.149,-.59)],'Fleet | chambray')
        outline([(.90,.151,.176,-.70),(1.03,.167,.192,-.67),(1.22,.161,.226,-.62),(1.29,.118,.172,-.59)],'Fleet | kapok')
        for shoulder in (-1,1):
            v=yseat+shoulder*.154
            limb((-.62,v,1.21),(-.45,v+shoulder*.056,1.035),.079,.062,'Fleet | chambray')
            limb((-.45,v+shoulder*.056,1.035),(-.24,v-shoulder*.063,1.07),.06,.046,'Fleet | chambray')
            oval(p,*point(-.207,v-shoulder*.068,1.076),.072,.051,.05,'Fleet | skin',12,6)
            u=-.70+shoulder*.083
            limb((u,yseat+shoulder*.087,.81),(u+.17,yseat+shoulder*.107,.48),.099,.078,'Fleet | dungarees')
            limb((u+.17,yseat+shoulder*.107,.49),(u+.08,yseat+shoulder*.144,.165),.077,.058,'Fleet | dungarees')
            oval(p,*point(u+.124,yseat+shoulder*.144,.095),.129,.073,.076,DARK,14,6)
        limb((-.59,yseat,1.28),(-.577,yseat,1.407),.075,.072,'Fleet | skin')
        outline([(1.345,.068,.067,-.561),(1.386,.094,.084,-.569),(1.478,.106,.088,-.58),(1.56,.103,.091,-.59),(1.61,.074,.07,-.594)],'Fleet | skin')
        oval(p,*point(-.472,yseat,1.463),.037,.028,.039,'Fleet | skin',12,6)
        for k in (-1,1):
            oval(p,*point(-.566,yseat+k*.085,1.46),.026,.024,.040,'Fleet | skin',10,5)
            oval(p,*point(-.485,yseat+k*.042,1.493),.009,.014,.008,DARK,8,4)
        outline([(1.532,.148,.125,-.587),(1.552,.151,.129,-.587),(1.565,.124,.114,-.587),(1.625,.117,.108,-.594),(1.68,.075,.074,-.602),(1.688,.012,.012,-.602)],s.hull)
        oval(p,*point(-.32,yseat,1.03),.17,.083,.084,DARK,14,6)
    return tips

def boat(p,s,x,y,z,length,beam):
    def ring(level,k):
        return [(x+length*.5*cos(tau*j/28), y+beam*.5*k*sin(tau*j/28)*(1-.18*cos(tau*j/28)), z+level+.20*abs(cos(tau*j/28))**3) for j in range(28)]
    loft(p,[ring(-.48,.43),ring(-.20,.78),ring(.16,1),ring(.24,1.02),ring(.18,.88),ring(-.12,.63)],'Haruna | lifeboat',True,False)
    for v in (-.29,-.13,.04,.23):box(p,x+v*length,y,z+.13,.23,beam*(.84-abs(v)*.58),.10,CANVAS)
    sign=1 if y>0 else -1
    for u in (-.32,.32):
        a=x+u*length;pipe(p,[(a,y-sign*1.08,z-.55),(a,y-sign*1.08,z+1.7),(a,y-sign*.53,z+2.10),(a,y,z+2.1)],.09,s.house)
        rod(p,(a,y,z+2.10),(a,y,z+.24),.025,DARK,n=5)

def bank(p,s,x,z):
    rod(p,(x,0,z),(x,0,z+.56),1.05,s.hull,n=20)
    for j in range(4):
        y=(j-1.5)*.53
        rod(p,(x-2.32,y,z+.84),(x+2.32,y,z+.84),.28,s.house,n=12)
        rod(p,(x+2.32,y,z+.84),(x+2.34,y,z+.84),.223,DARK,n=12)
    box(p,x-.33,0,z+1.22,2.25,2.2,.52,s.house)

def crane(p,s,x,y,z,side):
    a=(x,y,z);b=(x-7,y+side*4,z+6.4)
    rod(p,(x,y,z-1.0),(x,y,z+2.5),.28,s.house,n=12)
    for dy in (-.34,.34):
        rod(p,(x,y+dy,z), (b[0],b[1]+dy*.34,b[2]),.128,EDGE,.07,8)
        rod(p,(x,y+dy,z+2.3),b,.036,DARK,n=5)
    rod(p,b,(b[0],b[1],b[2]-2.2),.026,DARK,n=5)

def build(col,s):
    p=MeshPart(col,s.title+' | shell, deckhouses and equipment')
    shell(p,s);cr=s is CRUISER;jp=s is KAGERO
    bx=28 if cr else (22 if jp else 17)
    b=11.1 if cr else 6.2
    base=sheer(s,bx)-.12
    z=house(p,s,bx-1.2,base,24 if cr else 12.5,b*1.17,3.20 if cr else 2.22)
    z=house(p,s,bx,z,14.8 if cr else 7.95,b*.91,2.89 if cr else 2.12)
    gallery(p,bx+.35,z,15.2 if cr else 8.9,b*1.21,not cr)
    z=house(p,s,bx+.7,z+.12,9.9 if cr else 5.40,b*.78,2.13 if cr else 1.58,True)
    gallery(p,bx+.55,z,10.9 if cr else 6.05,b*.91)
    rod(p,(bx+1,0,z+.15),(bx+1,0,z+1.45),1.12 if cr else .67,s.house,n=18)
    rod(p,(bx+1,-b*.27,z+1.36),(bx+1,b*.27,z+1.36),.25,EDGE,n=12)
    aft=house(p,s,-s.length*.205,s.aft-.12,21 if cr else 12.8,9.9 if cr else 5.75,3.48 if cr else 2.10)
    gallery(p,-s.length*.205,aft,12.2 if cr else 7.3,9.9 if cr else 5.75)
    if cr:
        hangar=house(p,s,-4.5,s.aft,37,14.2,6.20)
        for side in (-1,1):
            for j in range(11):box(p,-10+j*1.4,side*7.16,9.0,.85,.1,3.37,DARK)
            boat(p,s,-8,side*5.45,hangar+.78,9.1,2.02)
            crane(p,s,-20,side*5.7,hangar,side)
            box(p,2.8,side*6.30,hangar+.77,9.8,.76,.61,EDGE)
        funnel(p,s,11,hangar,21.7,3.45,2.62,-1.23)
        funnel(p,s,-12,hangar,23.5,3.04,2.47,-1.41)
        house(p,s,-31,aft,8.9,7.6,2.70,True)
        for bx_,base_,high_,rad in [(25,z,36.8,3.1),(-34,aft+2.8,28.8,2.40)]:
            for zz,ww in [(high_-9.0,rad*2.2),(high_-6.8,rad*1.62)]:
                gallery(p,bx_-.35,zz,ww*.92,ww)
                house(p,s,bx_-.40,zz+.16,ww*.66,ww*.62,1.25,True)
            for dy in (-1,1):
                rod(p,(bx_-4.9,dy*rad*1.48,base_-.25),(bx_-.7,dy*.40,high_-4.2),.22,s.house,.092,9)
        for xx in (-4,14):
            for side in (-1,1):
                x=xx;y=side*5.08
                rod(p,(x,y,hangar+.1),(x,y,hangar+1.54),.22,s.house,n=12)
                oval(p,x,y,hangar+1.70,.49,.46,.38,EDGE,14,7)
        ma=mast(p,s,25,z,36.8,3.18,True);mb=mast(p,s,-34,aft+2.8,28.8,2.65,True)
        turret(p,s,61,sheer(s,61),8.61,3)
        mu=turret(p,s,45.7,sheer(s,45.7),8.61,3,.025,3.65)
        turret(p,s,-59.5,sheer(s,-59.5),8.61,3,pi)
        # Keep the hangar roof, aircraft handling rails and cranes unobstructed.
        # Use the exposed shoulders of the two deckhouses, below their upper galleries.
        forward_roof=base+3.20+.16
        for side in (-1,1):
            aa=light_mount(p,s,17.6,side*3.95,forward_roof,.98*side)
            light_mount(p,s,-45.3,side*2.62,aft,1.26*side)
    else:
        zmid=house(p,s,.45,s.aft-.20,22 if jp else 15.8,6.0 if jp else 6.6,1.59)
        if jp:
            funnel(p,s,9.0,zmid,15.65,2.65,1.73,-1.03)
            funnel(p,s,-7.55,zmid,13.8,1.86,1.46,-.63)
            bank(p,s,.09,zmid);bank(p,s,-16.25,s.aft)
        else:
            funnel(p,s,2.0,zmid,17.1,3.04,1.89,-1.65)
            bank(p,s,-9.5,s.aft+.1);bank(p,s,-16.5,s.aft+.1)
        for side in (-1,1):
            boat(p,s,1.25 if jp else -1.2,side*(s.beam*.373),zmid+.78,6.5,1.61)
            # Small projecting wings share the deckhouse roof datum and have a visible underside.
            station=-4.45 if jp else 5.9
            outline=clipped(station,side*3.05,3.0,2.15,.38)
            slab(p,outline,zmid-.10,zmid+.10,EDGE)
            for dx in (-.88,.88):
                rod(p,(station+dx,side*2.93,zmid-.92),(station+dx,side*3.93,zmid-.10),.082,s.house)
            light_mount(p,s,station,side*3.15,zmid+.10,1.28*side)
        ma=mast(p,s,bx-3.3,base+2.4,23.1 if jp else 25.5,1.78)
        mb=mast(p,s,-20.6,s.aft+1.8,15.75 if jp else 13.4,1.38)
        mu=turret(p,s,s.length*.326,sheer(s,s.length*.326),4.2,2 if jp else 1,-.38 if jp else 0.)
        if not jp:turret(p,s,s.length*.237,sheer(s,s.length*.237),3.85,1,0,2.10)
        turret(p,s,-s.length*.268,s.aft,4.06,2 if jp else 1,pi,2.06)
        turret(p,s,-s.length*.390,s.aft,4.06,2 if jp else 1,pi)
        if jp:
            aa=[]
        else:
            for side in (1,-1):
                aa=light_mount(p,s,-s.length*.205+2.03,side*1.34,aft+.11,1.13*side)
    for delta in (-.20,.20):
        pipe(p,[(ma[0],delta*.5,ma[2]-.65),((ma[0]+mb[0])*.5,delta,(ma[2]+mb[2])*.5-1.47),(mb[0],delta,mb[2]-.63)],.032,DARK,5)
    for side in (-1,1):
        for t in (-.39,-.31,.39):
            x=t*s.length;y=breadth(s,x)*side*.68
            box(p,x,y,sheer(s,x)+.16,1.16,.75,.3,s.house)
    for x in (bx-3.0,-s.length*.20):
        y=- (b*.59 if x>0 else (5.05 if cr else 2.98))
        z0=sheer(s,x)+.1;top=z0+(3.15 if cr else 2.16)
        for dx in (-.25,.25):rod(p,(x+dx,y,z0),(x+dx-.64,y,top),.035,EDGE,n=6)
        for j in range(8):
            t=j/7;xx=x-.64*t;zz=z0+(top-z0)*t
            rod(p,(xx-.25,y-.06,zz),(xx+.25,y-.06,zz),.034,EDGE,n=6)
    mesh=p.finish()
    return mesh,mu,aa
