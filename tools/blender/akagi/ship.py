"""External form reconstructed from the 1939 side view and the spring 1942 deck views."""
from forms import *


WIDTH = [(-130,.15),(-128,2.35),(-124,4.9),(-117,7.5),(-105,10.3),(-87,12.8),
         (-62,14.7),(-32,15.5),(5,15.55),(35,15.25),(58,14.1),(78,12.1),
         (96,9.1),(111,5.95),(122,3.25),(128,1.05),(130.6,.09)]
DECK = [(-124.4,12.6),(-123.8,13.3),(-111,13.65),(-91,14.7),(-52,15.25),
        (42,15.25),(73,14.55),(100,13.45),(121.8,12.25),(124.6,11.65)]
LIFTS = [(-81,12.5,12.8),(4,12.5,12.8),(75,13.1,15.0)]
HANGARS = [([(-99,7.6),(-89,10.3),(-64,12.1),(57,12.55),(81,10.9),(98,6.7)],7.75,13.25),
           ([(-91,7.9),(-84,10.2),(-50,12.1),(49,12.15),(70,11.15),(88,8.75)],13.25,19.45)]


def width(x): return interp(WIDTH,x)
def deckwidth(x): return interp(DECK,x)
def sheer(x): return 8.05+.00029*max(x-48,0)**2+.00019*max(-x-83,0)**2
def deckz(x): return 20.45-.00015*max(abs(x)-67,0)**2


def palette():
    for name,c,r,m in [
            ('Shadow steel',(.071,.086,.097),.67,.38),('Hull grey',(.152,.178,.190),.62,.32),
            ('Rolled plate',(.215,.235,.241),.55,.40),('Pale steel',(.36,.383,.38),.57,.35),
            ('Stanchion',(.34,.353,.34),.49,.55),('Cable',(.062,.070,.065),.72,.45),
            ('Scuttle',(.021,.032,.037),.32,.43),('Boot topping',(.048,.054,.054),.75,.2),
            ('Antifouling',(.245,.064,.043),.78,.13),('Teak seam',(.115,.085,.053),.9,0),
            ('Ivory',(.81,.785,.66),.84,.03),('Oxide marking',(.43,.087,.059),.78,.05),
            ('Canvas',(.66,.60,.47),.95,0),('Canvas shadow',(.48,.445,.35),.95,0),
            ('Bridge glass',(.036,.091,.112),.20,.5),('Brass',(.49,.31,.092),.36,.64),
            ('Propeller bronze',(.37,.206,.069),.45,.72),('Oiled timber',(.26,.115,.043),.76,.05),
            ('Launch interior',(.405,.261,.144),.74,.03),('Aviation grey green',(.51,.535,.449),.57,.21),
            ('Hinomaru',(.41,.032,.023),.61,.08),('Cowling',(.031,.035,.037),.42,.53),
            ('Rubber',(.025,.026,.023),.83,.02),('Flag white',(.86,.819,.72),.87,0)]:
        grain=(.3,1.4,.46) if name in ['Hull grey','Rolled plate','Antifouling','Ivory'] else None
        material(name,c,r,m,grain)
    for i,k in enumerate([.70,.79,.87,.94,1,1.07,1.14,1.20,1.26]):
        material('Hinoki %d'%i, (.39*k,.248*k,.119*k),.82,.015,(.52,26,4))


def hull(col):
    p=part(col,'01 • Faired steel shell and boot topping')
    profile=[(0,-1),(.39,-.987),(.68,-.89),(.83,-.67),(.935,-.36),(.99,-.09),
             (1,0),(1.007,.065),(1.017,.34),(1.009,.73),(.994,1)]
    stations=[x for x,w in WIDTH]
    stations=sorted(set(stations + list(range(-128,130,2))))
    rings=[]
    for x in stations:
        w=width(x)
        bottom=8.45*interp([(-130,.27),(-125,.50),(-114,.75),(-87,1),(91,1),(115,.84),(130.6,.65)],x)
        rake=max(0,(x-102)/28.6)**2
        def station_point(f,z):
            height=z*(bottom if z<0 else sheer(x))
            stern=max(0,(-x-93)/37)**2
            retreat=stern*(max(0,(sheer(x)-height)/sheer(x))**1.35)*4.25
            return (x-rake*.35*(sheer(x)-height)+retreat,w*f,height)
        right=[station_point(f,z) for f,z in profile]
        ring=right+[(x,-y,z) for x,y,z in right[:0:-1]]
        rings.append(ring)
    # Share vertices between plates, keeping the sheer and keel continuous around the ends.
    n=len(rings[0])
    p.verts.extend(pt for ring in rings for pt in ring)
    for i,ring in enumerate(rings[:-1]):
        for j,a in enumerate(ring):
            k=(j+1)%n
            z=(a[2]+ring[k][2])/2
            mat='Antifouling' if z<-.6 else 'Boot topping' if z<.58 else 'Hull grey'
            p.faces.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
            p.ids.append(p.slots.setdefault(mat,len(p.slots))); p.smooth.append(j!=len(profile)-1)
    for indices in (tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))):
        p.faces.append(indices); p.ids.append(p.slots['Hull grey']); p.smooth.append(False)
    # The weather deck closes the entire sheer line including the open forecastle.
    weather=part(col,'02 • Fo’c’sle and quarterdeck')
    for a,b in zip(stations,stations[1:]):
        sheet(weather,[(a,-width(a)*.994,sheer(a)),(b,-width(b)*.994,sheer(b)),
                       (b,width(b)*.994,sheer(b)),(a,width(a)*.994,sheer(a))],'Rolled plate')
    ends=part(col,'03 • Stems and underwater appendages')
    for s in (-1,1):
        rod(ends,(-121.4,s*1.35,-5.1),(-121.4,s*1.35,-1.8),.36,'Antifouling',n=12)
        fin=[(-127,s*1.35,-4.3),(-119,s*1.35,-4.1),(-120,s*1.35,-8.5),(-126,s*1.35,-8.25)]
        loft(ends,[fin,[(x,y+.25*s,z) for x,y,z in fin]],'Antifouling')
        for x,y in [(-113,4.5),(-106,8.45)]:
            z=-5.65
            rod(ends,(x,y*s,z),(x+19,(y+1)*s,z+.85),.34,'Shadow steel')
            rod(ends,(x-1.2,y*s,z),(x+2,y*s,z),.63,'Propeller bronze',.38)
            for i in range(3):
                ang=i*math.tau/3+.28
                outline=[]
                for rad,twist,dx in [(.27,-.3,0),(1.1,-.36,-.2),(2.32,-.02,-.35),(2.45,.36,-.19),
                                     (1.85,.65,.12),(.7,.5,.19)]:
                    outline.append((x+dx,y*s+rad*math.cos(ang+twist),z+rad*math.sin(ang+twist)))
                loft(ends,[outline,[(u+.10,v,w) for u,v,w in outline]],'Propeller bronze',True)
    details=part(col,'04 • Scuttles, rubbing strakes and hawse fittings')
    for s in (-1,1):
        for h in (3.9,6.15):
            for i in range(-119,119,3):
                x=i+(.75 if h<5 else 0)
                if h<5 and (abs(x)>106 or (int(x)+122)%21<5): continue
                y=width(x)*1.02*s
                rod(details,(x,y-.03*s,h),(x,y+.105*s,h),.275,'Rolled plate',n=12)
                rod(details,(x,y+.105*s,h),(x,y+.12*s,h),.19,'Scuttle',n=12)
        for h,fac in [(1.75,1.015),(7.35,1.014)]:
            pipe(details,[(x,s*width(x)*fac,h) for x in stations[1:-1]],.065,'Rolled plate',6)
        x=120
        y=width(x)*s
        rod(details,(x,y,7.4),(x,y+s*.52,7.4),.94,'Shadow steel',n=20)
        rod(details,(x,y+s*.49,7.4),(x,y+s*.56,7.4),.69,'Scuttle',n=20)
        pipe(details,[(x+.25,y+s*.6,7.7),(x-.2,y+s*.66,6.05),(x-1.7,y+s*.72,5.12)],.22,'Shadow steel')
        for dx in [-1.15,1.15]:
            rod(details,(x-1.1,y+s*.68,5.3),(x-1.1+dx,y+s*.73,5.7),.25,'Rolled plate',.065)


def hangars(col):
    p=part(col,'05 • Stepped hangars and end bulkheads')
    bands=HANGARS
    for profile,z,top in bands:
        outline=[(x,-y) for x,y in profile]+[(x,y) for x,y in reversed(profile)]
        slab(p,outline,z,top,'Hull grey')
        slab(p,[(x,y*1.019) for x,y in outline],top-.28,top+.08,'Pale steel')
    side=part(col,'06 • Hangar ventilation, doors, frames and galleries')
    for s in (-1,1):
        for profile,z,top in bands:
            for x in range(math.ceil(profile[0][0])+3,int(profile[-1][0])-1,4):
                y=s*(interp(profile,x)+.14)
                box(side,x,y,(z+top)/2,.115,.17,top-z-.15,'Rolled plate')
                if x%3:
                    box(side,x+1.3,y+.09*s,z+2.4,1.6,.13,1.38,'Shadow steel')
                    for j in range(4):
                        box(side,x+1.3,y+.19*s,z+1.9+j*.30,1.62,.19,.095,'Rolled plate')
                else:
                    box(side,x+1.2,y+.08*s,z+1.22,1.45,.14,2.32,'Pale steel')
                    box(side,x+1.2,y+.19*s,z+1.22,1.16,.16,2.06,'Hull grey')
                    rod(side,(x+1.5,y+.26*s,z+1.2),(x+1.7,y+.26*s,z+1.2),.06,'Cable')
        for a,b,z in [(-92,-51,11.4),(-48,9,13.3),(15,62,13.3),(61,90,10.2)]:
            pts=[]
            for x in range(a,b+1):
                y=s*min(width(x)+1.05,14.55)
                pts.append((x,y,z))
                if x<b:
                    box(side,x+.5,y-.85*s,z-.15,1.01,1.75,.29,'Rolled plate')
                if (x-a)%4==0:
                    rod(side,(x,y-1.53*s,z-1.45),(x,y,z-.10),.12,'Shadow steel')
            rail(side,pts[::3]+[pts[-1]],.92,2)
    for x,z,y in [(-91,16.1,0),(88,16.0,0),(-99,10.2,0),(98,10.3,0)]:
        sign=1 if x>0 else -1
        box(side,x+sign*.10,y,z,.20,10.7,4.75,'Shadow steel')
        for k in range(16):
            box(side,x+sign*.23,0,z-2.1+k*.27,.16,10.3,.15,'Rolled plate')


def deck(col):
    plate=part(col,'07 • Flight deck edge plates, steel margins and camber')
    stations=sorted(set([x for x,y in DECK]+list(range(-123,125,3))))
    for a,b in zip(stations,stations[1:]):
        xy=[(a,-deckwidth(a)),(b,-deckwidth(b)),(b,deckwidth(b)),(a,deckwidth(a))]
        loft(plate,[[(x,y,deckz(x)+offset) for x,y in xy] for offset in (-.54,0)],'Rolled plate')
    wood=part(col,'08 • Staggered individual timber planks')
    def half(x): return deckwidth(x)-.55
    def board(a,b,y,w,mat):
        y0=max(y,-half(a)); y1=min(y+w,half(a))
        v0=max(y,-half(b)); v1=min(y+w,half(b))
        if y0>=y1 or v0>=v1: return
        sheet(wood,[(a,y0,deckz(a)+.028),(b,v0,deckz(b)+.028),
                    (b,v1,deckz(b)+.028),(a,y1,deckz(a)+.028)],mat)
    for j in range(126):
        y=-15.12+j*.24
        a=-113.5
        while a<111.5:
            b=min(a+rng.uniform(4.4,8.4),111.5)
            cuts=sorted(set([a,b]+[edge for x,l,w in LIFTS if abs(y+.119)<w/2+.14
                        for edge in [x-l/2-.12,x+l/2+.12] if a<edge<b]))
            for u,v in zip(cuts,cuts[1:]):
                if not any(abs((u+v)/2-x)<l/2+.12 and abs(y+.119)<w/2+.14 for x,l,w in LIFTS):
                    board(u+.010,v-.010,y,.231,'Hinoki %d'%rng.choices(range(9),weights=[1,2,4,7,8,7,4,2,1])[0])
            a=b
    lift=part(col,'09 • Three flush lifts with individually framed panels')
    for x,l,w in LIFTS:
        box(lift,x,0,deckz(x)+.029,l+.22,w+.22,.028,'Shadow steel')
        box(lift,x,0,deckz(x)+.047,l-.1,w-.12,.025,'Rolled plate')
        for j in range(int(w/.24)-2):
            y=-w/2+.29+j*.24
            for side in [-1,1]:
                box(lift,x+side*l*.245,y,deckz(x)+.064,l*.476,.227,.022,'Hinoki %d'%rng.randint(2,6))
        for s in (-1,1):
            box(lift,x+s*(l/2-.19),0,deckz(x)+.082,.14,w-.22,.018,'Pale steel')
    marks=part(col,'10 • April deck paint, landing stripes and edge fixtures')
    def paint(a,b,ya,yb,w,mat='Ivory'):
        sheet(marks,[(a,ya-w/2,deckz(a)+.094),(b,yb-w/2,deckz(b)+.094),
                     (b,yb+w/2,deckz(b)+.094),(a,ya+w/2,deckz(a)+.094)],mat)
    for a in range(-113,124,3):
        paint(a,min(a+3,124.5),0,0,.44)
    for s in (-1,1):
        for x in range(-111,124,4):
            paint(x,min(x+2.55,124.45),s*8.85,s*8.85,.32)
        for y,extent in [(4.3,12.8),(7.7,17.4)]:
            for j in range(4):
                paint(122.5-extent*j/4,122.5-extent*(j+1)/4,s*y*j/4,s*y*(j+1)/4,.16)
    for i in range(26):
        y=-12.35+i*.95
        for a in [-124.3,-122.5,-120.5,-118.5,-116.5,-114.5]:
            paint(a,min(a+2,-113.55),y,y,.93,'Ivory' if i%2 else 'Oxide marking')
    for x in [-99,-93,-87,-72,-65,-58,-51,-44]:
        rod(marks,(x,-12.7,deckz(x)+.13),(x,12.7,deckz(x)+.13),.043,'Cable',n=6)
        for s in (-1,1):
            box(marks,x,s*12.8,deckz(x)+.13,.6,.31,.14,'Shadow steel')
    for s in (-1,1):
        for i in range(-122,124,3):
            y=s*(deckwidth(i)-.22)
            box(marks,i,y,deckz(i)+.05,.26,.18,.10,'Pale steel')
    return plate


def exposed_frames(col):
    lattice=part(col,'11 • Fore and aft flight-deck girders and lattice posts')
    for a,b in [(-123,-88),(87,123)]:
        # The shallow lattice under the overhang is visible from both ends.
        for y in [-9,-5,0,5,9]:
            xs=list(range(a,b+1,3))
            if xs[-1]!=b: xs.append(b)
            for x0,x1 in zip(xs,xs[1:]):
                top0,top1=deckz(x0)-.58,deckz(x1)-.58
                for d in [0,1.2]:
                    box_at_angle(lattice,(x0,y,top0-d),(x1,y,top1-d),.22,.17,'Shadow steel')
                rod(lattice,(x0,y,top0-1.17),(x1,y,top1-.03),.095,'Rolled plate')
        for x in range(a,b+1,3):
            y=deckwidth(x)-.3
            box(lattice,x,0,deckz(x)-.66,.22,2*y,.23,'Rolled plate')
    for x in [-119,-111,-102,-95,92,100,109,119]:
        for s in (-1,1):
            y=min(width(x)*.78,8.2)*s
            ytop=s*min(abs(y)+1.35,10)
            low,hi=sheer(x)+.05,deckz(x)-1.71
            if x<0:
                # Four longitudinal angles form a see-through tapered trestle.
                for dx,dy in [(-.46,-.42),(-.46,.42),(.46,.42),(.46,-.42)]:
                    rod(lattice,(x+dx,y+dy,low),(x+dx*1.45,ytop+dy*1.35,hi),.138,'Rolled plate')
                for j in range(6):
                    u,v=j/6,(j+1)/6
                    for side in (-1,1):
                        rod(lattice,(x-.5,(1-u)*y+u*ytop+side*.47,low+(hi-low)*u),
                            (x+.5,(1-v)*y+v*ytop+side*.47,low+(hi-low)*v),.085,'Pale steel')
                    box(lattice,x,(1-u)*y+u*ytop,low+(hi-low)*u,1.23,1.02,.15,'Rolled plate')
            else:
                rod(lattice,(x,y,low),(x,ytop,hi),.51,'Rolled plate',.40,n=14)
                rod(lattice,(x,ytop,hi-.3),(x+2.3,ytop,hi+.93),.22,'Shadow steel')
                rod(lattice,(x,ytop,hi-.3),(x-2.3,ytop,hi+.93),.22,'Shadow steel')
            box(lattice,x,y,low+.13,1.52,1.38,.26,'Shadow steel')


def build_primary(scene):
    palette()
    h=collection(scene,'01  |  Hull and lower decks')
    d=collection(scene,'02  |  Flight deck and open steelwork')
    hull(h); hangars(h); deck(d); exposed_frames(d)
    return h,d
