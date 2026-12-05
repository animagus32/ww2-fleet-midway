"""Build the self-contained 40 s film from the existing launch scene in a background Blender."""
from math import atan2, cos, exp, pi, radians, sin, sqrt, tau
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build_akagi import opening_view
from build_launch_film import coords, key, make_camera, photograph, ship_transform
from forms import MeshPart, material, materials, oval, pipe, sheet
from midway_effects import effects, underwater
from midway_models import airframe, haruna, nautilus, palette, propeller, stern_details
from midway_sound import mixdown
from ship import deckz

FRAMES=960
FPS=24
ORIGIN=Vector((23000,12000,-100))
CUTS=[(1,'A • carrier and distant battle line'),(68,'B • downturned funnel'),
      (103,'C • the lookout'),(145,'D • Wildcat crossing'),(238,'E • crossing tracks'),
      (313,'F • below the surface'),(433,'G • Dauntless formation'),
      (547,'H • the carrier comes into view'),(649,'I • deck alarm'),
      (707,'J • water and hangar flash'),(817,'K • the smoke remains')]


def obj(prefix):return next(o for o in bpy.context.scene.objects if o.name.startswith(prefix))


def group(scene,name):
    col=bpy.data.collections.new(name);scene.collection.children.link(col)
    return col


def hide(o):
    o.hide_render=True;o.hide_set(True)


def cycle(anim):
    if not anim or not anim.action:return
    for layer in anim.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    fc.modifiers.new('CYCLES')


def move(obj,frame,loc,rot=None):
    obj.location=loc;key(obj,'location',frame)
    if rot:
        obj.rotation_euler=rot;key(obj,'rotation_euler',frame)


def deck_party(col,deck):
    import bmesh
    base=obj('Deck crew • hauling')
    # Reuse the tailored figure without the wooden wheel chocks or their rope.
    mesh=bpy.data.meshes.new('Canvas parties • clean uniform')
    bm=bmesh.new();bm.from_mesh(base.data)
    remove=[f for f in bm.faces if base.data.materials[f.material_index].name.startswith(('Gear | chock','Gear | worn wood','Gear | flax','Shadow steel'))]
    bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(mesh);bm.free()
    for m in base.data.materials:mesh.materials.append(m)
    hide(base)
    for n,x,y,ang in [('Hose team • hauling canvas line',40,-11.25,-145),('Deck hand • taking cover',43,-10.5,-158)]:
        o=bpy.data.objects.new(n,mesh.copy());col.objects.link(o);o.parent=deck;o.rotation_euler.z=radians(ang)
        xyz=coords(o);h=np.clip((xyz[:,2]-.28)/1.14,0,1);bend=xyz.copy()
        bend[:,2]-=.48*h;bend[:,0]+=.23*h
        o.shape_key_add(name='Standing watch');b=o.shape_key_add(name='Brace on bent knees');b.data.foreach_set('co',bend.ravel())
        for f,a in [(1,.08),(626,.08),(651,.18),(688,.91),(721,.69),(754,.97),(815,.51),(960,.62)]:
            b.value=a;key(b,'value',f)
        for f,d in [(1,0),(649,0),(693,.42),(746,.72),(819,1.26),(960,1.45)]:
            move(o,f,(x+d*(.36 if 'cover' in n else 1),y+d*.10,deckz(x)+.05))
    p=MeshPart(col,'Fire party • payed-out canvas hose and brass nozzle')
    points=[(28+j*.30,-12.9+.67*sin(j*.23)+.14*sin(j*.63),deckz(30)+.105) for j in range(37)]
    points.extend([(39.4,-11.9,20.65),(39.77,-11.52,20.98),(40.0,-11.15,21.19)])
    pipe(p,points,.079,'Canvas shadow',10)
    from forms import rod
    rod(p,points[-1],(40.24,-10.95,21.26),.098,'Aluminium lip',.064,n=14)
    hose=p.finish();hose.parent=deck
    xyz=coords(hose);w=np.clip((xyz[:,0]-35)/5,0,1);xyz[:,0]+=1.45*w;xyz[:,1]+=.145*w
    hose.shape_key_add(name='Laid hose');drag=hose.shape_key_add(name='Line drawn forward');drag.data.foreach_set('co',xyz.ravel())
    for f,a in [(1,0),(649,0),(693,.29),(746,.50),(819,.87),(960,1)]:
        drag.value=a;key(drag,'value',f)
    # Pull the nearby reserve sacks into a compact splinter screen for the deck insert.
    from forms import loft
    p=MeshPart(col,'Fire party • weathered canvas sandbags')
    for course in range(3):
        for j in range(5-course%2):
            x=42.2+j*.68+(course%2)*.31;y=-11.76+.035*sin(j*4.4)
            oval(p,x,y,20.62+.20*course,.40,.242,.145,'Canvas shadow' if (course+j)%4==0 else 'Canvas',18,8)
    bags=p.finish();bags.parent=deck
    look=obj('Bridge watch • binoculars');look.location=(13.8,-9.2,deckz(13.8)+.05);look.rotation_euler.z=radians(-42)
    xyz=coords(look);w=np.clip((xyz[:,2]-1.27)/.23,0,1)
    lift=xyz.copy();lift[:,2]+=.074*w;lift[:,0]-=.052*w
    look.shape_key_add(name='Scanning horizon');up=look.shape_key_add(name='Skyward glance');up.data.foreach_set('co',lift.ravel())
    for f,v in [(1,0),(105,0),(128,.8),(144,1),(433,1),(610,.53),(960,.61)]:
        up.value=v;key(up,'value',f)


def deck_id(col,deck):
    # Rebuild the central disk as individual painted plank strips, preserving seams.
    from forms import box
    p=MeshPart(col,'June deck recognition disc • worn vermilion on timber')
    base=29;radius=8.3
    for j in range(-33,34):
        y=j*.248;half=sqrt(max(0,radius**2-(abs(y)+.105)**2));a=base-half
        while a<base+half-.04:
            b=min(base+half,a+2.5+.90*sin(a+j))
            sheet(p,[(a,y-.113,deckz(a)+.108),(b-.027,y-.113,deckz(b)+.108),
                     (b-.027,y+.113,deckz(b)+.108),(a,y+.113,deckz(a)+.108)],
                  'Weathered red %d'%((j+int(a))%4));a=b
    o=p.finish();o.parent=deck


def flight(typ,index,t):
    if typ=='SBD-3':
        u=t-18-index*.14
        if u<=9.0:
            loc=Vector((-570+66.7*u,-275+31.2*u,453-8*u-3.87*u*u))
            pitch=atan2(8+7.74*u,73.6)*180/pi;yaw=24.9
        else:
            v=u-9;loc=Vector((30.3+71*v,5.8+27.4*v,67.53-43*(1-exp(-max(0,v)*1.6))+2.9*v*v))
            pitch=42*exp(-v*1.6)-min(19,v*4.4);yaw=21
        loc+=Vector((0,[0,15,31][index],[0,3.9,8.8][index]))
        return loc,(radians(-13+9*sin(u*.80+index)),radians(pitch),radians(yaw))
    if typ=='F4F-4':
        u=t-6-index*.12
        loc=Vector((-345+61*u,-51+8.7*u+index*17,100+4.2*sin(.87*u)+index*9))
        return loc,(radians(10+24*sin(.74*u+.3)),radians(-3.2*cos(.87*u)),radians(8.1))
    u=t-6
    return Vector((315-62*u,8-4.4*u,105+17*sin(.51*u+index)+index*9)),(radians(-26+20*sin(.75*u)),radians(7*cos(.51*u)),radians(184))


def aircraft(scene,col,course):
    for typ,count in [('F4F-4',2),('SBD-3',3),('A6M2',2)]:
        master,nose=airframe(col,typ);spinner=propeller(col,typ,nose)
        for j in range(count):
            if j:
                o=bpy.data.objects.new(typ+' • wingman %d'%j,master.data);col.objects.link(o)
                spin=bpy.data.objects.new(typ+' • propeller %d'%j,spinner.data);col.objects.link(spin);spin.location.x=spinner.location.x
            else:o,spin=master,spinner
            spin.parent=o;o.parent=course
            first,last=(421,817) if typ=='SBD-3' else (125,313)
            for f in list(range(first,last,3))+[last]:
                t=(f-1)/FPS;loc,rot=flight(typ,j,t);move(o,f,loc,rot)
            for f in (1,first,last,960):
                spin.rotation_euler.x=(f-1)*.71+j*.6;key(spin,'rotation_euler',f)
            for f,hidden in [(1,True),(first,False),(last+1,True)]:
                o.hide_render=hidden;key(o,'hide_render',f);spin.hide_render=hidden;key(spin,'hide_render',f)


def parked_zeros(col,deck):
    from forms import rod
    frame=obj('A6M2 • master');rotor=obj('A6M2 • blurred rotating')
    gear=MeshPart(col,'A6M2 • landing gear, wheel hubs and tailwheel')
    for s in (-1,1):
        rod(gear,(.95,s*1.23,-.22),(.94,s*1.70,-1.51),.087,'Aluminium lip')
        rod(gear,(.94,s*1.57,-1.50),(.94,s*1.79,-1.50),.31,'Rubber',n=28)
        rod(gear,(.94,s*1.78,-1.50),(.94,s*1.81,-1.50),.14,'Aluminium lip',n=18)
        sheet(gear,[(1.16,s*1.29,-.31),(1.08,s*1.72,-1.51),(.72,s*1.72,-1.51),(.64,s*1.29,-.31)],'IJN grey green')
    rod(gear,(-4.5,0,-.13),(-4.68,0,-.66),.055,'Panel joint')
    rod(gear,(-4.68,-.071,-.67),(-4.68,.071,-.67),.138,'Rubber',n=16)
    wheel=gear.finish()
    for i,(x,y,heading) in enumerate([(-83.0,5.7,7),(-61.0,-4.6,-2)]):
        o=bpy.data.objects.new('A6M2 • deck reserve %d'%(i+1),frame.data);col.objects.link(o);o.parent=deck
        o.location=(x,y,deckz(x)+1.63);o.rotation_euler=(0,radians(-10.2),radians(heading))
        g=wheel if i==0 else bpy.data.objects.new('A6M2 • extended gear 2',wheel.data)
        if i:col.objects.link(g)
        g.parent=o
        spin=bpy.data.objects.new('A6M2 • reserve prop %d'%i,rotor.data);col.objects.link(spin);spin.parent=o;spin.location=rotor.location
        for f in (1,960):
            spin.rotation_euler.x=(f-1)*(.59 if i==0 else .32);key(spin,'rotation_euler',f)


def cameras(scene,col,course,deck,sub):
    cams=[]
    for i,(start,title) in enumerate(CUTS):
        end=CUTS[i+1][0]-1 if i+1<len(CUTS) else FRAMES
        parent=None if i==5 else deck if i in (2,8) else course
        cam=make_camera(col,title,parent);cam.data.clip_end=17000
        scene.timeline_markers.new(title,frame=start).camera=cam;cams.append(cam)
        for f in list(range(start,end,2))+[end]:
            u=(f-start)/(end-start);t=(f-1)/FPS
            if i==0:
                pos=(116-41*u,-284+25*u,54-13*u);target=(4-7*u,0,12);lens=31
            elif i==1:
                pos=(25-17*u,-93+8*u,12+.9*u);target=(-13-7*u,-6,14.4);lens=38
            elif i==2:
                pos=(16.8+.54*u,-11.6+.58*u,21.69+.28*u);target=(13.8,-9.2,21.77+.20*u);lens=49
            elif i in (3,4):
                lead,rot=flight('F4F-4',0,t)
                if i==3:pos=lead+Vector((11.3-9*u,-22.7+2*u,7.5+2.0*u));target=lead+Vector((-.4,1.2,-.38));lens=41
                else:pos=lead+Vector((-23+4*u,-46,13-5*u));target=lead+Vector((2-3*u,6,2));lens=35
            elif i==5:
                hull=Vector((-11+2.7*(t-13),0,0))+ORIGIN
                pos=hull+Vector((-63+26*u,-96+6*u,15-5*u));target=hull+Vector((-2+5*u,0,3.0));lens=29+2*u
            elif i in (6,7):
                lead,rot=flight('SBD-3',0,t)
                if i==6:pos=lead+Euler(rot).to_matrix()@Vector((24-15*u,-34,20+2*u));target=lead+Vector((-3,8,2));lens=33+2*u
                else:pos=lead+Vector((-18+3*u,-12+u,17+u));target=lead+Vector((8+9*u,3.5+4*u,-6.8-6*u));lens=32
            elif i==8:
                pos=(45.5+1.4*u,-14.8+.23*u,21.77+.12*u)
                target=(41-1.2*u,-10+1.5*u,22.05+.62*u);lens=25
            elif i==9:
                pos=(71-29*u,-177-8*u,66+9*u);target=(-2-10*u,-1,17+10*u);lens=35+2*u
            else:
                pos=(62+21*u,-291-110*u,42-9*u);target=(-8-11*u,1,22+7*u);lens=34.5+1.5*u
            photograph(cam,Vector(pos),Vector(target),lens,f)
    overhead=make_camera(col,'I2 • aircraft over the flight deck',deck)
    scene.timeline_markers.new(overhead.name,frame=677).camera=overhead
    for f in range(677,707):
        t=(f-1)/24
        aircraft_point,angles=flight('SBD-3',1,t)
        pos=Vector((78,11.4,22.2));u=(f-677)/29
        target=aircraft_point+Vector((2*u,0,.4))
        photograph(overhead,pos,target,31+8*u,f)
    scene.camera=cams[0]


def finish_materials(scene):
    # Keep fine weathering attached to the moving airframes.
    for name in ('Blue gray upper','Light gray underside','IJN grey green','Kure grey','Wet casing'):
        m=materials[name];tree=m.node_tree;node=tree.nodes.new;link=tree.links.new
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        base=list(bs.inputs['Base Color'].default_value)[:3]
        coord=node('ShaderNodeTexCoord');noise=node('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=3.4;noise.inputs['Detail'].default_value=3.5
        link(coord.outputs['Object'],noise.inputs['Vector'])
        ramp=node('ShaderNodeValToRGB')
        for e,pos,gain in zip(ramp.color_ramp.elements,(.21,.79),(.81,1.13)):
            e.position=pos;e.color=(*(c*gain for c in base),1)
        link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
    sea=obj('North Pacific •').data.materials[0].node_tree
    bs=next(n for n in sea.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in sea.nodes if n.type=='OUTPUT_MATERIAL')
    blend=out.inputs['Surface'].links[0].from_node
    haziness=blend.inputs[0].links[0].from_socket
    base=bs.inputs['Base Color'].links[0].from_socket
    damp=sea.nodes.new('ShaderNodeMixRGB');sea.links.new(haziness,damp.inputs[0]);sea.links.new(base,damp.inputs[1]);damp.inputs[2].default_value=(0,0,0,1)
    sea.links.new(damp.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Emission Color'].default_value=(.47,.55,.58,1);sea.links.new(haziness,bs.inputs['Emission Strength'])
    sea.links.new(bs.outputs[0],out.inputs['Surface'])
    for n in sea.nodes:
        if n.type=='BUMP':n.inputs['Strength'].default_value*=.84
    scene.view_settings.look='AgX - Medium High Contrast'


def build():
    s=bpy.context.scene
    assert Path(bpy.data.filepath).name=='akagi-1942-launch-film.blend'
    s.frame_set(1);s.timeline_markers.clear();s.sequence_editor_clear()
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s.name='Akagi • Midway, 4 June 1942';s.world.name='North Pacific • maritime daylight'
    palette()
    for j in range(4):material('Weathered red %d'%j,(.266+.017*j,.047+.005*j,.031+.005*j),.84,.06)
    for m in ('Canvas','Canvas shadow','D3A • flight jacket','D3A • clear canopy'):assert m in materials,m
    course=obj('Course •');deck=obj('Deck • gentle')
    for o in list(s.objects):
        if o.type=='CAMERA' and o.name.startswith('Film '):bpy.data.objects.remove(o,do_unlink=True);continue
        if o.name.startswith('D3A1 '):hide(o)
    for o in (course,deck):o.animation_data_clear()
    for f in list(range(1,FRAMES+1,5))+[FRAMES]:
        t=(f-1)/FPS;m=ship_transform(t);move(course,f,(5.9*t,0,0));move(deck,f,m.to_translation(),m.to_euler())
    for pref in ['Indian Ocean •','Broken crests','14 • Mast','Deck crew • tracking']:
        o=obj(pref)
        if o.data.shape_keys:cycle(o.data.shape_keys.animation_data)
    sea=obj('Indian Ocean •')
    sea.name='North Pacific • animated swells and foam';nt=sea.data.materials[0].node_tree
    if nt.animation_data and nt.animation_data.action:
        for layer in nt.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:fc.extrapolation='LINEAR'
    # Hide the inherited volume and substitute the editable event smoke in this cut.
    hide(obj('Funnel • diluted'))
    for o in s.objects:
        if o.name.startswith('Distant consort'):
            o.parent=course
    detail=group(s,'13 | June deck and damage-control party');deck_id(detail,deck);deck_party(detail,deck)
    air=group(s,'14 | US and Japanese aircraft');aircraft(s,air,course);parked_zeros(air,deck)
    fleet=group(s,'15 | Haruna and USS Nautilus')
    bb=haruna(fleet);bb.parent=course
    for f in (1,960):move(bb,f,(-330+f*.024,475+f*.005,-.46),(0,0,radians(-18)))
    sub=nautilus(fleet);stern_details(fleet,sub)
    for f in [1,313,432,960]:
        t=(f-1)/FPS;move(sub,f,ORIGIN+Vector((-11+2.7*(t-13),0,0)),(0,0,radians(-2)))
    underwater(fleet,sub,ORIGIN)
    fx=group(s,'16 | Smoke, water eruptions and firelight');effects(s,fx,deck,course)
    cam=group(s,'17 | Midway film cameras');cameras(s,cam,course,deck,sub);finish_materials(s)
    s.frame_start=1;s.frame_end=960;s.render.fps=24;s.render.fps_base=1
    s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=10;s.cycles.samples=6;s.cycles.use_denoising=True
    s.cycles.max_bounces=4;s.cycles.transparent_max_bounces=12;s.render.use_persistent_data=True
    s.render.image_settings.media_type='VIDEO';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.audio_codec='AAC';s.render.ffmpeg.audio_bitrate=192
    s.render.filepath='//akagi-1942-midway-edit.mp4'
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'North Pacific - air and sea.wav';mixdown(path)
        strip=s.sequence_editor_create().strips.new_sound('June 4 • atmospheric sound',str(path),1,1)
        bpy.ops.file.pack_all();assert strip.sound.packed_file;strip.sound.filepath='//North Pacific - air and sea.wav'
    s.render.use_sequencer=True;s.frame_set(1);opening_view(s)
    s['Film']='Midway, 4 June 1942 • original cinematic montage. Multiple actions and locations compressed to 40 seconds.'
    s['Reference']='NHHC 80-G-312000; NHHC H-Gram 006; PIXOMONDO Midway VFX breakdown. Positions, timing, damage and personnel are dramatic interpretation.'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'akagi-1942-midway.blend'),compress=True)

if __name__=='__main__':build()

