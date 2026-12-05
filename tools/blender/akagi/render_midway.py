"""Render an incremental frame sequence from the Midway .blend and assemble its packed soundtrack.

blender -b akagi-1942-midway.blend --python-exit-code 2 -P render_midway.py -- /tmp/midway-frames
Use --draft for a 40-second, 4 fps storyboard.
"""
import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import bpy


def render(work,draft):
    expected=Path(bpy.data.filepath).resolve()
    crew_edition=expected.stem in ('akagi-1942-midway-crew','akagi-1942-midway-dusk','akagi-1942-midway-fleet')
    s=bpy.data.scenes['Akagi • Midway | edited camera sequence'] if crew_edition else bpy.context.scene
    cuts={'akagi-1942-midway':12,'akagi-1942-midway-revised':14,'akagi-1942-midway-crew':14,'akagi-1942-midway-dusk':14,'akagi-1942-midway-fleet':19}
    assert s.frame_end==960 and s.render.fps==24 and len(s.timeline_markers)==cuts[expected.stem]
    work.mkdir(parents=True,exist_ok=True)
    s.render.resolution_percentage=24 if draft else 100
    step=6 if draft else 1
    s.frame_step=step
    s.eevee.taa_render_samples=4 if draft else (16 if crew_edition else 10)
    s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='JPEG'
    s.render.image_settings.quality=96;s.render.use_sequencer=False
    s.render.filepath=str(work/'frame-')
    s.render.use_overwrite=False;s.render.use_placeholder=False
    bpy.ops.render.render(animation=True,scene=s.name)
    frames=range(1,961,step)
    for f in frames:
        p=work/f'frame-{f:04}.jpg'
        if not p.is_file() or p.stat().st_size<2500:raise ValueError(f'Incomplete frame {p}')
    dest=work/'storyboard.mp4' if draft else expected.with_suffix('.mp4')
    with TemporaryDirectory(dir=dest.parent) as temporary:
        tmp=Path(temporary);audio=tmp/'sea-air.wav'
        sound=s.sequence_editor.strips[0].sound
        assert sound.packed_file
        audio.write_bytes(sound.packed_file.data)
        # Keep frame files reusable; contiguous frame links also handle the storyboard stride.
        for i,f in enumerate(frames,1):
            (tmp/f'{i:04}.jpg').symlink_to(work/f'frame-{f:04}.jpg')
        candidate=tmp/'film.mp4'
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-framerate',str(24//step),
            '-i',str(tmp/'%04d.jpg'),'-i',str(audio),'-map','0:v','-map','1:a','-t','40',
            '-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264',
            '-crf','17','-preset','medium','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-c:a','aac','-b:a','192k','-movflags','+faststart','-metadata','title=Akagi | Midway, June 1942',
            str(candidate)],check=True)
        candidate.replace(dest)
    print('FILM COMPLETE',dest,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path);parser.add_argument('--draft',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);render(args.work.resolve(),args.draft)

