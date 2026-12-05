"""Refresh an editable Midway exhibit from the current weathering and atoll sources.

blender -b <fleet.blend> --python-exit-code 1 -P refresh_historical_exhibit.py -- <surface maps> <output.blend>
"""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import air_wear
import surface_finish
import watch_atoll


def refresh(maps, output):
    if output.resolve() == Path(bpy.data.filepath).resolve():
        raise ValueError('Use a separate output path for the refreshed exhibit.')
    scene = bpy.context.scene
    original_frame = scene.frame_current
    scene.frame_set(1)
    surface_finish.apply(scene, maps)
    air_wear.refresh_atlas()
    watch_atoll.install(scene)
    scene.frame_set(original_frame)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()), compress=True)


if __name__ == '__main__':
    maps, output = map(Path, sys.argv[sys.argv.index('--')+1:])
    refresh(maps, output)
