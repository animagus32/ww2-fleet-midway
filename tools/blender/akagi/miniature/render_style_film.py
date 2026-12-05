"""Render a matched six-second orbit from either Akagi style study."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import place_view
from build_launch_film import sea_state


def prepare(scene, source):
    scene.render.fps = 24
    scene.render.fps_base = 1
    scene.frame_start, scene.frame_end = 1, 144

    if source.stem == 'akagi-at-sea':
        ocean = next(o for o in scene.objects if o.name.startswith('Indian Ocean •'))
        sea_state(ocean, scene)
        # Travelling swells rise higher than the still's sculpted surface. Break
        # only their uppermost tips and keep the hull wash on its original mask.
        tree = ocean.data.materials[0].node_tree
        coverage = next(node for node in tree.nodes if node.label == 'Whitecaps and ship wake')
        crest = coverage.inputs[0].links[0].from_node
        height, patches = (socket.links[0].from_node for socket in list(crest.inputs)[:2])
        height.inputs['From Min'].default_value = .33
        height.inputs['From Max'].default_value = .59
        patches.inputs['From Min'].default_value = .56
        patches.inputs['To Max'].default_value = .21
    elif source.stem != 'akagi-miniature':
        raise ValueError('Open akagi-at-sea.blend or akagi-miniature.blend before running.')

    for frame in range(scene.frame_start, scene.frame_end + 1):
        progress = (frame - 1) / (scene.frame_end - 1)
        ease = progress * progress * (3 - 2 * progress)
        place_view(scene.camera, 38 * ease)
        scene.camera.keyframe_insert(data_path='location', frame=frame)
        scene.camera.keyframe_insert(data_path='rotation_euler', frame=frame)
    scene.frame_set(1)
    scene.render.resolution_percentage = 60
    scene.render.use_persistent_data = True
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 5


def render():
    source = Path(bpy.data.filepath)
    scene = bpy.context.scene
    prepare(scene, source)
    with TemporaryDirectory(dir=source.parent, prefix='.' + source.stem + '-frames-') as directory:
        frames = Path(directory)
        scene.render.filepath = str(frames / 'frame-')
        status = bpy.ops.render.render(animation=True)
        if 'FINISHED' not in status or not (frames / f'frame-{scene.frame_end:04d}.png').is_file():
            raise RuntimeError('Frame sequence is incomplete.')
        movie = frames / (source.stem + '.mp4')
        subprocess.run([
            'ffmpeg', '-nostdin', '-v', 'error', '-framerate', '24', '-start_number', '1',
            '-i', str(frames / 'frame-%04d.png'), '-frames:v', str(scene.frame_end),
            '-vf', 'scale=out_color_matrix=bt709', '-c:v', 'libx264', '-preset', 'medium',
            '-crf', '16', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-movflags', '+faststart',
            str(movie),
        ], check=True)
        movie.replace(source.with_suffix('.mp4'))


if __name__ == '__main__':
    render()
