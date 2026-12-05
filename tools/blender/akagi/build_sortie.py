"""Build the spring 1942 sortie as a separate Blender project."""
from pathlib import Path
import math
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bpy
from mathutils import Quaternion, Vector
from build_akagi import aim, photography, save_standalone
from fittings import bridge, galleries, sideworks
from forms import parts
from ship import build_primary
from sortie_aircraft import build_airgroup
from sortie_funnel import build_funnel
from sortie_life import build_deck_life
from sortie_weathering import canvas_screens, deck_finish
from water import ocean

OUTPUT = HERE / 'akagi-1942-sortie.blend'


def lens(scene, name, position, focus, focal, sensor=36):
    cam=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,cam)
    camera_collection=next(c for c in scene.collection.children if c.name.startswith('08  |'))
    camera_collection.objects.link(obj)
    obj.location=position; aim(obj,focus)
    cam.lens=focal; cam.sensor_width=sensor; cam.sensor_fit='HORIZONTAL'
    cam.clip_start=.10; cam.clip_end=18000
    return obj


def archive_camera(scene):
    # Pinhole fit to the four deck corners and two amidships edge points in NH 73059.
    # Coordinates are measured at 1250 x 729; shadow detail is not an alignment constraint.
    azimuth,elevation,roll=map(math.radians,(15.594,25.363,-4.796))
    direction=Vector((math.sin(azimuth)*math.cos(elevation),
                      -math.cos(azimuth)*math.cos(elevation),math.sin(elevation)))
    target=Vector((0,0,20))
    cam=lens(scene,'P • NH 73059 | archival perspective',target+direction*1612.063,target,200.07)
    cam.rotation_euler=(cam.rotation_euler.to_quaternion() @ Quaternion((0,0,1),roll)).to_euler()
    cam.data.shift_x=-.02143
    cam.data.shift_y=-.06124
    return cam


def sortie_lighting(scene):
    photography(scene)
    sun=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.location=(95,-140,118); aim(sun,(0,0,0))
    sun.data.energy=3.1; sun.data.color=(1,.872,.72); sun.data.angle=math.radians(2.6)
    sun.name='Daylight • across the starboard bow'
    scene.camera=lens(scene,'J • Sortie | starboard bow',(213,-307,155),(17,0,10),50.2)
    scene.camera.data.shift_x=.049
    lens(scene,'K • Just clear | looking aft',(189,-14,35.2),(60,-1.5,21.2),43).data.shift_x=.117
    lens(scene,'L • Lee of the bridge | deck party',(-22.4,3.6,25.4),(-10.8,13.6,22.35),39)
    lens(scene,'M • Open funnel | right waterline',(24,-64,5.6),(8.5,-16.55,13.8),61)
    lens(scene,'N • Flight deck | returning the chocks',(-88.2,6.8,23.3),(-78.8,12.5,21.25),38)
    lens(scene,'R • Deck eyewitness | airborne beyond the bow',(87,12.15,22.32),(141.2,-.2,25.75),58)
    lens(scene,'T • Sandbags | canvas and open field kit',(-20.7,18.8,24.5),(-12.9,13.2,21.05),46)
    archive_camera(scene)
    scene.render.resolution_x=2560;scene.render.resolution_y=1440
    scene.render.filepath='//sortie-views/akagi-sortie.png'
    scene.cycles.samples=56
    scene['Visual brief']='Akagi underway in spring 1942. A D3A1 has just cleared the bow. The flight-deck group is a reconstruction.'
    scene['Axes & nominal units']='Bow +X, port +Y. One Blender unit is one metre.'
    scene['Reference']='NH 73059 (summer 1941); Kure Maritime Museum photographs, March/April 1942. Image comparison matches deck outline, not hidden funnel detail.'


def build():
    scene=bpy.data.scenes.new('Akagi • April 1942 | aircraft departing')
    build_primary(scene)
    bridge(scene)
    canvas_screens(scene)
    galleries(scene)
    sideworks(scene)
    build_funnel(scene)
    build_deck_life(scene)
    build_airgroup(scene)
    deck_finish()
    for batch in parts.values():
        batch.finish()
    ocean(scene)
    sortie_lighting(scene)
    return scene


if __name__=='__main__':
    save_standalone(build(),OUTPUT)
