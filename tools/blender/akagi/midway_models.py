"""Exterior aircraft, Haruna and Nautilus for the Midway film. Metres, nose +X."""
from math import cos, pi, sin, sqrt, tau
from forms import MeshPart, box, loft, material, materials, oval, pipe, rod, sheet, slab
from sortie_aircraft import aviator, longitudinal


def palette():
    import bpy
    materials.update({m.name.removesuffix('.001'):m for m in bpy.data.materials})
    for name, rgb, rough, metal in [
        ('Blue gray upper',(.12,.174,.223),.57,.19),
        ('Chalked blue gray',(.167,.214,.249),.64,.16),
        ('Light gray underside',(.46,.50,.49),.67,.13),
        ('IJN grey green',(.478,.489,.399),.61,.17),
        ('US stencil white',(.83,.84,.78),.67,.06),
        ('Insignia blue',(.019,.040,.075),.63,.14),
        ('Panel joint',(.077,.097,.101),.69,.15),
        ('Aluminium lip',(.38,.42,.411),.42,.62),
        ('Brake lacquer',(.36,.039,.028),.57,.24),
        ('Smoke glass',(.13,.245,.29),.20,.46),
        ('Oxide black',(.028,.036,.039),.53,.34),
        ('Signal yellow',(.77,.51,.077),.63,.10),
        ('Kure grey',(.20,.238,.254),.68,.27),
        ('Haruna weather deck',(.35,.303,.225),.78,.13),
        ('Ocean grey',(.138,.196,.215),.63,.32),
        ('Pressure hull',(.067,.108,.124),.52,.36),
        ('Wet casing',(.103,.154,.166),.49,.33),
        ('Phosphor',(.36,.51,.48),.52,.06),
    ]: material(name,rgb,rough,metal)
    shader=next(n for n in materials['Smoke glass'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Alpha'].default_value=.49


# x, semispan, fin height, cockpit ends, cowl radius
AIR = {'F4F-4':(8.76,5.80,1.92,(-.61,1.15),.81),
       'SBD-3':(10.06,6.33,2.13,(-2.24,1.02),.81),
       'A6M2':(9.06,6.00,1.86,(-1.30,.59),.71)}


def emblem(p,typ,point,r):
    # White star in a blue disk, with the 1942 red center removed.
    mat='Hinomaru' if typ=='A6M2' else 'Insignia blue'
    def fan(radius,angle,extra):
        return point(radius*cos(angle),radius*sin(angle),extra)
    for j in range(48):
        a=tau*j/48;b=tau*(j+1)/48
        for ring in range(4):
            low=ring*r/4;high=(ring+1)*r/4
            verts=[fan(low,a,0),fan(high,a,0),fan(high,b,0)]
            if ring:verts.append(fan(low,b,0))
            sheet(p,verts,mat)
    if typ!='A6M2':
        for j in range(10):
            a=pi/2+tau*j/10;b=a+tau/10
            ra=r*(.98 if j%2==0 else .38); rb=r*(.38 if j%2==0 else .98)
            A=(ra*cos(a),ra*sin(a));B=(rb*cos(b),rb*sin(b))
            for row in range(4):
                low=row/4;high=(row+1)/4
                verts=[point(A[0]*low,A[1]*low,.012),point(A[0]*high,A[1]*high,.012),point(B[0]*high,B[1]*high,.012)]
                if row:verts.append(point(B[0]*low,B[1]*low,.012))
                sheet(p,verts,'US stencil white')


def brake(p,side):
    # Red inner faces and open holes on the raised SBD split flap.
    for row in range(3):
        for col in range(23):
            y0=1.15+col*.162; z0=.077+row*.137
            def pt(u,v):
                z=z0+v*.137
                return (-1.08-.31*z-(y0+u*.162)*.062,side*(y0+u*.162),z)
            ring=[pt(.5+.34*cos(tau*j/12),.5+.34*sin(tau*j/12)) for j in range(12)]
            edge=[]
            for j in range(12):
                a=tau*j/12; dx=cos(a);dy=sin(a);m=max(abs(dx),abs(dy))
                edge.append(pt(.5+.50*dx/m,.5+.50*dy/m))
            for j in range(12):
                k=(j+1)%12;sheet(p,[ring[j],edge[j],edge[k],ring[k]],'Brake lacquer')


def airframe(col,typ):
    length,span,fin,(back,front),rad=AIR[typ]
    p=MeshPart(col,typ+' • master airframe')
    f=length*.43; tail=f-length
    top='IJN grey green' if typ=='A6M2' else 'Blue gray upper'
    belly='IJN grey green' if typ=='A6M2' else 'Light gray underside'
    sections=[(tail,.05,.11,.22),(tail+.48,.18,.31,.22),(tail+1.4,.34,.49,.17),
              (-2.45,.51,.63,.10),(-1.50,.64,.71,.08),(-.35,.75,.78,.06),
              (1.25,rad,.81,0),(f-1.31,rad*.96,.79,0),(f-.39,rad*.92,.70,0)]
    sections.sort()
    n=40
    rings=[[(x,w*cos(tau*j/n),z+h*sin(tau*j/n)) for j in range(n)] for x,w,h,z in sections]
    for a,b in zip(rings,rings[1:]):
        for j in range(n):
            k=(j+1)%n;p.geom([a[j],a[k],b[k],b[j]],[(0,1,2,3)],belly if sin(tau*(j+.5)/n)<-.32 else top,True)
    cowl=top if typ!='A6M2' else 'Oxide black'
    longitudinal(p,[(f-1.32,rad*.96,rad*.96,0),(f-1.15,rad*1.07,rad*1.07,0),
                    (f-.51,rad*1.08,rad*1.08,0),(f-.23,rad*.99,rad*.99,0),
                    (f-.209,rad*.84,rad*.84,0),(f-.34,rad*.80,rad*.80,0)],cowl)
    rod(p,(f-.34,0,0),(f-.326,0,0),rad*.8,'Oxide black',n=40)
    for j in range(14):
        a=tau*j/14
        rod(p,(f-.29,.17*cos(a),.17*sin(a)),(f-.26,.59*cos(a),.59*sin(a)),.068,'Aluminium lip')
        y,z=rad*1.064*cos(a),rad*1.064*sin(a)
        rod(p,(f-1.1,y,z),(f-1.26,y,z),.009,'Panel joint',n=4)
    oval(p,f-.035,0,0,.31 if typ=='A6M2' else .20,.19,.19,'Aluminium lip',24,10)
    # Variable chord sections and leading-edge camber distinguish the three planforms.
    profiles={
      'F4F-4':[(0,-1.36,1.34),(.63,-1.28,.98),(.85,-1.18,.66),(.96,-.97,.43),(1,-.53,.08)],
      'SBD-3':[(0,-1.37,1.55),(.34,-1.30,1.35),(.76,-1.41,.68),(.95,-1.28,.23),(1,-.89,-.27)],
      'A6M2':[(0,-1.49,1.24),(.57,-1.26,1.02),(.84,-.99,.62),(.96,-.73,.32),(1,-.32,-.06)]}[typ]
    from forms import interp
    root=.03 if typ=='F4F-4' else -.34
    def wing(side,sy,u,lower=False):
        v=sy/span;r=interp([(a,b) for a,b,c in profiles],v);q=interp([(a,c) for a,b,c in profiles],v)
        h=(q-r)*.079*sin(pi*u)**.73
        return (q-(q-r)*u,side*sy,root+sy*.074+h*(-.58 if lower else 1))
    for s in (-1,1):
        spans=sorted({v*span for v,r,q in profiles}|{span*j/14 for j in range(15)})
        for a,b in zip(spans,spans[1:]):
            for lo,m in [(False,top),(True,belly)]:
                for j in range(8):
                    u=j/8;v=(j+1)/8
                    p.geom([wing(s,a,u,lo),wing(s,b,u,lo),wing(s,b,v,lo),wing(s,a,v,lo)],[(0,1,2,3)],m,True)
        for y in (.40*span,.66*span,.81*span):
            pipe(p,[wing(s,y,j/12) for j in range(1,12)],.008,'Panel joint',5)
        pipe(p,[wing(s,y,.77) for y in spans if y>.35*span],.014,'Panel joint',5)
        if s==1 or typ=='A6M2':
            cy=span*.68;cx=wing(s,cy,.48)[0]
            def decal(u,v,h):
                sy=cy+v;r=wing(s,sy,1)[0];q=wing(s,sy,0)[0];z=wing(s,sy,max(0,min(1,(q-cx-u)/(q-r))))[2]
                return (cx+u,s*sy,z+.035+h)
            # Tessellation lets insignia follow the wing crown without the white paint clipping.
            emblem(p,typ,decal,.61 if typ=='A6M2' else .70)
        finedge=[(tail+.32,.1),(tail+.07,.89),(tail+.14,fin*.85),(tail+.49,fin),(tail+.85,fin*.98),(tail+1.18,fin*.77),(tail+2.34,.24)]
        if s==1:loft(p,[[(x,yy,z) for x,z in finedge] for yy in (-.056,.056)],top)
        outline=[(tail+.40,.06),(tail+.37,1.56),(tail+.50,2.01),(tail+.88,2.22),(tail+1.26,2.16),(tail+1.87,1.35),(tail+2.34,.06)]
        loft(p,[[(x,s*y,.22+y*.045+dz) for x,y in outline] for dz in (0,.064)],top,True)
        if typ=='SBD-3':brake(p,s)
        # Fuselage insignia lies along the local fuselage taper.
        cx=-2.73 if typ=='SBD-3' else -2.18; cz=.18
        def sidepoint(u,v,h):
            x=cx+u;ry,rz,zc=[interp([(t[0],t[j]) for t in sections],x) for j in (1,2,3)]
            return (x,s*(ry*sqrt(max(.10,1-((cz+v-zc)/rz)**2))+.041+h),cz+v)
        emblem(p,typ,sidepoint,.32)
    # Access covers, lapped fuselage stations and the matte wing-root walkway.
    for i in (2,3,4,6):
        x,w,h,z=sections[i]
        pts=[(x,(w+.005)*cos(tau*k/50),z+(h+.005)*sin(tau*k/50)) for k in range(51)]
        pipe(p,pts,.009,'Panel joint',5)
        for k in range(0,30,2):
            a=tau*k/30;oval(p,x+.031,(w+.006)*cos(a),z+(h+.006)*sin(a),.013,.013,.013,'Aluminium lip',6,3)
    for s in (-1,1):
        def skin(y,u,h):
            x,Y,z=wing(s,y,u);return(x,Y,z+h)
        for k in range(7):
            u=.28+k*.083; sheet(p,[skin(.66,u,.013),skin(1.02,u,.013),skin(1.00,u+.077,.013),skin(.66,u+.077,.013)],'Panel joint')
        for y in (1.35,2.65,3.72):
            for k in range(9):
                x,Y,z=skin(y,.24+k*.061,.013);oval(p,x,Y,z,.014,.014,.006,'Aluminium lip',6,3)
    # Slanted dark windscreen sill and two exhaust stubs below the cowling.
    for s in (-1,1):
        rod(p,(f-1.14,s*rad*.76,-.32),(f-1.52,s*rad*.83,-.43),.106,'Oxide black',.125)
    # Structural canopy bows, pilot silhouettes, longitudinal glazing bars.
    count=7 if typ=='SBD-3' else 4
    rows=[]
    for j in range(count+1):
        t=j/count;x=back+(front-back)*t;w=.38+.095*sin(pi*t);h=.17+.39*sin(pi*t)**.68
        rows.append([(x,w*cos(pi*k/12),.72+h*sin(pi*k/12)) for k in range(13)])
    for row in rows:pipe(p,row,.025,top,6)
    for a,b in zip(rows,rows[1:]):
        for j in range(12): sheet(p,[a[j],a[j+1],b[j+1],b[j]],'Smoke glass')
        for j in (0,3,9,12):rod(p,a[j],b[j],.017,top,n=6)
    aviator(p,front-.64,.99)
    if typ=='SBD-3':aviator(p,back+.69,.97,False)
    mast=front-.92
    rod(p,(mast,.06,1.18),(mast-.14,.06,1.97),.026,'Oxide black',n=6)
    rod(p,(mast-.14,.06,1.97),(tail+.60,0,fin),.009,'Cable',n=5)
    return p.finish(),f


def propeller(col,typ,x):
    p=MeshPart(col,typ+' • blurred rotating propeller')
    for j in range(3):
        a=tau*j/3
        for lo,hi,m in [(-.49,-.17,'D3A • translucent propeller edge'),(-.17,.03,'D3A • propeller sweep'),(.03,.115,'D3A • shutter core')]:
            for k in range(5):
                a0=a+lo+(hi-lo)*k/5;a1=a0+(hi-lo)/5
                sheet(p,[(0,r*cos(b),r*sin(b)) for r,b in ((.21,a0),(1.53,a0),(1.53,a1),(.21,a1))],m)
        sheet(p,[(.012,r*cos(a+b),r*sin(a+b)) for r,b in ((1.40,.034),(1.51,.034),(1.51,.111),(1.40,.111))],'Signal yellow')
    ob=p.finish();ob.location.x=x+.13
    return ob


def haruna(col):
    p=MeshPart(col,'Haruna • Kongo-class battleship and foaming wake')
    sec=[(-110,1,4.1),(-105,8,5.1),(-89,12.3,5.3),(-65,14.5,5.5),(-25,15.3,6.0),(32,15.3,6.2),(66,13.6,7.3),(94,7.2,9.0),(111,.20,10.6)]
    for a,b in zip(sec,sec[1:]):
        def ring(s):
            x,y,z=s;return [(x,-y*.63,-5),(x,-y,1),(x,-y,z),(x,y,z),(x,y,1),(x,y*.63,-5)]
        a,b=ring(a),ring(b)
        for i in range(6):p.geom([a[i],a[(i+1)%6],b[(i+1)%6],b[i]],[(0,1,2,3)],'Haruna weather deck' if i==2 else 'Kure grey',True)
    for x,z in [(65,8.6),(44,11.3),(-48,10.9),(-72,7.7)]:
        rod(p,(x,0,z-2),(x,0,z+1),5.4,'Kure grey',n=32)
        slab(p,[(x-5,-5.5),(x+3.3,-5.5),(x+6,-3),(x+6,3),(x+3.3,5.5),(x-5,5.5)],z,z+3.2,'Kure grey')
        for s in (-2.0,2.0):
            direction=1 if x>0 else -1
            rod(p,(x+4*direction,s,z+2.2),(x+16.6*direction,s,z+3.0),.48,'Kure grey',.36,n=10)
    box(p,4,0,8.7,82,18,5.3,'Kure grey')
    for x,z,l,w in [(26,13,18,16),(25,16,15,14),(24,19,12,12),(23,23,9,9),(23,27,7,8),(23,30.6,6,7),(23,34,5,5)]:
        box(p,x,0,z,l*.79,w*.78,4,'Kure grey');box(p,x,0,z+1.6,l,w,.62,'Ocean grey')
    for x,h in [(-13,22),(-29,26),(22.4,44)]:
        if x==-13:rod(p,(x,0,10),(x-2,0,h),3.15,'Kure grey',2.75,28)
        else:
            rod(p,(x,0,9),(x-1,0,h),.46,'Ocean grey',.13)
            for s in (-1,1):rod(p,(x-5,s*3.8,11),(x-1,0,h-5),.28,'Ocean grey')
            rod(p,(x-1,-5,h-4),(x-1,5,h-4),.17,'Kure grey')
    for x in (-42,-22,-4,9,36):
        for s in (-1,1):rod(p,(x,s*9.0,9.2),(x,s*9,11.2),1.7,'Kure grey',n=16)
    for s in (-1,1):
        for j in range(56):
            x=103-4.4*j;y=s*(2+min(13,max(0,103-x)*.16)+max(0,-x-60)*.045)
            oval(p,x,y,.16,5.4,.65+.014*j,.23,'Fleet • wake',8,3)
    return p.finish()


def nautilus(col):
    p=MeshPart(col,'USS Nautilus SS-168 • interwar cruiser submarine')
    profiles=[(-55,.18,.53,0),(-52,1.9,1.7,0),(-45,3.05,3.2,0),(-35,4.35,4.4,.1),(-16,4.94,5.0,0),
              (12,5.0,5.12,0),(32,4.55,4.52,.18),(45,3.25,3.72,.55),(54,1.6,2.92,1.20),(56,.24,2.05,1.43)]
    longitudinal(p,profiles,'Pressure hull',48)
    casing=[(-48,.4,3.6),(-38,2.7,4.64),(-14,3.37,5.14),(24,3.31,5.21),(44,2.45,4.83),(55,.28,4.0)]
    loft(p,[[(x,-w,z-1.3),(x,-w,z),(x,w,z),(x,w,z-1.3)] for x,w,z in casing],'Wet casing',True)
    sail=[(-8,-.8),(-6.4,-1.7),(1.7,-1.7),(5.4,-1.05),(6,0),(4.7,1.25),(1.5,1.7),(-6.4,1.7),(-8,.8)]
    slab(p,sail,5.02,8.74,'Wet casing');slab(p,[(x*.76+1,y*.84) for x,y in sail],8.74,10.43,'Ocean grey')
    # Open lookout gallery, curved fairwater top, bridge slits and mast fittings.
    bridge=[(-4.7,-1.72),(.4,-1.78),(3.1,-1.23),(4.05,-.48),(4.05,.48),(3.1,1.23),(.4,1.78),(-4.7,1.72),(-5.3,.81),(-5.3,-.81)]
    slab(p,bridge,9.49,9.68,'Wet casing')
    for a,b in zip(bridge,bridge[1:]+bridge[:1]):
        rod(p,(*a,9.68),(*a,10.64),.055,'Wet casing',n=6)
        for z in (10.17,10.64):rod(p,(*a,z),(*b,z),.05,'Ocean grey',n=6)
    for s in (-1,1):
        for j in range(5):box(p,-3.45+j*1.05,s*1.7,8.16,.56,.056,.29,'Oxide black')
        for x in (-34,-18,-8,11,29):
            tip=3.5 if abs(x)>25 else 4.7
            for k in range(13):
                a=pi*.30+k*.095;b=a+.095
                rod(p,(x,s*tip*sin(a),tip*cos(a)),(x,s*tip*sin(b),tip*cos(b)),.030,'Wet casing',n=5)
        for x in (-38,37):
            rod(p,(x,s*1.1,5.4),(1,s*.1,13.0),.032,'Wet casing',n=5)
    for j in range(8):rod(p,(-5.2,-1.71,5.6+j*.39),(-4.63,-1.71,5.6+j*.39),.04,'Ocean grey',n=5)
    rod(p,(-.5,0,9.6),(-.5,0,14.6),.18,'Wet casing',.13)
    rod(p,(1.5,0,10),(1.5,0,15.3),.14,'Wet casing',.11)
    for x in (-22,19):
        rod(p,(x,0,5),(x,0,6.14),.76,'Wet casing',n=20)
        rod(p,(x-1.5,0,6.41),(x+2,0,6.64),.43,'Pressure hull')
        rod(p,(x+1,0,6.61),(x+5.5,0,7.01),.21,'Wet casing',.135)
    for s in (-1,1):
        for j in range(52):
            x=-38+j*1.51; y=min(3.32,2.65+(x+38)*.05) if x<0 else min(3.31,2.55+(42-x)*.055)
            box(p,x,s*(y+.012),4.34,.77,.055,.22,'Oxide black')
        for x,z,span in [(-48,-.3,6.6),(40,1.1,6.4)]:
            loft(p,[[(x-3.1,s*1.3,z+h),(x-3.4,s*span,z+h),(x-.6,s*(span+.5),z+h),(x+2,s*1.5,z+h)] for h in (-.11,.11)],'Wet casing')
        for j in range(15):
            x=-27+j*3.1
            rod(p,(x,s*2.4,5.11),(x,s*2.4,5.88),.037,'Wet casing',n=4)
        rod(p,(-27,s*2.4,5.88),(16.5,s*2.4,5.88),.035,'Wet casing',n=4)
    return p.finish()



def stern_details(col,hull):
    p=MeshPart(col,'Nautilus • stern rudder, shafts and bronze screws')
    rudder=[(-53.3,.62),(-56.6,2.8),(-58.2,2.65),(-58.6,-2.4),(-57.0,-4.4),(-54.7,-4.15),(-52.5,-1.10)]
    loft(p,[[(x,y,z) for x,z in rudder] for y in (-.12,.12)],'Wet casing',True)
    for side in (-1,1):
        center=(-53.16,side*2.7,-1.25)
        rod(p,(-44,side*2.25,-1.42),center,.19,'Wet casing',.16,n=12)
        oval(p,*center,.60,.32,.32,'Propeller bronze',18,8)
        for j in range(3):
            a=tau*j/3+side*.47
            profile=[(.1,-.27),(.73,-.39),(1.56,-.18),(1.83,.06),(1.81,.22),(1.43,.43),(.69,.33),(.15,.22)]
            shape=[(center[0]-.20*r/1.8,center[1]+r*cos(a+theta),center[2]+r*sin(a+theta)) for r,theta in profile]
            loft(p,[shape,[(x+.065,y,z) for x,y,z in shape]],'Propeller bronze',True)
        for x in range(-29,34,4):
            for j in range(4):
                box(p,x+j*.34,side*2.07,5.24,.12,.49,.032,'Oxide black')
    ob=p.finish();ob.parent=hull
