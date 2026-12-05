"""Install aircraft finishes, air screws and the submarine drive into a packed watch exhibit.
blender -b <taskforce-edition.blend> --python-exit-code 1 -P build_underway_refit.py -- <work>
"""
from pathlib import Path
import sys
import subprocess
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

def mix(scene, directory):
    folder=directory/'voices';folder.mkdir(exist_ok=True)
    strips=sorted((s for s in scene.sequence_editor.strips if s.type=='SOUND' and not s.mute),key=lambda s:s.channel)
    if len(strips)<4:raise ValueError('The source must include the entire Midway soundtrack.')
    args=['ffmpeg','-v','error','-nostdin','-y']
    branches=[]
    for i,strip in enumerate(strips):
        if not strip.sound.packed_file or strip.frame_start!=1 or strip.frame_final_duration!=960:
            raise ValueError('Expected a packed, full-duration exhibit stem: '+strip.name)
        path=folder/f'track-{i}.wav';path.write_bytes(strip.sound.packed_file.data)
        args+=['-i',str(path)]
        branches.append(f'[{i}:a]volume={strip.volume:.10f}[s{i}]')
    mixbus=''.join(f'[s{i}]' for i in range(len(strips)))+f'amix=inputs={len(strips)}:normalize=0,atrim=duration=40,apad=whole_dur=40'
    pcm=subprocess.check_output(args+['-filter_complex',';'.join(branches+[mixbus]),'-ac','2','-ar','48000','-f','f32le','pipe:1'])
    data=np.frombuffer(pcm,dtype='<f4')
    if len(data)!=48000*40*2:raise ValueError('Unexpected audio sample count.')
    scale=min(1,.92/max(float(np.max(np.abs(data))),.001))
    for strip in strips:strip.volume*=scale
    out=folder/'mix.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-af',f'volume={scale:.10f}','-c:a','pcm_s16le',str(out)],input=pcm,check=True)

def sync_flyovers(scene, directory):
    if not any(s.name=='Flight • airborne propellers' for s in scene.sequence_editor.strips):
        return
    sys.path.insert(0,str(ROOT/'fleet-detail-refit'))
    import flight_audio
    flight_audio.apply(scene,directory)

def finish(directory):
    import air_wear, aircraft_drive, underway_sub
    scene=bpy.context.scene
    if not scene.get('Task Force 17 exhibit'): raise ValueError('Expected the Yorktown and Hammann exhibit.')
    scene.frame_set(1)
    if not scene.get('Underway detail exhibit'):
        air_wear.install(scene)
        aircraft_drive.apply(scene)
        aircraft_drive.frame_wildcat(scene)
        underway_sub.apply(scene)
        sync_flyovers(scene,directory)
    mix(scene,directory)
    scene['Underway detail exhibit']='Aircraft-specific finishes; animated air screws; twin-screw submarine and artistic slipstream.'
    scene.frame_set(1)
    scene.render.filepath='//akagi-1942-midway-watch.mp4'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(directory/'akagi-1942-midway-watch.blend'),compress=True)
    print('UNDERWAY READY',len(scene.objects),flush=True)

if __name__=='__main__':finish(Path(sys.argv[-1]))

