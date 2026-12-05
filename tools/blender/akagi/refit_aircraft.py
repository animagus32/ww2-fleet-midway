"""Exterior display meshes. X forward, Y port. Contours are measured in fractions of fuselage length."""
from dataclasses import dataclass
from math import cos, sin, sqrt, pi, tau
from forms import MeshPart, interp, loft, material, materials, oval, pipe, rod, sheet
from sortie_aircraft import aviator


@dataclass(frozen=True)
class Shape:
    length: float
    span: float
    width: float
    height: float
    root: float
    tip_rise: float
    wing: tuple
    tailspan: float
    tail: tuple
    fin: tuple
    cockpit: tuple
    cowl: float
    hull: tuple
    paint: str


# Each wing station gives semispan fraction, leading edge and trailing edge.
# Reference silhouettes are FM 30-30 pp. 123 and 139, and the Japanese aircraft views
# credited in the HTML. Noses and tails on different sheets were registered independently.
SHAPES = {
 'F4F-4': Shape(8.76,11.58,.82,.92,.03,.40,
    ((0,.195,.535),(.18,.204,.523),(.40,.210,.493),(.73,.224,.443),(.94,.234,.420),(.982,.243,.415),(1,.261,.396)),
    2.13,((0,.801,.986),(.24,.827,.991),(.87,.880,.990),(1,.901,.978)),
    ((.18,.732,.990),(.55,.815,.990),(1.35,.866,.986),(1.85,.888,.972),(1.96,.913,.953)),
    (.264,.503,1.29),.174,
    ((.16,.88,.82,-.02),(.22,.98,.98,-.02),(.30,1,1,-.035),(.41,.99,1,-.04),(.52,.86,.89,-.04),(.65,.63,.66,-.06),(.78,.38,.43,-.04),(.91,.18,.25,.02),(1,.026,.08,.10)),'Air | Atlantic blue grey'),
 'SBD-3': Shape(10.06,12.65,.76,.84,-.37,.59,
    ((0,.181,.546),(.26,.181,.536),(.46,.195,.490),(.72,.211,.426),(.88,.228,.379),(.95,.244,.346),(.989,.267,.320),(1,.282,.300)),
    2.70,((0,.762,.943),(.25,.769,.944),(.66,.796,.941),(.90,.813,.919),(.984,.843,.889),(1,.859,.874)),
    ((.13,.690,.996),(.56,.790,.985),(1.2,.831,.966),(1.88,.861,.945),(2.18,.878,.920)),
    (.208,.575,1.29),.165,
    ((.13,.9,.91,0),(.19,.98,1,0),(.29,1,1,-.02),(.42,.94,.96,-.02),(.53,.79,.82,-.035),(.63,.58,.62,-.045),(.80,.32,.37,0),(.94,.135,.18,.055),(1,.025,.07,.05)),'Air | Pacific blue grey'),
 'A6M2': Shape(9.06,12.0,.645,.715,-.31,.54,
    ((0,.192,.496),(.13,.197,.471),(.40,.211,.447),(.71,.226,.409),(.87,.233,.382),(.94,.245,.369),(.985,.272,.337),(1,.293,.311)),
    2.29,((0,.723,.903),(.24,.754,.905),(.80,.808,.884),(.95,.829,.862),(1,.844,.851)),
    ((.08,.696,.976),(.55,.760,.957),(1.15,.819,.934),(1.56,.858,.921),(1.63,.871,.897)),
    (.239,.509,1.02),.195,
    ((.13,.89,.88,0),(.20,.96,.94,-.015),(.29,1,1,-.02),(.43,.94,.93,-.015),(.54,.78,.78,-.02),(.7,.53,.54,0),(.84,.28,.32,.04),(.94,.13,.17,.04),(1,.021,.055,.04)),'Air | warm ash grey'),
 'D3A1': Shape(10.20,14.37,.695,.745,-.34,.66,
    ((0,.169,.487),(.25,.180,.477),(.50,.197,.474),(.70,.222,.454),(.88,.263,.424),(.966,.293,.394),(.993,.306,.372),(1,.321,.349)),
    2.24,((0,.814,.998),(.25,.837,.995),(.65,.865,.985),(.90,.894,.961),(.99,.924,.946),(1,.934,.939)),
    ((.10,.607,.995),(.47,.760,.980),(1.14,.811,.976),(1.75,.854,.963),(1.86,.884,.944)),
    (.236,.501,1.06),.162,
    ((.115,.90,.91,0),(.175,.96,.95,0),(.27,1,1,-.02),(.43,.98,.96,.0),(.53,.88,.81,.0),(.65,.61,.64,.01),(.79,.4,.43,.02),(.91,.193,.26,.02),(1,.027,.06,.01)),'Air | amber grey')
}


def palette():
    for name,col,r,m in [
        ('Atlantic blue grey',(.16,.22,.265),.54,.24),('Pacific blue grey',(.125,.191,.231),.56,.21),
        ('warm ash grey',(.50,.48,.377),.53,.17),('amber grey',(.48,.462,.362),.58,.17),
        ('naval light grey',(.49,.526,.527),.62,.15),('cowl lacquer',(.034,.037,.046),.35,.46),
        ('graphite',(.035,.046,.051),.67,.23),('skin lap',(.102,.119,.125),.57,.30),
        ('dull aluminium',(.38,.392,.383),.43,.62),('blade enamel',(.039,.045,.047),.46,.30),
        ('warm metal',(.33,.28,.214),.47,.56),('cockpit',(.083,.105,.074),.84,.05),
        ('tyre',(.026,.031,.031),.89,.02),('port red',(.46,.029,.016),.27,.28),
        ('starboard green',(.017,.23,.087),.25,.30),('safety yellow',(.72,.50,.068),.50,.19),
        ('canopy',(.215,.315,.344),.16,.18)]:
        material('Air | '+name,col,r,m)
    for spec in SHAPES.values():
        base=materials[spec.paint].diffuse_color
        material(spec.paint+' fabric',tuple(v*1.06+.009 for v in base[:3]),.78,.08)
    mat=materials['Air | canopy']
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Alpha'].default_value=.34
    mat.diffuse_color=(*mat.diffuse_color[:3],.34)


def xat(spec, station):
    return (.44-station)*spec.length


def column(table,t,k):
    return interp([(r[0],r[k]) for r in table],t)


def fuse_section(s,t):
    return column(s.hull,t,1)*s.width,column(s.hull,t,2)*s.height,column(s.hull,t,3)


def fuse_at(s,t,a,expand=0):
    w,h,z=fuse_section(s,t)
    return xat(s,t),(w+expand)*cos(a),z+(h+expand)*sin(a)


def metal_body(p,s,underside,japanese):
    front,back,_=s.cockpit
    ts=sorted({v[0] for v in s.hull}|{front,back}|{j/84 for j in range(84) if j/84>s.hull[0][0]})
    n=48
    vertices=[fuse_at(s,t,tau*i/n) for t in ts for i in range(n)]
    for is_belly,paint in [(False,s.paint),(True,underside)]:
        faces=[]
        for j,(a,b) in enumerate(zip(ts,ts[1:])):
            for k in range(n):
                if front<=(a+b)/2<=back and 6<=k<18:continue
                if (sin(tau*(k+.5)/n)<-.38)!=is_belly:continue
                i=j*n+k;w=j*n+(k+1)%n
                faces.append((i,i+n,w+n,w))
        p.geom(vertices,faces,paint,True)
    for t in (s.cowl+.012,.56,.681,.831):
        if front<t<back:continue
        pipe(p,[fuse_at(s,t,tau*k/48,.003) for k in range(49)],.005,'Air | skin lap',5)
    cow='Air | cowl lacquer' if japanese else s.paint
    # Open annular shell with an actual interior reveal and recessed radial face.
    ringdata=[(s.cowl,.94),(s.cowl-.013,1.035),(.103,1.07),(.064,1.055),(.054,1.01),(.050,.93),(.052,.81),(.060,.76),(.088,.74)]
    def cowlpt(t,ratio,a):return (xat(s,t),s.width*ratio*cos(a),s.height*ratio*.97*sin(a))
    loft(p,[[cowlpt(t,r,tau*k/64) for k in range(64)] for t,r in ringdata],cow,True,False)
    engine=xat(s,.085)
    rod(p,(engine-.035,0,0),(engine,0,0),s.width*.79,'Air | graphite',n=48)
    for j in range(7 if japanese or s==SHAPES['F4F-4'] else 9):
        a=tau*j/(7 if japanese or s==SHAPES['F4F-4'] else 9)+.16
        def cyl(r,dx=0):return(engine+.045+dx,r*cos(a),r*sin(a))
        rod(p,cyl(.15),cyl(s.width*.68),.10,'Air | dull aluminium',.115,12)
        for f in (.42,.49,.56,.63):rod(p,cyl(s.width*f),cyl(s.width*f+.013),.117,'Air | graphite',n=12)
        for offset in (-.055,.055):
            rod(p,(engine+.12,.15*cos(a)+offset,.15*sin(a)),(engine+.105,s.width*.66*cos(a)+offset,s.width*.66*sin(a)),.014,'Air | dull aluminium',n=6)
    oval(p,engine+.09,0,0,.18,.215,.215,'Air | graphite',24,10)
    for side in (-1,1):
        for j in range(6):
            a=side*(.47+j*.42)
            pts=[(xat(s,s.cowl-.032),s.width*1.035*sin(a),s.height*.99*cos(a)),(xat(s,s.cowl-.007),s.width*1.045*sin(a),s.height*cos(a))]
            pipe(p,pts,.007,'Air | skin lap',5)
        rod(p,(xat(s,s.cowl),side*s.width*.8,-.29),(xat(s,s.cowl+.044),side*s.width*.90,-.39),.087,'Air | warm metal',.094,12)


def canopy_point(s,t,a):
    front,back,peak=s.cockpit
    u=front+(back-front)*t;_,w,_=fuse_at(s,u,pi/4)
    roof=column(((0,0),(.17,.94),(.29,1),(.56,.98),(.77,.88),(1,0)),t,1)
    ry,rz,zc=fuse_section(s,u)
    skin=zc+rz*sqrt(max(0.,1.-(w*cos(a)/ry)**2))
    return (xat(s,u),w*cos(a),skin+(peak-zc-rz)*roof*sin(a)**.72)


def canopy(p,s,multi):
    front,back,peak=s.cockpit
    stations=(0,.16,.33,.50,.66,.83,1) if multi else (0,.20,.43,.73,1)
    def pt(t,a):return canopy_point(s,t,a)
    arcs=[pi*k/16 for k in range(17)]
    floor=min(fuse_at(s,u,pi/4)[2] for u in (front,back))-.20
    for side in (-1,1):
        a=0 if side>0 else pi
        lip=[pt(t,a) for t in stations]
        pipe(p,lip,.025,s.paint,7)
        for v,w in zip(lip,lip[1:]):
            sheet(p,[v,w,(w[0],w[1]*.82,floor),(v[0],v[1]*.82,floor)],'Air | cockpit')
    sheet(p,[(xat(s,u),v*.32,floor) for u,v in [(front,-1),(back,-1),(back,1),(front,1)]],'Air | cockpit')
    for t in ((.30,.75) if multi else (.49,)):
        u=front+(back-front)*t;x=xat(s,u)
        oval(p,x-.075,0,floor+.095,.12,.21,.26,'Air | cockpit',16,6)
        aviator(p,x,floor+.42,t<=.5)
        forward=1 if t<=.5 else -1
        oval(p,x-.226*forward,0,floor+.32,.084,.173,.183,'Air | cockpit',18,8)
    dash=xat(s,front+(back-front)*.167)
    oval(p,dash,0,floor+.20,.077,.35,.16,'Air | graphite',20,7)
    for j in range(5):
        y=(j-2)*.088
        rod(p,(dash-.072,y,floor+.23),(dash-.086,y,floor+.23),.030,'Air | dull aluminium',n=10)
    rings=[[pt(t,a) for a in arcs] for t in stations]
    for row in rings:pipe(p,row,.021,s.paint,7)
    for r,q in zip(rings,rings[1:]):
        for j in range(16):sheet(p,[r[j],q[j],q[j+1],r[j+1]],'Air | canopy')
        for j in (0,4,12,16):rod(p,r[j],q[j],.014,s.paint,n=6)
    mast=xat(s,back+.018)
    rod(p,(mast,0,.55),(mast-.11,0,peak+.38),.022,'Air | graphite',.012)
    rod(p,(mast-.11,0,peak+.38),(xat(s,s.fin[-1][1]),0,s.fin[-1][0]),.006,'Cable',n=5)


def foil_point(s,table,span,base,rise,v,u,lower=False,tail=False):
    lead=column(table,v,1);trail=column(table,v,2)
    chord=(trail-lead)*s.length
    # Rounded leading edge and a thin trailing edge. Geometry only, for display.
    thick=(.027 if tail else .054)*chord*(max(0,sin(pi*u**.69))**.66)
    camber=(.004 if tail else .012)*chord*sin(pi*u)
    dihedral=rise*max(0.,(v-.18)/.82)
    return xat(s,lead+u*(trail-lead)),span*v,base+dihedral+camber+(-thick if lower else thick)


def wings(p,s,table,span,base,rise,underside,tail=False):
    vlist=sorted({v[0] for v in table}|{i/32 for i in range(33)})
    us=[(1-cos(j*pi/18))/2 for j in range(19)]
    def at(v,u,lower=False):return foil_point(s,table,span,base,rise,v,u,lower,tail)
    for sign in (-1,1):
        for lo,paint in [(False,s.paint),(True,underside)]:
            verts=[(x,sign*y,z) for v in vlist for u in us for x,y,z in [at(v,u,lo)]]
            faces=[];fabric=[];n=len(us)
            for j in range(len(vlist)-1):
                for k in range(n-1):
                    i=j*n+k;face=(i,i+n,i+n+1,i+1)
                    face=face if (sign==1)!=lo else face[::-1]
                    is_control=(tail or .44<vlist[j]<.96) and us[k]>=.74 and not lo
                    (fabric if is_control else faces).append(face)
            p.geom(verts,faces,paint,True)
            if fabric:p.geom(verts,fabric,s.paint+' fabric',True)
        loop=[at(1,u) for u in us]+[at(1,u,True) for u in us[-2:0:-1]]
        sheet(p,[(x,sign*y,z) for x,y,z in loop],s.paint)
        def skin(v,u):
            x,y,z=at(v,u);return x,sign*y,z+.003
        fractions=(.32,.67) if tail else (.24,.42,.61,.79,.902)
        for v in fractions:
            pipe(p,[skin(v,j/16) for j in range(1,16)],.0038,'Air | skin lap',5)
        line_start=.14 if tail else .44
        pipe(p,[skin(line_start+(.955-line_start)*j/23,.733 if tail else .782) for j in range(24)],.008,'Air | skin lap',6)
        if not tail:
            for j in range(10):
                a=.185+j*.059;b=a+.056
                sheet(p,[skin(.115,a),skin(.175,a),skin(.175,b),skin(.115,b)],'Air | graphite')
            x,y,z=skin(.982,.32)
            oval(p,x,y,z,.068,.034,.025,'Air | port red' if sign==1 else 'Air | starboard green',12,5)
    return at


def insignia(p,typ,pt,r):
    us=typ in ('F4F-4','SBD-3')
    n=50
    for j in range(n):
        a=tau*j/n;b=tau*(j+1)/n
        for k in range(4):
            def paint(t,g,h=0):return pt(r*t*cos(g),r*t*sin(g),h)
            u,v=k/4,(k+1)/4
            pts=[paint(u,a),paint(v,a),paint(v,b)]
            if k:pts.append(paint(u,b))
            sheet(p,pts,'Insignia blue' if us else 'Hinomaru')
    if us:
        for j in range(10):
            a=tau*j/10;b=tau*(j+1)/10;ra=r*(.94 if j%2==0 else .36);rb=r*(.36 if j%2==0 else .94)
            for k in range(4):
                u,v=k/4,(k+1)/4
                def mark(t,ang,rad):return pt(t*rad*cos(ang),t*rad*sin(ang),.0045)
                pts=[mark(u,a,ra),mark(v,a,ra),mark(v,b,rb)]
                if k:pts.append(mark(u,b,rb))
                sheet(p,pts,'US stencil white')


def markings(p,s,typ,at,japanese):
    for sign in (-1,1):
        for lower in (False,True):
            # January 1942 USN scheme: both faces of both wings, plus both fuselage sides.
            v=.673 if japanese else .62;cx=at(v,.47)[0]
            def skin(dx,dy,h):
                q=v+dy/(s.span*.5);edge=at(q,0)[0];chord=edge-at(q,1)[0]
                x,y,z=at(q,(edge-cx-dx)/chord,lower)
                return x,sign*y,z+(-1 if lower else 1)*(.013+h)
            insignia(p,typ,skin,.78 if typ=='D3A1' else .60)
        t=.621 if japanese else .637
        def badge(vert,horiz,h):
            u=t-horiz/s.length;w,rz,z=fuse_section(s,u)
            return xat(s,u),sign*(w*sqrt(max(.04,1-(vert/rz)**2))+.015+h),z+vert
        insignia(p,typ,badge,.33 if japanese else .355)


def fin(p,s):
    # Symmetric lenticular sections avoid slab silhouettes in front/rear views.
    rows=[]
    for z,a,b in s.fin:
        us=[(1-cos(i*pi/12))/2 for i in range(13)]
        def point(u,side):
            return xat(s,a+(b-a)*u),side*(.013+.055*sin(pi*u)**.66),z
        rows.append([point(u,1) for u in us]+[point(u,-1) for u in us[::-1]])
    loft(p,rows,s.paint,True)
    for side in (-1,1):
        pipe(p,[(xat(s,a+(b-a)*.69),side*.068,z) for z,a,b in s.fin[:-1]],.009,'Air | skin lap',5)


def prop(p,s,typ):
    japanese=typ in ('A6M2','D3A1')
    # Mesh origin is the hub. The blades all share the same swept, twisted sections.
    for k in range(3):
        theta=tau*k/3+.19
        rings=[]
        for r,w,skew,slope in [(.12,.045,0,.7),(.34,.098,.013,.59),(.70,.145,.05,.40),(1.08,.134,.084,.29),(1.39,.074,.073,.22),(1.49,.018,.043,.19)]:
            ring=[]
            for j in range(12):
                a=tau*j/12;v=w*cos(a)
                ring.append((v*slope+.021*sin(a),r*cos(theta)-(v+skew)*sin(theta),r*sin(theta)+(v+skew)*cos(theta)))
            rings.append(ring)
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            loft(p,[a,b],'Air | safety yellow' if not japanese and j==4 else ('Air | warm metal' if japanese else 'Air | blade enamel'),True,j==4)
    nose=.034*s.length
    rings=[[(x,r*cos(tau*j/32),r*sin(tau*j/32)) for j in range(32)] for x,r in [(-.11,.16),(0,.22),(nose*.37,.196),(nose*.76,.128),(nose,.019)]]
    loft(p,rings,('Air | dull aluminium' if japanese else 'Air | graphite'),True)


def wheel(p,x,y,z,r):
    sections=[(-.109,.71),(-.103,.86),(-.079,.96),(-.038,1),(.038,1),(.079,.96),(.103,.86),(.109,.71)]
    rings=[[(x+r*k*cos(tau*j/32),y+v,z+r*k*sin(tau*j/32)) for j in range(32)] for v,k in sections]
    loft(p,rings,'Air | tyre',True)
    rod(p,(x,y-.112,z),(x,y+.112,z),r*.55,'Air | dull aluminium',n=28)
    for sign in (-1,1):
        rod(p,(x,y+sign*.112,z),(x,y+sign*.125,z),r*.245,'Air | graphite',n=16)


def gear(p,s,val):
    for sign in (-1,1):
        y=sign*(1.65 if val else 1.70);x=1.07 if val else .94;z=-1.50
        wheel(p,x,y,z,.34 if val else .31)
        rod(p,(x-.15,y*.77,-.31),(x,y,-1.51),.076,'Air | dull aluminium',.058,12)
        if val:
            # Streamlined spat with a round nose, deep sides and a drawn-out tail.
            rings=[]
            for dx,r,h,cz in [(-.84,.016,.05,-1.37),(-.63,.087,.15,-1.34),(-.32,.157,.25,-1.32),(.03,.184,.31,-1.36),(.29,.14,.23,-1.40),(.39,.048,.12,-1.43)]:
                rings.append([(x+dx,y+r*cos(tau*j/28),cz+h*sin(tau*j/28)) for j in range(28)])
            loft(p,rings,s.paint,True)
            oval(p,x-.077,y,-.84,.19,.078,.54,s.paint,20,8)
        else:
            rod(p,(x-.64,y*.66,-.35),(x-.01,y,-1.31),.040,'Air | graphite',n=8)
            rod(p,(x,y,-1.07),(x,y,-1.49),.058,'Air | dull aluminium',n=10)
            pts=[(x-.22,y,-.62),(x+.14,y,-.57),(x+.18,y,-1.30),(x-.14,y,-1.36)]
            sheet(p,pts,s.paint)
    x=-4.68 if not val else -4.63
    rod(p,(x+.24,0,-.15),(x,0,-.62),.05,'Air | dull aluminium',n=10)
    wheel(p,x,0,-.62,.19 if val else .18)


def dive_panels(p,s,at):
    # Exposed red inner faces with actual openings, following the tapered wing.
    for side in (-1,1):
        def pt(v,w):
            y=.95+3.85*v
            x,_,z=at(y/(s.span*.5),.73)
            return x-.29*w,side*y,z+.029+.40*w
        for k in range(24):
            for row in range(3):
                def uv(a,b):return pt((k+a)/24,(row+b)/3)
                hole=[];edge=[]
                for j in range(12):
                    a=tau*j/12;dx=cos(a);dy=sin(a);m=max(abs(dx),abs(dy))
                    hole.append(uv(.5+dx*.35,.5+dy*.35));edge.append(uv(.5+.5*dx/m,.5+.5*dy/m))
                for j in range(12):
                    n=(j+1)%12;sheet(p,[hole[j],edge[j],edge[n],hole[n]],'Brake lacquer')
        pipe(p,[pt(j/18,1) for j in range(19)],.012,s.paint,6)


def airframe(col,typ):
    s=SHAPES[typ];p=MeshPart(col,typ+' | reconstructed airframe')
    japanese=typ in ('A6M2','D3A1')
    underside=s.paint if japanese else 'Air | naval light grey'
    metal_body(p,s,underside,japanese);canopy(p,s,typ in ('SBD-3','D3A1'))
    at=wings(p,s,s.wing,s.span/2,s.root,s.tip_rise,underside)
    wings(p,s,s.tail,s.tailspan,.17,.12,underside,True);fin(p,s);markings(p,s,typ,at,japanese)
    if typ=='F4F-4':
        for sign in (-1,1):
            fold=[]
            for u,v in [(.05,.355),(.18,.346),(.37,.334),(.57,.314),(.77,.296),(.96,.278)]:
                x,y,z=at(v,u);fold.append((x,sign*y,z+.005))
            pipe(p,fold,.008,'Air | skin lap',6)
        # In flight the outside faces of the retracted wheels remain visible on the Wildcat.
        x=xat(s,.261);z=-.39
        for side in (-1,1):
            w,rz,zc=fuse_section(s,.261)
            y=side*(w*sqrt(1-((z-zc)/rz)**2)-.08)
            wheel(p,x,y,z,.315)
    if typ=='D3A1':gear(p,s,True)
    if typ=='SBD-3':dive_panels(p,s,at)
    return p.finish()

