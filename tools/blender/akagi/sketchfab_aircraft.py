"""Rebuild the five Midway flight models from the artists' Sketchfab GLBs."""
from collections import defaultdict
from math import cos, sin, pi
from pathlib import Path
import json
import subprocess
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'bocage'))
sys.path.insert(0, str(HERE))
from sketchfab_mesh import connected_parts, read_part, rebuild
from flight_crew import add_aircrew

# Original prop centre (forward, port, up), parked pitch, metres per source
# unit, hub in the fleet scene. Span and nose stations follow the exhibit.
AIRCRAFT = {
    'zero': ('d701787b75fa4c979792b0c0c14221e2', (267.8, 6.13, 126.0), .219, .01898, 3.67836),
    'val': ('de101e23e4e044b2909135416d8755d8', (4.723, 0, 2.414), .190, 1, 4.14120),
    'devastator': ('69294e0095454229970945e947161a0e', (5.037, 0, 2.916), .266, 1, 4.33202),
    'wildcat': ('ac26b8bf6be44ba7b903ca7fbdedf7e4', (5.133, 0, 2.11), .129, .753, 3.55656),
    'dauntless': ('685c95ec16a94c1b8d500615e5d3ec0f', (.731, 0, -.047), 0, 6.325, 4.08436),
}

# Horizontal hinge X / height, vertical hinge X / height in the level frame.
TAIL = {
    'zero': (-4.37, -.04, -4.96, .61),
    'val': (-5.03, -.08, -5.13, .68),
    'devastator': (-4.95, .48, -5.22, 1.06),
    'wildcat': (-4.03, .53, -4.11, .91),
    'dauntless': (-4.44, .36, -4.58, .84),
}


def empty(name, parent=None, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.parent = parent
    return obj


def split_tail(points, faces, normals, uv, key):
    """Bisect along each hinge, interpolating UVs at the new edge."""
    ex, ez, rx, _ = TAIL[key]
    # Cut only the aft triangles. Source UV seams and hard edges stay intact.
    mesh = bpy.data.meshes.new('tail')
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.uv_layers.new().data.foreach_set('uv', uv.astype('f').ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for axis, offset in [(0, ex), (0, rx), (1, -.20), (1, .20), (2, ez+.18)]:
        normal = [0., 0., 0.]
        normal[axis] = 1.
        verts = [v for v in bm.verts if v.co.x < ex+.6]
        edges = {e for v in verts for e in v.link_edges}
        polys = {f for e in edges for f in e.link_faces}
        bmesh.ops.bisect_plane(bm, geom=[*verts, *edges, *polys], dist=.00001,
                               plane_co=np.array(normal)*offset, plane_no=normal)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts)>3])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('tail cut', mesh)
    mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons),dtype=bool))
    result = read_part(obj)
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return result


def groups_for(key, label, number, data, hub):
    points, faces = data[:2]
    whole = np.arange(len(faces))
    if key == 'wildcat':
        group = {'Timon_Der':'elevator', 'Timon_Izq':'elevator', 'Timon_Prof':'rudder',
                 'Helice':'Propeller'}.get(label, 'DeckGear' if 3<=number<=33 or number in (35,41,42) else 'body')
        yield group, whole
        return
    if key == 'dauntless':
        group = {3:'elevator', 4:'elevator', 5:'brakes', 6:'brakes',
                 11:'rudder', 12:'rudder', 17:'Propeller', 18:'Propeller', 19:'Propeller'}
        yield group.get(number, 'body'), whole
        return
    if key == 'zero' and number in (0, 4, 5):
        yield 'Propeller' if number == 0 else 'DeckGear', whole
        return

    ex, ez, rx, _ = TAIL[key]
    centers = points[faces].mean(1)
    x,y,z = centers.T
    labels = np.full(len(faces), 'body', dtype='U16')
    labels[(x<ex) & (abs(y)>.20) & (abs(z-ez)<.18)] = 'elevator'
    labels[(x<rx) & (abs(y)<.20) & (z>ez+.18)] = 'rudder'
    if number == 0 and key in ('val', 'devastator'):
        for ids in connected_parts(points, faces):
            lo, hi = (f(points[faces[ids]],axis=(0,1)) for f in (np.min,np.max))
            mid = (lo+hi)/2
            if hi[0] > hub-.10 and lo[0] > hub-.64:
                labels[ids] = 'Propeller'
            if key == 'val' and lo[0]>.2 and hi[0]<2.25 and hi[2]<-.68:
                labels[ids] = 'ExternalStore'
            if key == 'devastator':
                if 1.48 < abs(mid[1]) < 2.10 and lo[2]<-.73:
                    labels[ids] = 'DeckGear'
                elif mid[0]<-4 and hi[2]<.05:
                    labels[ids] = 'DeckGear'
                elif abs(mid[1])<.35 and hi[2]<-.73 and lo[0]>-1.1 and hi[0]<3.3:
                    labels[ids] = 'ExternalTorpedo'
    for name in np.unique(labels):
        yield name, np.flatnonzero(labels==name)


def finish_paint(mat, rgb):
    # Replace only the colour and gloss. Keep the artist's normal map and UVs.
    shader = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for channel, value in [('Base Color', (*rgb, 1)), ('Metallic', .09), ('Roughness', .63)]:
        socket = shader.inputs[channel]
        for link in list(socket.links):
            mat.node_tree.links.remove(link)
        socket.default_value = value


def national_marks(body, key, surfaces):
    """Drape six June 1942 roundels over the imported skin, including wing camber."""
    tree = BVHTree.FromPolygons(*surfaces, all_triangles=True)
    wing_x, span = (1.19, 4.02) if key=='dauntless' else (1.01, 3.64)
    for star in (False, True):
        vertices, triangles = [], []
        for side in (-1, 1):
            for face in ('upper', 'lower', 'side'):
                start = len(vertices)
                # Five radial rings follow the curved side of the fuselage.
                for ring in range(6):
                    for i in range(60):
                        angle = i*pi/30
                        edge = 1.
                        if star:
                            t = (i % 6) / 6
                            a, b = (.94,.36) if (i//6)%2==0 else (.36,.94)
                            edge = a*b*sin(pi/5)/(b*sin((1-t)*pi/5)+a*sin(t*pi/5))
                        r = (.335 if face=='side' else .585)*ring/5*edge
                        u,w = r*cos(angle), r*sin(angle)
                        if face=='side':
                            source, ray = (-2.06+w, side*1.1, .10+u), (0,-side,0)
                        else:
                            up = 1 if face=='upper' else -1
                            source, ray = (wing_x+u, side*(span+w), up*2), (0,0,-up)
                        hit, _, _, _ = tree.ray_cast(source, ray)
                        if hit is None:
                            raise ValueError((key, face, source))
                        vertices.append(np.array(hit) - np.array(ray)*(.018 if star else .011))
                        if ring:
                            j = start+60*ring+i
                            k = start+60*ring+(i+1)%60
                            if ring>1:
                                triangles.append((j-60,j,k-60))
                            triangles.append((j,k,k-60))
        name = 'US stencil white' if star else 'Insignia blue'
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        finish_paint(mat, (.84,.84,.79) if star else (.012,.023,.078))
        mat.use_backface_culling = False
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], triangles)
        mesh.materials.append(mat)
        obj = bpy.data.objects.new('GEO-'+name, mesh)
        obj.parent = body
        bpy.context.collection.objects.link(obj)


def prepare_canopy(key, surfaces):
    # Only these two models have opaque panes. Their frames are in separate
    # materials (Corps and Material_010). Keep the other artists' alpha maps.
    name = {'zero': 'Verriere', 'dauntless': 'Material_016'}.get(key)
    if not name:
        return
    panes = next(mat for mat in surfaces if mat.name == name)
    glass = bpy.data.materials.new('Air | canopy')
    glass.use_nodes = True
    glass.surface_render_method = 'BLENDED'
    glass.use_backface_culling = True
    shader = glass.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.31, .43, .49, 1)
    shader.inputs['Alpha'].default_value = .18
    shader.inputs['Metallic'].default_value = .035
    shader.inputs['Roughness'].default_value = .12
    surfaces[glass] = surfaces.pop(panes)


def build(key, temp):
    uid, center, pitch, scale, hub = AIRCRAFT[key]
    src = ROOT / '参考模型/Sketchfab-中途岛' / (key+'.glb')
    with src.open('rb') as f:
        f.seek(12)
        length = int.from_bytes(f.read(4),'little')
        f.read(4)
        credit = json.loads(f.read(length))['asset']['extras']
    if not credit['source'].endswith(uid) or not credit['license'].startswith(('CC0-', 'CC-BY-')):
        raise ValueError('Unexpected source for '+key)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    originals = list(bpy.context.scene.objects)
    meshes = [o for o in originals if o.type=='MESH' and o.data.materials]
    matrix = np.array([[cos(pitch),0,sin(pitch)], [0,1,0], [-sin(pitch),0,cos(pitch)]])
    swap = np.eye(3) if key=='zero' else np.array([[0,-1,0],[1,0,0],[0,0,1]])
    groups = defaultdict(lambda:defaultdict(list))
    surfaces = ([], [])
    for i, obj in enumerate(meshes):
        points, faces, normals, uv = read_part(obj.evaluated_get(graph))
        points = (points@swap.T-center)@matrix.T*scale + [hub,0,0]
        normals = normals@swap.T@matrix.T
        mat = obj.data.materials[0]
        if key=='dauntless' and i in (2,3,4,7,8,11,12,13,20,21):
            finish_paint(mat, (.135,.202,.27))
        if key=='wildcat' and obj.parent.name=='Timon_Prof':
            mat = mat.copy()
            finish_paint(mat, (.084,.123,.174))
        if (key=='wildcat' and i==40) or (key=='dauntless' and i in (8,20)):
            surfaces[1].extend(faces+len(surfaces[0]))
            surfaces[0].extend(points)
        data = (points, faces, normals, uv)
        if key not in ('dauntless','wildcat') and points[:,0].min() < TAIL[key][0]:
            data = split_tail(*data, key)
        for name, ids in groups_for(key, obj.parent.name, i, data, hub):
            groups[name][mat].append((*data, ids))
    body = empty('GEO-'+key)
    for k,v in credit.items():
        body[k] = v
    body['changes'] = 'WW2 Fleet: level flight frame, moving parts, adapted paint, cockpit glazing and seated crew, optimized meshes and textures'
    prepare_canopy(key, groups['body'])
    if surfaces[0]:
        national_marks(body, key, surfaces)
    ex, ez, rx, rz = TAIL[key]
    pivots = {'Propeller':(hub,0,0), 'elevator':(ex,0,ez), 'rudder':(rx,0,rz), 'brakes':(.34,0,-.45)}
    assert {'Propeller','elevator','rudder','body'} <= groups.keys(), groups.keys()
    for name, by_material in groups.items():
        origin = np.array(pivots.get(name,(0,0,0)))
        node = body if name=='body' else empty(name, body, origin)
        if name in ('elevator','rudder','brakes'):
            node['part'] = name
            node['mode'] = 'turn' if name!='brakes' else 'hinge'
            node['travel'] = {'elevator':17,'rudder':19,'brakes':45}[name]
            node['axis'] = [0,1,0] if name=='rudder' else [0,0,-1]
            node['view'] = [-3,1.7,3] if name!='brakes' else [-4,3,5]
        for mat, pieces in by_material.items():
            material = mat
            if name=='Propeller':
                material = mat.copy()
                material.name = key+' | blade enamel '+mat.name
            obj, _ = rebuild('GEO-'+name+' '+mat.name, pieces, node, origin, material)
            if name=='Propeller':
                # Match the footprint of the fleet viewer's shared shutter disk.
                if key=='val':
                    obj.scale.x = .96
                radius = {'zero':1.65, 'dauntless':1.66, 'wildcat':1.215, 'val':1.64, 'devastator':1.672}[key]
                obj.scale.y = obj.scale.z = 1.49 / radius
    bpy.data.batch_remove(originals)
    add_aircrew(key, body)
    bpy.context.view_layer.update()
    raw = temp / 'rig.glb'
    bpy.ops.export_scene.gltf(filepath=str(raw), export_format='GLB', export_extras=True,
                              export_vertex_color='ACTIVE', export_animations=False, export_skins=False, export_cameras=False)
    packed = temp / (key+'.glb')
    subprocess.run(['npx','-y','gltfpack@1.3.0','-i',str(raw),'-o',str(packed),
                    '-cc','-kn','-km','-ke','-vp','16','-vt','14'],check=True)
    subprocess.run(['node','--input-type=module','-e',
                    "import {convertGlbTexturesToWebp} from './tools/blender/bocage/glb-textures.mjs';"
                    "convertGlbTexturesToWebp(process.argv[1],process.argv[1],1024);",
                    str(packed)], cwd=ROOT, check=True)
    print('FLEET',key,packed.stat().st_size,list(groups),flush=True)
    (ROOT/'runtime/fleet'/packed.name).write_bytes(packed.read_bytes())


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory:
        selected = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
        for key in selected or AIRCRAFT:
            build(key, Path(directory))
