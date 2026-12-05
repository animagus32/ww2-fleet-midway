"""Replace the visible exterior meshes in a copy of the complete, animated Midway scene.

Open akagi-1942-midway-crew.blend and run this script in background Blender.
The existing object hierarchy, animation, and linked aircraft instances are retained.
"""
from math import cos, sin
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import refit_aircraft as air
import refit_haruna as ship
from forms import materials, MeshPart


def val_stance():
    # Front and tail wheels meet the deck in the original D3A object coordinate frame.
    xm,xt,zm,zt,rm,rt=1.07,-4.63,-1.50,-.62,.34,.19
    low,high=-.36,0
    for _ in range(32):
        a=(low+high)/2
        if -(xm-xt)*sin(a)+(zm-zt)*cos(a)>rm-rt:low=a
        else:high=a
    rot=Matrix.Rotation(a,4,'Y')
    contact=rot @ Vector((xm,0,zm))
    return Matrix.Translation((xm-contact.x,0,rm-contact.z)) @ rot


def run():
    source=Path(bpy.data.filepath)
    if source.name!='akagi-1942-midway-crew.blend':
        raise RuntimeError('Open akagi-1942-midway-crew.blend as the input')
    sc=bpy.context.scene
    originals=[o for o in sc.objects if o.type=='MESH']
    materials.update({m.name.removesuffix('.001'):m for m in bpy.data.materials})
    materials.update({m.name:m for m in bpy.data.materials})
    air.palette();ship.palette()
    drafts=bpy.data.collections.new('Draft mesh holders');sc.collection.children.link(drafts)
    def take(ob):
        mesh=ob.data;bpy.data.objects.remove(ob,do_unlink=True);return mesh
    for typ,s in air.SHAPES.items():
        body=take(air.airframe(drafts,typ))
        prop=MeshPart(drafts,typ+' | formed blades and hub');air.prop(prop,s,typ)
        prop_mesh=take(prop.finish())
        matrix=val_stance() if typ=='D3A1' else Matrix.Identity(4)
        if typ=='D3A1':body.transform(matrix)
        if typ=='A6M2':
            gear=MeshPart(drafts,typ+' | detailed extended undercarriage')
            air.gear(gear,s,False);gear_mesh=take(gear.finish())
        hub=matrix @ Vector((air.xat(s,.034),0,0))
        for o in originals:
            if not o.name.startswith(typ):continue
            name=o.name.lower()
            if 'prop' in name:
                o.data=prop_mesh;o.location=hub
                if typ=='D3A1':o.delta_rotation_euler.y=matrix.to_euler().y
            elif 'gear' in name or 'wheel hubs' in name:
                o.data=gear_mesh
            else:
                o.data=body
                if typ=='D3A1' and 'spotted aft' in name:
                    item=bpy.data.objects.new(o.name.split('|')[0].strip()+' | parked propeller',prop_mesh)
                    o.users_collection[0].objects.link(item);item.parent=o;item.location=hub
                    item.rotation_euler.y=matrix.to_euler().y
                    item.rotation_euler.x=int(o.name[5:7])*.82
        print('REFIT',typ,len(body.polygons),'faces',flush=True)
    bb=next(o for o in originals if o.name.startswith('Haruna •'))
    bb.data=take(ship.build(drafts))
    bpy.data.collections.remove(drafts)
    sc['Exterior revision']='Four modeled aircraft types; Haruna with twin funnels and open pagoda structure. Exterior display reconstruction.'
    for mesh in list(bpy.data.meshes):
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    sc.frame_set(125)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'akagi-1942-midway-refit.blend'),compress=True)


if __name__=='__main__':run()

