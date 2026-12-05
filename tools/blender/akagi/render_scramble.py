"""Render the four delivery cameras from the saved scramble project in Blender."""
from pathlib import Path
import bpy

scene=bpy.context.scene
directory=Path(bpy.data.filepath).resolve().parent/'scramble-views'
directory.mkdir(exist_ok=True)
cameras=[('U','emergency-launch',2560),('V','starboard-underway',2304),
         ('W','island-watch',2000),('X','stern-galleries',2000)]

# Prefer a Metal device on this workstation. The scene also renders with Cycles on CPU.
try:
    preferences=bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type='METAL'
    preferences.refresh_devices()
    if any(d.type=='METAL' for d in preferences.devices):
        for device in preferences.devices:device.use=device.type=='METAL'
        scene.cycles.device='GPU'
except (RuntimeError,TypeError):
    pass

scene.cycles.samples=64
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
for key,name,width in cameras:
    scene.camera=next(o for o in scene.objects if o.type=='CAMERA' and o.name.startswith(key+' •'))
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*9/16)
    scene.render.filepath=str(directory/(name+'.png'))
    bpy.ops.render.render(write_still=True)
