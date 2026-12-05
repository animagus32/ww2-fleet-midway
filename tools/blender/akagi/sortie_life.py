"""A working deck in spring 1942. Dimensions in metres, bow towards +X.

The men and equipment clusters are interpretative set dressing. The separate
island-cladding reconstruction uses the historical photograph as its reference.
"""
import math
import random
from mathutils import Vector

from forms import (
    box, collection, loft, material, materials, oval, part, pipe, rod, sheet, slab,
)
from ship import deckz


def palette():
    colors = [
        ('Sack | flax', (.355,.253,.145), .93),
        ('Sack | sun bleached', (.488,.385,.235), .96),
        ('Sack | damp base', (.252,.185,.110), .96),
        ('Sack | seam twine', (.235,.170,.094), .96),
        ('Gear | flax line', (.288,.218,.132), .90),
        ('Gear | scuffed hose', (.064,.071,.063), .79),
        ('Gear | canvas olive', (.201,.221,.154), .96),
        ('Gear | worn wood edges', (.45,.302,.147), .83),
        ('Gear | chock timber', (.391,.274,.139), .84),
        ('Dress | faded navy', (.064,.094,.113), .91),
        ('Dress | cotton drill', (.549,.524,.413), .93),
        ('Dress | faded khaki', (.338,.301,.206), .92),
        ('Dress | faded shirt', (.648,.620,.505), .93),
        ('Dress | cap band', (.128,.137,.12), .88),
        ('Dress | leather', (.122,.075,.043), .76),
        ('Dress | skin', (.47,.282,.177), .77),
        ('Dress | skin shade', (.292,.166,.105), .82),
        ('Dress | hair', (.046,.035,.028), .78),
    ]
    for name,color,rough in colors:
        if name not in materials:
            material(name,color,rough)
    material('Gear | weathered chest boards',(.245,.139,.069),.78,.07,(2.1,34,54))
    # Woven surface is only visible when the camera is down at plank level.
    for key in ('Sack | flax','Sack | sun bleached','Sack | damp base'):
        nodes=materials[key].node_tree.nodes
        links=materials[key].node_tree.links
        bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        grime=nodes.new('ShaderNodeTexNoise');grime.inputs['Scale'].default_value=12
        grime.inputs['Detail'].default_value=3.5
        geo=nodes.new('ShaderNodeNewGeometry');links.new(geo.outputs['Position'],grime.inputs['Vector'])
        dye=nodes.new('ShaderNodeValToRGB');rgb=bs.inputs['Base Color'].default_value[:3]
        for el,level,k in zip(dye.color_ramp.elements,[.29,.72],[.54,1.12]):
            el.position=level;el.color=(*(c*k for c in rgb),1)
        links.new(grime.outputs['Fac'],dye.inputs[0]);links.new(dye.outputs[0],bs.inputs['Base Color'])
        if bs.inputs['Normal'].is_linked:
            continue
        coord=nodes.new('ShaderNodeTexCoord')
        waves=[]
        for direction,k in [('X',225),('Y',210)]:
            w=nodes.new('ShaderNodeTexWave'); w.bands_direction=direction
            w.inputs['Scale'].default_value=k
            w.inputs['Distortion'].default_value=.69
            links.new(coord.outputs['Object'],w.inputs['Vector']); waves.append(w)
        weave=nodes.new('ShaderNodeMath'); weave.operation='MULTIPLY'
        links.new(waves[0].outputs['Fac'],weave.inputs[0]);links.new(waves[1].outputs['Fac'],weave.inputs[1])
        bump=nodes.new('ShaderNodeBump'); bump.inputs['Distance'].default_value=.00085
        bump.inputs['Strength'].default_value=.22
        links.new(weave.outputs[0],bump.inputs['Height']);links.new(bump.outputs[0],bs.inputs['Normal'])


def place_new(p, start, pos, degrees, scale=1):
    """Transform just the component appended since start; keep one inspectable mesh."""
    a=math.radians(degrees); c,s=math.cos(a),math.sin(a)
    ox,oy,oz=pos
    for j in range(start,len(p.verts)):
        x,y,z=p.verts[j]
        p.verts[j]=(ox+scale*(c*x-s*y),oy+scale*(s*x+c*y),oz+scale*z)


def bag(p,pos,angle,length,width,height,tone,seed):
    """Soft cross-sections run into a gathered and tied mouth; support plane is z=0."""
    start=len(p.verts); rand=random.Random(seed); phase=rand.uniform(0,6)
    rings=[]; ns=28
    profile=[(-.51,.08,.27),(-.495,.77,.65),(-.44,.94,.83),(-.31,1.03,.98),
             (-.12,1.04,1.02),(.08,1.035,1.04),(.25,1.,.99),(.34,.94,.90),
             (.39,.78,.80),(.44,.48,.64),(.48,.16,.42),(.53,.15,.43),(.57,.37,.61)]
    for i,(along,wide,deep) in enumerate(profile):
        ring=[]
        for k in range(ns):
            a=math.tau*k/ns
            co,si=math.cos(a),math.sin(a)
            # Compression at the bottom, rounded shoulders, tiny lengthwise creases.
            y=math.copysign(abs(co)**.70,co)*width*.5*wide
            mid=height*(.49+.018*math.sin(along*5+phase))
            z=mid+height*.49*deep*math.copysign(abs(si)**.61,si)
            if si<-.56 and -0.40<along<.32:
                z=max(.003,.42*z)
            fold=(.014*math.cos(5*a+along*14+phase)+.006*math.cos(11*a+phase))
            if along>.21:
                z-=.013*max(0,math.cos(a*5-along*8+phase))**5*max(0,si)
            if along<-.23:
                y+=.010*math.sin(4*a+phase+along*10)*abs(co)
            edge=abs(along)**1.1 +.08
            ring.append((along*length+.008*math.cos(2*a+phase),y+fold*edge*co,
                         max(.001,z+fold*edge*si)))
        rings.append(ring)
    loft(p,rings,tone,True)
    for k in [1,13]:
        seam=[row[k] for row in rings[1:11]]
        pipe(p,seam,.006,'Sack | seam twine',n=4)
    # Short gathered stitches at the closed end, below the broad top surface.
    for k in (1,3,5,7,9,11,13):
        a=Vector(rings[1][k]); b=Vector(rings[1][(k+1)%ns])
        a.x-=.003; b.x-=.003
        rod(p,a,a.lerp(b,.65),.004,'Sack | seam twine',n=4)
    tie=rings[-2]
    pipe(p,tie+[tie[0]],.009,'Gear | flax line',n=5)
    a=Vector(tie[19])
    pipe(p,[a,a+Vector((.018,.02,-.026)),a+Vector((.033,.049,-.044))],.008,'Gear | flax line',n=4)
    place_new(p,start,pos,angle)


def sandbags(col):
    p=part(col,'Sacks • compressed staggered reserve with stitched ends')
    base=deckz(-11.65)+.030
    for row in range(2):
        for i in range(3):
            seed=10+row*7+i
            rand=random.Random(seed)
            bag(p,(-12.78+.84*i,13.11+.414*row,base),rand.uniform(-4.8,4.8)+180*((i+row)%2),
                .81+rand.uniform(-.03,.03),.448,.217+rand.uniform(-.013,.013),
                ['Sack | damp base','Sack | flax','Sack | damp base'][i],seed)
    for row in range(2):
        for i in range(2):
            bag(p,(-12.34+i*.86,13.14+.39*row,base+.193),184*(row%2)-2*i,.84,.438,.234,
                ['Sack | flax','Sack | sun bleached'][(i+row)%2],30+i+4*row)
    bag(p,(-11.80,13.31,base+.403),11,.80,.418,.23,'Sack | sun bleached',53)


def field_kit(col):
    p=part(col,'Tool chest • open lid, tray, hand tools and worn corners')
    start=len(p.verts)
    # The rear board and lid open towards the island; joinery and handle clear the tools.
    for xx in (-.435,.435):
        box(p,xx,0,.20,.045,.45,.36,'Gear | weathered chest boards')
    for yy in (-.207,.207):
        box(p,0,yy,.20,.90,.036,.36,'Gear | weathered chest boards')
        for h in [.105,.216,.322]:
            box(p,0,yy*1.08,h,.86,.009,.006,'Gear | worn wood edges')
    box(p,0,0,.040,.90,.45,.065,'Gear | weathered chest boards')
    box(p,-.005,-.095,.163,.82,.176,.028,'Launch interior')
    box(p,.13,.081,.149,.029,.175,.21,'Gear | worn wood edges')
    for xx in (-.445,.445):
        for yy in (-.218,.218):
            box(p,xx,yy,.073,.046,.045,.126,'Shadow steel')
    front=Vector((0,.204,.383)); top=Vector((0,.294,.764))
    rings=[[(sgn*.45,v.y+offset,v.z) for sgn,v in [(-1,front),(1,front),(1,top),(-1,top)]]
           for offset in [0,.031]]
    loft(p,rings,'Gear | weathered chest boards')
    for xx in (-.33,.33):
        rod(p,(xx-.065,.211,.389),(xx+.065,.211,.389),.017,'Brass')
        rod(p,(xx,.213,.412),(xx,.280,.726),.021,'Gear | worn wood edges',n=5)
    box(p,0,-.230,.30,.088,.017,.075,'Brass')
    pipe(p,[(-.104,-.229,.22),(-.104,-.273,.204),(.104,-.273,.204),(.104,-.229,.22)],.011,'Shadow steel')
    for i,(a,b) in enumerate([((-.33,-.11,.186),(-.075,-.07,.193)),((-.13,-.15,.196),(.175,-.108,.204))]):
        rod(p,a,b,.014,'Rolled plate',.012)
        t=Vector(b)
        for s in [-1,1]:
            pipe(p,[t,t+Vector((.024,s*.027,0)),t+Vector((.052,s*.028,0))],.010,'Rolled plate')
    rod(p,(.19,.035,.21),(.33,.164,.286),.017,'Gear | weathered chest boards')
    rod(p,(.302,.190,.286),(.365,.134,.286),.031,'Shadow steel')
    place_new(p,start,(-14.25,12.83,deckz(-14.25)+.030),-12)
    tarp=part(col,'Canvas • folded and lashed, with hem and pressed edges')
    start=len(tarp.verts)
    ux,vy=15,11
    for layer in range(3):
        rows=[]
        for i in range(ux):
            u=i/(ux-1)
            row=[]
            for j in range(vy):
                v=j/(vy-1)
                xx=(u-.5)*1.03-.016*layer+.024*math.sin(5*v+layer)
                yy=(v-.5)*.475+.017*math.cos(4*u+.5*layer)
                ridge=.025*math.cos(v*math.pi*5+u*.8)+.008*math.sin(u*9+v)
                # Binding depresses the stack at both strap positions.
                pinch=.042*sum(math.exp(-((u-k)/.045)**2) for k in [.22,.78])
                row.append((xx,yy,.047+layer*.053+ridge-(.35+.325*layer)*pinch))
            rows.append(row)
        verts=[v for r in rows for v in r]
        faces=[(i*vy+j,(i+1)*vy+j,(i+1)*vy+j+1,i*vy+j+1) for i in range(ux-1) for j in range(vy-1)]
        tarp.geom(verts,faces,'Gear | canvas olive',True)
        for j in [0,vy-1]: pipe(tarp,[r[j] for r in rows],.020,'Gear | canvas olive')
        for i in [0,ux-1]: pipe(tarp,rows[i],.02,'Gear | canvas olive')
    for u in (.22,.78):
        i=round(u*(ux-1)); top=[(x,y,z+.010) for x,y,z in rows[i]]
        pipe(tarp,top+[(top[-1][0],top[-1][1],.015),(top[0][0],top[0][1],.015),top[0]],.011,'Gear | flax line')
    place_new(tarp,start,(-14.45,13.63,deckz(-14.45)+.030),4)


def hose_station(col):
    p=part(col,'Port passage • coiled hose, brass coupling and belayed lines')
    # The upper hangar plating at this station is y=12.11; the hooks attach to it.
    for k,x in enumerate([-22.50,-20.34,-18.91]):
        y=12.13; z=15.13
        box(p,x,y,z+.48,.32,.13,.30,'Rolled plate')
        pipe(p,[(x,y,z+.46),(x,y+.46,z+.46),(x,y+.50,z+.60)],.058,'Shadow steel')
        n=6 if k==0 else 5
        path=[]
        for j in range(n*44+1):
            a=j*math.tau/44
            cx=.53 if not k else .29
            cz=.68 if not k else .47
            path.append((x+cx*math.sin(a)+.013*math.sin(3*a+.2*k),y+.13+j*.00078,
                         z+(.46-cz)+cz*math.cos(a)+.022*math.cos(2*a+k)))
        last=Vector(path[-1])
        if k==0:
            path.extend([last+Vector((.26,.09,-.20)),last+Vector((.43,.12,-.65)),
                         last+Vector((.49,.13,-1.18))])
        else:
            path.extend([last+Vector((.19,.05,-.17)),last+Vector((.24,.09,-.52))])
        pipe(p,path,.048 if not k else .023,'Gear | scuffed hose' if not k else 'Gear | flax line',6)
        if k==0:
            end=Vector(path[-1])
            rod(p,end,end+Vector((.015,0,-.14)),.068,'Brass',.055,n=12)


def limb(p,joints,radii,mat):
    """Tapered cloth follows a bend through its bisector, without a ball joint at the elbow."""
    pts=[Vector(q) for q in joints]; rings=[]
    for i,(pt,r) in enumerate(zip(pts,radii)):
        axial=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        a=axial.cross(Vector((0,1,0))).normalized(); b=axial.cross(a)
        rings.append([tuple(pt+r*(1+.036*math.sin(3*t))*(a*math.cos(t)+b*math.sin(t)))
                      for t in [math.tau*j/12 for j in range(12)]])
    loft(p,rings,mat,True)


def jacket(p,poses,width,shirt):
    rings=[]
    for (x,z),w,d in zip(poses,[.86,.96,.88,1.,1.14,.57],[1.,1.05,.91,1.,.89,.68]):
        rings.append([(x+d*.134*math.cos(k*math.tau/18),w*width*math.sin(k*math.tau/18),
                       z+.009*math.sin(3*k*math.tau/18)) for k in range(18)])
    loft(p,rings,shirt,True)
    for a,b in zip(poses[2:],poses[3:]):
        rod(p,(a[0]+.132,0,a[1]),(b[0]+.120,0,b[1]),.010,'Dress | cap band',n=4)
    # A placket with buttons and a sewn chest pocket breaks the flat uniform front.
    front,zp=poses[3]
    for dz in (-.13,-.035,.058):
        oval(p,front+.135,-.004,zp+dz,.009,.010,.010,'Dress | cap band',8,4)
    pocket=[(front+.127,.028,zp-.05),(front+.106,.114,zp-.05),
            (front+.110,.109,zp+.044),(front+.131,.027,zp+.044)]
    sheet(p,pocket,shirt)
    pipe(p,[pocket[1],pocket[0],pocket[3]],.004,'Dress | cap band',n=4)
    x,z=poses[-1]
    for side in [-1,1]:
        sheet(p,[(x+.094,.006*side,z+.015),(x+.073,.080*side,z+.027),
                 (x+.145,.082*side,z-.075)],'Dress | cap band')


def head(p,at,turn,cap,tilt):
    start=len(p.verts)
    profile=[(-.118,.038,.055,.026),(-.090,.060,.076,.022),(-.042,.086,.096,.007),
             (.043,.094,.102,0),(.091,.082,.094,-.008),(.115,.045,.071,-.014)]
    rings=[[(xx+w*math.cos(j*math.tau/18),d*math.sin(j*math.tau/18),z) for j in range(18)]
           for z,w,d,xx in profile]
    loft(p,rings,'Dress | skin',True)
    for s in [-1,1]:
        oval(p,-.005,s*.097,-.012,.034,.017,.044,'Dress | skin',10,5)
        a=(.074,.052*s,.037); b=(.087,.029*s,.038)
        rod(p,a,b,.009,'Dress | hair',n=5)
        rod(p,(.082,.055*s,.016),(.091,.035*s,.018),.005,'Dress | skin shade',n=4)
    oval(p,.093,0,-.003,.032,.023,.035,'Dress | skin',10,6)
    rod(p,(.084,-.025,-.063),(.087,.021,-.063),.004,'Dress | skin shade',n=4)
    oval(p,-.020,0,.047,.080,.101,.061,'Dress | hair',16,6)
    shell=[[(x+w*math.cos(j*math.tau/18),d*math.sin(j*math.tau/18),z+.007*math.cos(j*math.tau/18))
            for j in range(18)] for x,z,w,d in [(0,.055,.097,.108),(-.005,.088,.108,.112),
                                                (-.015,.129,.111,.110),(-.012,.151,.076,.080)]]
    loft(p,shell,cap,True)
    pipe(p,shell[1]+[shell[1][0]],.006,'Dress | cap band')
    rim=[(.060,-.09,.082),(.117,-.092,.069),(.158,-.061,.051),(.173,0,.051),
         (.158,.061,.051),(.117,.092,.069),(.060,.09,.082)]
    loft(p,[rim,[(x,y,z+.009) for x,y,z in rim]],cap,True)
    cs,sn=math.cos(tilt),math.sin(tilt)
    for j in range(start,len(p.verts)):
        x,y,z=p.verts[j];p.verts[j]=(x*cs-z*sn,y,x*sn+z*cs)
    place_new(p,start,at,turn)


def chock(p,center,angle):
    start=len(p.verts)
    profile=[(-.15,.0),(.205,.0),(.177,.048),(-.135,.186),(-.165,.160)]
    loft(p,[[(x,y,z) for x,z in profile] for y in [-.074,.074]],'Gear | chock timber')
    for yy in [-.061,.061]:
        rod(p,(-.14,yy,.178),(.170,yy,.045),.006,'Gear | worn wood edges',n=4)
    rod(p,(-.08,-.078,.088),(-.08,.078,.088),.021,'Shadow steel',n=8)
    place_new(p,start,center,angle)


def sailor(col,name,x,y,heading,pose,shirt,trousers,scale=1):
    p=part(col,name)
    kneel=(pose=='kneel'); stride=(pose=='carry')
    z_hip=.63 if kneel else .93
    upper=.12 if kneel else .025
    neck=(upper+.1 if kneel else upper,0,z_hip+(.46 if kneel else .57))
    # Torso/head heights reflect a 1.70 m adult in a cotton work jacket.
    poses=[(0,z_hip-.10),(.005,z_hip+.025),(.014+upper*.33,z_hip+.14),
           (.038+upper*.5,z_hip+.28),(.053+upper*.80,neck[2]-.10),(neck[0],neck[2]-.015)]
    jacket(p,poses,.197,shirt)
    for side in [-1,1]:
        hip=(0,.094*side,z_hip)
        if kneel:
            knee=(.36 if side>0 else -.21,side*.130,.44 if side>0 else .09)
            foot=(.37 if side>0 else -.49,side*.143,.045)
        else:
            spread=.11*side if stride else .047*side
            knee=(.052+spread,side*.118,.51)
            foot=(spread*1.67,side*.138,.045)
        ankle=Vector(foot)+Vector((-.035,0,.12))
        limb(p,[hip,knee,ankle],[.106,.088,.065],trousers)
        rod(p,ankle,ankle+Vector((0,0,.033)),.074,trousers,r2=.078,n=12)
        fx,fy,fz=foot
        # Bloused ankle enters the shoe; cloth continues behind the leather tongue.
        rod(p,(fx-.025,fy,.070),(ankle.x,ankle.y,.189),.061,trousers,r2=.072,n=12)
        oval(p,fx-.016,fy,.082,.081,.063,.071,'Dress | leather',14,6)
        oval(p,fx+.040,fy,fz+.009,.143,.071,.055,'Dress | leather',14,6)
        slab(p,[(fx-.086,fy-.060),(fx+.125,fy-.067),(fx+.17,fy-.039),(fx+.18,fy+.012),
                (fx+.148,fy+.051),(fx-.083,fy+.06)],.004,.025,'Rubber')
        sh=(poses[-2][0],side*.187,poses[-2][1]-.029)
        if pose=='watch' and side>0:
            elbow=(.13,.337,neck[2]-.11); hand=(neck[0]+.128,.057,neck[2]+.175)
        elif pose=='gesture' and side<0:
            elbow=(.20,-.32,neck[2]-.20);hand=(.44,-.49,neck[2]-.10)
        elif kneel:
            elbow=(.22,side*.22,z_hip+.10);hand=(.47 if side>0 else .39,side*.143,.64 if side>0 else .53)
        elif stride and side>0:
            elbow=(-.06,.25,z_hip+.27);hand=(-.035,.28,z_hip+.025)
        elif pose=='observe':
            elbow=(.17,side*.25,z_hip+.37);hand=(.17,side*.066,neck[2]+.043)
        else:
            elbow=(-.03,side*.242,z_hip+.23);hand=(.106,side*.21,z_hip+.035)
        a=Vector(elbow); b=Vector(hand);c=a.lerp(b,.38)
        limb(p,[sh,elbow,c],[.081,.065,.057],shirt)
        rod(p,c,c.lerp(b,.07),.063,'Dress | faded shirt',r2=.057,n=12)
        limb(p,[c,c.lerp(b,.59),hand],[.046,.047,.035],'Dress | skin')
        oval(p,*hand,.048,.041,.061,'Dress | skin',12,6)
        if kneel and side<0:
            grip=Vector(hand)
            head_pos=grip+Vector((.17,-.018,-.075))
            rod(p,grip+Vector((-.055,.006,.018)),head_pos,.014,'Rolled plate',n=8)
            for sign in (-1,1):
                jaw=head_pos+Vector((.019,.022*sign,-.012))
                pipe(p,[head_pos,jaw,jaw+Vector((.031,sign*.007,-.015))],.009,'Rolled plate')
        if stride and side>0:
            for off,spin in [(-.14,-24),(.17,20)]:
                c0=(hand[0]+off,hand[1]+.065,hand[2]-.51+.05*(off>0))
                chock(p,c0,spin)
                h=Vector(hand)
                pipe(p,[h,h+Vector((off*.52,.048,-.24)),(c0[0]-.035,c0[1],c0[2]+.12)],.013,'Gear | flax line',n=6)
    rod(p,(neck[0],0,neck[2]-.033),(neck[0]+.009,0,neck[2]+.08),.065,'Dress | skin',n=12)
    head(p,(neck[0]+.006,0,neck[2]+.146),-15 if stride else 22 if pose=='gesture' else 0,
         'Dress | faded shirt' if pose in ('watch','carry','gesture') else 'Dress | faded khaki',
         -.28 if kneel else .16 if pose in ('observe','watch') else .015)
    if pose=='observe':
        for yy in (-.048,.048):
            rod(p,(.14,yy,neck[2]+.078),(.32,yy,neck[2]+.103),.036,'Cowling',.046,n=12)
            rod(p,(.32,yy,neck[2]+.103),(.33,yy,neck[2]+.105),.039,'Bridge glass',n=12)
    place_new(p,0,(x,y,deckz(x)+.030),heading,scale)


def build_deck_life(scene):
    palette()
    men=collection(scene,'09  |  Deck party · individually posed')
    gear=collection(scene,'10  |  Loose gear, reserve sandbags and rope')
    sandbags(gear); field_kit(gear); hose_station(gear)
    roster=[
        ('Aft • returning paired wheel chocks',-81.1,12.82,-19,'carry','Dress | faded shirt','Dress | faded navy',1.015),
        ('Aft • shielding eyes towards bow',-77.40,13.20,14,'watch','Dress | faded khaki','Dress | faded navy',1.00),
        ('Aft • watching the departing aircraft',-65.8,12.92,5,'rest','Dress | cotton drill','Dress | faded khaki',.98),
        ('Island • mechanic sorting hand tools',-14.91,12.05,58,'kneel','Dress | faded navy','Dress | faded khaki',1.03),
        ('Island • petty officer at the deck edge',-10.02,11.88,-29,'gesture','Dress | faded shirt','Dress | faded navy',1.015),
        ('Island • lookout with glasses',-18.27,14.08,7,'observe','Dress | cotton drill','Dress | faded navy',.985),
        ('Starboard • tracking the bow',-24.13,-13.70,11,'watch','Dress | faded shirt','Dress | faded khaki',.995),
        ('Starboard • wingtip watch',-34.14,-14.02,162,'rest','Dress | faded navy','Dress | faded khaki',1.015),
    ]
    for person in roster:
        sailor(men,*person)
    return men,gear
