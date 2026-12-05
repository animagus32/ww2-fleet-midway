"""Build a separate display model from the April 1942 Akagi. Run in background Blender."""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_akagi import aim, opening_view


def material(name, color, roughness, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = mat.diffuse_color
    bs.inputs['Roughness'].default_value = roughness
    bs.inputs['Metallic'].default_value = metallic
    return mat


def walnut():
    mat = material('Oiled walnut • longitudinal figure', (.11, .045, .02), .34)
    t = mat.node_tree
    coords = t.nodes.new('ShaderNodeTexCoord')
    scale = t.nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (.05, .87, 1.7)
    t.links.new(coords.outputs['Object'], scale.inputs[0])
    grain = t.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 1.3
    grain.inputs['Detail'].default_value = 3.5
    grain.inputs['Distortion'].default_value = .65
    t.links.new(scale.outputs[0], grain.inputs['Vector'])
    ramp = t.nodes.new('ShaderNodeValToRGB')
    for point, pos, rgb in zip(ramp.color_ramp.elements, (.24, .76),
                               ((.031, .012, .007), (.18, .078, .032))):
        point.position = pos
        point.color = (*rgb, 1)
    bs = t.nodes.get('Principled BSDF')
    t.links.new(grain.outputs['Fac'], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bs.inputs['Base Color'])
    return mat


def block(name, center, dimensions, mat, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = 'GEO-' + name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    edge = obj.modifiers.new('Rounded joinery', 'BEVEL')
    edge.width = bevel
    edge.segments = 4
    obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def trim_sea(obj):
    # Clip the original sculpted swell in ship coordinates; its packed foam UVs survive each cut.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for point, normal in [((148, 0, 0), (1, 0, 0)), ((-148, 0, 0), (-1, 0, 0)),
                          ((0, 39, 0), (0, 1, 0)), ((0, -39, 0), (0, -1, 0))]:
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces],
                               dist=.0001, plane_co=point, plane_no=normal, clear_outer=True)
    rim = [e for e in bm.edges if e.is_boundary]
    side = material('Sea • polished resin cut edge', (.012, .095, .12), .17)
    obj.data.materials.append(side)
    extruded = bmesh.ops.extrude_edge_only(bm, edges=rim)['geom']
    for element in extruded:
        if isinstance(element, bmesh.types.BMVert):
            element.co.z = -2.6
        elif isinstance(element, bmesh.types.BMFace):
            element.material_index = len(obj.data.materials) - 1
            element.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    obj.name = 'GEO-Cast sea with the original bow wave and wake'


def display_base():
    wood = walnut()
    brass = material('Satin brass', (.48, .32, .13), .3, .72)
    foot = material('Ebonised wood', (.024, .019, .016), .35)
    block('Recessed foot', (0, 0, -10.05), (300, 82, 2.8), foot, .9)
    block('Walnut plinth', (0, 0, -6), (304, 86, 7), wood, 1.2)
    block('Brass stringing', (0, 0, -8.6), (304.12, 86.12, .29), brass, .11)
    block('Nameplate', (0, 43.1, -5.5), (41, .35, 4.8), brass, .16)
    text = bpy.data.curves.new('Etched lettering', 'FONT')
    text.body = 'A K A G I    /    1 9 4 2'
    text.size = 2.55
    text.align_x = 'CENTER'
    text.align_y = 'CENTER'
    obj = bpy.data.objects.new('GEO-Nameplate lettering', text)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (0, 43.30, -5.5)
    obj.rotation_euler = (pi / 2, 0, pi)
    text.materials.append(foot)


def softbox(name, xyz, size, power, color):
    light = bpy.data.lights.new(name, 'AREA')
    light.shape = 'DISK'
    light.size = size
    light.energy = power
    light.color = color
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = xyz
    aim(obj, (0, 0, 0))


def studio(scene):
    world = bpy.data.worlds.new('Soft studio ambient')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (.6, .68, .76, 1)
    bg.inputs[1].default_value = .35
    scene.world = world
    softbox('Key • warm broad window', (65, 124, 177), 115, 520000, (1, .89, .74))
    softbox('Rim • overhead strip', (-105, -95, 153), 95, 630000, (.78, .88, 1))
    softbox('Fill • bow', (165, -50, 68), 100, 150000, (1, .95, .85))
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -11.45))
    floor = bpy.context.object
    floor.name = 'GEO-Matte studio table'
    floor.data.materials.append(material('Table • warm grey', (.23, .213, .19), .75))
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.name = 'Studio • port bow'
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.clip_end = 2400
    place_view(scene.camera, 0)


def place_view(camera, angle):
    azimuth = radians(58 + angle)
    camera.location = (410 * cos(azimuth), 410 * sin(azimuth), 213)
    aim(camera, (0, 0, 5))
    camera.data.ortho_scale = 323


def ink_edges(scene):
    # Selected exterior contours only. Plank seams, paint and railings keep their native shading.
    for obj in list(scene.objects):
        if obj.name.startswith(('01 •', '05 •', '07 •', '08 •', '09 •', '10 •', '12 •', '15a •')):
            obj.pass_index = 1
    scene.view_layers[0].use_pass_object_index = True
    tree = bpy.data.node_groups.new('Fine ink • ship edges', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    def node(kind, x, y, label):
        n = tree.nodes.new(kind)
        n.label = label
        n.location = (x, y)
        return n
    layers = node('CompositorNodeRLayers', 0, 0, 'Studio photograph')
    layers.scene = scene
    mask = node('CompositorNodeIDMask', 240, -110, 'Hull, island, deck edge and funnel')
    mask.inputs['Index'].default_value = 1
    mask.inputs['Anti-Alias'].default_value = True
    tree.links.new(layers.outputs['Object Index'], mask.inputs[0])
    edge = node('CompositorNodeFilter', 455, -110, 'Fine silhouette')
    edge.inputs['Type'].default_value = 'Sobel'
    tree.links.new(mask.outputs[0], edge.inputs['Image'])
    opacity = node('ShaderNodeMath', 655, -110, 'Ink strength')
    opacity.operation = 'MULTIPLY'
    opacity.inputs[1].default_value = .095
    opacity.use_clamp = True
    tree.links.new(edge.outputs[0], opacity.inputs[0])
    mix = node('ShaderNodeMixRGB', 860, 0, 'Charcoal grey over material')
    mix.inputs[2].default_value = (.022, .027, .032, 1)
    tree.links.new(opacity.outputs[0], mix.inputs[0])
    tree.links.new(layers.outputs['Image'], mix.inputs[1])
    out = node('NodeGroupOutput', 1070, 0, 'Finished print')
    tree.links.new(mix.outputs[0], out.inputs[0])


def build():
    bpy.ops.wm.open_mainfile(filepath=str(HERE.parent / 'akagi-1942-sortie.blend'))
    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj.type in {'CAMERA', 'LIGHT'} or obj.name.startswith(('D3A1 09', 'D3A1 10')):
            bpy.data.objects.remove(obj, do_unlink=True)
    next(c for c in scene.collection.children if c.name.startswith('06 ')).name = '06  |  Eight parked D3A1 aircraft'
    sea = next(obj for obj in scene.objects if obj.name.startswith('Indian Ocean'))
    trim_sea(sea)
    display_base()
    studio(scene)
    ink_edges(scene)
    scene.name = '赤城号 | April 1942 • studio miniature'
    scene['Visual brief'] = 'April 1942 exterior study, eight parked aircraft. Walnut, resin sea and fine graphic contours are exhibit treatments.'
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1050
    scene.render.resolution_percentage = 100
    scene.view_settings.exposure = .18
    scene.render.filepath = '//akagi-miniature.png'
    bpy.data.orphans_purge(do_recursive=True)
    opening_view(scene)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'akagi-miniature.blend'), compress=True)


if __name__ == '__main__':
    build()
