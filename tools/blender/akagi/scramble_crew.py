"""Foreground figures: tailored work clothes, weight-bearing poses and hand-held gear."""
from functools import lru_cache
from pathlib import Path
import math
import bpy
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree
from forms import MeshPart, loft, material, materials, oval, pipe, rod, sheet
from ship import deckz
from sortie_life import chock
from build_scramble import named

TAU=math.tau
SHIRT='Drill • bleached linen'
BLUE='Drill • indigo fatigue'
PANTS='Drill • blue serge'
TAPE='Drill • woven webbing'
JUTE='Drill • kapok olive'
SKIN='Dress | skin'
LEATHER='Dress | leather'


@lru_cache(maxsize=1)
def head_surface():
    vertices=[]; faces=[]
    for line in Path(__file__).with_name('crew-head.obj').read_text().splitlines():
        if line.startswith('v '): vertices.append(tuple(map(float,line.split()[1:])))
        if line.startswith('f '): faces.append(tuple(int(x)-1 for x in line.split()[1:]))
    return vertices,faces


def dress_materials():
    for name,rgb in [(SHIRT,(.46,.434,.327)),(BLUE,(.092,.125,.132)),(PANTS,(.050,.068,.076)),
                     (TAPE,(.19,.136,.082)),(JUTE,(.338,.210,.08)),('Drill • faded seams',(.209,.207,.146)),
                     ('Eyes • ivory',(.35,.296,.217)),('Eyes • brown',(.048,.028,.015))]:
        material(name,rgb,.85,0,(30,27,55))
        tree=materials[name].node_tree
        shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        ramp=next(n for n in tree.nodes if n.type=='VALTORGB').color_ramp
        for stop,k in zip(ramp.elements,(.90,1.07)):stop.color=(*(c*k for c in rgb),1)
        shader.inputs['Sheen Weight'].default_value=.19 if not name.startswith('Eyes') else .02


def tailored_tube(p, points, sizes, mat, seed, n=24, wrinkles=.075):
    """Unequal cloth sections and oblique ripples around bent limbs, in metres."""
    centers=[Vector(q) for q in points]; rings=[]
    for i,(c,(depth,width)) in enumerate(zip(centers,sizes)):
        axis=(centers[min(i+1,len(centers)-1)]-centers[max(0,i-1)]).normalized()
        right=Vector((0,1,0))-axis*axis.y
        if right.length<.15: right=axis.cross(Vector((0,0,1)))
        right.normalize(); fore=right.cross(axis).normalized()
        ring=[]
        for j in range(n):
            a=TAU*j/n
            k=1+wrinkles*(math.sin(3*a+i*.59+seed)+.53*math.sin(5*a-i*.68))
            ripple=.009*math.sin(2*a+.8*i+seed) if i not in (0,len(centers)-1) else 0
            ring.append(c+fore*(depth*k*math.cos(a))+right*(width*k*math.sin(a))+axis*ripple)
        rings.append(ring)
    loft(p,rings,mat,True)
    return rings


def body(p,cloth,mode,top):
    # Local forward is +X. The bearer is stepping sidewards with his weight on his rear leg.
    hip=.82 if mode=='carry' else .9
    lean=.15 if mode=='carry' else .045
    rows=[(-.025,hip-.10,.126,.178),(-.02,hip-.045,.143,.194),(-.004,hip+.01,.140,.180),
          (.016,hip+.052,.156,.201),(.013,hip+.085,.136,.179),(.025,hip+.121,.155,.196),
          (.035,hip+.175,.141,.178),(.053,hip+.25,.147,.193),(.070,hip+.34,.151,.212),
          (.070,hip+.42,.124,.226),(.082,hip+.463,.116,.190),(.080,hip+.494,.089,.085)]
    rows=[(x+lean*(z-hip),z,d,w) for x,z,d,w in rows]
    torso=tailored_tube(cloth,[(x,0,z) for x,z,d,w in rows],[(d,w) for x,z,d,w in rows],top,.4,40,.077)
    n=len(torso[0])
    quads=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(torso)-1) for j in range(n)]
    surface=BVHTree.FromPolygons([v for ring in torso for v in ring],quads)
    def shirt_front(y,h,gap=.0026):
        point=surface.ray_cast(Vector((1,y,hip+h)),Vector((-1,0,0)))[0]
        if point is None:point=Vector((rows[-1][0]+.068,y,hip+h))
        return point+Vector((gap,0,0))
    for i in range(21):
        h=.024+i*.020
        sheet(p,[shirt_front(-.012,h),shirt_front(.011,h),shirt_front(.011,h+.020),shirt_front(-.012,h+.020)],top)
        rod(p,shirt_front(.011,h,.003),shirt_front(.011,h+.020,.003),.0014,'Drill • faded seams',n=5)
    for h in (.076,.160,.250,.341,.409):
        pt=shirt_front(0,h,.007);oval(p,*pt,.003,.006,.006,TAPE,10,5)
    for side in (-1,1):
        s=side
        pocket=[shirt_front(s*y,h) for y,h in [(.036,.335),(.125,.333),(.120,.248),(.078,.233),(.041,.247)]]
        centre=shirt_front(s*.077,.286,.0041)
        for j,v in enumerate(pocket):sheet(p,[centre,v,pocket[(j+1)%len(pocket)]],top)
        for ya,yb,ha,hb in [(.12,.115,.320,.256),(.115,.078,.256,.241),(.078,.046,.241,.250)]:
            pts=[shirt_front(s*(ya+(yb-ya)*j/8),ha+(hb-ha)*j/8,.0040) for j in range(9)]
            pipe(p,pts,.0015,'Drill • faded seams',5)
        sheet(p,[shirt_front(s*.01,.455,.008),shirt_front(s*.064,.478,.008),
                 shirt_front(s*.098,.393,.008),shirt_front(s*.046,.411,.008)],top)
        collar=[shirt_front(s*y,h,.013) for y,h in[(.065,.471),(.065,.451),(.043,.415),(.017,.389)]]
        pipe(p,collar,.009,'Drill • blue serge',8)
    knot=shirt_front(0,.383,.016)
    oval(p,*knot,.018,.020,.017,'Drill • blue serge',14,7)
    for s in (-1,1):
        sheet(p,[knot+Vector((0,.005*s,0)),shirt_front(s*.018,.383,.019),
                 shirt_front(s*.035,.297,.012),shirt_front(s*.018,.318,.017)],'Drill • blue serge')
    # A high trouser waist covers the intersection of the two legs and the tucked shirt.
    tailored_tube(p,[(-.02,0,hip-.125),(-.018,0,hip-.07),(-.009,0,hip-.015),(.004,0,hip+.025)],
                  [(.120,.152),(.154,.196),(.154,.202),(.150,.190)],PANTS,1,30,.018)
    tailored_tube(p,[(-.009,0,hip-.012),(.003,0,hip+.023)],[(.157,.205),(.152,.196)],TAPE,.7,32,.006)
    for s in [-1,1]:
        rod(p,(.168,s*.025,hip-.002),(.169,s*.025,hip+.019),.004,'Brass',n=6)
    for side in (-1,1):
        s=side
        if mode=='carry':
            knee=Vector((.195 if s>0 else -.035,s*.16,.418))
            ankle=Vector((.295 if s>0 else -.30,s*.175,.115))
        else:
            knee=Vector((.075 if s>0 else .026,s*.15,.445))
            ankle=Vector((.105 if s>0 else -.12,s*.195,.11))
        thigh=Vector((-.017,s*.099,hip))
        pts=[thigh,thigh.lerp(knee,.30),thigh.lerp(knee,.67),thigh.lerp(knee,.86),
             knee,knee.lerp(ankle,.13),knee.lerp(ankle,.23),knee.lerp(ankle,.56),
             knee.lerp(ankle,.78),knee.lerp(ankle,.83),knee.lerp(ankle,.94),ankle]
        sz=[(.103,.111),(.128,.119),(.110,.104),(.104,.090),(.099,.088),(.097,.089),
            (.081,.078),(.085,.084),(.083,.084),(.077,.073),(.084,.085),(.066,.066)]
        tailored_tube(p,pts,sz,PANTS,.7+s*.3)
        x,y,z=ankle
        rings=[]
        shoe_start=len(p.verts)
        for h,dx,fore,aft,wd in [(0,.029,.155,.095,.064),(.023,.029,.159,.097,.066),
                                  (.043,.028,.153,.092,.066),(.075,.021,.142,.084,.064),
                                  (.108,0,.090,.070,.056),(.147,-.008,.062,.060,.054)]:
            rings.append([(x+dx+(fore if math.cos(t)>0 else aft)*math.cos(t),y+wd*math.sin(t),h) for t in [TAU*j/20 for j in range(20)]])
        loft(p,rings[:2],'Rubber',True);loft(p,rings[1:],LEATHER,True)
        for i in range(3):
            pipe(p,[(x+.095-.016*i,y-.028,.081+.012*i),(x+.073-.016*i,y+.028,.091+.012*i)],.0035,TAPE,5)
        if mode=='carry' and s<0:
            for i in range(shoe_start,len(p.verts)):
                vx,vy,vz=p.verts[i];p.verts[i]=(vx,vy,vz+.27*max(0,x+.18-vx))
    return hip,Vector((rows[-1][0],0,hip+.495))


def head(p,origin,mode):
    verts,faces=head_surface();start=len(p.verts)
    contour=[]
    for x,y,z in verts:
        t=max(0,min(1,(z-.172)/.065))
        contour.append((x*(1-.15*t)-.003*t,y*(1-.13*t),z-.023*t))
    hair=[];skin=[]
    for face in faces:
        x,y,z=tuple(sum(verts[j][i] for j in face)/len(face) for i in range(3))
        target=hair if z>.095 and x<.002+.12*(z-.125) and abs(y)<.088 else skin
        target.append(tuple(reversed(face)))
    for faces,mat in [(skin,SKIN),(hair,'Dress | hair')]:
        indices=sorted({i for face in faces for i in face});remap={old:i for i,old in enumerate(indices)}
        p.geom([contour[i] for i in indices],[tuple(remap[i] for i in face) for face in faces],mat,True)
    # Eye centres transformed with the same scale and origin as the CC0 face shell.
    for s in (-1,1):
        oval(p,.0808,s*.0318,.154,.0139,.0143,.0138,'Eyes • ivory',18,10)
        oval(p,.0940,s*.0318,.154,.0023,.0054,.0054,'Eyes • brown',12,7)
        pipe(p,[(.089,s*.012,.169),(.093,s*.026,.175),(.089,s*.042,.174),
                (.082,s*.049,.168)],.0032,'Dress | hair',6)
    band=[]
    for z,dx,rx,ry in [(.174,.007,.095,.086),(.181,.007,.096,.088),(.209,.004,.100,.089),
                       (.224,-.005,.102,.092),(.243,-.010,.099,.088),(.262,-.012,.083,.074),(.268,-.012,.048,.051)]:
        band.append([(dx+rx*math.cos(a),ry*math.sin(a),z+.005*math.sin(2*a)) for a in [TAU*j/32 for j in range(32)]])
    cap=BLUE if mode=='signal' else SHIRT
    loft(p,band,cap,True);pipe(p,band[1]+[band[1][0]],.0028,TAPE,6)
    visor=[(.065,-.064,.194),(.109,-.067,.186),(.14,-.041,.174),(.147,0,.171),
           (.14,.041,.174),(.109,.067,.186),(.065,.064,.194)]
    loft(p,[visor,[(x,y,z+.005) for x,y,z in visor]],cap,True)
    phi={'carry':-61,'signal':18,'watch':-12}[mode]
    mat=Euler(tuple(map(math.radians,(4,8 if mode=='carry' else -7,phi)))).to_matrix()
    for i in range(start,len(p.verts)):p.verts[i]=tuple(mat@Vector(p.verts[i])+origin)


def hand(p,wrist,elbow,side,gesture):
    w=Vector(wrist);axis=(w-Vector(elbow)).normalized()
    if gesture=='grip':axis=Vector((.20,side*.08,-.98)).normalized()
    normal=Vector((0,side,0))
    tangent=axis.cross(normal).normalized()
    normal=tangent.cross(axis).normalized()
    palm=w+axis*.04
    rings=[]
    for h,b,d in [(0,.027,.021),(.026,.039,.025),(.056,.040,.024),(.077,.035,.019)]:
        rings.append([w+axis*h+tangent*(b*math.cos(a))+normal*(d*math.sin(a)) for a in [TAU*i/14 for i in range(14)]])
    loft(p,rings,SKIN,True)
    for j in range(4):
        root=w+axis*.064+tangent*((j-1.5)*.017)
        extent=.061 if j in (1,2) else .051
        if gesture=='grip':
            knuckle=root+axis*.025+normal*.009
            tip=knuckle+normal*.030-axis*.026
        else:
            knuckle=root+axis*(extent*.55)+normal*.008
            tip=root+axis*extent+normal*(.026 if gesture=='rest' else .012)+tangent*(j-1.5)*.004
        rod(p,root,knuckle,.010,SKIN,.0085,n=9)
        oval(p,*knuckle,.009,.009,.009,SKIN,10,5)
        rod(p,knuckle,tip,.0085,SKIN,.006,n=9)
    thumb=palm-tangent*.032+normal*.013
    pipe(p,[thumb,thumb+normal*.025+axis*.016,thumb+axis*.044+normal*.024],.011,SKIN,8)
    return w+axis*.071+normal*.016


def sew_sleeves(scene,p,cloth,shirt,hip):
    # Voxel union produces one sewn garment with rounded sleeve caps at the shoulder.
    draft=cloth.finish()
    fusion=draft.modifiers.new('Join the body and sleeves','REMESH')
    fusion.mode='VOXEL';fusion.voxel_size=.0055;fusion.use_smooth_shade=True
    relax=draft.modifiers.new('Ease the seam','SMOOTH')
    relax.factor=.78;relax.iterations=5
    graph=bpy.context.evaluated_depsgraph_get()
    graph.update()
    evaluated=draft.evaluated_get(graph);mesh=evaluated.to_mesh()
    points=[]
    for vertex in mesh.vertices:
        x,y,z=vertex.co
        h=z-hip
        # Bias small folds diagonally towards the loaded shoulder and the tucked waist.
        waist=math.exp(-((h-.105)/.103)**2)
        underarm=math.exp(-((abs(y)-.157)/.083)**2-((h-.322)/.10)**2)
        folds=(.0065*waist*math.sin(72*h+16*y+3*math.sin(12*x))+
               .0045*underarm*math.sin(85*h-29*abs(y)))
        points.append(tuple(vertex.co+vertex.normal*folds))
    p.geom(points,[f.vertices[:] for f in mesh.polygons],shirt,True)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(draft,do_unlink=True)


def figure(scene,col,name,xy,heading,mode):
    p=MeshPart(col,name)
    cloth=MeshPart(col,name+' | working jacket')
    shirt=BLUE if mode=='signal' else SHIRT
    hip,neck=body(p,cloth,mode,shirt)
    head(p,neck-Vector((.012,0,.026)),mode)
    if mode=='signal':
        for s in (-1,1):
            for j in range(3):
                h=hip+.19+j*.079
                oval(p,.142,s*.092,h,.075,.095,.060,JUTE,18,8)
                oval(p,-.081,s*.090,h,.043,.084,.052,JUTE,20,9)
            pipe(p,[(.18,s*.17,hip+.13),(.20,s*.17,hip+.40),(.12,s*.145,hip+.46),(.025,s*.14,hip+.47)],.016,JUTE)
            pipe(p,[(.025,s*.14,hip+.47),(-.037,s*.138,hip+.447),(-.089,s*.14,hip+.349)],.014,JUTE)
        for dz in (.175,.331):
            pipe(p,[(.20,-.036,hip+dz),(.212,.003,hip+dz-.015),(.20,.036,hip+dz)],.010,TAPE)
    for s in (-1,1):
        sh=Vector((neck.x-.025,s*.177,hip+.380))
        if mode=='carry':
            elbow=Vector((.15 if s>0 else -.165,s*.257,hip+.21))
            wrist=Vector((.225 if s>0 else -.33,s*.325,hip-.015 if s>0 else hip+.10))
            use='grip' if s>0 else 'rest'
        elif mode=='signal':
            elbow=Vector((.26 if s>0 else .018,s*.37,hip+(.44 if s>0 else .29)))
            wrist=Vector((.43 if s>0 else .145,s*.51,hip+(.64 if s>0 else .20)))
            use='signal'
        else:
            elbow=Vector((.13,s*.28,hip+.23));wrist=Vector((.23,s*.068,neck.z+.113))
            use='grip'
        # A rounded sleeve cap nests into the shoulder. Rolls have full cuffs with dark inner rims.
        cuff=elbow.lerp(wrist,.27)
        shoulder=sh+Vector((-.024,-s*.071,.009))
        pts=[shoulder,sh,sh.lerp(elbow,.19),sh.lerp(elbow,.43),sh.lerp(elbow,.78),elbow,elbow.lerp(cuff,.51),cuff]
        sizes=[(.082,.090),(.099,.089),(.096,.085),(.088,.077),(.070,.066),(.077,.069),(.062,.061),(.075,.067)]
        oval(cloth,sh.x-.014,s*.137,hip+.375,.108,.112,.089,shirt,20,11)
        tailored_tube(cloth,pts,sizes,shirt,1+s*.5)
        tailored_tube(p,[cuff,cuff.lerp(wrist,.09),cuff.lerp(wrist,.16)],[(.074,.067),(.073,.069),(.058,.059)],shirt,2.4)
        tailored_tube(p,[cuff.lerp(wrist,.10),cuff.lerp(wrist,.42),cuff.lerp(wrist,.74),wrist],
                      [(.053,.050),(.049,.043),(.037,.033),(.029,.024)],SKIN,.6,20,.012)
        grip=hand(p,wrist,elbow,s,use)
        if mode=='carry' and s>0:
            for sign,angle in [(-1,-28),(1,24)]:
                pt=grip+Vector((sign*.157,.025,-.42+.052*sign))
                chock(p,pt,angle)
                ring=pt+Vector((-.085,.030,.095))
                pipe(p,[ring,ring+Vector((.018,0,.055)),grip+Vector((sign*.05,0,-.082)),grip],.009,'Gear | flax line',9)
        if mode=='watch':
            for yy in [-.032,.032]:
                rod(p,(.192,s*.054+yy,neck.z+.118),(.303,s*.054+yy,neck.z+.140),.029,'Cowling',.036,n=14)
    sew_sleeves(scene,p,cloth,shirt,hip)
    obj=p.finish();obj.location=(xy[0],xy[1],deckz(xy[0])+.032)
    obj.rotation_euler.z=math.radians(heading)
    return obj


def dress_deck(scene):
    dress_materials()
    men=next(c for c in scene.collection.children if c.name.startswith('09  |'))
    for old in ['Aft • returning','Island • petty','Island • lookout']:
        bpy.data.objects.remove(named(scene,old),do_unlink=True)
    figure(scene,men,'Deck crew • hauling the chocks clear',(38.6,-13.50),-154,'carry')
    figure(scene,men,'Deck crew • tracking departure',(48.5,-11.10),42,'signal')
    figure(scene,men,'Bridge watch • binoculars at the island',(-2.0,11.28),21,'watch')
