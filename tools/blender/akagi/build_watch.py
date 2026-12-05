"""Add editable watch sections to the fleet film and export a shared web detail library.
blender -b akagi-1942-midway-fleet.blend -P build_watch.py -- /path/to/web-work
"""
import json
import math
from pathlib import Path
import random
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from forms import MeshPart, material, materials, box, oval, pipe, rod, sheet
from fleet_exteriors import KAGERO,SIMS,CRUISER,breadth,sheer
from refit_haruna import width as haruna_width,height as haruna_height
from ship import deckz
from sortie_life import bag
import watch_crew as cast
import watch_film
import watch_refit
import watch_atoll
import watch_portraits

# Deck-relative metres. Each group has its own command, supply and lookout activity.
LAYOUT={
 'carrier': [('signal',68,-11.5,145),('radio',66.5,-12,28),('look',73.2,-12.1,-72),('kneel',69.3,-12.5,-84),
  ('carry',63.7,-10.9,22),('hose',19.1,-12.2,163),('kneel',17.5,-12.1,-16),('radio',21.4,-11.9,181),
  ('carry',10.8,11.5,174),('signal',9.4,12,16),('look',6.3,12.7,72),('kneel',4.3,11.7,-56),
  ('carry',-61.6,-12.1,13),('radio',-66,-12.4,167),('kneel',-63.5,-12.1,68),('look',-75.5,-12.2,-64)],
 'haruna':[('signal',56,-8.15,-80),('radio',54.1,-8.5,9),('look',59.2,-9.6,-94),('kneel',56.8,-9.65,5),
  ('carry',51.6,-8.8,41),('hose',58,-7.4,18),('look',-56.6,8.4,125),('radio',-53.8,8.3,64),
  ('carry',-60.3,7.4,167),('kneel',-57.6,7.2,22),('look',88.4,-4.6,-40),('signal',86.7,-3,-45),
  ('look',38.46,10.64,80),('radio',36.1,9.7,156),('look',-33.69,10.63,113),('radio',-35.9,9.65,33)],
 'arashi':[('signal',33,-3.28,-40),('radio',31.6,-3.25,16),('look',34.3,-3.69,-66),('kneel',32.2,-2.53,-22),
  ('carry',14.2,3.65,26),('look',13,4.01,70),('radio',-35.1,-3.24,39),('hose',-36.5,-2.80,177)],
 'nowaki':[('look',35.2,3.3,53),('signal',32.6,3.5,90),('radio',31.1,3.42,8),('carry',29.8,3.35,-16),
  ('kneel',-37.3,-2.74,-50),('hose',-35.7,-3.00,163),('look',-39,-2.6,-86),('radio',15.2,-3.7,130)],
 'northampton':[('signal',55.7,-6.67,-70),('radio',54.2,-6.44,25),('look',57.5,-6.9,-94),('kneel',56,-5.65,1),
  ('carry',52.5,-6.81,11),('hose',-47.4,6.56,5),('kneel',-49.0,6.4,12),('radio',-50.1,6.4,50),
  ('look',70.0,4.1,69),('carry',67.9,4.30,-4),('radio',-68.2,-4.9,110),('look',-70.6,-4.25,-92)],
 'hammann':[('signal',35.0,-3.05,-55),('radio',33.3,-3.14,3),('kneel',34.1,-2.65,31),('look',36.7,-3.02,-69),
  ('hose',-37.1,2.86,6),('carry',-35.4,3.0,191),('radio',10.8,3.88,161),('look',12.3,4.06,77)]
}
STATIONS={'carrier':[(68,-11.5),(5.0,11.7)],'haruna':[(56,-8.15),(-56.6,8.4)],
    'arashi':[(33,-3.28)],'nowaki':[(32.6,3.5)],'northampton':[(55.7,-6.67),(-47.4,6.56)],'hammann':[(35,-3.05)]}
PREFIX={'carrier':'Deck • gentle','haruna':'Haruna •','arashi':'Arashi •','nowaki':'Nowaki •','northampton':'USS Northampton •','hammann':'USS Hammann •'}
CLASSES={'arashi':KAGERO,'nowaki':KAGERO,'hammann':SIMS,'northampton':CRUISER}

def floor_at(key,x,y):
    if key=='carrier':return deckz(x)+.030
    if key=='haruna':
        if -41<x<43 and abs(y)<11.80:
            return 10.32 if any((x-a)**2+(abs(y)-9.8)**2<2.19**2 for a in (-35,13.2,37.2)) else 8.81
        return haruna_height(x)
    return sheer(CLASSES[key],x)

def gear(col,name,root,seed):
    r=random.Random(seed);p=MeshPart(col,'kit_'+name);sacks=0
    for x,y in STATIONS[name]:
        sign=1 if y>0 else -1
        # Place staggered sacks on the outer edge of the station. Leave a passage inboard.
        rail_offset=1.67 if name in ('carrier','haruna','northampton') else .68
        count=5 if name in ('carrier','haruna') else 3
        sx=x+1.20;sy=y+rail_offset*sign
        for level in range(2):
            for k in range(count-level):
                xx=sx+(k-(count-level-1)*.5)*.662+r.uniform(-.031,.031)
                yy=sy+r.uniform(-.048,.048)
                if name in CLASSES:
                    narrow=min(breadth(CLASSES[name],xx+dx) for dx in (-.43,.43))
                    yy=sign*min(abs(yy),narrow*.976-.37)
                z=floor_at(name,xx,yy)+.19*level+.014
                bag(p,(xx,yy,z),r.uniform(-6,6),r.uniform(.67,.76),r.uniform(.39,.43),.205,
                    r.choice(('Sack | flax','Sack | damp base','Sack | sun bleached')),r.randrange(99999));sacks+=1
        # A coiled delivery hose and the worn stretcher box at the head of the station.
        cx=x-1.18;cy=y+.26*sign;z=floor_at(name,cx,cy)+.028
        coil=[]
        for k in range(122):
            a=k*.163;radius=.21+.0042*k
            coil.append((cx+radius*math.cos(a),cy+.61*radius*math.sin(a),z+.044))
        pipe(p,coil,.035,'Gear | scuffed hose',7)
        a=Vector(coil[-1]);b=a+Vector((.17,-.047,.005))
        rod(p,a,b,.049,'Brass',n=12)
        xx=x-2.65;yy=y+.14*sign;zz=floor_at(name,xx,yy)
        box(p,xx,yy,zz+.207,.78,.427,.41,'Watch | chalked wood')
        for off in (-.24,.24):
            box(p,xx+off,yy,zz+.418,.038,.44,.022,'Dress | leather')
            for side in (-1,1):box(p,xx+off,yy+side*.215,zz+.214,.038,.021,.395,'Dress | leather')
        for _ in range(55):
            xx=x+r.uniform(-3.6,3.3);yy=y+r.uniform(-.52,.51);zz=floor_at(name,xx,yy)+.017
            length=r.uniform(.065,.38);width=r.uniform(.004,.021)
            sheet(p,[(xx,yy,zz),(xx+length*.48,yy+width,zz),(xx+length,yy+r.uniform(-.015,.015),zz),(xx+length*.31,yy-width*.70,zz)],
                r.choice(('Watch | wet scuff','Watch | chalked wood')))
    if name=='haruna':
        # Open deck fittings occupy the established circular galleries in the original mesh.
        for xx,sign in ((37.2,1),(-35,1),(13.2,-1)):
            yy=sign*9.8;z=10.32
            # Seat the cradle on the existing rounded pedestal.
            box(p,xx,yy,z+1.12,.63,.54,.24,'Haruna | steel')
            for a in (-.17,.17):
                box(p,xx+a,yy,z+1.25,.16,.68,.19,'Haruna | shadow')
                rod(p,(xx+a,yy+sign*.23,z+1.28),(xx+a,yy+sign*1.33,z+1.76),.048,'Watch | faded iron',.030,10)
    if name!='carrier':
        # Thin, irregular runs are projected onto the actual hull under ports and near the waterline.
        half=111 if name=='haruna' else CLASSES[name].length*.5
        base=(.105,.139,.163) if name in ('northampton','hammann') else (.175,.205,.227)
        rust=material('Watch | streak '+name,tuple(.65*c+.35*d for c,d in zip(base,(.226,.114,.061))),.86)
        salt=material('Watch | salt '+name,tuple(.78*c+.22*d for c,d in zip(base,(.335,.347,.332))),.84)
        damp=material('Watch | tide '+name,tuple(.80*c for c in base),.75)
        for side in (-1,1):
            def surface(x,z):
                hit,pos,nrm,_=root.ray_cast(Vector((x,side*32,z)),Vector((0,-side,0)),distance=45)
                return (pos.x,pos.y+side*.018,pos.z) if hit else None
            for j in range(round(half*1.7)):
                x=r.uniform(-.91,.92)*half
                rail=haruna_height(x) if name=='haruna' else sheer(CLASSES[name],x)
                port=j%3==0
                if port:x=round(x/3)*3+(.27 if name!='haruna' else 0.)
                top=rail-(1.02 if name!='haruna' else 1.44) if port else r.uniform(.52,1.75)
                length=r.uniform(.28,1.36) if port else r.uniform(.13,.51)
                width=r.uniform(.018,.10) if port else r.uniform(.035,.26)
                sw=r.uniform(-.08,.08)
                pts=[surface(x+dx*width+sw*t,top-t*length) for dx,t in [(-.53,0),(.74,.01),(.44,.24),(.21,.65),(0,1),(-.22,.65),(-.31,.31)]]
                if all(pts):sheet(p,pts,rust if port else r.choice((damp,salt)))
    ob=p.finish();ob.parent=root;ob['Sandbags']=sacks;return ob

def library(path,items):
    scene=bpy.data.scenes.new('Browser detail library');previous=bpy.context.window.scene
    bpy.context.window.scene=scene
    # One matte vertex-colour material keeps scores of seamen inexpensive in a browser.
    web=bpy.data.materials.new('Watch paint');web.use_nodes=True
    nt=web.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value=.79;nt.links.new(nt.nodes.new('ShaderNodeVertexColor').outputs['Color'],bs.inputs['Base Color'])
    for label,mesh in items.items():
        mesh=mesh.copy();palette=np.array([m.diffuse_color[:] for m in mesh.materials],dtype='f')
        shade=mesh.color_attributes.new(name='Watch paint',type='BYTE_COLOR',domain='CORNER')
        mesh.color_attributes.active_color=shade
        idx=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',idx)
        counts=np.empty(len(idx),'i');mesh.polygons.foreach_get('loop_total',counts)
        colors=palette[idx].repeat(counts,axis=0)
        ground=mesh.color_attributes.get(watch_atoll.GROUND)
        if ground is not None:
            pigments=np.empty(len(ground.data)*4,'f')
            ground.data.foreach_get('color',pigments)
            corners=np.empty(len(mesh.loops),'i')
            mesh.loops.foreach_get('vertex_index',corners)
            colors*=pigments.reshape(-1,4)[corners]
        shade.data.foreach_set('color',np.ascontiguousarray(colors).ravel())
        mesh.materials.clear();mesh.materials.append(web)
        ob=bpy.data.objects.new('display__'+label,mesh);scene.collection.objects.link(ob)
    bpy.ops.export_scene.gltf(filepath=str(path/'watch.raw.glb'),export_format='GLB',use_active_scene=True,
         export_animations=False,export_texcoords=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_skins=False)
    bpy.context.window.scene=previous

def main():
    if Path(bpy.data.filepath).name!='akagi-1942-midway-fleet.blend':raise ValueError('Open the fleet film.')
    path=Path(sys.argv[sys.argv.index('--')+1]);path.mkdir(exist_ok=True,parents=True)
    s=bpy.data.scenes['Akagi • Midway | edited camera sequence'];bpy.context.window.scene=s;s.frame_set(1)
    materials.update({m.name.removesuffix('.001'):m for m in bpy.data.materials});materials.update({m.name:m for m in bpy.data.materials});cast.palette()
    drafts=bpy.data.collections.new('Watch prototypes');s.collection.children.link(drafts)
    masters={};lib={};manifest={}
    history=bpy.data.collections.new('25 | Midway shore and period finishes');s.collection.children.link(history)
    heads=watch_portraits.build(s,drafts,path)
    watch_refit.apply(s,history,path)
    shore=watch_atoll.build(history);lib['midway']=shore.data
    shore.location=watch_atoll.POSITION
    shore['Geography']='Sand, Eastern and Spit islands. Distance and landform compressed for display, June 1942.'
    camera=bpy.data.cameras.new('Midway atoll overview');cam=bpy.data.objects.new('Review • Midway atoll',camera)
    history.objects.link(cam);cam.parent=shore;cam.location=(80,-515,321)
    cam.rotation_euler=(Vector((0,10,0))-cam.location).to_track_quat('-Z','Y').to_euler();camera.lens=29;camera.clip_end=6000
    for name,roster in LAYOUT.items():
        root=next(o for o in s.objects if o.name.startswith(PREFIX[name]))
        col=bpy.data.collections.new('24 | Deck watch | '+name);s.collection.children.link(col)
        kit=gear(col,name,root,610+len(manifest));lib[kit.name]=kit.data
        manifest[name]=[]
        for i,(role,x,y,az) in enumerate(roster):
            faction='us' if name in ('hammann','northampton') else 'jp'
            label=f'{faction}_{role}'
            if label not in masters:
                body,arm=cast.build(drafts,role,faction=='us');masters[label]=(body,arm)
                lib[label]=body.data
                if arm:lib[label+'_arm']=arm.data
            body,arm=masters[label];h=floor_at(name,x,y)+.008
            sc=.973+((i*7+len(name))%11)*.006
            man=bpy.data.objects.new(f'{name} | {i+1:02d} {role}',body.data);col.objects.link(man);man.parent=root
            man.location=(x,y,h);man.rotation_euler.z=math.radians(az);man.scale=(sc,)*3;man['Station']=role
            anchor=(.138,0,1.03) if role=='kneel' else (.053,0,1.39)
            for part in ('senior' if role in ('radio','hose','look') else 'junior','eyes'):
                item=bpy.data.objects.new(man.name+' | '+part,heads[part]);col.objects.link(item);item.parent=man;item.location=anchor
            phase=(i*1.73+len(name))%6.28
            manifest[name].append(dict(role=label,x=x,y=y,z=h,heading=az,scale=sc,phase=round(phase,3)))
            if arm:
                limb=bpy.data.objects.new(man.name+' | signalling arm',arm.data);col.objects.link(limb);limb.parent=man;limb.location=cast.SHOULDER
                for f in range(1,961,8):
                    limb.rotation_euler.x=.25*math.sin(f*.038+phase);limb.keyframe_insert(data_path='rotation_euler',frame=f)
        print('STATION',name,len(roster),kit['Sandbags'],flush=True)
    for ob in list(drafts.objects):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(drafts)
    watch_film.finish(s,path)
    s['Watch roster']=json.dumps(manifest);s.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    args=sys.argv[sys.argv.index('--')+1:]
    output=Path(args[1]) if len(args)>1 else HERE/'akagi-1942-midway-watch.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    library(path,lib)
    (path/'watch.json').write_text(json.dumps(manifest,separators=(',',':')))
if __name__=='__main__':main()

