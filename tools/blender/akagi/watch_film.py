"""Author alternate close-ups and mix generated dialogue with the packed original stereo effects."""
from pathlib import Path
import subprocess
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_fleet_film import shot

def finish(scene,work):
    shore=scene.objects['midway']
    deck=next(o for o in scene.objects if o.name.startswith('Deck • gentle'))
    crew=scene.objects['carrier | 02 radio']
    col=shore.users_collection[0]
    def insert(start,end,name,parent,cameras):
        old=next((m for m in scene.timeline_markers if m.frame==start),None)
        if old:scene.timeline_markers.remove(old)
        return shot(scene,col,name,start,end,parent,cameras)
    insert(36,68,'Watch • morning over Eastern and Sand',shore,[(36,(54,-543,265),(0,14,1),25),(67,(71,-520,255),(0,14,1),25)])
    insert(103,145,'Watch • message from the bridge',crew,[(103,(1.29,-.61,1.58),(.04,.015,1.40),43),(144,(1.25,-.79,1.56),(.04,.015,1.40),45)])
    insert(649,677,'Watch • hands to the hose',deck,[(649,(24.1,-18.1,23.2),(19.1,-12.2,21.0),39),(676,(23.8,-18.0,23.1),(19.1,-12.2,21.0),40)])
    insert(870,909,'Watch • Japanese deck signal',deck,[(870,(71.3,-16.6,22.8),(67.5,-11.6,21.15),34),(908,(70.8,-16.3,22.75),(67.5,-11.6,21.15),34)])
    original=next(m.camera for m in scene.timeline_markers if m.frame==817);scene.timeline_markers.new('Watch • final wake',frame=909).camera=original
    soundtrack(scene,work)

def soundtrack(scene,work):
    voices=work/'voices'
    scene['Editorial note']='June 1942 exterior study. Shore distance, deck exchanges and actions are staged. Original dialogue voiced by MiniMax Speech 2.8 HD in Japanese and English.'
    sea=scene.sequence_editor.strips[0].sound
    assert sea.packed_file
    (voices/'effects.wav').write_bytes(sea.packed_file.data)
    events=[(.8,'jp0',-.26),(3.3,'jp1',.34),(4.52,'jp6',.2),(6.65,'jp2',-.33),(8.52,'jp3',.33),(12.1,'jp7',-.17),
            (17.0,'us0',-.30),(18.55,'us1',.34),(20.06,'us2',-.2),(25.05,'jp2',.31),(27.12,'jp4',-.33),(29.12,'jp5',.34),
            (31.5,'us3',-.26),(32.83,'us4',.36),(34.1,'us5',-.32),(36.55,'jp6',-.30),(38.35,'jp7',.24)]
    filters=[];args=['ffmpeg','-nostdin','-v','error','-y'];labels=[]
    for i,(at,line,pan) in enumerate(events):
        args+=['-i',str(voices/(line+'.mp3'))]
        l,r=(1-pan)**.5*.67,(1+pan)**.5*.67
        filters.append(f'[{i}:a]pan=stereo|c0={l:.3f}*c0|c1={r:.3f}*c0,adelay={int(at*1000)}:all=1[v{i}]')
        labels.append(f'[v{i}]')
    filters.append(''.join(labels)+f'amix=inputs={len(labels)}:normalize=0,apad,atrim=0:40[v]')
    stem=voices/'deck-voices.wav'
    subprocess.run(args+['-filter_complex',';'.join(filters),'-map','[v]','-ar','48000',str(stem)],check=True)
    original_strip=scene.sequence_editor.strips[0];original_strip.volume=.82
    clip=scene.sequence_editor.strips.new_sound(name='MiniMax Speech HD • Japanese and English',filepath=str(stem),channel=2,frame_start=1)
    clip.sound.pack();clip.volume=.95
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(voices/'effects.wav'),'-i',str(stem),
        '-filter_complex','[0:a]volume=0.82[a];[1:a]volume=0.95[v];[a][v]amix=inputs=2:normalize=0,alimiter=limit=0.92:level=0,atrim=0:40',
        '-ar','48000','-ac','2',str(voices/'mix.wav')],check=True)

def render(work):
    scene=bpy.context.scene
    assert Path(bpy.data.filepath).stem=='akagi-1942-midway-watch'
    scene.render.use_sequencer=False;scene.render.resolution_percentage=100;scene.eevee.taa_render_samples=max(8,scene.eevee.taa_render_samples)
    scene.render.image_settings.media_type='IMAGE';scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=96
    folder=work/'hd';folder.mkdir(exist_ok=True)
    scene.render.filepath=str(folder/'frame-');scene.render.use_overwrite=False;scene.render.use_placeholder=False
    bpy.ops.render.render(animation=True,scene=scene.name)
    frames=list(folder.glob('frame-*.jpg'));assert len(frames)==960 and min(f.stat().st_size for f in frames)>10000
    movie=work/'watch-finished.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate','24','-i',str(folder/'frame-%04d.jpg'),
         '-i',str(work/'voices/mix.wav'),'-map','0:v','-map','1:a','-t','40',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-crf','17','-preset','fast','-c:a','aac','-b:a','192k','-movflags','+faststart',str(movie)],check=True)
    movie.replace(Path(bpy.data.filepath).with_suffix('.mp4'))

if __name__=='__main__':
    render(Path(sys.argv[sys.argv.index('--')+1]))

