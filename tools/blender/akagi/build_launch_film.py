"""Build the 12-second launch animation from the self-contained scramble scene."""
from pathlib import Path
import math
import sys
from tempfile import TemporaryDirectory

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
from build_akagi import aim, opening_view
from build_scramble import named
from finish_launch_film import soundscape
from ship import deckz
from sortie_aircraft import park, surface

FPS=24
FRAMES=12*FPS
CUT_DECK=91
CUT_BOW=179
SOURCE=HERE/'akagi-1942-scramble.blend'
OUTPUT=HERE/'akagi-1942-launch-film.blend'


def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def key(obj,path,frame):
    obj.keyframe_insert(data_path=path,frame=frame)


def ship_transform(t):
    heave=.11*math.sin(.79*t+.3)+.046*math.sin(1.7*t)
    angles=Euler((.0048*math.sin(.64*t),.0016*math.sin(.81*t+.18),0))
    return Matrix.Translation((0,0,heave))@angles.to_matrix().to_4x4()


def flight_position(t):
    # The arc is authored in the ship's local frame. The final shot continues the same take.
    bow_time=7.67
    if t<bow_time:
        x=-26+8.1*t+1.50*t*t
        y=-.85+.56*smooth(t/6.5)
        return x,y,0
    u=t-bow_time
    x=-26+8.1*bow_time+1.5*bow_time**2+(8.1+3*bow_time)*u+.45*u*u
    return x,-.29-1.15*u*u,min(4.3,u)*(.95+1.58*u)


def bind_structure(scene,collection):
    def empty(name):
        e=bpy.data.objects.new(name,None);collection.objects.link(e);e.empty_display_size=4
        return e
    course=empty('Course • ship advancing through water')
    deck=empty('Deck • gentle pitch and roll');deck.parent=course
    ocean=named(scene,'Indian Ocean •')
    cast=[o for o in scene.objects if o.type=='MESH' and not o.parent]
    fixed_mats=set()
    for o in cast:
        if o.name.startswith('Distant consort'):continue
        if o==ocean or o.name.startswith(('Broken crests','Funnel • diluted','D3A1 09','D3A1 10')):
            o.parent=course
        else:
            o.parent=deck
        if o!=ocean:fixed_mats.update(m for m in o.data.materials if m)
    for m in fixed_mats:
        if not m.node_tree:continue
        tree=m.node_tree
        for n in list(tree.nodes):
            if n.type!='NEW_GEOMETRY' or not n.outputs['Position'].is_linked:continue
            links=[l.to_socket for l in n.outputs['Position'].links]
            coord=tree.nodes.new('ShaderNodeTexCoord');coord.object=deck
            for socket in links:tree.links.new(coord.outputs['Object'],socket)
    return course,deck,ocean


def rotor(plane):
    bm=bmesh.new();bm.from_mesh(plane.data)
    ids={s for s,m in enumerate(plane.data.materials) if m.name.startswith(('D3A • shutter core','D3A • propeller sweep','D3A • translucent propeller edge'))}
    faces=[f for f in bm.faces if f.material_index in ids];assert faces,plane.name
    geom=bmesh.new();slots=sorted(ids);verts={}
    pivot=Vector((4.163,0,1.982))
    for f in faces:
        faceverts=[]
        for v in f.verts:
            if v not in verts:verts[v]=geom.verts.new(v.co-pivot)
            faceverts.append(verts[v])
        poly=geom.faces.new(faceverts);poly.material_index=slots.index(f.material_index)
    mesh=bpy.data.meshes.new(plane.name[:7]+' | revolving propeller')
    for slot in slots:mesh.materials.append(plane.data.materials[slot])
    geom.to_mesh(mesh);geom.free()
    bmesh.ops.delete(bm,geom=faces,context='FACES');bm.to_mesh(plane.data);bm.free()
    ob=bpy.data.objects.new(mesh.name,mesh);plane.users_collection[0].objects.link(ob)
    ob.parent=plane;ob.location=pivot
    return ob


def cycle_shape(obj,label,delta,frequency,phase=0):
    if not obj.data.shape_keys:obj.shape_key_add(name='Rest')
    keyblock=obj.shape_key_add(name=label)
    values=np.empty((len(keyblock.data),3),dtype=np.float32)
    keyblock.data.foreach_get('co',values.ravel());values+=delta
    keyblock.data.foreach_set('co',values.ravel());keyblock.slider_min=-1
    for f in list(range(1,FRAMES+1,3))+[FRAMES]:
        keyblock.value=math.sin((f-1)/FPS*frequency+phase)
        key(keyblock,'value',f)


def coords(obj):
    xyz=np.empty((len(obj.data.vertices),3),dtype=np.float32)
    obj.data.vertices.foreach_get('co',xyz.ravel())
    return xyz


def sea_state(ocean,scene):
    xyz=coords(ocean);x,y,z=xyz.T
    for phase,label in [(0,'Swell • in phase'),(math.pi/2,'Swell • cross phase')]:
        delta=np.zeros_like(xyz)
        delta[:,2]=.18*np.sin(.056*x+.119*y+phase)+.09*np.sin(-.103*x+.173*y-phase)
        cycle_shape(ocean,label,delta,.94,phase)
    tree=ocean.data.materials[0].node_tree;node=tree.nodes.new;link=tree.links.new
    tex=next(n for n in tree.nodes if n.type=='TEX_COORD')
    original=[l.to_socket for l in tex.outputs['Object'].links]
    offset=node('ShaderNodeVectorMath');offset.operation='ADD'
    link(tex.outputs['Object'],offset.inputs[0])
    for sock in original:link(offset.outputs[0],sock)
    for f in (1,FRAMES):
        t=(f-1)/FPS
        offset.inputs[1].default_value=(7.5*t,.63*t,0);key(offset.inputs[1],'default_value',f)
    # Advect patterned foam inside the fixed envelope around the hull.
    wake=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
    uv=wake.inputs['Vector'].links[0].from_socket
    distortion=node('ShaderNodeTexNoise');distortion.noise_dimensions='4D'
    distortion.inputs['Scale'].default_value=36.0;distortion.inputs['Detail'].default_value=2.0
    link(uv,distortion.inputs['Vector'])
    center=node('ShaderNodeVectorMath');center.operation='SUBTRACT'
    link(distortion.outputs['Color'],center.inputs[0]);center.inputs[1].default_value=(.5,.5,.5)
    amount=node('ShaderNodeVectorMath');amount.operation='MULTIPLY'
    link(center.outputs[0],amount.inputs[0]);amount.inputs[1].default_value=(.024,.012,0)
    combined=node('ShaderNodeVectorMath');combined.operation='ADD'
    link(uv,combined.inputs[0]);link(amount.outputs[0],combined.inputs[1]);link(combined.outputs[0],wake.inputs['Vector'])
    for f in (1,FRAMES):
        distortion.inputs['W'].default_value=(f-1)/FPS*.47;key(distortion.inputs['W'],'default_value',f)
    spray=named(scene,'Broken crests');xyz=coords(spray);x,y,z=xyz.T
    for phase in (0,math.pi/2):
        delta=np.zeros_like(xyz);w=np.sin(x*.95+y*.13+phase)
        delta[:,0]=w*.32;delta[:,1]=np.sign(y)*w*.15;delta[:,2]=w*.14
        cycle_shape(spray,'Breaking crests %.2f'%phase,delta,3.1,phase)


def signal_and_crew(scene):
    flag=named(scene,'14 • Mast')
    mask=np.zeros(len(flag.data.vertices),dtype=bool)
    for f in flag.data.polygons:
        if flag.data.materials[f.material_index].name.startswith(('Hinomaru','Flag white')):mask[list(f.vertices)]=True
    assert mask.any()
    xyz=coords(flag);x,y,z=xyz.T
    u=np.clip((-5.7-x)/2.65,0,1)*mask
    for phase in (0,math.pi/2):
        delta=np.zeros_like(xyz);delta[:,1]=u*.24*np.sin(6.4*u+1.1*z+phase)
        delta[:,2]=u*.095*np.sin(7*u+phase);cycle_shape(flag,'Ensign ripple %.2f'%phase,delta,5.1,phase)
    sailor=named(scene,'Deck crew • tracking');xyz=coords(sailor);x,y,z=xyz.T
    w=np.clip((y-.15)/.155,0,1)*np.clip((z-1.04)/.18,0,1)
    dy=y-.17;dz=z-1.28;ang=-.58*w
    delta=np.zeros_like(xyz);delta[:,1]=dy*(np.cos(ang)-1)-dz*np.sin(ang)
    delta[:,2]=dy*np.sin(ang)+dz*(np.cos(ang)-1)
    sailor.shape_key_add(name='Signal raised');arm=sailor.shape_key_add(name='Sweep arm towards bow')
    arm.data.foreach_set('co',(xyz+delta).ravel())
    for frame,val in [(1,.86),(75,.86),(103,.08),(127,0),(150,1),(175,.27),(201,.02),(FRAMES,.18)]:
        arm.value=val;key(arm,'value',frame)
    bearer=named(scene,'Deck crew • hauling');xyz=coords(bearer)
    x,y,z=xyz.T
    head=np.clip((z-1.29)/.14,0,1)
    angle=.34*head
    delta=np.zeros_like(xyz)
    delta[:,0]=(x-.14)*(np.cos(angle)-1)-y*np.sin(angle)
    delta[:,1]=(x-.14)*np.sin(angle)+y*(np.cos(angle)-1)
    handgear=np.zeros(len(xyz),dtype=bool)
    for face in bearer.data.polygons:
        mat=bearer.data.materials[face.material_index].name
        if mat.startswith(('Gear | chock','Gear | worn wood','Gear | flax','Shadow steel')):
            handgear[list(face.vertices)]=True
    a=.27;dy=y[handgear]-.325;dz=z[handgear]-.805
    delta[handgear,1]+=dy*(math.cos(a)-1)-dz*math.sin(a)
    delta[handgear,2]+=dy*math.sin(a)+dz*(math.cos(a)-1)
    bearer.shape_key_add(name='Watching the flight deck')
    follow=bearer.shape_key_add(name='Look after departing aircraft')
    follow.data.foreach_set('co',(xyz+delta).ravel())
    for frame,val in [(1,0),(99,0),(132,.82),(154,1),(190,.36),(FRAMES,.42)]:
        follow.value=val;key(follow,'value',frame)


def make_camera(col,name,parent):
    data=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name,data);col.objects.link(cam)
    cam.parent=parent;data.clip_end=15000;data.sensor_fit='HORIZONTAL'
    return cam


def photograph(cam,pos,focus,focal,f):
    cam.location=pos
    old=cam.rotation_euler.copy()
    aim(cam,focus)
    cam.rotation_euler.make_compatible(old)
    cam.data.lens=focal
    key(cam,'location',f);key(cam,'rotation_euler',f);key(cam.data,'lens',f)


def soundtrack(scene):
    with TemporaryDirectory() as folder:
        wav=Path(folder)/'Akagi - sea and aircraft.wav'
        soundscape(wav)
        strip=scene.sequence_editor_create().strips.new_sound('Sea and radial engines',str(wav),1,1)
        bpy.ops.file.pack_all()
        assert strip.sound.packed_file
        strip.sound.filepath='//Akagi - sea and aircraft.wav'
    scene.render.use_sequencer=True


def build(scene):
    assert bpy.data.filepath and Path(bpy.data.filepath).name==SOURCE.name
    scene.name='Akagi • departure film'
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    rig=bpy.data.collections.new('12  |  Film motion and three cameras');scene.collection.children.link(rig)
    course,deck,ocean=bind_structure(scene,rig)
    hero=named(scene,'D3A1 09');lead=named(scene,'D3A1 10')
    props=[rotor(hero),rotor(lead)]
    sea_state(ocean,scene);signal_and_crew(scene)
    wide=make_camera(rig,'Film A • underway',course)
    witness=make_camera(rig,'Film B • at the deck edge',deck)
    chase=make_camera(rig,'Film C • leaving the carrier',course)
    for f in range(1,FRAMES+1):
        t=(f-1)/FPS; transform=ship_transform(t)
        course.location.x=8.1*t;key(course,'location',f)
        deck.location=transform.to_translation();deck.rotation_euler=transform.to_euler()
        key(deck,'location',f);key(deck,'rotation_euler',f)
        x,y,rise=flight_position(t);release=smooth((x-112)/23)
        park(hero,min(x,123.8),y,-.35)
        base=hero.location.z
        rotation=hero.rotation_euler.copy()
        pitch=math.radians(-7.2)*smooth((x-105)/31)
        rotation.y+=pitch
        if x>105:
            wheels=[rotation.to_matrix()@Vector(pt) for pt in ((1.07,-1.65,0),(1.07,1.65,0),(-4.87,0,0))]
            base=max(surface(min(123.8,x+w.x),y+w.y)-w.z for w in wheels)
        aboard=Vector((x,y,base+rise));at_sea=transform@aboard
        hero.location=at_sea.lerp(aboard,release)
        rot=(transform.to_3x3()@rotation.to_matrix()).to_euler()
        hero.rotation_euler=Euler(tuple((1-release)*a+release*b for a,b in zip(rot,rotation)))
        hero.rotation_euler.x-=math.radians(10)*smooth((t-8.0)/3.1)
        hero.rotation_euler.z-=math.radians(12)*smooth((t-8.0)/3.6)
        if 105<x<154:
            # Keep the tail clear of the pitching deck while blending to the free-flight frame.
            relative=transform.inverted()@Matrix.LocRotScale(hero.location,hero.rotation_euler,None)
            contacts=[relative@Vector(pt) for pt in ((1.07,-1.65,0),(1.07,1.65,0),(-4.87,0,0))]
            hero.location.z+=max(0,max(surface(min(w.x,123.8),w.y)-w.z for w in contacts))+.001
        key(hero,'location',f);key(hero,'rotation_euler',f)
        lead.location=(170+24*t,-3-2.2*t,33+2.25*t)
        lead.rotation_euler=tuple(map(math.radians,(-5-2*math.sin(t),-5,-5)))
        key(lead,'location',f);key(lead,'rotation_euler',f)
        for i,prop in enumerate(props):
            prop.rotation_euler.x=(31+4*i)*t+.22*math.sin(1.8*t);key(prop,'rotation_euler',f)
        if f<=CUT_DECK:
            a=min(1,t/3.75)
            photograph(wide,(122-57*a,-285+12*a,101-9*a),(3+9*a,0,10),35+a,f)
        if CUT_DECK-1<=f<=CUT_BOW:
            a=max(0,min(1,(f-CUT_DECK)/(CUT_BOW-CUT_DECK)))
            pos=Vector((27.0+2.3*a,-13.6+1.9*smooth(a),deckz(27)+1.76+.03*math.sin(a*4)))
            target=Vector((x+1.5+4*a,y+.6,deckz(min(x,124))+1.40+.7*a))
            photograph(witness,pos,target,27+11*smooth(a),f)
        if f>=CUT_BOW-1:
            a=max(0,(f-CUT_BOW)/(FRAMES-CUT_BOW))
            pos=Vector((x+67-5*a,y-36-22*a,base+rise+12+7*a))
            target=Vector((x-16-28*a,y+2.2,base+rise*.84-.9))
            photograph(chase,pos,target,38-3*a,f)
    for f,cam in [(1,wide),(CUT_DECK,witness),(CUT_BOW,chase)]:
        scene.timeline_markers.new(cam.name,frame=f).camera=cam
    scene.frame_start=1;scene.frame_end=FRAMES;scene.render.fps=FPS
    scene.frame_set(1);scene.camera=wide
    scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2
    scene.render.use_persistent_data=True
    scene.render.image_settings.media_type='VIDEO'
    scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264'
    scene.render.ffmpeg.audio_codec='AAC';scene.render.ffmpeg.audio_bitrate=192
    scene.render.filepath='//akagi-1942-launch-edit.mp4'
    scene['Film']='12 s at 24 fps. An imagined departure based on the existing April 1942 scene.'
    soundtrack(scene)
    opening_view(scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT),compress=True)


if __name__=='__main__':build(bpy.context.scene)
