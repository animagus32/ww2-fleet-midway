"""Rebuild the open-water counterpart to the Akagi miniature in Blender 5.3."""
import sys
from math import radians
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_akagi import aim, opening_view
from scramble_atmosphere import breaking_water, daylight


def wind_crests(water):
    # Only the higher, wind-exposed parts of the existing swell carry broken pale foam.
    tree = water.data.materials[0].node_tree
    wake = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
    consumers = [link.to_socket for link in wake.outputs['Color'].links]
    geo = tree.nodes.new('ShaderNodeNewGeometry')
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(geo.outputs['Position'], xyz.inputs[0])
    height = tree.nodes.new('ShaderNodeMapRange')
    height.interpolation_type = 'SMOOTHERSTEP'
    height.inputs['From Min'].default_value = .22
    height.inputs['From Max'].default_value = .39
    tree.links.new(xyz.outputs['Z'], height.inputs[0])
    gaps = tree.nodes.new('ShaderNodeTexNoise')
    gaps.inputs['Scale'].default_value = .44
    gaps.inputs['Detail'].default_value = 3.4
    tree.links.new(geo.outputs['Position'], gaps.inputs['Vector'])
    patches = tree.nodes.new('ShaderNodeMapRange')
    patches.inputs['From Min'].default_value = .50
    patches.inputs['From Max'].default_value = .70
    patches.inputs['To Max'].default_value = .48
    tree.links.new(gaps.outputs['Fac'], patches.inputs[0])
    crest = tree.nodes.new('ShaderNodeMath')
    crest.operation = 'MULTIPLY'
    tree.links.new(height.outputs[0], crest.inputs[0])
    tree.links.new(patches.outputs[0], crest.inputs[1])
    coverage = tree.nodes.new('ShaderNodeMath')
    coverage.label = 'Whitecaps and ship wake'
    coverage.operation = 'MAXIMUM'
    tree.links.new(crest.outputs[0], coverage.inputs[0])
    tree.links.new(wake.outputs['Color'], coverage.inputs[1])
    for socket in consumers:
        tree.links.new(coverage.outputs[0], socket)


def build():
    bpy.ops.wm.open_mainfile(filepath=str(HERE.parent / 'akagi-1942-sortie.blend'))
    scene = bpy.context.scene
    aircraft = next(c for c in scene.collection.children if c.name.startswith('06 '))
    for obj in list(aircraft.objects):
        if obj.name.startswith(('D3A1 09', 'D3A1 10')):
            bpy.data.objects.remove(obj, do_unlink=True)
    aircraft.name = '06  |  Eight parked D3A1 aircraft'

    # Copy the actual camera and framing that produced the companion still.
    with bpy.data.libraries.load(str(HERE / 'akagi-miniature.blend')) as (source, wanted):
        wanted.scenes = [next(name for name in source.scenes if 'studio miniature' in name)]
    reference = wanted.scenes[0]
    camera = reference.camera.copy()
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.name = 'At sea • matched port bow'
    for key in ('resolution_x', 'resolution_y', 'resolution_percentage',
                'pixel_aspect_x', 'pixel_aspect_y'):
        setattr(scene.render, key, getattr(reference.render, key))
    bpy.data.scenes.remove(reference)
    bpy.data.orphans_purge(do_recursive=True)

    daylight(scene)
    sun = next(o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sun.location = (-72, 116, 101)
    aim(sun, (0, 0, 0))
    sun.data.angle = radians(1.4)
    sun.data.color = (1, .92, .82)
    scene.view_settings.exposure = -.08
    sea_collection = next(c for c in scene.collection.children if c.name.startswith('07 '))
    wind_crests(next(o for o in sea_collection.objects if o.name.startswith('Indian Ocean')))
    breaking_water(scene, sea_collection)
    scene.name = '赤城号 | April 1942 • open sea'
    scene['Visual brief'] = 'April 1942 exterior study, eight parked D3A1s. Daylight, sea state and wake are illustrative.'
    scene.render.use_freestyle = False
    scene.render.use_compositing = False
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = '//akagi-at-sea.png'
    opening_view(scene)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'akagi-at-sea.blend'), compress=True)


if __name__ == '__main__':
    build()
