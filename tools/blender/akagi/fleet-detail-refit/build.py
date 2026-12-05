"""Run with Blender -b small-craft-refit/akagi-tenders.blend -P build.py -- OUTPUT.blend WORK."""
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import cv5_details
import flight_audio
import japanese
import sea
import submarine
import us_escorts
from forms import MeshPart,materials


def export_detail(scene,key,objects,root,work):
    # Retain shared skin/eye geometry; bake only the transforms relative to the ship.
    scene.view_layers[0].update()
    inverse=root.matrix_world.inverted_safe() if root else Matrix.Identity(4)
    meshes=[(o.data,inverse@o.matrix_world,o.name) for o in objects if o.type=='MESH']
    output=bpy.data.scenes.new('Export detail '+key)
    try:
        bpy.context.window.scene=output
        for mesh,local,name in meshes:
            copy=bpy.data.objects.new(name+' web',mesh)
            output.collection.objects.link(copy);copy.matrix_world=local
        bpy.ops.export_scene.gltf(filepath=str(work/(key+'.glb')),export_format='GLB',
            use_active_scene=True,export_animations=False,export_cameras=False,export_lights=False,
            export_skins=False,export_extras=False)
    finally:
        bpy.context.window.scene=scene
        for copy in list(output.objects):bpy.data.objects.remove(copy,do_unlink=True)
        bpy.data.scenes.remove(output)


def main(output,work):
    s=bpy.context.scene
    if not s.get('Service craft refit') or s.get('Fleet detail edition'):
        raise ValueError('Use the small-craft refit as the source.')
    work.mkdir(parents=True,exist_ok=True);s.frame_set(1)
    materials.update({m.name:m for m in bpy.data.materials})
    groups=japanese.apply(s)
    for obj in us_escorts.apply(s):
        groups[obj['escort_detail']]=[obj]
    groups['yorktown']=cv5_details.apply(s)
    for key,items in groups.items():
        root=next(o for o in s.objects if o.get('cv5_yorktown_model')) if key=='yorktown' else items[0].parent
        export_detail(s,key,items,root,work)
    submarine.apply(s)
    # The old submarine web mesh already contains the initial lengths of timber
    # and wire. Export just the new end pieces, using the same draw functions.
    sub=MeshPart(s.collection,'SS-168 | timber ends, lifeline spans and deck fittings')
    submarine.deck_ends(sub);submarine.rail_ends(sub);submarine.deck_and_bridge_fittings(sub)
    sub_web=sub.finish()
    export_detail(s,'sub',[sub_web],None,work)
    bpy.data.objects.remove(sub_web,do_unlink=True)
    flight_audio.apply(s,work)
    sea.apply(s)
    s['Fleet detail edition']='Eight ships | Pacific swells and airborne propellers'
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)


if __name__=='__main__':
    main(*(Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]))
