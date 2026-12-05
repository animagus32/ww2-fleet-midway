"""An editable moving swell field shared by every surface vignette."""
import json
import math
from pathlib import Path

import bpy
import numpy as np

from fleet_motion import curves, linear_channel
import foam_nodes as foam

WAVES = json.loads((Path(__file__).resolve().parents[1] / 'watch_viewer/swell.json').read_text())
SPANS = {'Deck • gentle': 192, 'USS Yorktown •': 183, 'Haruna •': 160,
         'USS Northampton •': 133, 'USS Hammann •': 81, 'Arashi •': 81, 'Nowaki •': 81}


def water_grid(sea, centres):
    def axis(values):
        # Near-field mesh around each film location, including distant US ships.
        points = set(range(-3600, 3601, 36)) | {-9000, -5000, 5000, 9000}
        for center in values:
            start = 6 * round(center / 6)
            points.update(range(start - 306, start + 307, 6))
        return np.array(sorted(points), dtype='f')

    x, y = np.meshgrid(axis([p.x for p in centres]), axis([p.y for p in centres]))
    xyz = np.stack((x, y, np.zeros_like(x)), axis=-1).reshape(-1, 3).astype('f')
    ny, nx = x.shape
    first = (np.arange(ny-1)[:,None]*nx+np.arange(nx-1)).ravel()
    faces = np.stack([first,first+1,first+nx+1,first+nx],axis=-1).astype('i')
    mesh = bpy.data.meshes.new('Pacific | fleet water and bow wave')
    mesh.vertices.add(len(xyz)); mesh.vertices.foreach_set('co',xyz.ravel())
    mesh.loops.add(faces.size); mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    mesh.update(calc_edges=True)
    uv = mesh.uv_layers.new(name='Wake projection')
    coords = (xyz[:,:2]+[415,160])/[640,320]
    uv.data.foreach_set('uv',coords[faces.ravel()].astype('f').ravel())
    mesh.materials.append(sea.data.materials[0])
    old = sea.data
    sea.data = mesh
    if old.users == 0:
        bpy.data.meshes.remove(old)


# Scale the common wash footprint to each hull, in the same ship coordinates as the viewer.
HULL_SCALES={'Deck • gentle':(1.,1.), 'USS Yorktown •':(1.055,1.05), 'Haruna •':(1.19,1.035),
             'USS Northampton •':(1.43,1.56), 'USS Hammann •':(2.46,2.86),
             'Arashi •':(2.20,2.92), 'Nowaki •':(2.20,2.92)}


def wave_modifier(sea, fps, ships, scales):
    g,inputs,outputs=foam.group('Pacific | travelling swell, breakers and ship wash','GeometryNodeTree',
                                 [('Geometry','Geometry')],[('Geometry','Geometry')])
    op=g.math
    clock=g.new('GeometryNodeInputSceneTime')
    position=g.new('GeometryNodeInputPosition').outputs[0]
    time=op('SUBTRACT',clock.outputs['Seconds'],1/fps)
    x,y,_=g.split(position)
    world=g.xyz(op('MULTIPLY_ADD',time,5.9,x),y)
    height=0.
    geo=inputs['Geometry']
    for i,w in enumerate(WAVES):
        kx,kz,phi=w['x'],w['z'],w['phase']
        along=g.vec('DOT_PRODUCT',world,(-kz,-kx,0))
        bend=op('SINE',op('MULTIPLY_ADD',along,.21,phi))
        orbital=op('MULTIPLY_ADD',time,-w['speed'],g.vec('DOT_PRODUCT',world,(kx,-kz,0)))
        phase=op('ADD',orbital,op('MULTIPLY_ADD',bend,1.15,phi))
        height=op('MULTIPLY_ADD',op('SINE',phase),w['amplitude'],height)
        if i in (1,2):
            # Keep continuous metres/phase across vertices. The material wraps
            # age per pixel, allowing narrow foam lips on a six-metre sea grid.
            store=g.new('GeometryNodeStoreNamedAttribute');store.data_type='FLOAT_VECTOR'
            store.domain='POINT';store.inputs['Name'].default_value=f'Pacific wind {i}'
            g.link(geo,store.inputs['Geometry'])
            v=g.xyz(op('DIVIDE',along,math.hypot(kx,kz)),phase,time)
            g.link(v,store.inputs['Value']);geo=store.outputs['Geometry']
    group=foam.wash_group(foam.packed_image('ship-wash.png'),True)
    lift=0.
    for ship,_ in ships:
        info=g.new('GeometryNodeObjectInfo');info.transform_space='RELATIVE'
        info.inputs['Object'].default_value=ship;info.label=ship.name
        rotate=g.new('ShaderNodeVectorRotate');rotate.rotation_type='EULER_XYZ';rotate.invert=True
        g.link(g.vec('SUBTRACT',position,info.outputs['Location']),rotate.inputs['Vector'])
        g.link(info.outputs['Rotation'],rotate.inputs['Rotation'])
        at=foam.wash_at(g,group,rotate.outputs['Vector'],time,scales[ship])
        lift=op('MAXIMUM',lift,at['Lift'])
    move=g.new('GeometryNodeSetPosition')
    g.link(geo,move.inputs['Geometry']);g.link(g.xyz(0,0,op('ADD',height,lift)),move.inputs['Offset'])
    g.link(move.outputs[0],outputs['Geometry']);foam.arrange(g.tree)
    sea.modifiers.new('Moving Pacific swells','NODES').node_group=g.tree


def height_at(x,y,t):
    return sum(w['amplitude']*math.sin(w['x']*x-w['z']*y-w['speed']*t+w['phase']+
               1.15*math.sin(.21*(-w['z']*x-w['x']*y)+w['phase'])) for w in WAVES)


def float_ships(scene, ships, fps, drafts):
    frames=[*range(scene.frame_start,scene.frame_end,6),scene.frame_end]
    for ship,span in ships:
        channels={(f.data_path,f.array_index):f for f in curves(ship)}
        def current(path,axis,f):
            curve=channels.get((path,axis))
            return curve.evaluate(f) if curve else getattr(ship,path)[axis]
        levels=[]; rolls=[]; pitches=[]
        draft=drafts.get(ship.name,ship.location.z)
        ship['Pacific reference draft']=draft
        for f in frames:
            t=(f-scene.frame_start)/fps
            x=current('location',0,f)+5.9*t;y=current('location',1,f)
            yaw=current('rotation_euler',2,f);c,s=math.cos(yaw),math.sin(yaw)
            def sample(a,b):return height_at(x-5.9*.38+c*a-s*b,y+s*a+c*b,t-.38)
            beam=span*.13
            fore,aft=sample(.38*span,0),sample(-.38*span,0)
            port,starboard=sample(0,.48*beam),sample(0,-.48*beam)
            levels.append((f,draft+.24*(fore+aft)+.21*(port+starboard)+.10*sample(0,0)))
            rolls.append((f,.63*(port-starboard)/(.96*beam)))
            pitches.append((f,-.83*(fore-aft)/(.76*span)))
        linear_channel(ship,'location',2,levels)
        linear_channel(ship,'rotation_euler',0,rolls)
        linear_channel(ship,'rotation_euler',1,pitches)
    spray=next(o for o in scene.objects if o.name.startswith('Broken crests'))
    linear_channel(spray,'location',2,[(f,height_at(112+5.9*(f-1)/fps,0,(f-1)/fps)) for f in frames])


def apply(scene, drafts=None):
    if scene.get("Pacific foam edition")==2:
        return
    scene.frame_set(scene.frame_start)
    fps=scene.render.fps/scene.render.fps_base
    sea=next(o for o in scene.objects if o.name.startswith('North Pacific •'))
    ships=[(next(o for o in sea.parent.children if o.name.startswith(prefix)),span)
           for prefix,span in SPANS.items()]
    previous=sea.modifiers.get('Moving Pacific swells')
    if previous:
        old=previous.node_group
        sea.modifiers.remove(previous)
        if not old.users:
            bpy.data.node_groups.remove(old)
    water_grid(sea,[ship.location for ship,_ in ships])
    scales={ship:next(scale for prefix,scale in HULL_SCALES.items() if ship.name.startswith(prefix)) for ship,_ in ships}
    wave_modifier(sea,fps,ships,scales)
    foam.surface(sea,ships,WAVES,scales)
    float_ships(scene,ships,fps,drafts or {})
    scene['Pacific foam edition']=2
    scene.frame_set(scene.frame_start)
