"""Install the Yorktown close-ups, dated exhibits and maritime weather.

blender -b <exhibit.blend> --python-exit-code 1 -P refresh_yorktown_views.py -- <output.blend>
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / 'fleet-detail-refit')]

import cv5_island
import lst_1
import midway_reinforcement
import watch_weather
import yorktown_bombers


def review_camera(parent, name, eye, target, focal_length):
    if bpy.data.objects.get(name):
        return
    data = bpy.data.cameras.new(name)
    data.lens = focal_length
    camera = bpy.data.objects.new(name, data)
    parent.users_collection[0].objects.link(camera)
    camera.parent = parent
    camera.location = eye
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def refresh(output):
    if output.resolve() == Path(bpy.data.filepath).resolve():
        raise ValueError('Use a separate output path for the refreshed exhibit.')
    scene = bpy.context.scene
    frame = scene.frame_current
    scene.frame_set(1)
    carrier = scene.objects['USS Yorktown • CV-5']
    cv5_island.install(scene)
    yorktown_bombers.install(scene)
    midway_reinforcement.install(scene)
    lst_1.install(scene)
    watch_weather.install(scene)
    review_camera(carrier, 'Yorktown • bridge and signal platform', (45, -32, 34), (24, -11.5, 28), 36)
    review_camera(carrier, 'Yorktown • starboard gallery fittings', (67, -24, 20), (56, -12.5, 16), 42)
    scene.frame_set(frame)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()), compress=True)


if __name__ == '__main__':
    refresh(Path(sys.argv[-1]))
