"""Install the maritime animation pass on a combined Midway exhibit.
blender -b <combined.blend> -P build_wind_and_spray.py -- <output.blend>
"""
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

def shoot_details(scene):
    from build_fleet_film import shot,new_col
    from fleet_motion import curves
    from bow_spray import STATIONS
    from flag_wind import FLAG_CENTRES
    col=new_col(scene,'29 | Bow waves and ensign photography')
    start,end=272,312
    # Choose the Japanese ship entering the strongest crest during this cut.
    ranks=[]
    for key in ('haruna','carrier','arashi','nowaki'):
        flanks=[scene.objects['Bow spray | '+key+side] for side in (' port',' starboard')]
        energy=[next(c for c in curves(ob.modifiers['Bow wave entry'].node_group) if 'default_value' in c.data_path) for ob in flanks]
        score=sum(max(fc.evaluate(f) for fc in energy) for f in range(start,end+1,4))
        if key=='haruna':score*=1.15
        ranks.append((score,key,flanks[0].parent))
    weight,key,hull=max(ranks,key=lambda row:row[0]);x,b=STATIONS[key]['sections'][1]
    scale=1.0 if key in ('haruna','carrier') else .72
    views=[]
    for frame,forward,side in [(start,32,-9),(end,30,-10)]:
        views.append((frame,(x+forward*scale,side*scale,6.2*scale),(x+.2,0,1.4),36))
    shot(scene,col,'Sea state • crest at '+key+' bow',start,end,hull,views)
    carrier=next(o for o in scene.objects if o.name.startswith('Deck • gentle'))
    (x,y,z),_=FLAG_CENTRES['ship'][0]
    shot(scene,col,'Wind • Akagi signal mast and ensign',835,869,carrier,
        [(835,(x-2.5,y+6.4,z+.85),(x+.10,y,z-.34),38.5),
         (869,(x-2.41,y+6.25,z+.82),(x+.12,y,z-.33),38.5)])
    print('Bow shot',key,'energy',round(weight,2),'flag target',x,y,z,flush=True)



def build(scene,output):
    import bow_spray,flag_wind
    if not scene.get('Underway detail exhibit') or scene.get('Pacific foam edition')!=2:
        raise ValueError('Expected the combined fleet and wave exhibit.')
    scene.frame_set(1)
    flag_wind.install(scene)
    bow_spray.apply(scene)
    if not scene.get('Wind and spray exhibit'):shoot_details(scene)
    scene.frame_set(1)
    scene['Wind and spray exhibit']='Wave-driven bow spray, anchored signal flags and naval ensigns.'
    scene.render.filepath='//akagi-1942-midway-watch.mp4'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    print('WIND AND SPRAY READY',len(scene.objects),flush=True)

if __name__=='__main__':build(bpy.context.scene,Path(sys.argv[-1]))

