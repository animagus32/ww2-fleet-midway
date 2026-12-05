"""The June 4 morning watch. Locations are interpreted in Yorktown's local metres."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import watch_crew as cast
import yorktown as cv
from forms import MeshPart, box, clipped, interp, loft, material, materials, oval, pipe, rod, sheet, slab
from scramble_crew import tailored_tube

PREFIX = 'CV-5 detail | '


def palette():
    materials.update({m.name.removesuffix('.001'): m for m in bpy.data.materials})
    materials.update({m.name: m for m in bpy.data.materials})
    for name, rgb, rough in [
        ('Ticking', (.292, .277, .225), .96), ('Faded ticking', (.361, .345, .287), .96),
        ('Napped seam', (.224, .210, .171), .91), ('Rubber runner', (.037, .042, .042), .87),
        ('Rubber rib', (.048, .053, .051), .83), ('Washed canvas', (.374, .402, .354), .91),
        ('Board ivory', (.54, .492, .373), .77), ('Board russet', (.204, .104, .062), .81),
    ]:
        key = PREFIX + name
        if key not in materials:
            material(key, rgb, rough)


def forecastle(p):
    # The actual photographed rail is BELOW the overhanging flight deck (80-G-312016).
    def rail_at(x, side, h):
        z = interp(cv.FREEBOARD, x)
        return Vector((x, side * (cv.hullw(x, z) - .15), z + h))

    stations = [105.5, 107.5, 109.5, 111.5, 113.5, 115.5, 117.5, 119.5, 121.1]
    for side in (-1, 1):
        for x in stations:
            rod(p, rail_at(x, side, .01), rail_at(x, side, 1.07), .038, 'CV5 Frame grey', n=8)
        for a, b in zip(stations, stations[1:]):
            for h in (.39, .70, 1.04):
                pipe(p, [rail_at(a, side, h), rail_at((a+b)/2, side, h-.034),
                         rail_at(b, side, h)], .016, 'CV5 Dark line', 7)
    for i, x in enumerate((112.14, 113.30, 114.49, 115.65, 116.83)):
        start, end = rail_at(x-.555, -1, 1.04), rail_at(x+.555, -1, 1.04)
        along = (end-start).normalized()
        outer = Vector((along.y, -along.x, 0)).normalized()
        top = Vector((0, 0, 1))
        # Padded horseshoe section, its short inner return visible from above.
        contour = [(-.128,-.57),(-.170,-.49),(-.185,-.09),(-.134,.064),
                   (-.052,.115),(.064,.117),(.142,.062),(.169,-.050),
                   (.179,-.20),(.183,-.34),(.185,-.478),(.179,-.60),(.154,-.737),(.082,-.788),(.019,-.751),
                   (.038,-.535),(.047,-.096),(.005,-.049),(-.053,-.096),
                   (-.058,-.493),(-.081,-.572)]
        recesses = (.23, .79)
        def point(t, index):
            v, z = contour[index]
            pinch = sum(math.exp(-((t-r)/.045)**2) for r in recesses)
            sag = .024*math.sin(math.pi*t)**2 + .009*math.sin(6*t+i)
            tuft = sum(math.exp(-((t-u)/.081)**2-((z-h)/.089)**2)
                       for u in (.38,.65) for h in (-.20,-.478)) if index in range(7,14) else 0
            irregular = .011*math.sin(9*t+i+z*4)*min(1, abs(z)*2) - .029*tuft
            return (start.lerp(end,t) + outer*(v*(1-.15*pinch)+irregular)
                    + top*(z-sag-.015*pinch + .012*math.sin(7*t+i)*min(1,abs(z)*2)))
        rings = [[point(t/30,j) for j in range(len(contour))] for t in range(31)]
        # Right-handed along, outer, up is negative, as is the clockwise section.
        loft(p, rings, PREFIX+('Ticking' if i%3 else 'Faded ticking'), True)
        for j in (7,13,20):
            pipe(p, [point(t/30,j) for t in range(31)], .009, PREFIX+'Napped seam', 5)
        for t in (.38,.65):
            for j in (8,10):
                tuft=point(t,j)+outer*.002
                rod(p,tuft-along*.024-top*.007,tuft+along*.024+top*.007,.0055,PREFIX+'Napped seam',n=5)
        for t in recesses:
            # A line over the fold and down each face, cinching the soft filling.
            path = [point(t,j) for j in range(14)]
            pipe(p, path, .012, 'CV5 Rope', 6)
            knot = point(t,10)
            oval(p,*knot,.025,.022,.033,'CV5 Rope',9,5)
            pipe(p,[knot,knot+outer*.024-top*.095,knot+outer*.017-top*.145],.009,'CV5 Rope',5)


def gallery(p):
    # Plate and tread on an existing 5-inch work platform. The board game was
    # photographed on a mount on this ship; its choice of port station is staged.
    level = 14.65
    for x in (77,85):
        y = cv.deckw(x)+.51
        slab(p, clipped(x-.23,y+.26,4.95,2.30,.34),level+.002,level+.019,PREFIX+'Rubber runner')
        for j in range(-25,26):
            xx=x+j*.087-.23
            for k in range(-4,5):
                yy=y+.26+k*.213
                rod(p,(xx-.034,yy-.055,level+.022),(xx+.034,yy+.055,level+.022),
                    .007,PREFIX+'Rubber rib',n=5)
        for sign in (-1,1):
            for dx in (-1.76,1.67):
                box(p,x+dx,y+sign*1.15,level-.08,.16,.11,.22,'CV5 Frame grey')
    platform=[(75.63,12.83),(76.29,12.70),(77.24,12.94),(77.48,13.21),
              (77.38,13.62),(76.71,13.62),(76.60,13.30),(76.21,13.30),
              (76.15,13.63),(75.72,13.60),(75.53,13.37)]
    slab(p,platform,15.015,15.082,'CV5 Frame grey')
    for x,y in ((75.90,13.12),(76.80,13.18),(77.17,13.28)):
        rod(p,(x,y,14.665),(x,y,15.02),.068,'CV5 Shadow steel',n=10)
    # Fold-out acey-deucey board with wedge-shaped points and small draughtsmen.
    x,y,z=76.49,13.166,15.087
    box(p,x,y,z+.019,.48,.34,.038,'CV5 Wood')
    box(p,x,y,z+.040,.442,.302,.012,PREFIX+'Board ivory')
    for side in (-1,1):
        for j in range(12):
            xx=x+(j-5.5)*.034
            pts=[(xx-.014,y+side*.144,z+.047),(xx+.014,y+side*.144,z+.047),(xx,y+side*.020,z+.047)]
            sheet(p,pts[::-1] if side==1 else pts, PREFIX+('Board russet' if j%2 else 'Napped seam'))
        for j in range(8):
            xx=x+(-.177+.034*(j%3) if side==1 else .177-.034*(j%3))
            yy=y+side*(.111-.032*(j//3))
            rod(p,(xx,yy,z+.048),(xx,yy,z+.055),.014,'CV5 Dark line' if side<0 else 'CV5 Worn line',n=12)
    for xx in (-.016,.023):
        box(p,x+xx,y+.023,z+.056,.018,.018,.018,'CV5 Worn line')
    for xx in (56,58.8,61.6,64.4):
        y=cv.deckw(xx)+.47
        # The exposed lip and triangular supports read through the gallery rail.
        for sign in (-1,1):
            rod(p,(xx+sign*.54,y+.73,15.68),(xx+sign*.40,y-.10,15.10),.058,'CV5 Shadow steel',n=7)
        rail=[(xx+.91*math.cos(t/14*math.pi),y+.91*math.sin(t/14*math.pi),15.747) for t in range(15)]
        pipe(p,rail,.035,'CV5 Worn grey',7)


def posed_body(col, kind):
    """Seated, squatting and kneeling figures share the exhibition's tailored limbs."""
    p=MeshPart(col, PREFIX+kind)
    is_chock=kind=='wheel tender'
    hip,lean = {'wheel tender':(.49,.16),'seated player':(.48,.14),'squatting player':(.30,.165)}[kind]
    for side in (-1,1):
        ankle,knee=((.24,.105),(.35,.40)) if side>0 else ((-.41,.105),(-.13,.084))
        if kind=='seated player':
            ankle,knee=(.40+side*.052,.105),(.39,.49)
        elif kind=='squatting player':
            ankle,knee=(.025+side*.04,.098),(.34,.37)
        a=Vector((0,side*.101,hip));b=Vector((knee[0],side*.151,knee[1]));c=Vector((ankle[0],side*.159,ankle[1]))
        tailored_tube(p,[a,a.lerp(b,.26),a.lerp(b,.74),b,b.lerp(c,.25),b.lerp(c,.73),c],
            [(.117,.112),(.116,.11),(.097,.09),(.096,.087),(.084,.08),(.078,.075),(.062,.067)],
            'Fleet | dungarees',side,16)
        cast.oval_rings(p,[(c.x+.052,c.y,.008,.147,.064),(c.x+.045,c.y,.032,.146,.066),
            (c.x+.025,c.y,.075,.139,.065),(c.x,c.y,.127,.085,.060),(c.x,c.y,.16,.060,.052)],cast.BELT)
    shirt = cast.BLUE if kind!='squatting player' else PREFIX+'Washed canvas'
    cast.oval_rings(p,[(0,0,hip-.084,.154,.162),(.015,0,hip+.045,.146,.180),
                       (lean*.6,0,hip+.24,.15,.202),(lean,0,hip+.39,.141,.209),
                       (lean+.037,0,hip+.44,.095,.134)],shirt,24)
    anchor=(lean+.054,0,hip+.445)
    rod(p,(lean+.012,0,hip+.39),(anchor[0],0,anchor[2]+.061),.071,cast.SKIN,n=12)
    cast.oval_rings(p,[(.005,0,hip-.005,.155,.17),(.012,0,hip+.019,.152,.172)],cast.BELT)
    for side in (-1,1):
        sheet(p,[(lean+.085,side*.035,hip+.430),(lean+.050,side*.096,hip+.402),
                  (lean+.128,side*.073,hip+.313)],'Fleet | dungarees')
        elbow=(.30,side*.25,hip+.14)
        wrist=(.48,side*.12,hip-.17)
        if is_chock:
            elbow=(.31,side*.22,hip+.16 if side==1 else hip+.02)
            wrist=(.34 if side==1 else .51,side*.105,.40 if side==1 else .20)
        if kind=='seated player':
            elbow=(.29,side*.25,hip+.18);wrist=(.38,side*.17,hip-.005)
        if kind=='squatting player':
            elbow=(.29,side*.19,hip+.12);wrist=(.43,side*.13,.075 if side==1 else .17)
        cast.sleeve(p,side,(lean+.01,side*.183,hip+.365),elbow,wrist,shirt,False)
    if is_chock:
        cast.head(p,anchor,True,'idle')
    return p.finish(),anchor


def apply(scene):
    root=next(o for o in scene.objects if o.get('cv5_yorktown_model'))
    group='CV-5 | June 4 forecastle and watch'
    col=bpy.data.collections.get(group)
    if col and root.get('June 4 deck watch'):
        return list(col.objects)
    palette()
    col=bpy.data.collections.new(group)
    root.users_collection[0].children.link(col)
    for label,draw in [('Mattresses on forecastle lifelines',forecastle),('Gallery non-skid and acey-deucey board',gallery)]:
        p=MeshPart(col,PREFIX+label);draw(p);obj=p.finish();obj.parent=root
    prototypes={o['Station']:o for o in scene.objects if o.name.startswith('hammann |') and o.get('Station')}
    temporary=[]
    origins={}
    for kind in ('wheel tender','seated player','squatting player'):
        ob,anchor=posed_body(col,kind);prototypes[kind]=ob;origins[kind]=anchor;temporary.append(ob)
    idle,_=cast.build(col,'idle',True);prototypes['idle']=idle;temporary.append(idle)
    # A face and both eyes stay attached even when the crouching posture has a lower neck.
    face_source={}
    for kind in ('look','carry'):
        for child in prototypes[kind].children:
            face_source[child.name.rsplit(' | ',1)[-1]]=child.data
    # The source portraits were drawn for a cap. Give the two bare heads short
    # cropped hair directly on their fitted scalp, so the hair follows the gaze.
    for age in ('junior','senior'):
        bare=face_source[age].copy()
        bare.name=PREFIX+age+' cropped hair'
        hair=bare.attributes['Hairline'].data
        slot=len(bare.materials);bare.materials.append(materials[cast.HAIR])
        for face in bare.polygons:
            if sum(hair[i].value for i in face.vertices) > len(face.vertices)*.75:
                face.material_index=slot
        face_source[age+' player']=bare
    lineup=[
        ('wheel tender',50.95,5.80,cv.DECK,180),('idle',51.84,6.63,cv.DECK,214),
        ('wheel tender',37.95,-4.72,cv.DECK,180),('idle',38.88,-5.86,cv.DECK,143),
        ('carry',-38.22,9.26,cv.DECK,207),('idle',-40.18,9.94,cv.DECK,330),
        ('carry',-88.30,-9.58,cv.DECK,9),('idle',-86.22,-9.39,cv.DECK,169),
        ('look',28.83,-14.17,25.81,304),('look',22.27,-8.60,25.81,57),
        ('seated player',76.065,13.43,14.668,2),('squatting player',77.04,13.44,15.083,194),
    ]
    for i,(role,x,y,z,az) in enumerate(lineup,1):
        body=bpy.data.objects.new(PREFIX+f'{i:02d} {role}',prototypes[role].data)
        col.objects.link(body);body.parent=root;body.location=(x,y,z);body.rotation_euler.z=math.radians(az)
        body['Morning watch']=role
        anchor=origins.get(role,(.053,0,1.39))
        for part in ('senior' if role in ('look','seated player') else 'junior','eyes'):
            source=part+' player' if 'player' in role and part!='eyes' else part
            item=bpy.data.objects.new(body.name+' | '+part,face_source[source]);col.objects.link(item)
            item.parent=body;item.location=anchor
            if 'player' in role:
                item.rotation_euler.y=.39
    for ob in temporary:
        bpy.data.objects.remove(ob,do_unlink=True)
    root['June 4 deck watch']=12
    root['Watch evidence']='USN 80-G-21627 (deck park), 80-G-312016 (forecastle bedrolls), 80-G-312011 (acey-deucey). Specific stations staged.'
    return list(col.objects)
