"""Haruna exterior for the Midway scene. Positions of deck fittings are approximate."""
from math import cos, sin, pi, tau
from forms import (MeshPart, box, clipped, interp, loft, material, oval, pipe, rail,
                   rod, sheet, slab)


def palette():
    for n,col,rough,metal in [
        ('steel',(.175,.205,.227),.63,.38),('upperworks',(.235,.259,.268),.59,.31),
        ('edge',(.30,.315,.32),.53,.37),('shadow',(.065,.079,.085),.74,.16),
        ('glass',(.04,.101,.122),.25,.48),('wood',(.34,.264,.176),.77,.1),
        ('board joint',(.197,.154,.105),.81,.05),('boot',(.043,.056,.057),.65,.31),
        ('bottom',(.234,.070,.047),.83,.17),('linoleum',(.245,.122,.072),.77,.16),('canvas',(.52,.47,.367),.92,.03),
        ('lifeboat',(.43,.35,.23),.78,.1),('brass',(.34,.25,.112),.49,.53)]:
        material('Haruna | '+n,col,rough,metal)


S='Haruna | steel';U='Haruna | upperworks';E='Haruna | edge';D='Haruna | shadow'
G='Haruna | glass';W='Haruna | wood';J='Haruna | board joint'
# Longitudinal sheer and half-breadth stations from stern towards stem.
BODY=[(-111,.22,4.9),(-109,2.8,5),(-104,6,5.05),(-95,9.5,5.2),
      (-80,12.9,5.35),(-59,14.5,5.55),(-32,15.25,5.7),(0,15.48,6.15),
      (27,15.35,6.4),(48,14.9,7.1),(68,13.30,8.1),(84,10.1,9.05),
      (99,5.7,9.85),(108,2.2,10.16),(111.25,.09,10.38)]
def width(x):return interp([(a,b) for a,b,c in BODY],x)
def height(x):return interp([(a,c) for a,b,c in BODY],x)


def hull(p):
    xs=sorted({v[0] for v in BODY}|{float(x) for x in range(-110,111,3)})
    # The waterline strake and rounded bilge follow the same longitudinal stations.
    stations=[(.018,-8.55),(.39,-8.42),(.69,-7.16),(.86,-5.1),(.954,-2.48),(.972,-.55),(.978,.48),(.99,2.05),(1,None)]
    def pt(x,j,side):
        k,z=stations[j];top=height(x)
        if z is None:z=top
        if z<0:z*=min(1,.30+width(x)*.12)
        return (x,width(x)*k*side,z)
    for side in (-1,1):
        for j in range(len(stations)-1):
            verts=[pt(x,k,side) for x in xs for k in (j,j+1)]
            faces=[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)]
            paint=['Haruna | bottom']*5+['Haruna | boot',S,S]
            p.geom(verts,faces if side>0 else [f[::-1] for f in faces],paint[j],True)
        for z in (.82,2.18):
            pipe(p,[(x,side*width(x)*(.984 if z<1 else .99),z) for x in xs],.055,E,5)
        for x in range(-97,101,3):
            for row in (0,1):
                if row and (x%3 or abs(x)<27):continue
                xx=x+row*1.13;zz=height(xx)-1.25-row*.95;yy=width(xx)*.998
                rod(p,(xx,side*(yy-.04),zz),(xx,side*(yy+.055),zz),.209,E,n=10)
                rod(p,(xx,side*(yy+.054),zz),(xx,side*(yy+.068),zz),.140,D,n=10)
        rail(p,[(x,side*(width(x)-.18),height(x)+.01) for x in xs if width(x)>.9],.88,2.4)
    for x in (xs[0],xs[-1]):
        sheet(p,[pt(x,j,1) for j in range(len(stations))]+[pt(x,j,-1) for j in reversed(range(len(stations)))],S)
    for a,b in zip(xs,xs[1:]):
        sheet(p,[pt(a,0,-1),pt(b,0,-1),pt(b,0,1),pt(a,0,1)],'Haruna | bottom')
        sheet(p,[(a,-width(a),height(a)),(b,-width(b),height(b)),(b,width(b),height(b)),(a,width(a),height(a))],W)
    for i in range(-31,32):
        y=i*.45;pts=[(x,y,height(x)+.013) for x in xs if abs(y)<width(x)-.29]
        for a,b in zip(pts,pts[1:]):
            sheet(p,[(a[0],y-.016,a[2]),(b[0],y-.016,b[2]),(b[0],y+.016,b[2]),(a[0],y+.016,a[2])],J)
    for x in (-106,-99,-87,82,91,102,106):
        for side in (-1,1):
            y=side*width(x)*.74;z=height(x)
            slab(p,clipped(x,y,2.7,1.13,.22),z,z+.10,E)
            for dx in (-.69,.69):
                rod(p,(x+dx,y,z),(x+dx,y,z+.53),.20,S,n=12)
                rod(p,(x+dx,y,z+.47),(x+dx,y,z+.58),.245,E,n=12)
    for side in (-1,1):
        p0=(103.5,side*2.1,height(103.5)+.27)
        pp=(92.5,side*3.7,height(92.5)+.20)
        pipe(p,[pp,p0],.13,D,8)
        for x in range(93,104):
            y=side*(3.7-(x-92.5)*.146)
            oval(p,x,y,height(x)+.31,.25,.16,.079,E,9,4)
    for x in (-95,-89,-83,80,86):
        for side in (-1,1):box(p,x,side*4,height(x)+.18,1.50,.92,.35,U)


def deckhouse(p,x,y,z,length,width_,h,windows=True):
    xy=clipped(x,y,length,width_,min(1.2,width_*.16,length*.12))
    slab(p,xy,z,z+h,U);slab(p,clipped(x,y,length+.29,width_+.28,.77 if min(length,width_)>4 else .25),z+h,z+h+.14,E)
    if windows:
        count=max(2,int((length-1.45)/1.22))
        for side in (-1,1):
            for i in range(count):
                xx=x+(i-(count-1)/2)*min(1.22,(length-1.45)/count)
                box(p,xx,y+side*(width_/2+.025),z+h*.66,.73,.065,min(h*.36,.66),G)
            for i in range(max(1,int(width_/1.48)-1)):
                yy=y+(i-(max(1,int(width_/1.48)-1)-1)/2)*1.23
                box(p,x+side*(length/2+.025),yy,z+h*.66,.075,.82,min(h*.36,.66),G)


def observation(p,x,z,l,w):
    xy=clipped(x,0,l,w,min(2.1,w*.2))
    slab(p,xy,z-.17,z+.06,E)
    rail(p,[(a,b,z+.07) for a,b in xy+[xy[0]]],.72,1.42)


def pagoda(p):
    # Asymmetric fore-and-aft overhangs, open levels, braces and enclosed bridge wings.
    core=[]
    for z,x,length,breadth in [(8.6,24,11.3,9.1),(15,24.3,9.2,8.4),(22.1,24.5,7.4,6.4),(28.6,24.7,5.2,4.9),(33.8,25.1,3.8,3.2)]:
        core.append([(a,b,z) for a,b in clipped(x,0,length,breadth,.85)])
    loft(p,core,S)
    for x,y in ((23.3,0),(29.8,-4.15),(29.8,4.15),(18.5,-3.7),(18.5,3.7)):
        rod(p,(x,y,7),(24.8,y*.31,33.9),.43,S,.26,12)
    levels=[(24.2,10.9,19.5,17.3),(24.9,14.0,16.4,19.5),(26.7,17.4,15.8,15.3),
            (24.4,20.9,13.5,16.4),(25.8,24.1,13.7,11.8),(25.8,27.55,11.7,9.35),
            (24.7,30.8,12.2,11.25),(26.25,33.9,10.2,8.45)]
    for i,(x,z,l,w) in enumerate(levels):
        # Forward-rounded lookout wings; the upper levels interlock around an exposed core.
        edge=[(-.51,-.28),(-.35,-.42),(-.13,-.42),(-.10,-.53),(.07,-.54),(.16,-.43),
              (.31,-.32),(.46,-.20),(.52,0),(.46,.20),(.31,.32),(.16,.43),(.07,.54),
              (-.10,.53),(-.13,.42),(-.35,.42),(-.51,.28)]
        outline=[(x+u*l,v*w) for u,v in edge]
        slab(p,outline,z-.22,z,E)
        slab(p,[(x+(a-x)*.993,b*.991) for a,b in outline],z,z+.058,'Haruna | linoleum')
        pts=[(a,b,z+.06) for a,b in outline]
        if i in (0,2,4,5,7):
            # Solid weather screens around the forward arc, open rail on the rear gallery.
            for a,b in zip(pts[3:14],pts[4:15]):
                h=.74 if i!=4 else .96
                sheet(p,[a,b,(b[0],b[1],b[2]+h),(a[0],a[1],a[2]+h)],U)
                rod(p,(a[0],a[1],a[2]+h),(b[0],b[1],b[2]+h),.057,E,n=6)
            rail(p,pts[14:]+pts[:4],.75,1.39)
        else:rail(p,pts+pts[:1],.76,1.5)
        if i in (0,2,3):
            deckhouse(p,x-.62,0,z+.06,l*.63,w*.59,2.33,i!=0)
        elif i in (1,4,5,7):
            z0=z+.07
            rings=[[(x+dx+rx*cos(tau*k/32),ry*sin(tau*k/32),zz)
                    for k in range(32)] for zz,dx,rx,ry in
                   [(z0,.2,l*.29,w*.27),(z0+1.45,.44,l*.32,w*.28),(z0+1.82,.45,l*.31,w*.28)]]
            loft(p,rings,U,True)
            if i in (1,5,7):
                for k in range(-10,10):
                    a,b=tau*(k+.10)/32,tau*(k+.90)/32
                    def wp(ang,hh):return (x+.45+l*.323*cos(ang),w*.285*sin(ang),z0+hh)
                    sheet(p,[wp(a,1.05),wp(b,1.05),wp(b,1.50),wp(a,1.50)],G)
        if i<len(levels)-1:
            for side in (-1,1):
                for dx in (-1,1):
                    rod(p,(x+dx*l*.35,side*w*.33,z+.1),(x+dx*l*.24,side*w*.22,z+3.15),.147,S,n=8)
        if i in (3,6):
            for sign in (-1,1):
                rod(p,(x+1.1,sign*w*.37,z+.28),(x+1.1,sign*w*.37,z+.98),.36,S,n=12)
                rod(p,(x+.51,sign*w*.37,z+1.06),(x+1.75,sign*w*.37,z+1.18),.237,D,n=12)
    # Two exposed support knees carry the small rangefinder platform above the gallery.
    for side in (-1,1):
        for xx in (19.5,22.5):
            rod(p,(xx,side*3.35,30.75),(21.7,side*1.68,36.95),.26,U,n=10)
    rod(p,(21.7,0,36.46),(21.7,0,37.45),1.25,S,n=24)
    rod(p,(21.7,-5.12,37.32),(21.7,5.12,37.32),.50,E,n=16)
    for side in (-1,1):box(p,21.7,side*4.94,37.32,1.14,.78,1.01,S)
    rod(p,(23.1,0,37.0),(23.1,0,39.4),.11,S,.047,8)
    rod(p,(23.1,-1.7,38.1),(23.1,1.7,38.1),.061,S,n=7)


def light_gallery(p):
    for side in (-1,1):
        for x,top,offset in [(8.2,17.7,0),(-1.0,16.1,1.1),(-11.8,14.7,0)]:
            y=side*(5.75+offset)
            def corner(j,layer):
                k=[(-1,-1),(1,-1),(1,1),(-1,1)][j%4]
                return (x+k[0]*(1.62-.52*layer),y+k[1]*(1.36-.42*layer),10.35+layer*(top-10.35))
            for j in range(4):
                rod(p,corner(j,0),corner(j,1),.145,S,.105,8)
                for a in (0,.50):
                    rod(p,corner(j,a),corner(j+1,a+.50),.075,E,n=7)
                    rod(p,corner(j+1,a),corner(j,a+.50),.075,E,n=7)
            rod(p,(x,y,top-.12),(x,y,top+.10),1.67,E,n=26)
            pts=[(x+1.60*cos(tau*j/24),y+1.60*sin(tau*j/24),top+.1) for j in range(25)]
            rail(p,pts,.68,1.5)
            rod(p,(x,y,top+.1),(x,y,top+.65),.37,S,n=14)
            rod(p,(x,y-.42,top+.98),(x,y+.40,top+1.08),.53,U,n=22)
            rod(p,(x,y+side*.416,top+1.045),(x,y+side*.47,top+1.05),.43,G,n=22)


def funnel(p,x,top,lean):
    def ring(z,rx,ry,shift):
        return [(x+shift+rx*cos(tau*j/42),ry*sin(tau*j/42),z) for j in range(42)]
    rows=[ring(9,3.6,2.88,0),ring(11,3.5,2.53,0),ring(top-1.6,2.74,2.42,lean),ring(top-.42,2.79,2.47,lean)]
    loft(p,rows,S,True,False)
    loft(p,[rows[-1],ring(top,2.86,2.50,lean),ring(top+.12,2.62,2.28,lean),ring(top-.55,2.57,2.23,lean)],D,True,False)
    sheet(p,ring(top-.54,2.54,2.22,lean),D)
    for zz in (13.,16.,19.0,top-1.4):
        if zz>=top-.4:continue
        t=(zz-11)/(top-11);pts=ring(zz,3.51-.73*t,2.56-.1*t,lean*t);pipe(p,pts+pts[:1],.073,E,6)
    for v in (-1.55,-.78,0,.78,1.55):
        half=2.55*(max(0,1-(v/2.2)**2)**.5)
        pipe(p,[(x+lean-half,v,top),(x+lean,v,top+.43),(x+lean+half,v,top)],.065,E,6)
    for side in (-1,1):
        pts=[(x-.34,side*2.86,10),(x+lean-.34,side*2.56,top-.9)]
        pipe(p,pts,.097,U,8)


def boats(p):
    for x,y,l,w in [(-19,8.2,10.4,2.77),(-19,-8.2,10.4,2.77),(-3,9.5,8.7,2.42),(-3,-9.5,8.7,2.42)]:
        z=10.85
        for dx in (-2.1,2.1):box(p,x+dx,y,z-.49,.42,w*.87,1.16,S)
        rings=[]
        for h,k in ((-.43,.46),(-.18,.77),(.26,1.0),(.36,1.01),(.32,.86),(-.12,.53)):
            rings.append([(x+l*.50*cos(tau*j/32),y+w*.50*k*sin(tau*j/32)*(1-.20*cos(tau*j/32)),z+h) for j in range(32)])
        loft(p,rings,'Haruna | lifeboat',True,False)
        for dx in (-2.4,-1.23,0,1.20,2.35):
            box(p,x+dx,y,z+.23,.27,w*.81*max(.48,1-(2*dx/l)**2),.10,'Haruna | canvas')
        for dx in (-3.2,3.2):
            sign=1 if y>0 else -1
            pipe(p,[(x+dx,y-sign*1.85,9),(x+dx,y-sign*1.8,13.6),(x+dx,y-sign*.63,14.55),(x+dx,y,14.55)],.107,E,8)
            rod(p,(x+dx,y,14.55),(x+dx,y,z+.4),.026,D,n=5)


def turret(p,x,z,sign):
    base=height(x)-.29
    if z-base>1.1:
        skirt=clipped(x-sign*1.6,0,15.2,13.0,2.7)
        slab(p,skirt,base,z-.30,S)
        slab(p,skirt,z-.30,z-.12,E)
    rod(p,(x,0,base),(x,0,z+1.1),5.25,S,n=48)
    # Sloped exterior, segmented roof and projecting canvas mantlets.
    rings=[]
    for h,l,w,dx,corner in [(1,11.8,10.15,0,1.7),(2.0,12.15,10.46,.12,1.7),(4.35,10.2,9.17,-.65,1.43),(4.56,9.5,8.82,-.70,1.3)]:
        rings.append([(x+sign*(a+dx),b,z+h) for a,b in clipped(0,0,l,w,corner)])
    loft(p,rings,U,False)
    for y in (-2.,2.):
        oval(p,x+sign*5.32,y,z+2.77,1.05,.79,.70,'Haruna | canvas',18,8)
        a=(x+sign*5.55,y,z+2.74);b=(x+sign*10.1,y,z+2.98);c=(x+sign*16.55,y,z+3.32)
        rod(p,a,b,.51,S,.414,16);rod(p,b,c,.414,S,.307,16)
        rod(p,c,(c[0]+sign*.04,y,c[2]),.211,D,n=16)
    for y in (-2.73,2.73):
        box(p,x-sign*.82,y,z+4.60,2.0,1.18,.18,E)
        rail(p,[(x-sign*3.6,y,z+4.6),(x+sign*.3,y,z+4.6)],.39,1.40)


def aft(p):
    deckhouse(p,-28,0,9.2,13,10.5,4.1);observation(p,-28.6,13.4,12,12.8)
    deckhouse(p,-29.6,0,13.5,8.6,7.6,3.7);observation(p,-29.8,17.3,9.8,10.2)
    deckhouse(p,-29.7,0,17.4,5.2,5.3,2.2)
    for y in (-4.65,4.65):
        rod(p,(-33,y,9.7),(-22,0,29.7),.42,S,.16,12)
    rod(p,(-23,0,10),(-22,0,41.6),.39,S,.074,12)
    for z,w in [(25,12.9),(33.5,9.3),(39.7,4.7)]:
        rod(p,(-22,-w*.5,z),(-22,w*.5,z),.105,S,.071,8)
        for sign in (-1,1):
            rod(p,(-22,0,z+1.95),(-22,sign*w*.47,z),.041,D,n=5)
    for y in (-3.6,3.6):
        pipe(p,[(-73,y,9),(-22,0,39.7),(23.1,y*.18,39.2),(67,y,11)],.034,D,5)
        pipe(p,[(23.1,y*.32,38.4),(-22,y*.95,33.6),(-45,y,12)],.025,D,5)
    # Open aft handling boom.
    rod(p,(-33,0,12),(-42,5.8,19.6),.156,S,.092,10)
    pipe(p,[(-30,0,22.0),(-42,5.8,19.6),(-42,5.8,15)],.042,D,6)


def build(col):
    p=MeshPart(col,'Haruna | 1942 exterior')
    hull(p)
    slab(p,clipped(1.2,0,89,23.5,4.5),6,8.55,U)
    slab(p,clipped(1.2,0,89.6,24.1,4.6),8.50,8.78,W)
    for side in (-1,1):
        for x in (-31,-22.4,-12.6,-2.5,8.2,18.5,32.0):
            y=side*11.2
            oval(p,x,y,7.0,2.03,1.47,.98,S,20,7)
            rod(p,(x,y,7.05),(x+.70,side*15.10,7.27),.176,S,.13,10)
        rail(p,[(x,side*11.81,8.82) for x in (-37,-20,0,20,39)],.83,2.18)
    for x,z,l,w,h in [(4,8.7,25,11,2.0),(-15,8.7,16,10,1.7),(26,8.62,21,14.1,2.26)]:
        deckhouse(p,x,0,z,l,w,h)
    pagoda(p);light_gallery(p);funnel(p,6.9,22.6,-.8);funnel(p,-11.65,21.2,-.85);aft(p);boats(p)
    for x,z,sign in [(69,8.25,1),(48.4,10.34,1),(-46.3,8.6,-1),(-73.1,5.65,-1)]:
        turret(p,x,z,sign)
    for side in (-1,1):
        for x in (-35,13.2,37.2):
            z=10.13;y=side*9.8
            rod(p,(x,y,8.78),(x,y,z),1.8,U,n=24)
            for zz,r in ((z,2.28),(z+.09,2.31)):rod(p,(x,y,zz),(x,y,zz+.10),r,E,n=28)
            arc=[(x+2.16*cos(tau*j/26),y+2.16*sin(tau*j/26),z+.2) for j in range(27)]
            rail(p,arc,.71,1.6)
            oval(p,x,y,z+.74,.66,.54,.60,S,14,7)
    return p.finish()

