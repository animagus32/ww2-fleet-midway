"""Bow entry spray sampled against the existing Pacific swell and ship motion."""
import base64
import json
import math
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'fleet-detail-refit'))
sys.path.insert(0, str(ROOT))
import foam_nodes
from sea import height_at
from fleet_motion import curves

EXHIBIT = ROOT.parents[2] / 'lib' / 'fleet-exhibit'
STATIONS = json.loads((EXHIBIT/'bow_stations.json').read_text())
HULLS = {'carrier':'Deck • gentle', 'yorktown':'USS Yorktown •', 'haruna':'Haruna •',
         'arashi':'Arashi •', 'nowaki':'Nowaki •', 'northampton':'USS Northampton •', 'hammann':'USS Hammann •'}


def droplets(key, sign):
    hull = STATIONS[key]
    size = math.sqrt(hull['span']/205)
    rows = hull['sections']
    state = 197 + sum(map(ord,key))*13 + (31 if sign > 0 else 0)
    def rnd():
        nonlocal state
        state = state*48271 % 2147483647
        return state/2147483647
    points=[]
    for family in range(34):
        u = (rnd()**1.35)*2.999
        i=int(u);w=u-i
        x,y=[rows[i][a]*(1-w)+rows[i+1][a]*w for a in (0,1)]
        rate=.58+.46*rnd();phase=rnd();aft=(1.7+3.5*rnd())*size
        reach=(1.25+2.5*rnd())*size+.39*aft
        height=(.65+1.36*rnd())*size
        threshold=.08+.36*rnd()
        for j in range(7):
            v=j/6.;tip=j>=5
            sag=(rnd()-.5)*.7
            pos=(x+j*.10*size+.32*sag, sign*(y+.20+v*.23+.10*rnd()), -.02+.12*rnd())
            velocity=(-(aft+.32*sag)*(.83+.43*v),sign*reach*(.76+.52*v),height*(.76+.47*v))
            r=(.032+.038*rnd())*size*(1-.58*v)
            if tip:r*=.49
            shape=(r*(1.55+.7*rnd()),r*(.90+.65*rnd()),r*(.54+.33*rnd()))
            clock=(rate, (phase-.040*j+.10*rnd())%1, threshold+(.20 if tip else 0))
            points.append((pos,velocity,shape,clock))
    return points


def make_material():
    mat=bpy.data.materials.new('Pacific | aerated bow spray')
    mat.use_nodes=True;mat.surface_render_method='BLENDED';mat.use_transparency_overlap=True
    mat.use_backface_culling=True
    tree=mat.node_tree;bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.63,.76,.75,1);bs.inputs['Roughness'].default_value=.48
    bs.inputs['Alpha'].default_value=.83
    bs.inputs['Emission Color'].default_value=(.42,.58,.57,1);bs.inputs['Emission Strength'].default_value=.22
    return mat


def sheet_material(scene,fps):
    mat=bpy.data.materials.new('Pacific | torn bow sheet')
    mat.use_nodes=True;mat.surface_render_method='BLENDED';mat.use_transparency_overlap=True
    tree=mat.node_tree;bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    with tempfile.NamedTemporaryFile(suffix='.png') as file:
        file.write(base64.b64decode(json.loads((EXHIBIT/'bow_lace.json').read_text())));file.flush()
        im=bpy.data.images.load(file.name);im.name='Pacific | bow sheet and detached droplets';im.pack()
    g=foam_nodes.Nodes(tree);op=g.math
    co=g.new('ShaderNodeTexCoord');u,v,_=g.split(co.outputs['UV'])
    time=g.new('ShaderNodeValue');time.label='Water travelling along the entry sheet'
    for f in (scene.frame_start,scene.frame_end):
        time.outputs[0].default_value=(f-scene.frame_start)/fps
        time.outputs[0].keyframe_insert(data_path='default_value',frame=f)
    for c in curves(tree):
        for p in c.keyframe_points:p.interpolation='LINEAR'
    t=time.outputs[0]
    def fold(kx,ky,rate,strength):
        phase=op('MULTIPLY_ADD',u,kx,op('MULTIPLY_ADD',v,ky,op('MULTIPLY',t,rate)))
        return op('MULTIPLY',op('SINE',phase),strength)
    coords=g.xyz(op('ADD',u,fold(12.,6.,-.87,.018)),op('ADD',v,fold(19.,-4.,.69,.039)))
    tex=g.new('ShaderNodeTexImage');tex.image=im;tex.extension='CLIP';g.link(coords,tex.inputs[0])
    tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);tree.links.new(tex.outputs['Alpha'],bs.inputs['Alpha'])
    bs.inputs['Roughness'].default_value=.66
    bs.inputs['Emission Color'].default_value=(.42,.57,.56,1);bs.inputs['Emission Strength'].default_value=.21
    return mat


def sheet_data(station,sign):
    span=station['span'];size=math.sqrt(span/205)
    rows=[(station['stem'],.06),*station['sections']]
    x,b=rows[-1];rows.append((x-.018*span,b+.006*span))
    verts=[];arc=[];uv=[];quads=[]
    for i in range(61):
        u=i/60;section=min(int(u*5),4);w=u*5-section
        x,b=[rows[section][k]*(1-w)+rows[section+1][k]*w for k in (0,1)]
        for j in range(9):
            v=j/8
            verts.append((x,sign*(b+.15),-.48))
            arc.append((-1.25*v*v*size,sign*size*(.24+4.4*v**1.44),size*(4.15*v+.38*math.sin(math.pi*v))))
            uv.append((u,v))
            if i and j:
                k=i*9+j;quads.append((k-10,k-1,k,k-9))
    return verts,quads,arc,uv


def geometry(material, fps):
    g,source,out=foam_nodes.group('Pacific | breaking bow spray', 'GeometryNodeTree',
        [('Geometry','Geometry'),('Entry','Float')],[('Geometry','Geometry')])
    op=g.math;entry=source['Entry']
    def attr(name):
        n=g.new('GeometryNodeInputNamedAttribute');n.data_type='FLOAT_VECTOR'
        n.inputs['Name'].default_value=name
        return n.outputs['Attribute']
    rate,phase,gap=g.split(attr('Spray clock'))
    aft,side,peak=g.split(attr('Spray flight'))
    t=op('SUBTRACT',g.new('GeometryNodeInputSceneTime').outputs['Seconds'],1/fps)
    age=op('FRACT',op('MULTIPLY_ADD',rate,t,phase))
    power=op('MULTIPLY_ADD',entry,.76,.24)
    run=op('MULTIPLY',age,power)
    lift=op('MULTIPLY',op('MULTIPLY',op('MULTIPLY',age,op('SUBTRACT',1,age)),4.),
            op('MULTIPLY',peak,op('MULTIPLY_ADD',entry,1.16,.15)))
    dz=op('SUBTRACT',lift,op('MULTIPLY',op('MULTIPLY',age,age),.74))
    moved=g.new('GeometryNodeSetPosition');g.link(source['Geometry'],moved.inputs['Geometry'])
    g.link(g.xyz(op('MULTIPLY',aft,run),op('MULTIPLY',side,run),dz),moved.inputs['Offset'])
    gate=g.smooth(op('SUBTRACT',entry,gap),-.18,.25)
    life=op('POWER',op('MAXIMUM',0.,op('SINE',op('MULTIPLY',age,math.pi))),.65)
    growth=op('MULTIPLY',gate,op('MULTIPLY',life,op('MULTIPLY_ADD',entry,.86,.26)))
    ico=g.new('GeometryNodeMeshIcoSphere');ico.inputs['Subdivisions'].default_value=2
    shading=g.new('GeometryNodeSetShadeSmooth');g.link(ico.outputs['Mesh'],shading.inputs['Geometry'])
    surface=g.new('GeometryNodeSetMaterial');surface.inputs['Material'].default_value=material
    g.link(shading.outputs[0],surface.inputs['Geometry'])
    instance=g.new('GeometryNodeInstanceOnPoints');g.link(surface.outputs[0],instance.inputs['Instance'])
    g.link(moved.outputs[0],instance.inputs['Points'])
    radius=attr('Spray radius');g.link(op('GREATER_THAN',g.split(radius)[0],0),instance.inputs['Selection'])
    g.link(g.vec('MULTIPLY',radius,g.xyz(growth,growth,growth)),instance.inputs['Scale'])
    sheet=g.new('GeometryNodeSetPosition');g.link(source['Geometry'],sheet.inputs['Geometry'])
    g.link(g.vec('MULTIPLY',attr('Sheet arc'),g.xyz(power,power,power)),sheet.inputs['Offset'])
    join=g.new('GeometryNodeJoinGeometry')
    g.link(sheet.outputs[0],join.inputs[0]);g.link(instance.outputs[0],join.inputs[0]);g.link(join.outputs[0],out['Geometry'])
    return g.tree,entry.identifier


def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)


def sample_ship(ship):
    keys={(c.data_path,c.array_index):c for c in curves(ship)}
    def channel(path,axis,frame):
        c=keys.get((path,axis))
        return c.evaluate(frame) if c else getattr(ship,path)[axis]
    return lambda frame:(Vector([channel('location',i,frame) for i in range(3)]),
                         Euler([channel('rotation_euler',i,frame) for i in range(3)]).to_matrix())


def apply(scene):
    """Mount both sides on all seven surface ships and bake only the 14 contact envelopes."""
    if scene.get('Wave entry spray edition')==2:return
    if scene.get('Wave entry spray edition')==1:
        previous=next(c for c in scene.collection.children if c.name=='Pacific | bow spray')
        for ob in list(previous.objects):
            mesh=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
            if mesh.users==0:bpy.data.meshes.remove(mesh)
        bpy.data.collections.remove(previous)
    fps=scene.render.fps/scene.render.fps_base
    nodes,socket=geometry(make_material(),fps);veil=sheet_material(scene,fps)
    collection=bpy.data.collections.new('Pacific | bow spray');scene.collection.children.link(collection)
    course=next(o for o in scene.objects if o.name.startswith('Course •'))
    parent_sample=sample_ship(course)
    frames=[*range(scene.frame_start,scene.frame_end,4),scene.frame_end]
    for key,prefix in HULLS.items():
        ship=next(o for o in course.children if o.name.startswith(prefix))
        sample=sample_ship(ship)
        station=STATIONS[key];x,b=station['sections'][1]
        for sign in (-1,1):
            points=droplets(key,sign)
            mesh=bpy.data.meshes.new('Pacific | spray launch points '+key)
            verts,quads,arc,uv=sheet_data(station,sign);n=len(points)
            mesh.from_pydata([p[0] for p in points]+verts,[],[tuple(n+i for i in face) for face in quads])
            mesh.materials.append(veil);mesh.update()
            uv_set=mesh.uv_layers.new(name='Bow sheet')
            for lp in mesh.loops:uv_set.data[lp.index].uv=uv[lp.vertex_index-n]
            for idx,label in enumerate(('Spray flight','Spray radius','Spray clock'),1):
                a=mesh.attributes.new(label,'FLOAT_VECTOR','POINT')
                a.data.foreach_set('vector',[value for p in points for value in p[idx]]+[0.]*(3*len(verts)))
            a=mesh.attributes.new('Sheet arc','FLOAT_VECTOR','POINT')
            a.data.foreach_set('vector',[0.]*(3*n)+[value for v in arc for value in v])
            ob=bpy.data.objects.new('Bow spray | '+key+(' port' if sign>0 else ' starboard'),mesh)
            collection.objects.link(ob);ob.parent=ship
            # Each contact owns one animatable input; all wrappers reference the
            # same spray graph. Node socket animation survives a file reload.
            wrapper,ins,outs=foam_nodes.group('Bow wave | '+ob.name,'GeometryNodeTree',
                [('Geometry','Geometry')],[('Geometry','Geometry')])
            drive=wrapper.new('GeometryNodeGroup');drive.node_tree=nodes
            wrapper.link(ins['Geometry'],drive.inputs['Geometry'])
            wrapper.link(drive.outputs['Geometry'],outs['Geometry'])
            mod=ob.modifiers.new('Bow wave entry', 'NODES');mod.node_group=wrapper.tree
            def contact(frame):
                t=(frame-scene.frame_start)/fps;p,r=sample(frame);pc,_=parent_sample(frame)
                probe=pc+p+r@Vector((x,sign*b,0))
                sea=height_at(probe.x,probe.y,t)
                return sea-probe.z
            peak=0.
            for f in frames:
                h=contact(f)
                # Relative rise is positive when a crest meets a bow already
                # dropping. Each flank samples the crossing wave independently.
                rise=(contact(f+fps*.12)-contact(f-fps*.12))/.24
                energy=smooth((.49+.57*h+.62*rise)/1.53)
                value=.055+.945*energy;peak=max(value,peak)
                ob.location.z=h+station['wakeLift']*.83-.08
                ob.keyframe_insert(data_path='location',index=2,frame=f)
                drive.inputs['Entry'].default_value=value
                drive.inputs['Entry'].keyframe_insert(data_path='default_value',frame=f)
            for fc in [*curves(ob),*curves(wrapper.tree)]:
                for point in fc.keyframe_points:point.interpolation='LINEAR'
            ob['Peak wave entry']=round(peak,3)
    scene['Wave entry spray edition']=2
    scene.frame_set(scene.frame_current)
