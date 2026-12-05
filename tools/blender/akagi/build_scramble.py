"""Build Akagi's emergency launch vignette from the editable April sortie project."""
import math
import re
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from build_akagi import aim, save_standalone
from build_sortie import lens
from forms import materials
from sortie_aircraft import park

BASE = HERE / 'akagi-1942-sortie.blend'
OUTPUT = HERE / 'akagi-1942-scramble.blend'
TITLE = 'Akagi | Indian Ocean — emergency launch'
VIEWS = {
    'U': ('Emergency launch', (32,-13.8,22.12),(74,-2.5,20.59),36),
    'V': ('Starboard under way',(218,-308,126),(23,0,9),47),
    'W': ('Watch by the island',(15.4,4.2,24.30),(-3.8,13.35,24.15),36),
    'X': ('Under the after flight deck',(-155,-24,11.05),(-101,0,14.1),39),
}


def append_base():
    with bpy.data.libraries.load(str(BASE), link=False) as (available, wanted):
        wanted.scenes = [next(n for n in available.scenes if n.startswith('Akagi'))]
    scene = wanted.scenes[0]
    scene.name = TITLE
    for obj in scene.objects:
        if obj.type == 'MESH':
            for mat in obj.data.materials:
                if mat:
                    materials[re.sub(r'\.\d{3}$', '', mat.name)] = mat
    return scene


def named(scene, prefix):
    return next(obj for obj in scene.objects if obj.name.startswith(prefix))


def place_cameras(scene):
    cams={}
    for key,(label,position,target,focal) in VIEWS.items():
        cams[key]=lens(scene,key+' • '+label,position,target,focal)
    scene.camera=cams['U']
    scene.render.resolution_x=2560
    scene.render.resolution_y=1440
    scene.render.resolution_percentage=100
    scene.render.filepath='//scramble-views/emergency-launch.png'
    scene.cycles.samples=64


def arrange_aircraft(scene):
    rolling=named(scene,'D3A1 09')
    park(rolling,59.1,-.35,-1.0)
    flying=named(scene,'D3A1 10')
    flying.location=(147,-2.4,31.8)
    flying.rotation_euler=tuple(map(math.radians,(-6.2,-7.0,-2.4)))


def build():
    from scramble_crew import dress_deck
    from scramble_ship import refine_ship
    from scramble_atmosphere import underway
    scene=append_base()
    arrange_aircraft(scene)
    place_cameras(scene)
    with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):
        dress_deck(scene)
    refine_ship(scene)
    underway(scene)
    scene['Visual brief']='April 1942, Indian Ocean. A staged emergency departure with two distant consorts.'
    scene['References']='Kure Maritime Museum, plates 24–25; D3A Indian Ocean departure photograph; HIGH-GEARed 1:350 rear and gallery studies.'
    return scene


if __name__=='__main__':
    save_standalone(build(),OUTPUT)
