"""Editable scenic SBD-3 pair for the Yorktown exhibit, with its own camera.

NHHC 80-G-32230 documents two SBD-3s near Yorktown on 4 June 1942.
The display path and spacings are composed for viewing the aircraft.
"""
from math import atan2, cos, hypot, pi, radians, sin, tan

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector


CAMERA = 'Yorktown • airborne SBD display'
ANCHOR = 'Yorktown • airborne SBD tracking point'
COLLECTION = 'Yorktown | Airborne Dauntlesses'


def _cruise_mesh(source, name):
    mesh = source.copy()
    mesh.name = name
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        hide = []
        for face in bm.faces:
            material = mesh.materials[face.material_index]
            if not material:
                continue
            if 'Brake lacquer' in material.name or 'muted red lip' in material.name:
                hide.append(face)
            elif material.name.startswith('Air | Pacific blue grey') and 'fabric' not in material.name:
                x, y, z = face.calc_center_median()
                span = abs(y)
                base = -.37 + .59 * max(0, (span / 6.325 - .18) / .82)
                if .92 < span < 4.84 and -.43 < x < .63 and base + .40 < z < base + .65:
                    hide.append(face)
        if hide:
            bmesh.ops.delete(bm, geom=hide, context='FACES')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    return mesh


def _new(collection, name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.parent = parent
    return obj


def _linear(obj):
    anim = obj.animation_data
    for layer in anim.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(anim.action_slot)
            if not bag:
                continue
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'


def install(scene):
    """Add the display objects without switching cameras or timeline edits."""
    if scene.objects.get(ANCHOR) and scene.objects.get(CAMERA):
        return scene.objects[CAMERA]

    ship = scene.objects['USS Yorktown • CV-5']
    source = scene.objects['SBD-3 • master airframe']
    spinner = scene.objects['SBD-3 • blurred rotating propeller']
    detail = next((child for child in source.children if '| exterior detail' in child.name), None)
    frame, current_camera = scene.frame_current, scene.camera
    scene.frame_set(scene.frame_start)
    basis = Matrix.Rotation(ship.matrix_world.to_euler().z, 3, 'Z')

    collection = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(collection)
    anchor = _new(collection, ANCHOR)
    anchor.empty_display_size = 5
    camera = _new(collection, CAMERA, bpy.data.cameras.new(CAMERA), anchor)
    camera.location = basis @ Vector((54, -72, 19))
    camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.lens = camera.data.sensor_height / (2 * tan(radians(35) / 2))
    camera.data.clip_end = 30000

    mesh = _cruise_mesh(source.data, 'Yorktown SBD-3 | cruise airframe')
    fittings = _cruise_mesh(detail.data, 'Yorktown SBD-3 | cruise fittings') if detail else None
    aircraft = []
    for i in (1, 2):
        plane = _new(collection, f'Yorktown • airborne SBD-3 Dauntless {i}', mesh, anchor)
        plane.rotation_mode = 'QUATERNION'
        prop = _new(collection, f'{plane.name} | propeller', spinner.data, plane)
        prop.location = spinner.location
        if fittings:
            fitted = _new(collection, f'{plane.name} | airframe details', fittings, plane)
            fitted.matrix_parent_inverse = detail.matrix_parent_inverse.copy()
            fitted.matrix_basis = detail.matrix_basis.copy()
        aircraft.append((plane, prop))

    fps = scene.render.fps / scene.render.fps_base
    rate = 2 * pi / 54
    sample_frames = sorted(set(range(scene.frame_start, scene.frame_end + 1, 4)) | {scene.frame_end})
    for at in sample_frames:
        scene.frame_set(at)
        time = (at - scene.frame_start) / fps
        angle = rate * time
        along, across = sin(angle), cos(angle)
        center = basis @ Vector((-153 + 505*along, -359 + 505*across, 86 + 2.5*sin(2*angle)))
        position = ship.matrix_world.translation
        anchor.location = center + Vector((position.x, position.y, 0))
        anchor.keyframe_insert(data_path='location', frame=at)
        pitch = -atan2(5*rate*cos(2*angle), hypot(505*rate*across, 505*rate*along))
        for i, (plane, _) in enumerate(aircraft):
            side = -1 if i == 0 else 1
            plane.location = basis @ Vector((side*(16*along + 9*across),
                                             -side*(9*along - 16*across), side*1.8))
            plane.rotation_quaternion = (basis.to_quaternion()
                                         @ Quaternion((0, 0, 1), -angle)
                                         @ Quaternion((0, 1, 0), pitch)
                                         @ Quaternion((1, 0, 0), .135 + side*.022))
            plane.keyframe_insert(data_path='location', frame=at)
            plane.keyframe_insert(data_path='rotation_quaternion', frame=at)
    for i, (plane, prop) in enumerate(aircraft):
        for at in (scene.frame_start, scene.frame_end):
            prop.rotation_euler.x = (at - scene.frame_start) * 3.4 / fps + i*.53
            prop.keyframe_insert(data_path='rotation_euler', frame=at)
        _linear(plane)
        _linear(prop)
    _linear(anchor)
    scene.frame_set(frame)
    scene.camera = current_camera
    return camera
