"""Layered clouds and drifting sea mist for the native Midway exhibit."""

from math import radians

import bpy
from mathutils import Vector


NAME = 'Weather • maritime clouds and sea mist'

# Centre, full dimensions, and orientation in the edited scene's world coordinates.
HIGH_BANKS = (
    ((-640, 1260, 169), (870, 330, 106), -9),
    ((275, 1370, 224), (975, 360, 132), 8),
    ((1120, 1520, 159), (785, 320, 98), -14),
    ((-290, 1840, 320), (1550, 400, 108), -8),
    ((-1120, 420, 148), (1130, 345, 104), 72),
    ((-1050, -2400, 198), (870, 730, 137), 29),
    ((-430, -1250, 140), (950, 370, 108), -27),
    ((980, -3900, 238), (2040, 380, 148), 16),
)
LOW_BANKS = (
    ((-180, 350, 13), (350, 175, 35), 22),
    ((95, 606, 18), (580, 160, 43), 4),
    ((455, 354, 12), (350, 132, 31), -11),
    ((370, -1737, 14), (430, 86, 33), 16),
    ((430, -2110, 11), (390, 96, 32), -8),
)


def _cloud_material(name, strength, color, softness, noise_scale, texture_stretch):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()

    def from_socket(input_socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, input_socket)
        else:
            input_socket.default_value = value

    def math(operation, a, b):
        node = tree.nodes.new('ShaderNodeMath')
        node.operation = operation
        from_socket(node.inputs[0], a)
        from_socket(node.inputs[1], b)
        return node.outputs[0]

    def vector(operation, a, b):
        node = tree.nodes.new('ShaderNodeVectorMath')
        node.operation = operation
        from_socket(node.inputs[0], a)
        from_socket(node.inputs[1], b)
        return node.outputs['Value' if operation == 'DOT_PRODUCT' else 'Vector']

    uvw = tree.nodes.new('ShaderNodeTexCoord').outputs['Generated']
    centered = vector('SUBTRACT', uvw, (.5, .5, .5))
    sphere = vector('MULTIPLY', centered, (2.0, 2.0, 2.0))
    radius = vector('DOT_PRODUCT', sphere, sphere)

    clouds = tree.nodes.new('ShaderNodeTexNoise')
    clouds.inputs['Scale'].default_value = noise_scale
    clouds.inputs['Detail'].default_value = 3.1
    clouds.inputs['Roughness'].default_value = .62
    tree.links.new(vector('MULTIPLY', uvw, (texture_stretch, 1.0, 1.22)), clouds.inputs['Vector'])
    variation = clouds.outputs['Fac']
    edge = math('SUBTRACT', math('ADD', .33, variation), radius)
    density = tree.nodes.new('ShaderNodeMapRange')
    density.interpolation_type = 'SMOOTHERSTEP'
    density.inputs['From Min'].default_value = .05
    density.inputs['From Max'].default_value = softness
    density.inputs['To Max'].default_value = strength
    tree.links.new(edge, density.inputs['Value'])

    holes = tree.nodes.new('ShaderNodeMapRange')
    holes.interpolation_type = 'SMOOTHERSTEP'
    holes.inputs['From Min'].default_value = .35
    holes.inputs['From Max'].default_value = .67
    holes.inputs['To Min'].default_value = .18
    tree.links.new(variation, holes.inputs['Value'])
    density_value = math('MULTIPLY', density.outputs['Result'], holes.outputs['Result'])

    volume = tree.nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value = (*color, 1.0)
    volume.inputs['Anisotropy'].default_value = .12
    volume.inputs['Absorption Color'].default_value = (.86, .92, 1, 1)
    volume.inputs['Emission Color'].default_value = (*color, 1.0)
    tree.links.new(density_value, volume.inputs['Density'])
    tree.links.new(math('MULTIPLY', density_value, .27), volume.inputs['Emission Strength'])
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(volume.outputs['Volume'], output.inputs['Volume'])
    return material


def _bounds(name, material):
    mesh = bpy.data.meshes.new(name)
    vertices = [(x, y, z) for z in (-.5, .5) for y in (-.5, .5) for x in (-.5, .5)]
    mesh.from_pydata(vertices, (), ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                                    (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)))
    mesh.materials.append(material)
    return mesh


def _banks(scene, collection, specs, mesh, name, speed):
    duration = (scene.frame_end - scene.frame_start) / (scene.render.fps / scene.render.fps_base)
    wind = Vector((speed, -.29 * speed, 0.0)) * duration
    for index, (center, size, angle) in enumerate(specs, 1):
        bank = bpy.data.objects.new(f'{name} {index:02}', mesh)
        collection.objects.link(bank)
        bank.display_type = 'WIRE'
        bank.rotation_euler.z = radians(angle)
        bank.scale = size
        bank.location = center
        if scene.frame_start == scene.frame_end:
            continue
        bank.keyframe_insert(data_path='location', frame=scene.frame_start)
        bank.location += wind
        bank.keyframe_insert(data_path='location', frame=scene.frame_end)
        animation = bank.animation_data
        channels = animation.action.layers[0].strips[0].channelbag(animation.action_slot)
        for curve in channels.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        bank.location = center


def install(scene):
    """Add independently editable clouds to the main sea exhibit once."""
    existing = scene.collection.children.get(NAME)
    if existing:
        return existing

    weather = bpy.data.collections.new(NAME)
    scene.collection.children.link(weather)
    cloud = _cloud_material('Weather • soft sky clouds', .033, (.79, .81, .85), .58, 3.2, 2.45)
    mist = _cloud_material('Weather • silvery sea mist', .014, (.72, .79, .84), .69, 4.7, 1.0)
    _banks(scene, weather, HIGH_BANKS, _bounds('Weather • cloud domain', cloud), 'High cloud', 1.8)
    _banks(scene, weather, LOW_BANKS, _bounds('Weather • mist domain', mist), 'Sea mist', 2.7)
    return weather
