"""Visible construction around the navigation bridge, outboard galleries and aft boat deck."""
import math
import random
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from forms import (MeshPart,box,box_at_angle,clipped,loft,material,materials,oval,pipe,
                   rail,rod,sheet,slab)
from ship import LIFTS,deckwidth,deckz,sheer,width
from fittings import launch
from build_scramble import named
from sortie_aircraft import wing_point

TAU=math.tau
IRON='Steel • weathered edge'
DARK='Steel • recess'
WOOD='Timber • worn ash'
GLASS='Bridge • clear marine glass'
UP=Vector((0,0,1))


def palette():
    for name,c,r,m in [(IRON,(.207,.239,.244),.64,.48),(DARK,(.040,.056,.058),.71,.29),
                       (WOOD,(.210,.147,.082),.83,.02),(GLASS,(.62,.72,.72),.115,.03),
                       ('Canvas • hemp binding',(.158,.119,.075),.91,0),
                       ('Deck • rubber heel',(.082,.075,.060),.95,0)]:
        material(name,c,r,m)
    bs=next(n for n in materials[GLASS].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Transmission Weight'].default_value=.72
    bs.inputs['Alpha'].default_value=.29
    bs.inputs['IOR'].default_value=1.45


def bridge_windows(scene):
    body=named(scene,'12 • Bridge')
    bm=bmesh.new();bm.from_mesh(body.data)
    remove=[]
    for f in bm.faces:
        name=body.data.materials[f.material_index].name
        levels={round(v.co.z,2) for v in f.verts}
        if name.startswith('Bridge glass') or (name.startswith('Hull grey') and
                any(levels<=set(band) for band in [(21.95,24.15),(24.35,26.39)])):
            remove.append(f)
    bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(body.data);bm.free()
    p=MeshPart(body.users_collection[0],'Bridge • open wheelhouse, panes, frames and navigation fittings')
    for base,lower,top,roof,l,w in [(21.95,23.15,23.90,24.15,8.95,4.45),(24.35,25.27,26.02,26.39,8.25,4.35)]:
        shape=clipped(-4.4,14.55,l,w,.65)
        slab(p,shape,base,lower,'Hull grey')
        slab(p,shape,top,roof,'Hull grey')
        # A back partition and the map table are visible through the front row of ports.
        box(p,-5.85,14.6,lower+.39,.15,2.45,.85,'Shadow steel')
        box(p,-3.16,14.5,lower+.145,1.9,.85,.09,WOOD)
        for xx in [-3.88,-2.46]:
            box(p,xx,14.5,lower-.10,.09,.68,.47,DARK)
        for k,(a,b) in enumerate(zip(shape,shape[1:]+shape[:1])):
            a,b=Vector((*a,lower)),Vector((*b,lower))
            n=max(1,round((b-a).length/.73));axis=(b-a).normalized()
            out=Vector((axis.y,-axis.x,0));h=top-lower
            for j in range(n):
                v=a.lerp(b,j/n);end=a.lerp(b,(j+1)/n)
                rod(p,v,end,.038,IRON,n=6)
                box_at_angle(p,v+UP*(h-.015),end+UP*(h-.015),.091,.083,IRON)
                box_at_angle(p,v-out*.072+UP*.43,v+out*.045+UP*.43,.067,h+.07,IRON)
                # Slightly recessed glazing; a few sliding lights stand half open.
                finish=.60 if (j+3*k)%8==3 else .975
                e=v.lerp(end,finish)
                wall=[v+axis*.036-out*.029+UP*.045,e-out*.029+UP*.045,
                      e-out*.029+UP*(h-.058),v+axis*.036-out*.029+UP*(h-.058)]
                sheet(p,wall,GLASS)
                if finish<.8: rod(p,wall[1],wall[2],.020,IRON)
                rod(p,v+axis*.08+UP*.13-out*.04,v+axis*.16+UP*.13-out*.04,.009,'Brass')
        for xx in [-3.1,-1.55]:
            rod(p,(xx,13.8,lower),(xx,13.8,lower+.46),.051,DARK)
            oval(p,xx,13.8,lower+.48,.13,.12,.075,'Brass',14,6)
    p.finish()


def canvas(scene):
    """Deform the whole sewn assembly together, so the lashing tracks the fabric."""
    bags=named(scene,'13 • Individually')
    def fold(v):
        x,y,z=v
        level=min([22.46,24.64,26.77],key=lambda h:abs(z-h))
        a=x+4.4;b=y-14.55
        long=abs(a)/4.3>abs(b)/2.35
        u=y if long else x
        depth=(.024*math.sin(u*15.7+level)+.026*math.sin(7.7*u-4*z)+
               .046*math.sin(1.55*u+level))
        if long:x+=math.copysign(1,a)*depth
        else:y+=math.copysign(1,b)*depth
        z+=.073*math.sin(u*3.42+level)+.045*math.cos(1.79*u+level)
        z+=(z-level)*(.16*math.sin(u*5.8+level)-.08*math.sin(u*9.2))
        return (x,y,z)
    for v in bags.data.vertices:v.co=fold(v.co)
    bags.data.update()
    p=MeshPart(bags.users_collection[0],'Bridge • canvas tie-downs, hems and cleats')
    rng=random.Random(4203)
    for z,l,w,h in [(22.46,9,4.51,1.34),(24.64,8.39,4.55,1.30),(26.77,6.94,3.70,.71)]:
        contour=clipped(-4.4,14.55,l+.34,w+.35,.65)
        for a,b in zip(contour,contour[1:]+contour[:1]):
            a,b=Vector((*a,z)),Vector((*b,z))
            along=(b-a).normalized();out=Vector((along.y,-along.x,0))
            n=max(1,round((b-a).length/.75))
            for v in (-.23,.20):
                cords=[]
                for q in range(max(8,n*10)+1):
                    t=q/max(8,n*10)
                    bow=.266+.009*math.sin(t*n*TAU*1.91)
                    cords.append(fold(a.lerp(b,t)+out*bow+UP*(h*v-.018*math.sin(math.pi*t*n)**2)))
                pipe(p,cords,.016,'Canvas • hemp binding',7)
            for j in range(n):
                t=(j+.58)/n
                pt=a.lerp(b,t); lean=rng.uniform(-.085,.085)
                guides=[pt+along*d+out*o+UP*(h*v) for d,o,v in
                        [(0,.04,-.53),(lean,.254,-.40),(lean*.4,.251,-.12),(0,.260,.20),
                         (-lean,.245,.39),(-lean*.6,.075,.52)]]
                pts=[Vector(fold(c)) for c in guides]
                for a1,b1 in zip(pts,pts[1:]):
                    sheet(p,[a1-along*.014,a1+along*.014,b1+along*.014,b1-along*.014],'Canvas • hemp binding')
                pipe(p,[pts[1],pts[1]+along*.055-UP*.074,pts[1]+along*.047-UP*.105],.009,'Waxed marline',6)
    p.finish()


def signal_hoist(scene):
    spar=named(scene,'14 • Mast')
    p=MeshPart(spar.users_collection[0],'Signal halyard • two wind-filled cloth pennants')
    top=Vector((-5.70,17.35,33.85));lower=Vector((-8.08,16.50,27.75))
    rod(p,top,lower,.018,'Gear | flax line',n=6)
    for rank,t in enumerate((.19,.39)):
        tack=top.lerp(lower,t)
        def textile(u,v):
            return tack+Vector((-1.76*u,.19*u*math.sin(8.4*u+1.7*v)-.13*u,
                                -.70*v*(1-.33*u)-.19*u+.095*u*math.sin(9*u-3*v)))
        for i in range(20):
            for j in range(10):
                u,v=i/20,j/10
                tone=(('Hinomaru' if .3<u<.7 else 'Flag white') if rank==0 else
                      ('Drill • blue serge' if v<.50 else 'Flag white'))
                sheet(p,[textile(u,v),textile(u+.05,v),textile(u+.05,v+.1),textile(u,v+.1)],tone)
        pipe(p,[textile(u/18,1) for u in range(19)],.005,'Canvas',5)
    p.finish()


def shell_fittings(scene):
    shell=named(scene,'01 • Faired')
    tree=BVHTree.FromPolygons([v.co for v in shell.data.vertices],[f.vertices[:] for f in shell.data.polygons])
    old=named(scene,'04 • Scuttles')
    p=MeshPart(old.users_collection[0],'04 • Hull-fitted scuttles, sheer bands and anchor cheeks')
    def skin(x,z,s):
        co,n,_,_=tree.ray_cast(Vector((x,26*s,z)),Vector((0,-s,0)),54)
        if co is None:raise ValueError(('Unresolved freeboard',x,z))
        if n.y*s<0:n=-n
        return co,n
    for s in (-1,1):
        for h in (3.9,6.15):
            for i in range(-119,119,3):
                x=i+(.75 if h<5 else 0)
                if h<5 and (abs(x)>106 or (int(x)+122)%21<5):continue
                center,n=skin(x,h,s);vert=(UP-n*UP.dot(n)).normalized();fore=vert.cross(n)
                rings=[]
                for r,gap in [(.235,.018),(.215,.036),(.173,.032),(.16,.011)]:
                    rings.append([center+n*gap+r*(fore*math.cos(TAU*j/20)+vert*math.sin(TAU*j/20)) for j in range(20)])
                loft(p,rings,IRON,True,False);sheet(p,rings[-1],DARK)
                upper=[center+n*.055+(.24*fore*math.cos(a)+.24*vert*math.sin(a)) for a in [math.pi*j/12 for j in range(13)]]
                pipe(p,upper,.014,IRON,6)
        for h in (1.75,7.35):
            line=[]
            for x in range(-125,126):
                co,n=skin(x,h,s);line.append(co+n*.023)
            pipe(p,line,.035,IRON,7)
        co,n=skin(119.65,7.38,s);v=(UP-n*n.z).normalized();u=v.cross(n)
        ring=[co+n*.13+.82*u*math.cos(TAU*j/36)+.64*v*math.sin(TAU*j/36) for j in range(36)]
        sheet(p,ring,DARK);pipe(p,ring+ring[:1],.073,IRON,9)
        crown=co+n*.25+Vector((-.91,0,-1.49))
        rod(p,crown,co+n*.31+UP*.15,.184,'Shadow steel',.135,n=14)
        for d in (-1,1):
            pipe(p,[crown,crown+u*.58*d+UP*.11,crown+u*1.02*d+UP*.57],.13,'Shadow steel')
    p.finish();bpy.data.objects.remove(old,do_unlink=True)


def lightened_web(p,origin,across,depths,length,number,thick=.07):
    """Flanged plate in a vertical plane, with true open oval lightening holes."""
    o=Vector(origin);a=Vector(across).normalized()
    normal=a.cross(UP).normalized();d0,d1=depths
    cell=length/number
    def at(u,v,w):
        depth=d0+(d1-d0)*u/length
        return o+a*u-UP*(depth*v)+normal*w
    for j in range(number):
        rings=[]
        for t,aperture in [(-thick/2,False),(-thick/2,True),(thick/2,True),(thick/2,False)]:
            row=[]
            for i in range(24):
                angle=TAU*i/24
                x,z=math.cos(angle),math.sin(angle)
                if aperture:x*=.326;z*=.287
                else:
                    den=2*max(abs(x),abs(z));x/=den;z/=den
                row.append(at((j+.5+x)*cell,.5+z,t))
            rings.append(row)
        loft(p,rings,IRON,False,False)
    box_at_angle(p,at(0,.04,0),at(length,.04,0),thick*3,.066,'Rolled plate')
    box_at_angle(p,at(0,.97,0),at(length,.97,0),thick*2.8,.055,'Rolled plate')


def afterworks(scene):
    col=named(scene,'16 • Sponsons').users_collection[0]
    p=MeshPart(col,'Gallery • pierced knees, flanges, access landings and catwalk drains')
    for s,spans in [(-1,[(-50,-31,16.7),(43,63,16.25)]),(1,[(-55,-29,16.7),(-27,4,16.7),(29,48,16.25)])]:
        for lo,hi,z in spans:
            for x in range(lo+1,hi-1,4):
                lightened_web(p,(x,13.30*s,z-.04),(0,s,0),(1.26,.23),2.56,3)
            for x in [lo+2,hi-2]:
                yy=15.0*s
                box(p,x,yy,z+.135,1.70,1.25,.13,IRON)
                for dy in [-.45,.45]:
                    rod(p,(x-.66,yy+dy,z+.2),(x-.66,yy+dy,z+.91),.028,IRON)
                for n in range(10):
                    u=n/9
                    box(p,x-.61+1.68*u,yy,z-.12-2.18*u,.20,.76,.047,IRON)
                for dy in [-.427,.427]:
                    box_at_angle(p,(x-.79,yy+dy,z),(x+1.22,yy+dy,z-2.38),.056,.13,IRON)
    p.finish()
    p=MeshPart(col,'Quarterdeck • cross-bracing, boat rails, cradle hangers and running rigging')
    for x in [-119,-111,-102,-95]:
        y=min(width(x)*.78,8.2)
        top=deckz(x)-1.72
        lightened_web(p,(x,-y-1.3,top+.95),(0,1,0),(.79,.79),2*(y+1.3),max(5,int(y*1.65)))
        for s in [-1,1]:
            for other in [-1,1]:
                end=(x+other*2.85,s*(y+1.35),top)
                box_at_angle(p,(x,s*(y+1.15),top-2.9),end,.12,.17,IRON)
                for k in range(6):
                    v=Vector((x+other*.45,s*y+s*.42,sheer(x)+.05)).lerp(Vector((x+other*.66,s*(y+1.35)+s*.55,top)),k/6)
                    oval(p,*v,.091,.075,.051,IRON,8,4)
    for s in [-1,1]:
        # Elevated boat racks, in the open space between existing lower boats and deck beams.
        yy=s*2.3; z=12.78
        launch(p,-110.35,yy,z,10.7,False)
        for xx in [-113,-107.7]:
            box(p,xx,yy,z-.69,.21,3.25,.18,IRON)
            for t in [-1,1]:
                box_at_angle(p,(xx,yy+t*.65,z-.62),(xx,yy+t*1.16,z+.24),.115,.16,WOOD)
                rod(p,(xx,yy+t*1.24,z-.62),(xx,yy+t*1.24,deckz(xx)-1.80),.038,IRON)
                rod(p,(xx-.09,yy+t*1.25,z+.34),(xx+.11,yy+t*1.26,z+1.16),.022,'Gear | flax line')
                oval(p,xx,yy+t*1.24,z+1.17,.090,.048,.132,WOOD,12,6)
        for x in [-113,-100,-78]:
            y=s*(width(x)*.48 if x<-80 else width(x)+.8)
            h=sheer(x)+1.02 if x<-80 else 10.0
            for dy in [-.30,0,.30]:
                box(p,x,y+dy,h+.067,4.55,.21,.07,WOOD)
            for j in [-1,1]:
                rod(p,(x-2.8,y+j*.34,h+.62),(x+2.6,y+j*.44,h+.64),.027,WOOD)
                oval(p,x-2.55,y+j*.39,h+.63,.39,.105,.031,WOOD,14,6)
    # A narrow transverse passage in front of the after hangar.
    box(p,-92.0,0,13.49,1.65,14.8,.15,IRON)
    rail(p,[(-92.78,-7.4,13.55),(-92.78,7.4,13.55)],.82,1.37)
    p.finish()


def surface_detail(scene):
    rng=random.Random(19420406)
    wood=named(scene,'08 • Staggered')
    p=MeshPart(wood.users_collection[0],'Flight deck • end grain, plugs, flush drain gratings and lift latches')
    for poly in wood.data.polygons:
        if len(poly.vertices)!=4:continue
        v=[wood.data.vertices[i].co for i in poly.vertices]
        for i,j,sign in [(0,3,1),(1,2,-1)]:
            if (v[i]-v[j]).length<.15:continue
            for u in (.24,.76):
                at=v[i].lerp(v[j],u);at.x+=.078*sign
                # Flush wooden plugs set over board fasteners; the natural shade varies by board.
                r=rng.uniform(.010,.015)
                z=deckz(at.x)+.0293
                sheet(p,[(at.x+r*math.cos(k*TAU/8),at.y+r*math.sin(k*TAU/8),z) for k in range(8)],WOOD)
    for x,l,w in LIFTS:
        for s in (-1,1):
            for xx in [x-l*.35,x-l*.15,x+l*.15,x+l*.35]:
                y=s*(w*.5-.28);h=deckz(xx)+.085
                slab(p,clipped(xx,y,.37,.14,.021),h,h+.006,IRON)
                box(p,xx,y,h+.010,.184,.055,.009,DARK)
    for x in [-106,-82,-60,-39,-20,0,22,37,52,68,84,99,113]:
        for s in [-1,1]:
            yy=s*(deckwidth(x)-.30); h=deckz(x)+.003
            box(p,x,yy,h,1.65,.28,.018,DARK)
            for i in range(17):box(p,x-.75+.094*i,yy,h+.015,.031,.268,.014,IRON)
    p.finish()
    for key,mat in materials.items():
        if not key.startswith('Hinoki '):continue
        tree=mat.node_tree; node=tree.nodes.new;link=tree.links.new
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        source=bs.inputs['Base Color'].links[0].from_socket
        dye=node('ShaderNodeHueSaturation');dye.inputs['Saturation'].default_value=.65
        dye.inputs['Value'].default_value=.87
        link(source,dye.inputs['Color']);link(dye.outputs[0],bs.inputs['Base Color'])
        pos=node('ShaderNodeNewGeometry');scale=node('ShaderNodeVectorMath');scale.operation='MULTIPLY'
        scale.inputs[1].default_value=(3.5,138,19);link(pos.outputs['Position'],scale.inputs[0])
        fibre=node('ShaderNodeTexNoise');fibre.inputs['Scale'].default_value=1;fibre.inputs['Detail'].default_value=2.3
        link(scale.outputs[0],fibre.inputs[0])
        bump=node('ShaderNodeBump');bump.inputs['Distance'].default_value=.003;bump.inputs['Strength'].default_value=.20
        link(fibre.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    # Colour and roughness share a low-frequency mask, producing worn sheen where people work.
    wear=MeshPart(wood.users_collection[0],'Deck • broken rubber prints by the work groups')
    for x,y,d in [(35,-13.6,.95),(40,-12.7,-.25),(-14,11.7,.52),(-21,12.6,-.35),(-76,12.9,.78)]:
        for k in range(13):
            cx=x+k*.65*math.cos(d);cy=y+k*.65*math.sin(d)+(-1)**k*.115
            if abs(cy)>deckwidth(cx)-.55:continue
            h=deckz(cx)+.0303
            for j in range(rng.randint(4,10)):
                dx,dy=rng.uniform(-.09,.1),rng.uniform(-.038,.038)
                ox=cx+dx*math.cos(d)-dy*math.sin(d);oy=cy+dx*math.sin(d)+dy*math.cos(d)
                l=rng.uniform(.008,.029);w=rng.uniform(.004,.011)
                sheet(wear,[(ox-l,oy-w,h),(ox+l,oy-w*.51,h),(ox+l*.63,oy+w,h),(ox-l*.77,oy+w*.6,h)],'Deck • rubber heel')
    wear.finish()


def aircraft_finish(scene):
    plane=named(scene,'D3A1 09')
    p=MeshPart(plane.users_collection[0],'Airframe detail • rolling D3A cockpit and cowling')
    for x in (3.13,3.77):
        for j in range(40):
            a=TAU*j/40
            y=.80*math.cos(a);z=(1.91 if x<3.5 else 1.97)+.787*math.sin(a)
            oval(p,x,y,z,.015,.010,.010,IRON,7,4)
    for s in (-1,1):
        # The individual identifier is staged. "AI" is repeated on neither the decks nor the other aeroplanes.
        strokes={'A': [[(0,0),(.45,1),(.9,0)],[(.23,.43),(.67,.43)]],
                 'I':[[(.42,0),(.42,1)]],'-':[[(.12,.43),(.76,.43)]],
                 '2':[[(0,.82),(.21,1),(.70,1),(.9,.78),(.79,.59),(0,0),(.89,0)]],
                 '1':[[(.16,.75),(.51,1),(.51,0)]],
                 '3':[[(0,.94),(.66,1),(.85,.76),(.43,.51),(.8,.4),(.85,.17),(.64,.014),(0,.06)]]}
        for j,char in enumerate('AI-213'):
            for stroke in strokes[char]:
                pts=[(-4.78-s*((j-2.5)*.141+u*.113),s*.071,2.04+v*.218) for u,v in stroke]
                pipe(p,pts,.013,'Cowling',6)
        def top(v,u):
            x,y,z=wing_point(s,v,u)
            return Vector((x,y,z+.014))
        for a,b in [(.73,.92),(.92,1.18)]:
            for i in range(11):
                u=.22+i*.058
                sheet(p,[top(a,u),top(b,u),top(b,u+.056),top(a,u+.056)],'D3A • recessed seams')
        for xx,z in [(-1.41,2.05),(.47,2.21)]:
            pipe(p,[(xx-.14,s*.245,z-.40),(xx-.18,s*.255,z+.085),(xx-.10,s*.23,z+.14)],.018,'D3A • cockpit green')
            pipe(p,[(xx-.05,s*.134,z+.125),(xx+.08,s*.163,z+.02),(xx+.104,s*.153,z-.10)],.021,'Gear | flax line')
        for x,z in [(-1.25,1.91),(-.50,2.00),(.17,2.10),(.78,2.18)]:
            box(p,x,s*.465,z+.01,.083,.065,.039,'D3A • canopy metal')
    for x,z in [(-1.50,2.15),(.34,2.31)]:
        oval(p,x,0,z,.075,.18,.12,'D3A • leather headgear',16,7)
    detail=p.finish()
    detail.parent=plane
    # Compress the contact patch in the local rubber surface around both loaded main wheels.
    for v in plane.data.vertices:
        if abs(abs(v.co.y)-1.65)<.15 and .6<v.co.x<1.48 and v.co.z<.077:
            v.co.z=max(0,(v.co.z-.027)*1.40)
    plane.data.update()
    # Keep the air group at ten selectable parent objects.
    mesh=bmesh.new();mesh.from_mesh(plane.data)
    bm=bmesh.new();bm.from_mesh(detail.data)
    offset={}
    for i,mat in enumerate(detail.data.materials):
        if mat.name not in plane.data.materials:plane.data.materials.append(mat)
        offset[i]=plane.data.materials.find(mat.name)
    newverts={v:mesh.verts.new(v.co) for v in bm.verts}
    for f in bm.faces:
        face=mesh.faces.new([newverts[v] for v in f.verts]);face.material_index=offset[f.material_index];face.smooth=f.smooth
    mesh.to_mesh(plane.data);mesh.free();bm.free()
    bpy.data.objects.remove(detail,do_unlink=True)


def refine_ship(scene):
    palette()
    bridge_windows(scene)
    canvas(scene)
    signal_hoist(scene)
    shell_fittings(scene)
    afterworks(scene)
    surface_detail(scene)
    aircraft_finish(scene)
