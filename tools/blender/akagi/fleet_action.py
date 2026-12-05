"""Hand-animated picture and sound effects for the fleet cut."""
import io
import wave
from math import cos, sin, pi, tau
from pathlib import Path
from tempfile import TemporaryDirectory
import bpy
import numpy as np
from mathutils import Vector
from forms import MeshPart, loft, material, materials, oval, pipe, rod, sheet
from midway_effects import plate
import refit_aircraft as air


def keys(obj, value, frame, prop):
    setattr(obj,prop,value)
    obj.keyframe_insert(data_path=prop,frame=frame)


def show_only(obj,start,end):
    for f,hide in ((1,True),(start,False),(end+1,True)):
        keys(obj,hide,f,'hide_render')
        keys(obj,hide,f,'hide_viewport')


def emit(name, rgb, power):
    material(name,rgb)
    nt=materials[name].node_tree
    nt.nodes.clear()
    lamp=nt.nodes.new('ShaderNodeEmission');lamp.inputs[0].default_value=(*rgb,1);lamp.inputs[1].default_value=power
    nt.links.new(lamp.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])


def muzzle(col,root,point,heading,f,large):
    """Short textured flash with lingering wind-blown smoke and reflected light."""
    direction=Vector((cos(heading),sin(heading),.125 if large else .72)).normalized()
    pos=Vector(point)
    size=4.6 if large else .78
    fire=bpy.data.meshes['Plate • fire %d'%(f%3)]
    smoke=bpy.data.meshes['Plate • burst %d'%(f%3)]
    origin=pos+direction*size*.72
    flash=plate(col,fire,'Muzzle | outward flash',root,[
        (f,origin,size*.90,size*.50),(f+1,origin+direction*.25*size,size*1.28,size*.74),
        (f+2,origin+direction*.27*size,size*.67,size*.36),(f+3,origin+direction*.34*size,.02,.02)],0)
    flash.rotation_euler.z=heading
    flash.rotation_euler.y=-.26 if large else -.64
    if large:
        for j in range(3):
            pos2=origin+direction*(j*1.42)
            plate(col,smoke,'Muzzle | smoke drifting clear',root,[
                (f+1+j,pos2,.24,.18),(f+5+j,pos2+direction*1.29,2.23+j*.30,1.47+j*.26),
                (f+15+j,pos2+Vector((-1.4,.9,1.5)),3.9+j*.7,2.7+j*.36),
                (f+27+j,pos2+Vector((-4.0,1.6,2.8)),1.22,1.0),(f+34+j,pos2+Vector((-6.0,2.0,3.6)),.04,.04)],j*17)
    else:
        p=MeshPart(col,'Machine-gun burst | passing streak')
        rod(p,(0,0,0),tuple(direction*1.22),.041,'Fleet | streak',.016,8)
        ob=p.finish();ob.parent=root;show_only(ob,f,f+2)
        for n,shift in ((f,2.9),(f+1,6.7),(f+2,12.3)):keys(ob,pos+direction*shift,n,'location')
    if large or f%2==0:
        data=bpy.data.lights.new('Muzzle | reflected firelight','POINT')
        data.color=(1,.43,.105);data.shadow_soft_size=1.8 if large else .36
        ob=bpy.data.objects.new(data.name,data);col.objects.link(ob);ob.parent=root;ob.location=origin
        for k,power in ((1,0),(f-1,0),(f,14500 if large else 820),(f+1,10700 if large else 570),(f+3,0)):keys(data,power,k,'energy')


TBD=air.Shape(10.67,15.24,.772,.865,-.34,.80,
    ((0,.17,.572),(.20,.177,.55),(.45,.201,.494),(.74,.235,.430),(.92,.268,.394),(.978,.286,.369),(1,.312,.342)),
    2.72,((0,.744,.955),(.28,.765,.963),(.70,.817,.936),(.94,.856,.904),(1,.877,.893)),
    ((.09,.685,.992),(.55,.740,.986),(1.32,.793,.970),(1.89,.847,.944),(2.04,.872,.919)),
    (.20,.690,1.30),.157,
    ((.14,.92,.88,0),(.21,1,.975,0),(.30,.99,1,0),(.42,.96,.92,-.015),
     (.54,.84,.78,-.014),(.66,.64,.68,-.022),(.78,.41,.49,-.013),(.90,.22,.32,.036),(1,.025,.08,.075)),'Air | Pacific blue grey')


def build_tbd(col):
    p=MeshPart(col,'TBD-1 Devastator | greenhouse and corrugated wings')
    s=TBD;under='Air | naval light grey'
    air.metal_body(p,s,under,False);air.canopy(p,s,True)
    at=air.wings(p,s,s.wing,s.span/2,s.root,s.tip_rise,under)
    air.wings(p,s,s.tail,s.tailspan,.11,.17,under,True);air.fin(p,s)
    # Chordwise skin fluting catches grazing light over each outer wing.
    for sign in (-1,1):
        for i in range(61):
            v=.16+i*.0134
            pts=[]
            for j in range(12):
                x,y,z=at(v,.085+.836*j/11);pts.append((x,sign*y,z+.006))
            pipe(p,pts,.0105,s.paint,5)
        x,y,z=at(.39,.63);air.wheel(p,x,sign*y,z-.18,.284)
    air.markings(p,s,'SBD-3',at,False)
    body=p.finish()
    rotor=bpy.data.objects.new('TBD-1 | revolving propeller',next(o.data for o in bpy.data.objects if 'blurred' in o.name and 'propeller' in o.name and o.name.startswith('SBD-3')))
    col.objects.link(rotor);rotor.parent=body;rotor.location=(air.xat(s,.034),0,0)
    for f,angle in ((510,0.),(603,82.7)):keys(rotor,(angle,0,0),f,'rotation_euler')
    return body,rotor


START,RELEASE,ENTRY,END=515,539,565,598
ORIGIN=Vector((-270,-245,0))

def plane_pos(f):
    t=(f-START)/(END-START)
    lift=max(0,(t-.38)/.62)
    return ORIGIN+Vector((-34.0+83.0*t, 2.4*t, 9.25+4.2*lift*lift))

def prop_pos(f):
    gap=max(0,(f-RELEASE)/(ENTRY-RELEASE))
    if f<=ENTRY:
        return plane_pos(f)+Vector((.07,-.02,-1.17-.97*gap-7.40*gap*gap))
    p=prop_pos(ENTRY)
    return p+Vector(((f-ENTRY)*.63,0,-.10))

def torpedo_scene(col,course):
    airframe,rotor=build_tbd(col);airframe.parent=course
    for ob in (airframe,rotor):show_only(ob,START-2,END+2)
    for f in (START,RELEASE,ENTRY,END):
        keys(airframe,plane_pos(f),f,'location')
        keys(airframe,(.035*sin((f-START)*.03),-.045*max(0,(f-RELEASE)/(END-RELEASE)),.027),f,'rotation_euler')
    p=MeshPart(col,'Dropped torpedo | unmarked exterior')
    rows=[(-2.38,.11),(-2.15,.18),(-1.64,.264),(-.94,.291),(1.58,.291),(2.06,.25),(2.31,.153),(2.43,.022)]
    loft(p,[[(x,r*cos(tau*i/32),r*sin(tau*i/32)) for i in range(32)] for x,r in rows],'Fleet | wet metal',True)
    for i in range(4):
        a=pi*.5*i+pi*.25
        def fin(x,r):return (x,r*cos(a),r*sin(a))
        sheet(p,[fin(-2.28,.13),fin(-2.27,.52),fin(-1.65,.47),fin(-1.39,.23)],'Air | graphite')
    ob=p.finish();ob.parent=course;show_only(ob,START-2,ENTRY+1)
    for f in range(START,ENTRY+2):
        keys(ob,prop_pos(f),f,'location');keys(ob,(0,.17*max(0,(f-RELEASE)/(ENTRY-RELEASE)),.027),f,'rotation_euler')
    contact=prop_pos(ENTRY);contact.z=.09
    for j,(dx,size) in enumerate(((0,1.5),(-1.1,2.3),(-2.6,1.41))):
        pt=contact+Vector((dx,0,0));wm=bpy.data.meshes['Plate • water %d'%(j%2)]
        plate(col,wm,'Torpedo | entry cascade',course,[
           (ENTRY+j,pt,.2,.06),(ENTRY+5+j,pt+Vector((0,0,size*.78)),size*1.35,size),
           (ENTRY+12+j,pt+Vector((-.55,0,size*.62)),size*1.67,size*.91),
           (ENTRY+21+j,pt+Vector((-1.05,0,.19)),size*1.95,.34),(ENTRY+29+j,pt,.02,.01)],j*13)
    # A broken, tapering strip of aerated water appears behind the entry, then dissipates.
    p=MeshPart(col,'Torpedo | transient surface bubbles')
    rng=np.random.default_rng(6604)
    for i in range(260):
        x=-float(rng.uniform(0,18));spread=.15+abs(x)*.026;y=float(rng.normal(0,spread))
        sz=float(rng.uniform(.04,.15));oval(p,x,y,float(rng.uniform(.00,.055)),sz*2,sz,.018,'Fleet | aerated water',8,3)
    streak=p.finish();streak.parent=course;show_only(streak,ENTRY+2,END+3)
    for f,length in ((ENTRY+2,.02),(ENTRY+9,.23),(ENTRY+22,.72),(END+3,1.0)):
        pos=prop_pos(f);pos.z=.14
        keys(streak,pos,f,'location');keys(streak,(length,1,1),f,'scale')
    return airframe


def mix_audio(scene,events):
    strip=scene.sequence_editor.strips[0];original=strip.sound
    with wave.open(io.BytesIO(original.packed_file.data),'rb') as r:
        rate=r.getframerate();assert r.getnchannels()==2 and r.getsampwidth()==2
        mix=np.frombuffer(r.readframes(r.getnframes()),dtype='<i2').reshape(-1,2).astype(float)/32768
    rng=np.random.default_rng(410)
    for frame,kind,pan in events:
        offset=round((frame-1)/24*rate);dur={'heavy':.83,'short':.12,'water':.67}[kind];n=int(rate*dur)
        t=np.arange(n)/rate;noise=rng.normal(size=n)
        def low(k):
            a=np.convolve(noise,np.ones(k)/k,'same')
            return a/max(.0001,a.std())
        if kind=='heavy':sound=(.22*low(74)+.18*np.sin(tau*(42*t+.56*(1-np.exp(-7*t))))+.11*low(5)*np.exp(-7*t))*np.exp(-6.1*t)
        elif kind=='short':sound=(.11*low(10)+.09*low(3)+.079*np.sin(tau*126*t))*np.exp(-41*t)
        else:sound=(.17*low(31)+.11*low(4)+.06*noise)*np.exp(-5.1*t)
        sound*=np.minimum(1,t*(730 if kind!='water' else 67))
        mix[offset:offset+n]+=sound[:,None]*np.sqrt([1-pan,1+pan])[None,:]
    mix*=.945/max(.945,np.abs(mix).max())
    with TemporaryDirectory() as folder:
        path=Path(folder)/'Fleet - sea, aircraft and deck reports.wav'
        with wave.open(str(path),'wb') as wav:
            wav.setnchannels(2);wav.setsampwidth(2);wav.setframerate(rate);wav.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
        fresh=bpy.data.sounds.load(str(path));strip.sound=fresh;bpy.ops.file.pack_all()
        assert fresh.packed_file
        fresh.filepath='//Fleet - sea, aircraft and deck reports.wav'


def palette():
    material('Fleet | wet metal',(.105,.139,.14),.38,.56)
    material('Fleet | aerated water',(.55,.72,.70),.63,.08)
    emit('Fleet | streak',(1,.48,.115),3.6)

