"""Linked Yorktown CAP Wildcat and an editable soundtrack rendered from its camera geometry."""
import math
import wave
from pathlib import Path
import numpy as np

RATE = 44100
STEM_NAME = 'Flight • airborne propellers'
SHOT_NAME = 'Yorktown • starboard flight deck'


def write_pcm(path, values):
    pcm = np.asarray(np.rint(np.clip(values,-1,1)*32767),dtype='<i2')
    with wave.open(str(path),'wb') as out:
        out.setnchannels(1 if pcm.ndim==1 else pcm.shape[1])
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm.tobytes())


def make_loop(path):
    """Four exact seconds of level-flight engine tone; every component is periodic."""
    seconds = 4
    count = RATE*seconds
    t = np.arange(count)/RATE
    turn = 2*np.pi
    shaft = turn*25*t+.18*np.sin(turn*.75*t)+.055*np.sin(turn*2*t)
    blade = shaft*3
    pressure = np.zeros(count)
    for h,a in enumerate((.40,.26,.15,.092,.063,.042,.030,.022),1):
        pressure += a*np.sin(h*blade+.21*h)
    firing = 7*shaft
    exhaust = sum(a*np.sin(h*firing+.54*h+.15*np.sin(shaft))
                  for h,a in enumerate((.32,.16,.105,.043,.039,.024,.011),1))
    # Periodic band-limited noise supplies the turbulent edge of each pulse.
    rng = np.random.default_rng(19420604)
    frequencies = np.fft.rfftfreq(count,1/RATE)
    spectrum = np.fft.rfft(rng.normal(size=count))
    noise = np.fft.irfft(spectrum*(1-np.exp(-(frequencies/210)**2))*np.exp(-(frequencies/2250)**2))
    noise /= np.std(noise)
    signal = (pressure+.82*exhaust)*(.89+.085*np.cos(shaft)+.020*np.sin(turn*1.25*t))
    signal += .24*np.sin(shaft)+(.060+.024*np.cos(blade))*noise
    signal = np.tanh(.86*signal)
    signal -= np.mean(signal)
    signal *= .87/max(abs(signal))
    write_pcm(path,signal)
    return signal


def shot_intervals(scene):
    markers = sorted((m for m in scene.timeline_markers if m.camera),key=lambda m:m.frame)
    for i,m in enumerate(markers):
        end = markers[i+1].frame-1 if i+1<len(markers) else scene.frame_end
        yield m.frame,end,m.camera


def cap_plane(scene):
    import bpy
    from mathutils import Vector
    ship = next(o for o in scene.objects if o.name.startswith('USS Yorktown •'))
    previous = next((o for o in scene.objects if o.get('yorktown_airborne')),None)
    if previous:
        return previous
    first,last,_ = next(s for s in shot_intervals(scene) if s[2].name==SHOT_NAME)
    source = next(o for o in scene.objects if o.name.startswith('F4F-4 • master airframe'))
    spinner = next(o for o in source.children if 'propeller' in o.name)
    group = bpy.data.collections.new('Yorktown CAP | Flight and sound')
    scene.collection.children.link(group)
    plane = bpy.data.objects.new('Yorktown CAP | airborne F4F-4',source.data)
    group.objects.link(plane)
    plane.parent = ship
    plane['yorktown_airborne'] = True
    prop = bpy.data.objects.new('Yorktown CAP | revolving propeller',spinner.data)
    group.objects.link(prop)
    prop.parent = plane
    prop.location = spinner.location
    for frame in range(first,last+2,3):
        u = (frame-first)/(last-first)
        plane.location = (-126+253*u,-60-48*u,42+5*math.sin(u*math.pi))
        plane.rotation_euler = (.07*math.sin(2*math.pi*u),-.062*math.cos(math.pi*u),-.187)
        plane.keyframe_insert(data_path='location',frame=frame)
        plane.keyframe_insert(data_path='rotation_euler',frame=frame)
    for frame in (first,last):
        prop.rotation_euler.x = 2.34*(frame-first)
        prop.keyframe_insert(data_path='rotation_euler',frame=frame)
    for obj in (plane,prop):
        for frame,hidden in ((scene.frame_start,True),(first,False),(last+1,True)):
            obj.hide_render = obj.hide_viewport = hidden
            obj.keyframe_insert(data_path='hide_render',frame=frame)
            obj.keyframe_insert(data_path='hide_viewport',frame=frame)
    return plane


def shot_planes(scene, camera, cap):
    # These editorial shots feature aircraft close enough to hear individual passes.
    if camera.name==SHOT_NAME:
        return [cap]
    if camera.name.startswith('D • Wildcat'):
        prefixes = ('F4F-4','A6M2')
    elif camera.name.startswith(('G • Dauntless','I2 • aircraft','H • the carrier')):
        prefixes = ('SBD-3',)
    elif camera.name.startswith('Fleet C • Devastator'):
        return [o for o in scene.objects if o.name.startswith('TBD-1 Devastator | greenhouse')]
    else:
        return []
    return [o for o in scene.objects if o.name.startswith(prefixes)
            and ('master airframe' in o.name or 'wingman' in o.name)]


def mix_shot(scene, camera, planes, first, last, loop, muffled, fps):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    keyframes = sorted(set([first,last,*range(first,last+1,5)]))
    curves = [[] for _ in planes]
    for frame in keyframes:
        scene.frame_set(frame)
        origin = camera.matrix_world.translation
        right = camera.matrix_world.to_quaternion() @ Vector((1,0,0))
        for plane,curve in zip(planes,curves):
            location = plane.matrix_world.translation
            offset = location-origin
            d = max(1,offset.length)
            screen = world_to_camera_view(scene,camera,location)
            edge = max(abs(screen.x-.5),abs(screen.y-.5))
            proximity = max(0,1-max(0,edge-.52)/.73) if screen.z>0 and not plane.hide_render else 0
            curve.append((d,np.clip(offset.dot(right)/d*2.4,-.96,.96),proximity))
    duration = (last-first+1)/fps
    count = round(duration*RATE)
    time = np.arange(count)/RATE
    control = (np.asarray(keyframes)-first)/fps
    stereo = np.zeros((count,2))
    for i,curve in enumerate(curves):
        distances,pans,views = np.array(curve).T
        if max(views)<.01:
            continue
        distance = np.interp(time,control,distances)
        pan = np.interp(time,control,pans)
        visible = np.interp(time,control,views)
        # Retarded source time gives the Doppler shift without pitch jumps.
        index = ((time-distance/343)*RATE*(1+.013*i)+i*71813)%len(loop)
        lo = index.astype(int)
        hi = (lo+1)%len(loop)
        frac = index-lo
        bright = loop[lo]*(1-frac)+loop[hi]*frac
        dull = muffled[lo]*(1-frac)+muffled[hi]*frac
        clarity = 1/(1+(distance/125)**1.35)
        level = .53*visible/(1+(distance/125)**1.25)
        mono = level*(dull*(1-clarity)+bright*clarity)
        stereo[:,0] += mono*np.sqrt((1-pan)*.5)
        stereo[:,1] += mono*np.sqrt((1+pan)*.5)
    fade = np.sin(.5*np.pi*np.clip(time/.13,0,1))**2 * np.sin(.5*np.pi*np.clip((duration-time)/.18,0,1))**2
    return stereo*fade[:,None]


def apply(scene, work):
    import bpy
    work = Path(work)
    work.mkdir(parents=True,exist_ok=True)
    loop = make_loop(work/'prop-loop.wav')
    muffled = np.fft.irfft(np.fft.rfft(loop)/(1+(np.fft.rfftfreq(len(loop),1/RATE)/650)**2))
    frame = scene.frame_current
    cap = cap_plane(scene)
    editor = scene.sequence_editor_create()
    old = next((s for s in editor.strips if s.name==STEM_NAME),None)
    mute = old.mute if old else False
    fps = scene.render.fps/scene.render.fps_base
    mix = np.zeros((round((scene.frame_end-scene.frame_start+1)*RATE/fps),2))
    try:
        for first,last,camera in shot_intervals(scene):
            planes = shot_planes(scene,camera,cap)
            if planes:
                section = mix_shot(scene,camera,planes,first,last,loop,muffled,fps)
                start = round((first-scene.frame_start)*RATE/fps)
                mix[start:start+len(section)] += section
                print('FLIGHT MIX',first,last,camera.name,'peak',round(float(np.max(abs(section))),3),flush=True)
    finally:
        scene.frame_set(frame)
    # Leave headroom in the existing 4-stem mix and retain independent muting.
    mix *= min(.82,.32/max(.001,np.max(abs(mix))))
    filepath = (work/'aircraft-flyovers.wav').resolve()
    write_pcm(filepath,mix)
    if old:
        channel = old.channel
        editor.strips.remove(old)
    else:
        channel = max((s.channel for s in editor.strips),default=0)+1
    strip = editor.strips.new_sound(name=STEM_NAME,filepath=str(filepath),channel=channel,frame_start=scene.frame_start)
    strip.sound.pack()
    strip.mute = mute
    return cap,strip
