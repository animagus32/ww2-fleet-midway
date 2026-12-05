"""Check the swept exterior meshes against the fixed bottom in midway-moving-parts.blend."""
import bpy
from mathutils.bvhtree import BVHTree


def surface(obj):
    vertices = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    return BVHTree.FromPolygons(vertices, [face.vertices[:] for face in obj.data.polygons])


for key in ('sub', 'arashi', 'nowaki', 'hammann', 'northampton', 'haruna'):
    scene = bpy.data.scenes[key]
    bpy.context.window.scene = scene
    fixed = next(col for col in scene.collection.children if 'fixed original' in col.name)
    paint = 'Web Sub • graphite shell' if key == 'sub' else 'Haruna | bottom'
    shell = surface(next(obj for obj in fixed.objects if obj.name.startswith(paint)))
    joints = [obj for obj in scene.objects if obj.get('part') in ('screws', 'rudder')]
    for frame in range(1, 146, 2):
        scene.frame_set(frame)
        for obj in joints:
            if shell.overlap(surface(obj)):
                raise ValueError(f'{key} · {obj.name} touches the fixed bottom at frame {frame}')
    print(f'{key} · {len(joints)} moving meshes clear the fixed shell at 73 poses')
