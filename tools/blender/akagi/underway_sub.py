"""Animate the mounted SS-168 screws and render their local underwater disturbance."""
import math

import bpy
import numpy as np
from mathutils import Vector


def coating(scene, hull):
    # Map colour multipliers in the boat's x/z plane. The old coating and its
    # existing grain, seams and fittings remain upstream of this local pass.
    width, height = 768, 144
    x, z = np.meshgrid((np.arange(width) + .5) * 116 / width - 59,
                       (np.arange(height) + .5) * 12 / height - 5.)
    patch = .5 + .5 * np.sin(x*.39 + np.sin(x*.18 + z*1.7) + z*.65)
    band = np.exp(-((z - 1.42 - .13*np.sin(x*.65))/.62)**2) * (.28+.72*patch)
    drain = np.exp(-((z-3.15)/1.1)**2) * np.maximum(0., np.cos(x*2.94+.35*np.sin(x*.22)))**10
    scuff = np.exp(-((x+46.)/9.)**2 - ((z+.35)/1.35)**2) * patch
    rgb = np.stack([1. + .12*band - .25*drain - .08*scuff,
                    1. + .18*band - .28*drain + .04*scuff,
                    1. + .13*band - .33*drain + .04*scuff, np.ones_like(x)], axis=-1)
    image = bpy.data.images.new('SS-168 | paint around drains and stern', width, height, float_buffer=True)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(rgb.astype('f').reshape(-1))
    image.pack()
    materials = set()
    for ob in (hull, *hull.children):
        if ob.type == 'MESH' and not ob.hide_render:
            materials.update(m for m in ob.data.materials if m and
                             any(n in m.name for n in ('graphite shell', 'casing paint')))
    for m in materials:
        tree = m.node_tree
        bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        base = bs.inputs['Base Color']
        old = base.links[0].from_socket if base.is_linked else None
        node, link = tree.nodes.new, tree.links.new
        co = node('ShaderNodeTexCoord'); co.object = hull
        split = node('ShaderNodeSeparateXYZ'); link(co.outputs['Object'], split.inputs[0])
        xy = node('ShaderNodeCombineXYZ'); link(split.outputs['X'], xy.inputs[0]); link(split.outputs['Z'], xy.inputs[1])
        uv = node('ShaderNodeVectorMath'); uv.operation = 'MULTIPLY_ADD'
        uv.inputs[1].default_value = (1/116, 1/12, 0); uv.inputs[2].default_value = (59/116, 5/12, 0)
        link(xy.outputs[0], uv.inputs[0])
        tex = node('ShaderNodeTexImage'); tex.image = image; tex.extension = 'EXTEND'; link(uv.outputs[0], tex.inputs[0])
        mix = node('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.
        if old: link(old, mix.inputs[1])
        else: mix.inputs[1].default_value = base.default_value[:]
        link(tex.outputs[0], mix.inputs[2]); link(mix.outputs[0], base)


def wash_material(scene):
    material = bpy.data.materials.new('SS-168 | suspended stern wash')
    material.use_nodes = True
    material.surface_render_method = 'BLENDED'
    material.use_transparency_overlap = True
    material.use_backface_culling = True
    tree = material.node_tree
    tree.nodes.clear()
    node, link = tree.nodes.new, tree.links.new
    attr = node('ShaderNodeVertexColor'); attr.layer_name = 'Wash'
    co = node('ShaderNodeTexCoord')
    offset = node('ShaderNodeVectorMath'); offset.operation = 'ADD'; link(co.outputs['Object'], offset.inputs[0])
    for frame in (scene.frame_start, scene.frame_end):
        offset.inputs[1].default_value[0] = (frame-scene.frame_start)*scene.render.fps_base/scene.render.fps*2.4
        offset.inputs[1].keyframe_insert(data_path='default_value', index=0, frame=frame)
    for layer in tree.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points: key.interpolation='LINEAR'
    noise = node('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = .82;noise.inputs['Detail'].default_value = 1.6
    link(offset.outputs[0], noise.inputs['Vector'])
    amplitude = node('ShaderNodeMapRange');amplitude.inputs['From Min'].default_value = .22
    amplitude.inputs['From Max'].default_value = .75;amplitude.inputs['To Max'].default_value = .40
    link(noise.outputs['Fac'], amplitude.inputs[0])
    opacity = node('ShaderNodeMath'); opacity.operation = 'MULTIPLY'
    link(attr.outputs['Color'], opacity.inputs[0]); link(amplitude.outputs[0], opacity.inputs[1])
    geom=node('ShaderNodeNewGeometry');facing=node('ShaderNodeVectorMath');facing.operation='DOT_PRODUCT'
    link(geom.outputs['Normal'],facing.inputs[0]);link(geom.outputs['Incoming'],facing.inputs[1])
    center=node('ShaderNodeMath');center.operation='ABSOLUTE';link(facing.outputs['Value'],center.inputs[0])
    soft=node('ShaderNodeMath');soft.operation='MULTIPLY';link(center.outputs[0],soft.inputs[0]);link(opacity.outputs[0],soft.inputs[1])
    light = node('ShaderNodeEmission'); light.inputs[0].default_value = (.19,.395,.42,1)
    light.inputs[1].default_value = .75
    mix = node('ShaderNodeMixShader');link(soft.outputs[0], mix.inputs[0])
    link(node('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1]);link(light.outputs[0],mix.inputs[2])
    out=node('ShaderNodeOutputMaterial');link(mix.outputs[0],out.inputs[0])
    return material


def wash(hull, screw, mat):
    center = screw.location
    sign = 1 if center.y > 0 else -1
    verts, faces, alpha = [], [], []
    # Smooth closed ellipsoids have no view-dependent ribbon edges. The sheets
    # of suspended water dissolve as the ray becomes tangent to each cell.
    rings, steps = 9, 16
    for k in range(5):
        phase = k * 2.39996
        length = 8.7 + 3.9 * math.sin(k * 9.1)**2
        for j in range(19):
            u = (j+.35+.23*math.sin(k*2.1))/19
            a = phase + sign*(1.62*u+.15*math.sin(5*u+phase))
            radius = (.56+(k%3)*.34) * (1.+.28*u)
            y = center.y+math.cos(a)*radius+.22*u*math.sin(6*u+phase)
            z = center.z+math.sin(a)*radius+.25*u*u
            w = (.20+.23*u)*(1.+.18*math.sin(10*u+phase))
            start = len(verts)
            for ring in range(rings+1):
                lat = math.pi*ring/rings
                x = center.x-.65-length*u+(1.05+.58*u)*math.cos(lat)
                for side in range(steps):
                    lon=math.tau*side/steps
                    verts.append((x,y+w*math.sin(lat)*math.cos(lon),z+w*math.sin(lat)*math.sin(lon)))
                    alpha.append(.57*math.sin(math.pi*u)**.85)
            for ring in range(rings):
                for side in range(steps):
                    a0=start+ring*steps+side;b0=start+ring*steps+(side+1)%steps
                    faces.append((a0,a0+steps,b0+steps,b0))
    mesh=bpy.data.meshes.new('SS-168 | local slipstream');mesh.from_pydata(verts,[],faces);mesh.update()
    for polygon in mesh.polygons:polygon.use_smooth=True
    colors=mesh.color_attributes.new(name='Wash',type='FLOAT_COLOR',domain='POINT')
    for i,a in enumerate(alpha):colors.data[i].color=(a,a,a,1)
    ob=bpy.data.objects.new('SS-168 | wash port' if sign>0 else 'SS-168 | wash starboard',mesh)
    hull.users_collection[0].objects.link(ob);ob.parent=hull;mesh.materials.append(mat)
    ob.visible_shadow=False


def apply(scene):
    """Apply after loading the Yorktown release. Does not change the hull's track."""
    hull=next(o for o in scene.objects if o.name.startswith('USS Nautilus SS-168'))
    revision=hull.get('Underway screw revision',0)
    if revision>=2:return
    screws=[o for o in hull.children if 'rotating screw' in o.name and not o.hide_render]
    if len(screws)!=2:raise ValueError('The mounted submarine must have two independent bronze screws')
    if revision==1:
        for ob in list(hull.children):
            if ob.name.startswith('SS-168 | wash '):
                mesh=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
                if mesh.users==0:bpy.data.meshes.remove(mesh)
        mat=wash_material(scene)
        for screw in screws:wash(hull,screw,mat)
        hull['Underway screw revision']=2
        scene.frame_set(scene.frame_current)
        return
    mat=wash_material(scene)
    for screw in screws:
        sign=1 if screw.location.y>0 else -1
        for layer in screw.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        if fc.data_path=='rotation_euler' and fc.array_index==0:
                            for p in fc.keyframe_points:
                                p.co.y=sign*(.16+2.2*(p.co.x-scene.frame_start)*scene.render.fps_base/scene.render.fps)
                                p.interpolation='LINEAR'
                            fc.update()
        wash(hull,screw,mat)
    coating(scene,hull)
    cut=next(m for m in scene.timeline_markers if m.frame==313)
    old=cut.camera
    data=bpy.data.cameras.new('Watch | twin screws');cam=bpy.data.objects.new(data.name,data)
    old.users_collection[0].objects.link(cam);cam.parent=hull;data.lens=40
    for f,eye,aim in [(313,(-73.5,-3.1,-5.9),(-51.,0,-.45)),(345,(-73.2,-3.8,-5.7),(-51.,0,-.38))]:
        cam.location=eye;cam.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
    # The original water-column painting faces the old broadside camera. Mount
    # its second face ahead of the submarine for this stern-facing lens.
    background=next(o for o in scene.objects if o.name.startswith('Water column •'))
    back=background.copy();hull.users_collection[0].objects.link(back);back.parent=hull
    back.name='SS-168 | stern shot water column';back.location=(0,0,0);back.rotation_euler.z=-math.pi/2
    for f,hidden in ((scene.frame_start,True),(313,False),(346,True)):
        back.hide_render=hidden;back.keyframe_insert(data_path='hide_render',frame=f)
    cut.camera=cam;scene.timeline_markers.new('Nautilus | hull underway',frame=346).camera=old
    hull['Underway screw revision']=2
    hull['Stern interpretation']='Opposing rotations and faint suspended-water streaks presented for clarity. Rotor size follows the existing model.'
    scene.frame_set(scene.frame_current)
