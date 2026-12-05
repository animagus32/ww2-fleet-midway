"""Use the project's UV-mapped MakeHuman heads and eyes for the watch crews."""
from pathlib import Path
import bpy
import numpy as np
from crew_detail_head import face, eyes

def build(scene,drafts,path):
    result={}
    web=bpy.data.scenes.new('Textured head export')
    for idx,make in [('junior',lambda:face(drafts,1)),('senior',lambda:face(drafts,-1)),('eyes',lambda:eyes(drafts))]:
        ob=make();deps=bpy.context.evaluated_depsgraph_get()
        orig=bpy.data.meshes.new_from_object(ob.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        result[idx]=orig
        mesh=orig.copy()
        mat=bpy.data.materials.new('Watch portrait '+idx);mat.use_nodes=True
        nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Roughness'].default_value=.82 if idx!='eyes' else .24
        tex=nt.nodes.new('ShaderNodeTexImage')
        # The cropped, attributed UV textures are stored with the modeling sources.
        tex.image=bpy.data.images.load(str(Path(__file__).with_name('crew-iris.jpg' if idx=='eyes' else 'crew-face-albedo.jpg')),check_existing=True)
        tex.image.pack()
        nt.links.new(tex.outputs['Color'],bs.inputs['Base Color']);mesh.materials.clear();mesh.materials.append(mat)
        if idx!='eyes':
            n=len(mesh.vertices);a=np.zeros(n,'f');b=np.zeros(n,'f');br=np.zeros(n,'f');lp=np.zeros(n,'f')
            mesh.attributes['Hairline'].data.foreach_get('value',a)
            mesh.attributes['Beard shadow'].data.foreach_get('value',b)
            if 'Eyebrow' in mesh.attributes:
                mesh.attributes['Eyebrow'].data.foreach_get('value',br)
            if 'Lip tint' in mesh.attributes:
                mesh.attributes['Lip tint'].data.foreach_get('value',lp)
            # Warm sun-weathered Pacific tone + dark hair + feathered eyebrows + natural lip shade
            color=np.ones((n,4),'f')
            color[:,:3]*=np.array([.96,.92,.88])
            color[:,:3]*=1-lp[:,None]*np.array([.04,.16,.18])
            color[:,:3]*=1-b[:,None]*np.array([.58,.52,.46])
            hair_mask=np.maximum(a,br*0.90)
            color[:,:3]*=1-hair_mask[:,None]*np.array([.89,.87,.84])
            attr=mesh.color_attributes.new(name='Hair and beard',type='BYTE_COLOR',domain='POINT');attr.data.foreach_set('color',color.ravel());mesh.color_attributes.active_color=attr
        item=bpy.data.objects.new('portrait__'+idx,mesh);web.collection.objects.link(item)
    bpy.context.window.scene=web
    bpy.ops.export_scene.gltf(filepath=str(path/'portrait.raw.glb'),export_format='GLB',use_active_scene=True,export_animations=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False)
    bpy.context.window.scene=scene
    return result

