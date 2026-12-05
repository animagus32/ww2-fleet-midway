"""Key the same local display joints for inspection in the editable Blender files."""
from math import cos, pi, radians, sin
from mathutils import Quaternion, Vector


def animate_parts(scene):
    scene.frame_start=1
    scene.frame_end=145
    for obj in scene.objects:
        mode=obj.get('mode')
        if not mode or obj.animation_data:
            continue
        x,y,z=obj['axis']
        axis=Vector((x,-z,y))
        travel=obj['travel']
        home=obj.location.copy()
        rest=obj.matrix_basis.to_quaternion()
        scale=obj.scale.copy()
        for frame in range(1,146,6):
            t=(frame-1)/144
            cycle=(1-cos(t*2*pi))*.5
            if mode=='linear':
                obj.location=home+axis*(travel*cycle)
                obj.keyframe_insert(data_path='location',frame=frame)
            elif mode=='rope':
                obj.scale.z=scale.z*(1+cycle*travel/1.24)
                obj.keyframe_insert(data_path='scale',frame=frame)
            elif mode=='heave':
                wave=sin(t*2*pi+obj['phase'])
                obj.location=home+axis*(travel*wave)
                obj.rotation_mode='QUATERNION'
                obj.rotation_quaternion=rest @ Quaternion((1,0,0),wave*.026)
                obj.keyframe_insert(data_path='location',frame=frame)
                obj.keyframe_insert(data_path='rotation_quaternion',frame=frame)
            else:
                amount={'turn':sin(t*2*pi),'spin':t*2,'open':1-cycle,'deploy':cycle}.get(mode)
                if amount is None:
                    continue
                obj.rotation_mode='QUATERNION'
                q=rest @ Quaternion(axis,radians(travel*amount))
                q.make_compatible(obj.rotation_quaternion)
                obj.rotation_quaternion=q
                obj.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    scene.frame_set(1)
