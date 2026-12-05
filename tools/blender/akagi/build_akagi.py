"""Rebuild with Blender -b -noaudio --factory-startup -P build_akagi.py."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
import bpy
from mathutils import Vector
from ship import build_primary
from fittings import bridge, exhaust, galleries, aircraft, sideworks
from forms import collection, parts
from water import ocean


def aim(obj, focus):
    obj.rotation_euler=(Vector(focus)-obj.location).to_track_quat('-Z','Y').to_euler()


def photography(scene):
    col=collection(scene,'08  |  Daylight and cameras')
    def camera(name,pos,focus,lens,ortho=None):
        data=bpy.data.cameras.new(name); obj=bpy.data.objects.new(name,data)
        col.objects.link(obj); obj.location=pos; aim(obj,focus)
        data.lens=lens; data.clip_end=16000; data.clip_start=.20
        if ortho:
            data.type='ORTHO'; data.ortho_scale=ortho
        return obj
    scene.camera=camera('A • Underway | port bow',(220,280,147),(13,0,6),53)
    camera('B • Starboard quarter',(-198,-308,123),(-14,0,7),54)
    camera('C • Bridge and canvas',(33,51,35),(-4,14.1,27.3),47)
    camera('D • Stern lattice and aircraft',(-161,76,34),(-94,0,16.7),53)
    camera('I • Waterline | port bow',(185,240,30),(18,0,11),40)
    camera('E • Deck plan',(0,0,310),(0,0,0),55,289)
    camera('F • Broadside port',(0,320,10),(0,0,10),60,285)
    camera('G • Bow elevation',(310,0,14),(0,0,14),55,73)
    camera('H • Stern elevation',(-310,0,14),(0,0,14),55,73)
    world=bpy.data.worlds.new('Subtropical daylight • sea haze')
    scene.world=world; world.use_nodes=True
    tree=world.node_tree
    bg=next(n for n in tree.nodes if n.type=='BACKGROUND')
    sky=tree.nodes.new('ShaderNodeTexSky')
    # Sky only supplies the broad daylight gradient; the sun is a separate editable light.
    try:
        sky.sky_type='NISHITA'
    except TypeError:
        pass
    if hasattr(sky,'sun_elevation'):
        sky.sun_elevation=.68; sky.sun_rotation=2.4; sky.sun_disc=False
    tree.links.new(sky.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.115
    # Cloud banks seen through the camera sit in the physical sky's broad daylight.
    nodes=tree.nodes; link=tree.links.new
    direction=nodes.new('ShaderNodeTexCoord')
    split=nodes.new('ShaderNodeSeparateXYZ'); link(direction.outputs['Generated'],split.inputs[0])
    height=nodes.new('ShaderNodeMath'); height.operation='MAXIMUM'
    link(split.outputs['Z'],height.inputs[0]); height.inputs[1].default_value=.028
    stretch=nodes.new('ShaderNodeVectorMath'); stretch.operation='DIVIDE'
    link(direction.outputs['Generated'],stretch.inputs[0]); link(height.outputs[0],stretch.inputs[1])
    wind=nodes.new('ShaderNodeVectorMath'); wind.operation='MULTIPLY'
    link(stretch.outputs[0],wind.inputs[0]); wind.inputs[1].default_value=(.72,1.0,.3)
    noise=nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=.72
    noise.inputs['Detail'].default_value=5.4; noise.inputs['Roughness'].default_value=.60
    noise.inputs['Distortion'].default_value=.44; link(wind.outputs[0],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB'); link(noise.outputs['Fac'],ramp.inputs[0])
    ramp.color_ramp.elements[0].position=.46; ramp.color_ramp.elements[1].position=.65
    sky_grad=nodes.new('ShaderNodeMapRange'); link(split.outputs['Z'],sky_grad.inputs[0])
    sky_grad.inputs['From Max'].default_value=.38
    sky_mix=nodes.new('ShaderNodeMixRGB'); link(sky_grad.outputs[0],sky_mix.inputs[0])
    sky_mix.inputs[1].default_value=(.63,.75,.81,1); sky_mix.inputs[2].default_value=(.20,.40,.61,1)
    fade=nodes.new('ShaderNodeMapRange'); fade.interpolation_type='SMOOTHSTEP'
    fade.inputs['From Min'].default_value=.018; fade.inputs['From Max'].default_value=.20
    link(split.outputs['Z'],fade.inputs[0])
    coverage=nodes.new('ShaderNodeMath'); coverage.operation='MULTIPLY'
    link(fade.outputs[0],coverage.inputs[0]);link(ramp.outputs[0],coverage.inputs[1])
    cloud_mix=nodes.new('ShaderNodeMixRGB'); link(coverage.outputs[0],cloud_mix.inputs[0])
    link(sky_mix.outputs[0],cloud_mix.inputs[1]); cloud_mix.inputs[2].default_value=(.92,.92,.86,1)
    visible=nodes.new('ShaderNodeBackground'); link(cloud_mix.outputs[0],visible.inputs[0])
    visible.inputs[1].default_value=.84
    rays=nodes.new('ShaderNodeLightPath'); combine=nodes.new('ShaderNodeMixShader')
    link(rays.outputs['Is Camera Ray'],combine.inputs[0]);link(bg.outputs[0],combine.inputs[1])
    link(visible.outputs[0],combine.inputs[2])
    output=next(n for n in nodes if n.type=='OUTPUT_WORLD');link(combine.outputs[0],output.inputs['Surface'])
    light=bpy.data.lights.new('Afternoon sun',type='SUN'); light.energy=3.15
    light.color=(1,.845,.66); light.angle=.040
    ob=bpy.data.objects.new('Afternoon sun • across the port bow',light)
    col.objects.link(ob); ob.location=(96,141,103); aim(ob,(0,0,0))
    scene.render.engine='CYCLES'; scene.cycles.samples=48
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4; scene.cycles.diffuse_bounces=2; scene.cycles.glossy_bounces=2
    scene.render.resolution_x=2304; scene.render.resolution_y=1220; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
    scene.render.filepath='//akagi-underway.png'
    scene.unit_settings.system='METRIC'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.28


def build():
    scene=bpy.data.scenes.new('Akagi • Indian Ocean | spring 1942')
    build_primary(scene)
    bridge(scene); exhaust(scene); galleries(scene); sideworks(scene); aircraft(scene)
    for batch in parts.values(): batch.finish()
    ocean(scene); photography(scene)
    scene['Subject']='赤城 | Akagi, spring 1942. Exterior historical interpretation.'
    scene['Coordinates']='Metres. +X bow, +Y port, Z=0 nominal waterline.'
    scene['Photography']='NH 73058 (1939); NH 73059 (1941); Kure Maritime Museum photo album pp. 24–25 (1942).'
    return scene


def opening_view(scene):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.clip_end=15000; sp.clip_start=.1
                sp.overlay.show_overlays=False; sp.shading.color_type='MATERIAL'
                if screen==bpy.context.window.screen:
                    sp.shading.type='MATERIAL'
                    sp.shading.use_scene_world=True
                    sp.shading.use_scene_lights=True
                region=sp.region_3d
                region.view_distance=260; region.view_location=(0,0,9)
                region.view_rotation=scene.camera.rotation_euler.to_quaternion()
                region.view_perspective='CAMERA'; region.view_camera_zoom=9


def save_standalone(scene, path):
    # Called in a factory-startup background process, never in the user's open project.
    bpy.context.window.scene=scene
    for empty in list(bpy.data.scenes):
        if empty!=scene: bpy.data.scenes.remove(empty)
    bpy.data.orphans_purge(do_recursive=True)
    opening_view(scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


if __name__=='__main__':
    save_standalone(build(),HERE/'akagi-1942.blend')
