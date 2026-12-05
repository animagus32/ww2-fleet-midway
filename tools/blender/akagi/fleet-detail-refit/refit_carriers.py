"""Rebuild the two carrier exterior layers in an existing editable Midway scene."""
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cv5_island
import japanese
from build import export_detail


def refit(scene, directory):
    directory.mkdir(parents=True, exist_ok=True)
    akagi = japanese.apply(scene, only='ship')['ship']
    export_detail(scene, 'detail_ship', akagi, akagi[0].parent, directory)
    yorktown = cv5_island.install(scene)
    export_detail(scene, 'detail_yorktown_island', yorktown, yorktown[0].parent, directory)


if __name__ == '__main__':
    directory, output = map(Path, sys.argv[sys.argv.index('--') + 1:])
    refit(bpy.context.scene, directory)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()), compress=True)
