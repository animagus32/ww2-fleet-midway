"""Extend the weathered Midway watch film. Run against its .blend with -- <output-dir> <score-dir>."""
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy

SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
import yorktown
import fleet_motion
import fleet_sound
import funnel_exhaust
from surface_finish import PREFIX
from build_fleet_film import wake, shot, new_col

def install(scene, directory, score):
    if scene.get('Task Force 17 exhibit'):
        raise ValueError('Start with the weathered watch edition.')
    scene.frame_set(1)
    roots={('carrier' if k=='ship' else k):next(o for o in scene.objects if o.name.startswith(v))
           for k,v in PREFIX.items()}
    course=next(o for o in scene.objects if o.name.startswith('Course •'))
    ship=yorktown.install(scene);ship.parent=course
    # Match the screen ship's bearing. Place it aft to port, in this group's own water.
    ship.name='USS Yorktown • CV-5';ship.rotation_euler.z=.49
    ship.location=(450,-1900,0);roots['yorktown']=ship
    scene.frame_set(1)
    wake(scene,ship,SimpleNamespace(length=247,beam=31.8))
    cams=new_col(scene,'28 | Yorktown photography')
    markers={m.frame:m for m in scene.timeline_markers}
    markers[468].frame=487
    scene.timeline_markers.remove(markers[754])
    shot(scene,cams,'Yorktown • starboard flight deck',435,486,ship,
         [(435,(145,-225,72),(13,0,12),29),(486,(140,-223,71),(12,0,12),29)])
    shot(scene,cams,'Yorktown • flight operations alongside island',737,773,ship,
         [(737,(-70,31,34),(-11,-5,21),32),(773,(-69,30,33.7),(-11,-5,21),32)])
    shore=scene.objects['midway']
    for node in [shore,*shore.children_recursive]:
        if node.type=='CAMERA':continue
        for f,hidden in [(1,True),(36,False),(68,True)]:
            node.hide_render=hidden;node.keyframe_insert(data_path='hide_render',frame=f,group='Geographical cutaway')
    funnel_exhaust.install(scene,roots,directory)
    fleet_sound.apply(scene,score)
    fleet_motion.apply(scene)
    # Slide Hammann's complete track into the same offshore vignette as CV-5.
    for curve in fleet_motion.curves(roots['hammann']):
        if curve.data_path=='location' and curve.array_index in (0,1):
            delta=(-3392,1654)[curve.array_index]
            for pt in curve.keyframe_points:
                for coord in (pt.co,pt.handle_left,pt.handle_right):coord.y+=delta
            curve.update()
    scene['Task Force 17 exhibit']='USS Yorktown CV-5 and USS Hammann DD-412. U.S. forces, Japanese forces and Midway Atoll appear in separate vignettes. Distances, lighting, exhaust and soundtrack are interpreted.'
    scene.frame_set(1);scene.camera=markers[1].camera
    scene.render.filepath='//akagi-1942-midway-watch.mp4'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(directory/'akagi-1942-midway-watch.blend'),compress=True)
    print('TASK FORCE READY',len(scene.timeline_markers),flush=True)

if __name__=='__main__':
    out,score=map(Path,sys.argv[sys.argv.index('--')+1:])
    install(bpy.context.scene,out,score)

