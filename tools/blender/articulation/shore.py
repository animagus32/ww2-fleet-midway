"""Rebuild both archival harbour sets and their editable Blender scenes."""
from pathlib import Path
import sys
import subprocess
import tempfile
import bpy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'akagi'))
sys.path.insert(0,str(here))
from native_preview import animate_parts
import lst_1
import midway_reinforcement as shore

out=here.parents[2]/'runtime/fleet/exhibit'
for module,name in ((lst_1,'landing_l_st1.glb'),(shore,'midway-reinforcement.glb')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw=Path(tmp)/name
        module.export(raw)
        subprocess.run([sys.argv[sys.argv.index('--')+1],'-i',raw,'-o',out/name,'-cc','-kn','-ke','-km','-vp','19','-vn','12'],check=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
lst_1.materials.clear()
scene=lst_1.install(bpy.context.scene)
import watch_atoll
watch_atoll.build(bpy.context.scene.collection)
animate_parts(shore.install(bpy.context.scene))
bpy.context.window.scene=scene
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'harbour-exhibits.blend'),compress=True)
