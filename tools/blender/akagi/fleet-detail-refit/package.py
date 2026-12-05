"""Publish Blender detail overlays to the shared fleet and export its offline exhibit."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from export_fleet_exhibit import STATIC, export


def pack(work, output, modules):
    catalog = json.loads((STATIC / 'catalog.json').read_text())
    overlays = {key.removeprefix('detail_'): ROOT / path for key, path in catalog['models'].items()
                if key.startswith('detail_')}
    with TemporaryDirectory(prefix='.detail-', dir=STATIC) as temporary:
        stage = Path(temporary)
        # Finish all eight exports before replacing any asset in the live gallery.
        for name, destination in overlays.items():
            subprocess.run([modules / '.bin/gltfpack', '-i', work / (name + '.glb'),
                            '-o', stage / destination.name, '-cc', '-vp', '19', '-vn', '12',
                            '-vt', '14', '-km'], check=True)
        audio = json.loads((STATIC / 'exhibit.json').read_text())['soundscape']['propeller']
        recording = ROOT / audio
        shutil.copyfile(work / 'prop-loop.wav', stage / recording.name)
        for destination in (*overlays.values(), recording):
            os.replace(stage / destination.name, destination)
    export(output)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('work',type=Path);args.add_argument('output',type=Path)
    args.add_argument('node_modules',type=Path,help='Contains gltfpack')
    ns=args.parse_args()
    pack(ns.work.resolve(),ns.output.resolve(),ns.node_modules.resolve())
