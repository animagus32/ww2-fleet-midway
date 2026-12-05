"""Exterior fittings, bridge, boats and separately editable parked aircraft."""
from ship import *


def ring(p,points,r,mat):
    pipe(p,points+[points[0]],r,mat)


def ladder(p,a,b,w=.57):
    a,b=Vector(a),Vector(b)
    v=Vector((0,w/2,0)) if abs(a.y-b.y)<.02 else Vector((w/2,0,0))
    for s in (-1,1):
        rod(p,a+s*v,b+s*v,.054,'Stanchion')
    count=max(2,int((b-a).length/.34))
    for i in range(count):
        pos=a.lerp(b,(i+.4)/count)
        rod(p,pos-v,pos+v,.042,'Stanchion')


def bridge(scene):
    col=collection(scene,'03  |  Port island, optics and signals')
    body=part(col,'12 • Bridge wings, deckhouse and windows')
    bags=part(col,'13 • Individually lashed bridge canvas')
    spar=part(col,'14 • Mast, signal yards, halyards and ensign')
    x,y=-4.4,14.55
    # A cantilever ties the island to the port gallery below.
    for xx in [x-4,x-.7,x+3.2]:
        box_at_angle(body,(xx,11.75,13.8),(xx,17.65,20.4),.55,.67,'Rolled plate')
    for z,l,w,ht in [(19.25,10.7,5.5,2.65),(21.75,8.95,4.45,2.40),(24.15,8.25,4.35,2.24),
                     (26.48,6.8,3.55,1.72)]:
        slab(body,clipped(x,y,l+.92,w+1.08,.8),z-.03,z+.2,'Pale steel')
        if z<20:
            slab(body,clipped(x-.5,y-.3,4.9,2.95,.65),z+.2,z+ht,'Shadow steel')
            for dx in [-4.2,-2.8,3.7,4.3]:
                for dy in [-1.8,1.8]:
                    rod(body,(x+dx,y+dy,z+.2),(x+dx*.94,y+dy*.92,z+ht),.16,'Rolled plate')
        elif z>26:
            slab(body,clipped(x-.43,y,4.8,2.71,.45),z+.2,z+ht-.58,'Shadow steel')
            for dx in [-2.65,2.65]:
                for dy in [-1.42,1.42]:
                    rod(body,(x+dx,y+dy,z+.2),(x+dx,y+dy,z+ht),.10,'Pale steel')
        else:
            slab(body,clipped(x,y,l,w,.65),z+.2,z+ht,'Hull grey')
        slab(body,clipped(x,y,l+.46,w+.52,.7),z+ht-.14,z+ht+.1,'Shadow steel')
    for z,l,w in [(23.15,8.94,4.48),(25.23,8.24,4.37)]:
        contour=clipped(x,y,l+.04,w+.04,.64)
        for a,b in zip(contour,contour[1:]+contour[:1]):
            a,b=Vector((*a,z)),Vector((*b,z))
            n=max(1,round((b-a).length/.71))
            for j in range(n):
                u=a.lerp(b,(j+.09)/n); v=a.lerp(b,(j+.91)/n)
                top=Vector((0,0,.64))
                sheet(body,[u,v,v+top,u+top],'Bridge glass')
    for z,l,w,height in [(22.46,9.0,4.51,1.34),(24.63,8.39,4.55,1.30),(26.76,6.94,3.70,.69)]:
        outline=clipped(x,y,l+.34,w+.35,.65)
        for a,b in zip(outline,outline[1:]+outline[:1]):
            a,b=Vector((*a,z)),Vector((*b,z))
            if (b-a).length<.75: continue
            axis=(b-a).normalized()
            n=round((b-a).length/.39)
            for j in range(n):
                c=a.lerp(b,(j+.5)/n)
                m='Canvas shadow' if rng.random()<.16 else 'Canvas'
                size=.92+rng.random()*.16
                across=Vector((axis.y,-axis.x,0))
                drift=rng.uniform(-.08,.08)
                levels=[]
                for hh,ww,depth in [(-.54,.73,.75),(-.44,1.0,.96),(-.13,1.04,1.04),
                                    (0,.94,.94),(.17,1.03,1.07),(.42,1.,.97),(.52,.77,.82)]:
                    center=c+axis*(drift*hh)
                    levels.append([tuple(center+axis*(ww*a0*.205)+across*(depth*b0*.218)+Vector((0,0,height*hh*size)))
                                  for a0,b0 in [(-.75,-1),(.75,-1),(1,-.72),(1,.72),(.75,1),(-.75,1),(-1,.72),(-1,-.72)]])
                loft(bags,levels,m,True)
            out=Vector((axis.y,-axis.x,0))*.22
            for dz in [-.25,.18]:
                rod(bags,a+out+Vector((0,0,dz)),b+out+Vector((0,0,dz)),.035,'Cable')
    for sign in (-1,1):
        xx=x+sign*4.75
        slab(body,clipped(xx,y+.32,2.3,4.9,.45),25.13,25.39,'Rolled plate')
        rail(body,[(xx+sign*.97,y-1.67,25.4),(xx+sign*.97,y+2.33,25.4),
                   (xx,y+2.33,25.4)],.76,1.2)
        # Binocular standards and small glass optics.
        for yy in [y+1.6,y-.9]:
            rod(body,(xx,yy,25.38),(xx,yy,26.44),.103,'Shadow steel')
            for gap in [-.11,.11]:
                rod(body,(xx-.22,yy+gap,26.52),(xx+.27,yy+gap,26.62),.12,'Cowling')
    # Lookout roof, repeater, speaking tubes, canvas screens and mast foot.
    roof=clipped(x-.35,y,6.05,3.12,.48)
    rail(body,[(u,v,28.32) for u,v in roof+[roof[0]]],.79,1.15)
    rod(body,(x+1.33,y,28.21),(x+1.33,y,29.06),.25,'Shadow steel')
    oval(body,x+1.33,y,29.23,.36,.36,.34,'Brass',16,7)
    for u in [-2.1,-1.15,.0]:
        rod(body,(x+u,y+2.26,22.93),(x+u,y+2.4,22.93),.22,'Rolled plate',n=16)
        rod(body,(x+u,y+2.40,22.93),(x+u,y+2.43,22.93),.154,'Scuttle',n=16)
    for dx in [-2.35,1.85]:
        pipe(body,[(x+dx,y+2.48,20.7),(x+dx,y+2.48,23.5),(x+dx+.28,y+2.49,23.9)],.085,'Pale steel')
    ladder(body,(x-3.75,y+2.92,21.87),(x-1.92,y+2.92,25.1),.60)
    for dx in [-3.95,-3.07]:
        box(body,x+dx,y+1.32,21.15,.67,.82,.92,'Oiled timber')
    axis=x-1.3
    rod(spar,(axis,y,27.98),(axis,y,36.5),.27,'Shadow steel',.07,n=14)
    for yy in (y-1.24,y+1.24):
        rod(spar,(axis-1.8,yy,27.98),(axis,y,32.65),.14,'Rolled plate',.068)
    rod(spar,(axis,y,30.40),(axis,y,30.74),.92,'Shadow steel',1.12,n=20)
    for yy in [-.72,.72]:
        rod(spar,(axis,y,29.37),(axis,y+yy,30.42),.095,'Shadow steel')
    ring(spar,[(axis+.99*math.cos(i*math.tau/24),y+.99*math.sin(i*math.tau/24),31.14) for i in range(24)],.05,'Stanchion')
    for i in range(8):
        aa=i*math.tau/8
        rod(spar,(axis+.98*math.cos(aa),y+.98*math.sin(aa),30.72),
            (axis+.98*math.cos(aa),y+.98*math.sin(aa),31.14),.042,'Stanchion')
    for z,span in [(31.4,7.9),(34.0,6.1)]:
        rod(spar,(axis,y-span/2,z),(axis,y+span/2,z),.085,'Stanchion')
        for s in (-1,1):
            rod(spar,(axis,y,z+1.65),(axis,y+s*span/2,z),.029,'Cable',n=5)
            for k in (0,1):
                rod(spar,(axis,y+s*(span/2-.33*k),z),(x-3.35,y+s*(1.65-.26*k),27.0),.018,'Cable',n=5)
    for dx in [-1,1]:
        rod(spar,(axis,y,34.8),(x+dx*4.9,y+.5,24.1),.026,'Cable',n=5)
    # Small loop on a separate bracket and a searchlight in a fork.
    for center,r in [((x+3.65,y+.32,29.27),.68),((axis,y,36.55),.16)]:
        cx,cy,cz=center
        ring(spar,[(cx+r*math.cos(i*math.tau/30),cy,cz+r*math.sin(i*math.tau/30)) for i in range(30)],.053,'Shadow steel')
        rod(spar,(cx,cy,cz-r),(cx,cy,cz-1.36),.081,'Rolled plate')
    searchlight(body,x+4.4,y+2.15,23.65)
    ladder(body,(x-4.9,y+1.56,20.55),(x-4.9,y+1.56,24.07))
    # Waved naval ensign drawn on a continuous triangular fabric grid.
    def flag(u,v):
        return (axis-2.65*u,y+.28*u*math.sin(7*u+2*v),35.88-1.62*v-.32*u+.09*u*math.sin(7*u+v))
    for i in range(75):
        for j in range(41):
            u=(i+.5)/75; v=(j+.5)/41
            dx,dy=(u-.36)*2.65,(v-.50)*1.62
            red=math.hypot(dx,dy)<.36 or math.cos(16*math.atan2(dy,dx))>=0
            sheet(spar,[flag(i/75,j/41),flag((i+1)/75,j/41),flag((i+1)/75,(j+1)/41),flag(i/75,(j+1)/41)],
                  'Hinomaru' if red else 'Flag white')


def searchlight(p,x,y,z):
    rod(p,(x,y,z),(x,y,z+.70),.22,'Shadow steel')
    for dx in (-.33,.33):
        rod(p,(x+dx,y,z+.50),(x+dx,y,z+1.22),.09,'Rolled plate')
    rod(p,(x,y-.39,z+1.17),(x,y+.38,z+1.27),.46,'Rolled plate',n=20)
    rod(p,(x,y+.38,z+1.27),(x,y+.41,z+1.27),.37,'Bridge glass',n=20)


def exhaust(scene):
    col=collection(scene,'04  |  Starboard downturned funnel')
    p=part(col,'15 • Swept funnel casing and recessed uptake')
    rings=[]
    def section(y,z,angle,ax,rz):
        # Cross section remains perpendicular to the tangent of the swept outlet.
        return [(13+ax*math.cos(i*math.tau/48),y-rz*math.sin(angle)*math.sin(i*math.tau/48),
                 z+rz*math.cos(angle)*math.sin(i*math.tau/48)) for i in range(48)]
    pts=[(-10.4,14.2,-.23,8.1,2.3),(-12.8,14.95,-.12,9.3,2.5),(-14.8,15.0,.14,9.35,2.6),
         (-16.6,14.27,.50,9.2,2.5),(-17.9,12.95,.86,8.92,2.48),(-18.65,11.35,1.14,8.7,2.4),
         (-19.00,10.15,1.28,8.6,2.31),(-19.16,9.57,1.31,8.57,2.29)]
    for i,s in enumerate(pts):
        ringpts=section(*s)
        if rings:
            loft(p,[rings[-1],ringpts],'Cowling' if i>=6 else 'Rolled plate',True,False)
        rings.append(ringpts)
        if i>1:
            ring(p,ringpts,.095,'Shadow steel')
    end=rings[-1]
    inset=[(13+(x-13)*.94,y+.25,z+.43) for x,y,z in end]
    loft(p,[end,inset],'Cowling',True,False)
    sheet(p,inset,'Scuttle')
    for i in range(2,23,2):
        rod(p,end[i],end[-i],.085,'Shadow steel')
    for x in (3.1,23.05):
        pipe(p,[(x,-12.1,16.55),(x,-15.9,16.56),(x,-18.0,14.65),(x,-18.95,12.06)],.44,'Hull grey',12)


def launch(p,x,y,z,l,covered):
    widths=[(-.50,.02),(-.45,.24),(-.32,.46),(.10,.52),(.32,.38),(.46,.16),(.50,.018)]
    half=l*.125
    for (a,wa),(b,wb) in zip(widths,widths[1:]):
        def frame(f,t):
            return [(x+f*l,y-t*half,z+.54),(x+f*l,y-t*half*.75,z+.03),
                    (x+f*l,y,z-.28),(x+f*l,y+t*half*.75,z+.03),(x+f*l,y+t*half,z+.54)]
        # Width table is expressed as a fraction of full beam.
        u,v=frame(a,wa*2),frame(b,wb*2)
        for i in range(4): sheet(p,[u[i],v[i],v[i+1],u[i+1]],'Pale steel')
        for i in (0,4): rod(p,u[i],v[i],.071,'Oiled timber')
        if covered:
            loft(p,[[r[0],(r[0][0],y,z+.86),r[4]] for r in [u,v]],'Canvas',False,False)
        else:
            sheet(p,[u[1],v[1],v[3],u[3]],'Launch interior')
    if not covered:
        for dx in [-.32,-.17,0,.16,.30]:
            box(p,x+dx*l,y,z+.45,.25,l*.19,.13,'Oiled timber')


def side_galleries(p):
    """Separate the low heavy platforms from the paired light outlines below the deck lip."""
    for s in (-1,1):
        stations=(-4,-22,-50) if s<0 else (-9,-26,-43)
        for x in stations:
            # Cantilevered galleries have a scalloped outboard face.
            y=width(x)*s
            z=12.0
            nx=7.8
            lower=HANGARS[0][0]
            rim=[(x-nx/2,s*(interp(lower,x-nx/2)-.05)),(x+nx/2,s*(interp(lower,x+nx/2)-.05)),(x+nx/2,y+1.85*s),
                 (x+nx*.34,y+3.48*s),(x+nx*.19,y+3.92*s),(x-nx*.19,y+3.92*s),
                 (x-nx*.34,y+3.50*s),(x-nx/2,y+1.85*s)]
            slab(p,rim,z-.45,z,'Rolled plate')
            for (a,d),(e,g) in zip(rim[2:],rim[3:]):
                box_at_angle(p,(a,d,z+.32),(e,g,z+.32),.12,.68,'Hull grey')
            for u in (-.34,0,.34):
                foot=s*(interp(lower,x+u*nx)-.08)
                rod(p,(x+u*nx,foot,z-2.9),(x+u*nx,y+3.09*s,z-.35),.19,'Shadow steel')
            # The starboard platforms aft of the funnel had weather shields.
            yy=y+1.65*s
            rod(p,(x,yy,z),(x,yy,z+.5),1.23,'Shadow steel',n=20)
            if s<0:
                oval(p,x,yy,z+.92,1.82,1.32,1.19,'Hull grey',16,8)
            else:
                box(p,x,yy,z+.96,2.2,1.75,1.15,'Rolled plate')
            for dx in (-.41,.41):
                rod(p,(x+dx,yy+.38*s,z+1.42),(x+dx+1.55,yy+3.1*s,z+1.90),.145,'Shadow steel',.080)

        # The lengthwise walks join small projecting bays, as seen in the Akagi side views.
        runs=((-84,-71,-58),(36,43.5,52,61)) if s<0 else ((-80,-71,-61),(32,42,53,63))
        for run in runs:
            z=17.65
            upper=HANGARS[1][0]
            lo,hi=run[0]-1,run[-1]+1
            edge=[lo]+[x for x,_ in upper if lo<x<hi]+[hi]
            slab(p,[(x,s*(interp(upper,x)-.05)) for x in edge]+[(hi,s*16.20),(lo,s*16.20)],z-.16,z,'Rolled plate')
            for a,b in zip(run,run[1:]):
                rail(p,[(a+1.53,s*16.17,z),(b-1.53,s*16.17,z)],.75,1.6)
            for x in run:
                y=17.0*s
                arc=[(x+1.68*math.cos(j*math.pi/16),y+s*1.56*math.sin(j*math.pi/16)) for j in range(17)]
                outline=[(x+1.68,s*15.65)]+arc+[(x-1.68,s*15.65)]
                slab(p,outline,z-.22,z,'Hull grey')
                for a,b in zip(arc,arc[1:]):
                    sheet(p,[(*a,z),(*b,z),(*b,z+.46),(*a,z+.46)],'Rolled plate')
                for dx in (-.90,.90):
                    foot=s*(interp(upper,x+dx)-.08)
                    rod(p,(x+dx,foot,z-2.7),(x+dx,17.38*s,z-.22),.115,'Shadow steel')
                # A small, seated twin silhouette leaves the surrounding walk legible.
                rod(p,(x,y,z),(x,y,z+.12),.54,'Shadow steel',n=20)
                rod(p,(x,y,z+.12),(x,y,z+.79),.24,'Hull grey',.17,n=16)
                box(p,x,y,z+.89,.72,.54,.27,'Rolled plate')
                for dx in (-.15,.15):
                    box(p,x+dx,y+.08*s,z+1.03,.17,.63,.19,'Shadow steel')
                    rod(p,(x+dx,y+.28*s,z+1.06),(x+dx,y+1.58*s,z+1.36),.055,'Shadow steel',.034,10)
                    box(p,x+dx,y-.47*s,z+.60,.26,.26,.08,'Hull grey')


def galleries(scene):
    col=collection(scene,'05  |  Boats, ship’s gear and outboard galleries')
    p=part(col,'16 • Sponsons, shields and platform structure')
    b=part(col,'17 • Boats, cradles, davits and falls')
    f=part(col,'18 • Foredeck ground tackle and quarterdeck fittings')
    nets=part(col,'19 • Folding deck nets, aerial outriggers and leads')
    side_galleries(p)
    for s in (-1,1):
        for x,l,top in [(-78,10.4,False),(-65.5,10.0,True),(29,9.2,True)]:
            y=(width(x)+.8)*s; z=10 if x<0 else 10.4
            launch(b,x,y,z,l,top)
            for dx in (-.28*l,.28*l):
                rod(b,(x+dx,y-1.70*s,z-1.2),(x+dx,y-.33*s,z-.2),.20,'Shadow steel')
                pipe(b,[(x+dx,y-1.35*s,z-.30),(x+dx,y-1.28*s,z+2.72),
                        (x+dx,y-.82*s,z+3.30),(x+dx,y+.46*s,z+3.18)],.128,'Pale steel')
                rod(b,(x+dx,y+.46*s,z+3.18),(x+dx,y+.43*s,z+.48),.031,'Cable',n=5)
        # Folded/open safety nets with a fine wire mesh between edge frames.
        for x in range(-119,120,5):
            if s==1 and -11<x<3: continue
            y=s*deckwidth(x); x2=x+4.70
            inner=s*deckwidth(x2)
            z=deckz(x)-.50
            outside=y+1.40*s; outer2=inner+1.40*s
            for a,c in [((x,y,z),(x,outside,z+.34)),((x,outside,z+.34),(x2,outer2,z+.34)),
                        ((x2,outer2,z+.34),(x2,inner,z))]:
                rod(nets,a,c,.058,'Rolled plate',n=5)
            for j in range(10):
                k=(j+.2)/10
                xx=x+(x2-x)*k; yy=y+(inner-y)*k
                rod(nets,(xx,yy,z),(min(xx+.42,x2),yy+s*1.4,z+.34),.019,'Cable',n=4)
            rod(nets,(x,y+s*.70,z+.17),(x2,inner+s*.7,z+.17),.024,'Cable',n=4)
        for x in [-100,-56,40,84]:
            y=s*deckwidth(x)
            tip=(x-2.9,y+s*7.1,deckz(x)+.21)
            for dx in [-.68,.68]:
                rod(nets,(x+dx,y,deckz(x)-.48),tip,.115,'Rolled plate',.04)
            rod(nets,(x+2,y,deckz(x)-1.2),tip,.032,'Cable')
        for a,end in [(-127,-100),(97,127)]:
            xs=list(range(a,end,2))
            rail(f,[(x,s*width(x)*.968,sheer(x)+.05) for x in xs],.89,2)
        for x in [103,115,-108,-118]:
            y=width(x)*s*.61; z=sheer(x)
            for dx in (-.50,.50):
                rod(f,(x+dx,y,z),(x+dx,y,z+.91),.26,'Shadow steel')
                rod(f,(x+dx,y,z+.87),(x+dx,y,z+.99),.36,'Rolled plate')
        for xx in (104.5,109.3):
            yy=s*2.6; z=sheer(xx)
            for r,h,off in [(.91,.36,0),(.61,.78,.30),(.87,.16,1.01)]:
                rod(f,(xx,yy,z+off),(xx,yy,z+off+h),r,'Shadow steel',n=16)
        for i in range(28):
            x=108+i*.43; y=s*(2.6+.035*i); z=sheer(x)+.22
            loop=[(x+.30*math.cos(j*math.tau/10),y+(.088 if i%2 else .157)*math.sin(j*math.tau/10),
                   z+(.15 if i%2 else .05)*math.sin(j*math.tau/10)) for j in range(10)]
            ring(f,loop,.043,'Cable')
        for x in (-113,-100):
            yy=s*width(x)*.48
            launch(b,x,yy,sheer(x)+1.02,8.6,False)
            for off in (-2.15,2.15):
                box(b,x+off,yy,sheer(x)+.42,.30,1.28,.84,'Oiled timber')
                for side in (-1,1):
                    rod(b,(x+off,yy+side*.24,sheer(x)+.65),
                        (x+off,yy+side*.87,sheer(x)+1.26),.12,'Oiled timber')
        for x in [-85,-48,57,85]:
            yy=s*(min(width(x),13.7)+.20)
            ladder(p,(x,yy,8.25),(x+1.35,yy,12.8))
    # Small gilt bow crest and petal relief facing forward.
    x=130.65; z=8.35
    rod(f,(x-.2,0,z),(x+.09,0,z),.62,'Brass',n=32)
    for i in range(16):
        a=i*math.tau/16
        rod(f,(x+.10,.20*math.sin(a),z+.2*math.cos(a)),
              (x+.10,.65*math.sin(a),z+.65*math.cos(a)),.09,'Brass',.046)
    rod(f,(x+.1,0,z),(x+.16,0,z),.19,'Brass',n=18)


def aircraft(scene):
    col=collection(scene,'06  |  Parked aircraft · hide collection for a clear deck')
    # Two static Aichi D3A1 impressions, with elliptical wings and fixed spats.
    for serial,(ox,oy,heading) in enumerate([(-71.5,6.0,1.5),(-77.3,-6.6,-2.2)],1):
        p=part(col,'D3A1 %02d • Airframe, glazing, spats and insignia'%serial)
        z0=deckz(ox)+.025
        profiles=[(-4.82,.10,.13,.95),(-4.2,.25,.35,1.02),(-3.15,.39,.49,1.12),
                  (-1.65,.52,.62,1.28),(.2,.65,.71,1.51),(1.85,.66,.67,1.69),(2.63,.63,.63,1.76)]
        def tube(rings,mat):
            loft(p,[[(x,ry*math.cos(i*math.tau/22),zc+rz*math.sin(i*math.tau/22))
                     for i in range(22)] for x,ry,rz,zc in rings],mat,True)
        tube(profiles,'Aviation grey green')
        tube([(2.49,.65,.65,1.75),(2.6,.76,.76,1.77),(3.44,.74,.73,1.82),(3.55,.60,.60,1.82)],'Cowling')
        rod(p,(3.55,0,1.82),(3.85,0,1.84),.24,'Brass',.119)
        for i in range(3):
            ang=i*math.tau/3+.31
            def blade(r,theta): return (3.71,r*math.cos(ang+theta),1.84+r*math.sin(ang+theta))
            outline=[blade(.13,-.14),blade(.74,-.16),blade(1.38,-.05),blade(1.44,.03),blade(1.27,.1),blade(.50,.17)]
            loft(p,[outline,[(x+.036,y,z) for x,y,z in outline]],'Oiled timber',True)
        for s in (-1,1):
            stations=[(.28,-1.55,1.78,1.33),(1.5,-1.45,1.65,1.27),(3.4,-1.31,1.48,1.38),
                      (5.1,-1.05,1.19,1.53),(6.25,-.65,.79,1.62),(6.93,-.12,.34,1.68),(7.13,.10,.14,1.69)]
            wings=[]
            for yy,back,front,z in stations:
                chord=front-back
                wings.append([(front,s*yy,z),(front-.23*chord,s*yy,z+.14),
                              (back,s*yy,z+.008),(front-.34*chord,s*yy,z-.09)])
            loft(p,wings,'Aviation grey green',True)
            cx,cy=.16,s*4.75
            def badge_point(rad,angle):
                xx=cx+rad*math.cos(angle)
                yy=cy+rad*math.sin(angle)
                absy=abs(yy)
                back,front,base=[interp([(row[0],row[k]) for row in stations],absy) for k in (1,2,3)]
                chord=front-back
                crown=front-.23*chord
                rise=interp([(back,.008),(crown,.14),(front,0)],xx)
                return (xx,yy,base+rise+.011)
            center=badge_point(0,0)
            for j in range(36):
                a=j*math.tau/36; b=(j+1)*math.tau/36
                sheet(p,[center,badge_point(.38,a),badge_point(.38,b)],'Hinomaru')
                sheet(p,[badge_point(.38,a),badge_point(.76,a),badge_point(.76,b),badge_point(.38,b)],'Hinomaru')
            for yy in [2.85,4.0,5.35]:
                rod(p,(-1.13,s*yy,1.36+(yy-3)*.067),(-.68,s*yy,1.38+(yy-3)*.067),.018,'Shadow steel',n=4)
            # Elliptical horizontal stabiliser.
            tail=[(-4.43,.12),(-4.53,1.0),(-4.43,2.08),(-4.17,2.42),(-3.88,2.39),(-3.13,1.69),(-2.70,.24)]
            outline=[(x,y*s,1.09+.033*y) for x,y in tail]
            loft(p,[outline,[(x,y,z+.067) for x,y,z in outline]],'Aviation grey green',True)
            oval(p,.84,s*1.57,.63,.47,.19,.53,'Aviation grey green',14,8)
            rod(p,(.82,s*1.57-.115,.315),(.82,s*1.57+.115,.315),.315,'Rubber',n=18)
            rod(p,(.82,s*1.57,.95),(1.03,s*1.57,1.35),.127,'Aviation grey green')
            rod(p,(-2.40,s*.43,1.20),(-2.40,s*.50,1.20),.41,'Hinomaru',n=26)
        fin=[(-4.49,1.04),(-4.70,2.26),(-4.53,2.66),(-4.21,2.72),(-3.88,2.48),(-3.12,1.35)]
        loft(p,[[(x,y,z) for x,z in fin] for y in [-.054,.054]],'Aviation grey green')
        rod(p,(-4.15,0,.79),(-4.39,0,.22),.075,'Shadow steel')
        rod(p,(-4.39,-.085,.19),(-4.39,.085,.19),.19,'Rubber',n=14)
        rows=[]
        for x,w,h,z in [(-2.0,.23,.15,1.70),(-1.57,.37,.34,1.83),(-.96,.41,.43,1.92),
                        (-.36,.42,.47,1.995),(.22,.42,.48,2.05),(.75,.40,.45,2.10),(1.18,.30,.13,2.1)]:
            row=[(x,w*math.cos(j*math.pi/8),z+h*math.sin(j*math.pi/8)) for j in range(9)]
            rows.append(row)
            pipe(p,row,.033,'Rolled plate')
        for a,b in zip(rows,rows[1:]):
            for j in range(8):
                sheet(p,[a[j],b[j],b[j+1],a[j+1]],'Bridge glass')
            for j in [0,2,4,6,8]:
                rod(p,a[j],b[j],.025,'Rolled plate')
        angle=math.radians(heading)
        p.verts=[(ox+x*math.cos(angle)-y*math.sin(angle),oy+x*math.sin(angle)+y*math.cos(angle),z0+z)
                 for x,y,z in p.verts]


def sideworks(scene):
    col=next(c for c in scene.collection.children if c.name.startswith('05  |'))
    p=part(col,'20 • Gallery canopies, open trusses and windscreens')
    trim=part(col,'21 • Plate laps, cable reels, casemate exteriors and vents')
    for s in (-1,1):
        # Different lengths on either side accommodate the starboard funnel.
        spans=[(-55,-29),(-27,4),(29,48)] if s==1 else [(-50,-31),(43,63)]
        for a,b in spans:
            y=13.6*s
            outline=[(a,y),(b,y),(b-1,y+s*2.6),(a+1,y+s*2.6)]
            z=16.7 if a<0 else 16.25
            slab(p,outline,z,z+.13,'Rolled plate')
            edge=y+s*2.5
            box(p,(a+b)/2,edge,z-.10,b-a-1,.16,.34,'Pale steel')
            for x in range(a+1,b-1,4):
                rod(p,(x,y-s*1.6,13.7),(x,edge,z-.12),.111,'Shadow steel')
                rod(p,(x,edge,z-.65),(min(b-.9,x+3.9),edge,z),.078,'Rolled plate')
                rod(p,(x,edge,z-.6),(min(b-.9,x+3.9),edge,z-.6),.081,'Shadow steel')
            for x in (a+1,b-1):
                rod(p,(x,edge,13.38),(x,edge,z),.101,'Rolled plate')
        # Distinct casemate openings at the afterbody, set into individual cheeks.
        for x in [-87,-78,-69]:
            y=s*(width(x)+.03); z=6.05
            proj=[(x-2.0,y-1.3*s),(x+2.8,y-1.3*s),(x+2.1,y+.44*s),
                  (x+1.4,y+.98*s),(x-1.0,y+1.04*s),(x-2.1,y+.48*s)]
            slab(trim,proj,z-.67,z+1.18,'Hull grey')
            box(trim,x+.06,y+1.04*s,z+.15,2.23,.10,1.14,'Shadow steel')
            oval(trim,x+.04,y+1.04*s,z+.12,.93,.30,.57,'Rolled plate',14,7)
            rod(trim,(x+.09,y+1.24*s,z+.15),(x-1.65,y+5.6*s,z+.35),.226,'Hull grey',.14,n=12)
        for low,hi in [(1.8,3.7),(4.45,5.90)]:
            for x in range(-104,109,8):
                x+=1.7 if low>3 else 0.
                y=width(x)*1.014*s
                rod(trim,(x,y,low),(x,y+.015*s,hi),.022,'Rolled plate',n=4)
        for x in [-94,-62,61,89,102]:
            z=sheer(x)+.13
            y=width(x)*.79*s
            # Cable reels with visible end flanges and wound line.
            for xx in [-.41,.41]:
                box(trim,x+xx,y,z+.40,.15,.86,.82,'Shadow steel')
                rod(trim,(x+xx-.06,y,z+.92),(x+xx+.06,y,z+.92),.58,'Rolled plate',n=16)
            rod(trim,(x-.36,y,z+.92),(x+.36,y,z+.92),.41,'Cable',n=14)
            for j in range(7):
                rod(trim,(x-.33+j*.10,y,z+.92),(x-.30+j*.10,y,z+.92),.435,'Shadow steel',n=12)
        for xx in [-91,-82,-19,60,81]:
            yy=s*(min(11.7,width(xx))-.70)
            z=13.42 if abs(xx)<80 else 8.5
            rod(trim,(xx,yy,z),(xx,yy,z+1.42),.33,'Rolled plate',n=14)
            oval(trim,xx,yy,z+1.49,.55,.55,.24,'Pale steel',14,6)
    # Port bridge access stair from the exposed gallery.
    for x,y,z,run,dh in [(-11.5,14.65,13.5,4.4,3.2),(-6.9,14.65,16.7,4.3,3.43)]:
        for side in [-1,1]:
            box_at_angle(trim,(x,y+.43*side,z),(x+run,y+.43*side,z+dh),.09,.17,'Rolled plate')
            rod(trim,(x,y+.43*side,z+.78),(x+run,y+.43*side,z+dh+.78),.065,'Stanchion')
        for i in range(13):
            t=i/12
            box(trim,x+run*t,y,z+dh*t,.35,1.01,.095,'Rolled plate')
