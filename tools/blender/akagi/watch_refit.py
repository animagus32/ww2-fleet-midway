"""Period exterior corrections applied to the native exhibit and standalone browser meshes."""
import math
import bpy
from mathutils import Matrix
import refit_aircraft as air
import fleet_exteriors as ships
import fleet_action
import refit_haruna
from fittings import side_galleries
from forms import MeshPart, material, sheet

def mottling(col):
    # Paint follows each station of the sloping shell. Boundaries are an interpretation of NH 96828.
    p=MeshPart(col,'hammann paint')
    inks=[material('MS12 | ocean grey',(.157,.197,.217),.80),
          material('MS12 | navy blue',(.073,.104,.132),.79)]
    s=ships.SIMS
    for side in (-1,1):
        for j in range(152):
            xa=s.length*(-.486+j*.973/152);xb=xa+s.length*.973/152
            def edge(x):
                a=.44+.19*math.sin(x*.34+.64*side)+.10*math.sin(x*.73+.4)+.10*math.cos(x*.177-1.2*side)
                return min(.93,max(.08,a))
            def pt(x,t):
                top=ships.sheer(s,x);w=ships.breadth(s,x);floor=.018*min(s.beam,2*w+1.3)
                z=floor+(top-floor)*t
                k=1-z/(top+.1) if t<1 else 0
                return ships.raked_x(s,x,k),side*(w*(.974+.026*t)+.019),z
            for ta,tb,ua,ub,ink in [(0,0,edge(xa),edge(xb),inks[1]),(edge(xa),edge(xb),1,1,inks[0])]:
                sheet(p,[pt(xa,ta),pt(xb,tb),pt(xb,ub),pt(xa,ua)],ink)
    return p.finish()

def freeze(s,key,objects,path):
    tab=bpy.data.scenes.new('Export '+key);bpy.context.window.scene=tab
    palette={}
    for original,matrix in objects:
        mesh=original.data.copy()
        for i,m in enumerate(list(mesh.materials)):
            if not m or not m.use_nodes:continue
            bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if not bs or not bs.inputs['Base Color'].is_linked:continue
            if m not in palette:
                clean=m.copy();shader=next(n for n in clean.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                clean.node_tree.links.remove(shader.inputs['Base Color'].links[0]);shader.inputs['Base Color'].default_value=m.diffuse_color
                palette[m]=clean
            mesh.materials[i]=palette[m]
        ob=bpy.data.objects.new(original.name+' display',mesh);tab.collection.objects.link(ob);ob.matrix_world=matrix
    bpy.ops.export_scene.gltf(filepath=str(path/(key+'.raw.glb')),export_format='GLB',use_active_scene=True,export_animations=False,
        export_cameras=False,export_lights=False,export_texcoords=False,export_skins=False)
    bpy.context.window.scene=s
    for ob in list(tab.objects):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.scenes.remove(tab)

def apply(s,col,path):
    for key,kind in [('wildcat','F4F-4'),('dauntless','SBD-3')]:
        result=air.airframe(col,kind)
        bodies=[o for o in s.objects if o!=result and o.type=='MESH' and o.name.startswith(kind) and 'prop' not in o.name.lower()]
        for o in bodies:o.data=result.data
        bpy.data.objects.remove(result,do_unlink=True)
        base=bodies[0];prop=next(c for c in base.children if 'prop' in c.name.lower())
        freeze(s,key,[(base,Matrix.Identity(4)),(prop,prop.matrix_basis.copy())],path)
    gallery=next(o for o in s.objects if o.name.startswith('16 • Sponsons'))
    part=MeshPart(col,'Aircraft carrier side galleries')
    side_galleries(part)
    draft=part.finish();gallery.data=draft.data;bpy.data.objects.remove(draft,do_unlink=True)
    freeze(s,'carrier_galleries',[(gallery,Matrix.Identity(4))],path)
    haruna=next(o for o in s.objects if o.name.startswith('Haruna •'))
    draft=refit_haruna.build(col);haruna.data=draft.data;bpy.data.objects.remove(draft,do_unlink=True)
    freeze(s,'haruna',[(haruna,Matrix.Identity(4))],path)
    ham=next(o for o in s.objects if o.name.startswith('USS Hammann •'))
    paint=mottling(col);paint.parent=ham;ham['Reference basis']='NH 96827 & NH 96828, January 1942. Approximate Measure 12 modified.'
    north=next(o for o in s.objects if o.name.startswith('USS Northampton •'))
    north['Reference basis']='NH 97808, April 1942. Aircraft handling area and deckhouse shoulders are distinct.'
    japanese=None
    for key,prefix,spec in [('arashi','Arashi •',ships.KAGERO),('nowaki','Nowaki •',ships.KAGERO),
                            ('northampton','USS Northampton •',ships.CRUISER),('hammann','USS Hammann •',ships.SIMS)]:
        base=next(o for o in s.objects if o.name.startswith(prefix))
        if key=='nowaki':
            base.data=japanese
        else:
            draft,_,tips=ships.build(col,spec);base.data=draft.data;bpy.data.objects.remove(draft,do_unlink=True)
            if key=='arashi':japanese=base.data
            if key=='hammann':
                fxcol=next(c for c in s.collection.children if c.name.startswith('22 |'))
                for ob in list(fxcol.objects):
                    if ob.parent==base and ob.name.startswith(('Muzzle |','Machine-gun burst |')):
                        bpy.data.objects.remove(ob,do_unlink=True)
                for frame in (775,778,781,791,794,797,803):
                    fleet_action.muzzle(fxcol,base,tips[0],-1.13,frame,False)
        children=[(o,o.matrix_basis.copy()) for o in base.children if o==paint or 'ensign' in o.name]
        freeze(s,key,[(base,Matrix.Identity(4))]+children,path)
    for prefix,reference in [('Arashi •','Arashi, December 1940 trials, Kure Maritime Museum album p.103.'),('Nowaki •','Nowaki, April 1941 trials, Kure Maritime Museum album p.104.')]:
        next(o for o in s.objects if o.name.startswith(prefix))['Reference basis']=reference

