"""Animate the existing aircraft propellers about their individual shafts.

The near-transparent annulus represents a shutter-integrated high-speed propeller.
Its weak three-blade residual rotates slowly enough for a 24 fps film or a web
viewer. Each aircraft keeps its original blades, tip paint and central hub.
"""
from math import cos, sin, tau
import bpy
import bmesh
from mathutils import Vector


def ash_material(material, alpha):
    key = material.name.split(' | exposed blade')[0] + f' | running {alpha:.2f}'
    cached = bpy.data.materials.get(key)
    if cached:
        return cached
    result = material.copy()
    result.name = key
    result.diffuse_color[3] = alpha
    result.surface_render_method = 'BLENDED'
    result.use_transparency_overlap = False
    shader = next(n for n in result.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Alpha'].default_value = alpha
    shader.inputs['Roughness'].default_value = .56
    return result


def exposure(source, mode, japanese):
    key = source.name[:35] + (' | deck shutter' if mode == 'deck' else ' | flight shutter')
    cached = bpy.data.meshes.get(key)
    if cached:
        return cached
    mesh = source.copy()
    mesh.name = key
    bm = bmesh.new()
    bm.from_mesh(mesh)
    old_wedges = {i for i,m in enumerate(mesh.materials) if 'shutter exposure' in m.name}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in old_wedges], context='FACES')
    for i, m in enumerate(list(mesh.materials)):
        if any(k in m.name for k in ('blade enamel', 'safety yellow', 'warm metal')):
            mesh.materials[i] = ash_material(m, .60 if mode == 'deck' else .46)

    # Light falls off towards both the spinner and the blade tips. All strips
    # share their boundary vertices, preventing coincident surfaces or seams.
    radii = (.235,.40,.65,1.04,1.28,1.415,1.495)
    density = (.035,.068,.088,.080,.058,.022)
    template = bpy.data.materials.get('Air | warm metal' if japanese else 'Air | blade enamel')
    circles = [[bm.verts.new((-.010, r*cos(tau*i/96), r*sin(tau*i/96))) for i in range(96)] for r in radii]
    for j,alpha in enumerate(density):
        mat = ash_material(template, alpha*(.70 if mode=='deck' else 1))
        slot = mesh.materials.find(mat.name)
        if slot < 0:
            slot = len(mesh.materials)
            mesh.materials.append(mat)
        for i in range(96):
            a = circles[j]
            b = circles[j+1]
            f = bm.faces.new((a[i], b[i], b[(i+1)%96], a[(i+1)%96]))
            f.material_index = slot
    # A soft 24-degree residual behind each of the three original blades keeps
    # the rotation legible against backlit water. The rest of the disk remains translucent.
    for blade in range(3):
        for step,alpha in enumerate((.035,.070,.115)):
            mat = ash_material(template, alpha)
            slot = mesh.materials.find(mat.name)
            if slot < 0:
                slot = len(mesh.materials)
                mesh.materials.append(mat)
            a = .19 + blade*tau/3 - .43 + step*.13
            radii = (.27,.64,1.15,1.43,1.485)
            skew = (0,.035,.064,.058,.029)
            rows = []
            for r,k in zip(radii,skew):
                rows.append([bm.verts.new((-.013, r*cos(a+k+j*.065),r*sin(a+k+j*.065))) for j in range(3)])
            for near,far in zip(rows,rows[1:]):
                for j in range(2):
                    f=bm.faces.new((near[j],far[j],far[j+1],near[j+1]))
                    f.material_index=slot
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def isolate_yorktown(plane, hub_x):
    # Original three-blade geometry uses two dedicated materials. The spinner
    # is axially symmetric and stays on the airframe.
    source = plane.data
    slots = {i for i,m in enumerate(source.materials) if m.name.split('.')[0] in ('Air | blade enamel','Air | safety yellow')}
    if len(slots) != 2:
        raise ValueError(f'Missing blade/tip materials on {plane.name}')
    body_name = 'CV-5 | SBD deck body with running prop'
    body = bpy.data.meshes.get(body_name)
    blade_name = 'CV-5 | original SBD blades'
    blades = bpy.data.meshes.get(blade_name)
    if not body:
        for extract, name in ((False,body_name),(True,blade_name)):
            result = source.copy()
            result.name = name
            bm = bmesh.new()
            bm.from_mesh(result)
            remove = [f for f in bm.faces if (f.material_index in slots) != extract]
            bmesh.ops.delete(bm, geom=remove, context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            if extract:
                for vert in bm.verts:
                    vert.co.x -= hub_x
                if not bm.verts or max(abs(v.co.x) for v in bm.verts) > .10:
                    raise ValueError('Deck rotor is not concentric with the SBD spinner')
            bm.to_mesh(result)
            bm.free()
            if extract:
                blades = result
            else:
                body = result
    plane.data = body
    index = 'forward' if plane.location.x > 40 else 'second'
    rotor = bpy.data.objects.new('CV-5 | SBD '+index+' running propeller', blades)
    plane.users_collection[0].objects.link(rotor)
    rotor.parent = plane
    rotor.location.x = hub_x
    return rotor


def rotation_curves(obj):
    a = obj.animation_data
    if not a or not a.action:
        return
    for layer in a.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                if bag.slot_handle == a.action_slot_handle:
                    for f in list(bag.fcurves):
                        if f.data_path == 'rotation_euler':
                            yield bag,f


def apply(scene):
    if scene.get('Aircraft drive version') == 1:
        return
    originals = [o for o in scene.objects if o.type=='MESH' and o.parent and
                 'prop' in o.name.lower() and
                 (o.name.startswith(('D3A1','A6M2','F4F-4','SBD-3','TBD-1')) or
                  o.parent.get('yorktown_airborne'))]
    sbd = next(o for o in originals if o.name.startswith('SBD-3'))
    planes = [o for o in scene.objects if o.name.startswith('CV-5 | SBD-3 deck aircraft') and o.location.x > 30]
    if len(planes) != 2:
        raise ValueError('Expected the two forward Yorktown Dauntlesses')
    originals += [isolate_yorktown(o,sbd.location.x) for o in planes]
    for rotor in originals:
        parent = rotor.parent
        deck = ('spotted aft' in parent.name or 'deck reserve' in parent.name or parent in planes)
        running = not deck or parent in planes or parent.name.startswith(('D3A1 08 ', 'A6M2 • deck reserve 2'))
        phase = rotor.rotation_euler.x
        for bag, curve in list(rotation_curves(rotor)):
            bag.fcurves.remove(curve)
        rotor['Engine state'] = 'idling on deck' if running and deck else ('running in flight' if running else 'stopped')
        if not running:
            rotor.rotation_euler.x = phase
            continue
        mode = 'deck' if deck else 'flight'
        tilt = rotor.rotation_euler.y + rotor.delta_rotation_euler.y
        rotor.delta_rotation_euler = (0, 0, 0)
        rotor.rotation_euler = (phase, tilt, 0)
        japanese = rotor.name.startswith(('A6M2','D3A1'))
        rotor.data = exposure(rotor.data,mode,japanese)
        # This is the visible residual phase of a long exposure, independent
        # of render rate. Fast physical rotations sampled as crisp poses alias.
        variation = (sum(ord(c) for c in rotor.name)%19)/45
        speed = (4.45 if deck else 2.42) + variation
        fps = scene.render.fps/scene.render.fps_base
        for frame in (scene.frame_start,scene.frame_end):
            rotor.rotation_euler.x = phase + (frame-scene.frame_start)*speed/fps
            rotor.keyframe_insert(data_path='rotation_euler',index=0,frame=frame)
        for _,f in rotation_curves(rotor):
            for k in f.keyframe_points:
                k.interpolation = 'LINEAR'
    scene.frame_set(scene.frame_current)
    scene['Aircraft drive version'] = 1



def frame_wildcat(scene):
    """Give the existing Wildcat crossing shot a forward tracking view, frames 145–181."""
    marker = next(m for m in scene.timeline_markers if m.camera and m.camera.name.startswith('D • Wildcat'))
    if marker.camera.get('Forward propeller study'):
        return
    original = marker.camera
    aircraft = next(o for o in scene.objects if o.name.startswith('F4F-4 • master airframe'))
    camera = original.copy()
    camera.data = original.data.copy()
    original.users_collection[0].objects.link(camera)
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    for constraint in list(camera.constraints):
        camera.constraints.remove(constraint)
    camera.name = 'D • Wildcat crossing, forward tracking view'
    camera['Forward propeller study'] = True
    camera.parent = aircraft
    camera.matrix_parent_inverse.identity()
    camera.data.lens = 39
    camera.data.dof.use_dof = False
    first = marker.frame
    end = min(m.frame for m in scene.timeline_markers if m.camera and m.frame>first)-1
    for f,eye in ((first,(14.35,11.65,5.40)),(end,(13.18,12.35,5.59))):
        camera.location = eye
        camera.rotation_euler = (Vector((.04,0,.02))-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera.keyframe_insert(data_path='location',frame=f)
        camera.keyframe_insert(data_path='rotation_euler',frame=f)
    marker.camera = camera
    scene.frame_set(scene.frame_current)
