"""Apply packed, ship-registered PBR finishes to the editable fleet exhibit.
blender -b <gallery edition> -P surface_finish.py -- <map directory> <candidate.blend>
"""
from pathlib import Path
import json
import re
import sys
import bpy
import numpy as np

UV='Ship finish atlas'
MICRO='Ship finish grain'
PREFIX={'ship':'Deck • gentle','haruna':'Haruna •','arashi':'Arashi •','nowaki':'Nowaki •',
        'northampton':'USS Northampton •','hammann':'USS Hammann •','sub':'USS Nautilus SS-168',
        'yorktown':'USS Yorktown • CV-5'}
FABRIC=re.compile(r'^(Crew \| (worn ivory cotton|cotton welting|blue work twill|indigo neckerchief|charcoal serge)|'
                  r'Dress \| (faded khaki|cotton drill)|Drill • (blue serge|indigo fatigue|woven webbing|kapok olive)|'
                  r'Fleet \| (dungarees|chambray|kapok)|Sack \| (flax|sun bleached|damp base)|Linen screen|'
                  r'Gear \| canvas olive|CV5 Canvas|CV-5 detail \| (Washed canvas|Faded ticking|Ticking))')

def kind_for(name,kinds):
    name=re.sub(r'(\.\d{3})+$','',name)
    return next((k for k,prefixes in kinds.items() if name.startswith(tuple(prefixes))),None)

def texture(path):
    im=bpy.data.images.load(str(path),check_existing=False)
    im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED'
    im.pack()
    return im

def map_uv(mesh,matrix,spec,kinds,transverse=False):
    if mesh.uv_layers.get(UV):return
    length,beam,lo,hi=spec
    points=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',points.ravel())
    mat=np.asarray(matrix,dtype='f');points=points@mat[:3,:3].T+mat[:3,3]
    count=len(mesh.polygons)
    normals=np.empty((count,3),'f');mesh.polygons.foreach_get('normal',normals.ravel())
    normals=normals@np.linalg.inv(mat[:3,:3]);normals/=np.maximum(1e-10,np.linalg.norm(normals,axis=1,keepdims=True))
    lens=np.empty(count,'i');mesh.polygons.foreach_get('loop_total',lens)
    idx=np.empty(count,'i');mesh.polygons.foreach_get('material_index',idx)
    loop=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',loop)
    x,y,z=points[loop].T
    top=np.repeat((abs(normals[:,2])>.735),lens)
    end=np.repeat((abs(normals[:,0])>.79),lens)
    cat=np.array([{'wood':1,'mark':1,'deck':2,'funnel':3}.get(k,0) for k in kinds])[np.repeat(idx,lens)]
    top=(top|(cat==1)|(cat==2))&(cat!=3)
    # The skewed end projection prevents transverse vertical faces from reducing to a line.
    px=x+np.where(end&~top,y*.83,0);py=np.where(top,y,z)
    band=np.where(top,np.where(cat==1,3,2),(y>=0).astype('i'))
    vv=np.where(top,y/beam+.5,(z-lo)/(hi-lo))
    uv=np.column_stack((np.clip(px/length+.5,.0002,.9998),(band+np.clip(vv,.001,.999))/4)).astype('f')
    local=np.column_stack((px/np.where(cat==1,3.67,1.31),py/np.where(cat==1,.83,1.09))).astype('f')
    if transverse:
        wood=cat==1
        local[wood]=np.column_stack((py[wood]/3.67,px[wood]/.83))
    prev=mesh.uv_layers.active_index if mesh.uv_layers else None
    render_uv=next((v.name for v in mesh.uv_layers if v.active_render),None)
    for name,coords in [(UV,uv),(MICRO,local)]:
        layer=mesh.uv_layers.new(name=name,do_init=False);layer.uv.foreach_set('vector',coords.ravel())
    if prev is not None:mesh.uv_layers.active_index=prev
    if render_uv:mesh.uv_layers[render_uv].active_render=True

def paint_group(atlas,grain,name,kind):
    group=bpy.data.node_groups.new('Finish | '+name+' | '+kind,'ShaderNodeTree')
    for key,typ in [('Coating','NodeSocketColor'),('Roughness','NodeSocketFloat'),('Normal','NodeSocketVector')]:
        group.interface.new_socket(name=key,in_out='INPUT',socket_type=typ)
        group.interface.new_socket(name=key,in_out='OUTPUT',socket_type=typ)
    ns=group.nodes;link=group.links.new
    def node(typ,x,y,label=''):
        n=ns.new(typ);n.location=(x,y);n.label=label;return n
    src=node('NodeGroupInput',-780,300);out=node('NodeGroupOutput',630,220)
    def sample(image,uv,x,y):
        coord=node('ShaderNodeUVMap',x-210,y);coord.uv_map=uv
        n=node('ShaderNodeTexImage',x,y,image.name);n.image=image;n.extension='EXTEND' if uv==UV else 'REPEAT';link(coord.outputs['UV'],n.inputs['Vector'])
        return n
    macro=sample(atlas,UV,-530,0);micro=sample(grain,MICRO,-530,-340)
    channels=node('ShaderNodeSeparateColor',-270,-350);link(micro.outputs['Color'],channels.inputs[0])
    tooth=channels.outputs['Red' if kind in ('mark','wood') else 'Green']
    amp=.28 if kind in ('wood','mark') else .12
    def mathnode(op,x,y,a,b,c=None):
        n=node('ShaderNodeMath',x,y);n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:link(v,n.inputs[i])
        return n.outputs[0]
    scale=mathnode('MULTIPLY_ADD',-60,-305,tooth,2*amp,2-amp)
    m=node('ShaderNodeVectorMath',-48,150,'Paint ageing and timber wear');m.operation='MULTIPLY'
    link(src.outputs['Coating'],m.inputs[0]);link(macro.outputs['Color'],m.inputs[1])
    gain=node('ShaderNodeVectorMath',155,180);gain.operation='SCALE';link(m.outputs['Vector'],gain.inputs[0]);link(scale,gain.inputs['Scale'])
    link(gain.outputs['Vector'],out.inputs['Coating'])
    old=mathnode('MULTIPLY',120,-10,src.outputs['Roughness'],.14)
    rough=mathnode('MULTIPLY_ADD',340,-15,macro.outputs['Alpha'],.86,old);link(rough,out.inputs['Roughness'])
    bump=node('ShaderNodeBump',345,-260,'Timber pores / rolled paint tooth')
    link(tooth,bump.inputs['Height']);link(src.outputs['Normal'],bump.inputs['Normal'])
    bump.inputs['Distance'].default_value=.006 if kind in ('mark','wood') else .003
    bump.inputs['Strength'].default_value=.25;link(bump.outputs[0],out.inputs['Normal'])
    return group

def finished(original,group,key):
    mat=original.copy();mat.name=original.name+' | service '+key
    nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    node=nt.nodes.new('ShaderNodeGroup');node.node_tree=group;node.location=(bs.location.x-215,bs.location.y+360)
    for channel,port in [('Base Color','Coating'),('Roughness','Roughness'),('Normal','Normal')]:
        socket=bs.inputs[channel]
        if socket.is_linked:nt.links.new(socket.links[0].from_socket,node.inputs[port])
        elif channel=='Normal':
            geo=nt.nodes.new('ShaderNodeNewGeometry');geo.location=(node.location.x-220,node.location.y-195);nt.links.new(geo.outputs['Normal'],node.inputs[port])
        else:node.inputs[port].default_value=socket.default_value
        nt.links.new(node.outputs[port],socket)
    # Most of the visible surface is paint or timber, even where its substrate is steel.
    if not bs.inputs['Metallic'].is_linked:bs.inputs['Metallic'].default_value*=.25
    # Earlier wear masks used world Position and slid across animated hulls.
    for old in list(nt.nodes):
        if old.type!='NEW_GEOMETRY' or not old.outputs['Position'].is_linked:continue
        coords=nt.nodes.new('ShaderNodeTexCoord');coords.location=(old.location.x,old.location.y-170)
        for edge in list(old.outputs['Position'].links):nt.links.new(coords.outputs['Object'],edge.to_socket)
    return mat

def wear_fabric():
    count=0
    for mat in bpy.data.materials:
        if not mat.node_tree or not mat.users or not FABRIC.match(mat.name) or mat.get('Exhibit fabric wear'):
            continue
        tree=mat.node_tree
        shader=next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if shader is None:continue
        color,normal=shader.inputs['Base Color'],shader.inputs['Normal']
        coords=tree.nodes.new('ShaderNodeTexCoord')
        coords.location=(shader.location.x-920,shader.location.y-370)
        cloud=tree.nodes.new('ShaderNodeTexNoise')
        cloud.location=(coords.location.x+205,coords.location.y)
        cloud.inputs['Scale'].default_value=5.6
        cloud.inputs['Detail'].default_value=2.0
        tree.links.new(coords.outputs['Object'],cloud.inputs['Vector'])
        tint=tree.nodes.new('ShaderNodeMixRGB')
        tint.label='Dust and faded dye'
        tint.blend_type='MULTIPLY'
        tint.location=(shader.location.x-230,shader.location.y+160)
        tint.inputs[2].default_value=(.77,.74,.69,1)
        if color.is_linked:tree.links.new(color.links[0].from_socket,tint.inputs[1])
        else:tint.inputs[1].default_value=color.default_value
        tree.links.new(cloud.outputs['Fac'],tint.inputs[0])
        tree.links.new(tint.outputs[0],color)
        fiber=tree.nodes.new('ShaderNodeTexNoise')
        fiber.location=(cloud.location.x,cloud.location.y-285)
        fiber.inputs['Scale'].default_value=270
        fiber.inputs['Detail'].default_value=1
        tree.links.new(coords.outputs['Object'],fiber.inputs['Vector'])
        bump=tree.nodes.new('ShaderNodeBump')
        bump.label='Worn fabric tooth'
        bump.location=(tint.location.x,tint.location.y-255)
        bump.inputs['Distance'].default_value=.0015
        bump.inputs['Strength'].default_value=.23
        tree.links.new(fiber.outputs['Fac'],bump.inputs['Height'])
        if normal.is_linked:tree.links.new(normal.links[0].from_socket,bump.inputs['Normal'])
        tree.links.new(bump.outputs[0],normal)
        mat['Exhibit fabric wear']=True
        count+=1
    return count

def apply(scene,directory):
    meta=json.loads((directory/'surface.json').read_text())
    edition=scene.get('Surface edition',0)
    if edition>=2:
        # Allow a new paint pass on a delivered exhibit without stacking a second shader or UV set.
        for name in [*meta['files'].values(),'surface-grain.png']:
            image=bpy.data.images.get(name)
            if image is None:continue
            path=directory/name
            if image.packed_file and image.packed_file.data==path.read_bytes():continue
            updated=texture(path);image.user_remap(updated);bpy.data.images.remove(image);updated.name=name
    grain=bpy.data.images.get('surface-grain.png') or texture(directory/'surface-grain.png')
    keys=PREFIX if edition<2 else ('sub','yorktown') if edition==2 else ()
    for key in keys:
        if key not in meta['files']:continue
        prefix=PREFIX[key]
        root=next(o for o in scene.objects if o.name.startswith(prefix))
        if key=='ship':
            objects=[o for c in scene.collection.children if c.name.split('|')[0].strip() in ('01','02','03','04','05')
                     for o in c.objects if o.type=='MESH']
        else:
            objects=[root]+[o for o in root.children_recursive if o.type=='MESH' and
                            (key in ('sub','yorktown') or o.name.startswith('hammann paint'))]
        name=meta['files'][key]
        groups={};mats={};n=0;atlas=bpy.data.images.get(name) or texture(directory/name)
        for obj in objects:
            if obj.type!='MESH':continue
            originals=[slot.material for slot in obj.material_slots]
            kinds=[kind_for(m.name,meta['kinds']) if m and ' | service ' not in m.name else None for m in originals]
            if not any(kinds):continue
            map_uv(obj.data,root.matrix_world.inverted()@obj.matrix_world,meta['ships'][key],kinds,key=='yorktown')
            for i,(orig,kind) in enumerate(zip(originals,kinds)):
                if not kind:continue
                if kind not in groups:groups[kind]=paint_group(atlas,grain,key,kind)
                if orig not in mats:mats[orig]=finished(orig,groups[kind],key)
                slot=obj.material_slots[i];slot.link='OBJECT';slot.material=mats[orig]
            n+=1
        print('SURFACE',key,n,len(mats),flush=True)
    scene['Surface edition']=3 if 'yorktown' in meta['files'] else 2
    print('FABRIC',wear_fabric(),flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];scene=bpy.context.scene
    previous=scene.frame_current;scene.frame_set(1);apply(scene,Path(args[0]));scene.frame_set(previous)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()),compress=True)

