"""Apply this local refit to a copy of the existing exhibit. Run via Blender -b source.blend -P refit.py -- surface.json destination.blend scratch-dir."""
import json
import math
import re
import sys
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from forms import MeshPart, box, box_at_angle, materials, oval, rod
import fittings
import fleet_exteriors as fleet
import refit_haruna as haruna
import service_craft as craft
import yorktown as york
import surface_finish as finish
from ship import width, sheer
from watch_refit import freeze


def part():return MeshPart(None,'work')
def plain(name):return re.sub(r'(\.\d{3})+$','',name)
def source(fn,*args):
    p=part();fn(p,*args);return p


def match_block(points,old):
    """Match the original authored vertex block exactly; never erase by a loose bounding box."""
    a=np.array(old.verts,dtype='f')
    matches=np.flatnonzero(np.max(np.abs(points-a[0]),axis=1)<.00008)
    hits=[i for i in matches if i+len(a)<=len(points) and np.allclose(points[i:i+len(a)],a,atol=.00008,rtol=0)]
    if len(hits)!=1:raise ValueError(f'Expected one original part at {a[0]}, found {hits} ({len(a)} verts)')
    return range(hits[0],hits[0]+len(a))


def close_carrier(bm,mesh):
    # First pass of the original builder writes only the lower shell and weather deck.
    xs=sorted({v[0] for v in york.BEAM}|{x for x in range(-118,123,3)})
    n=(len(xs)-1)*21*4
    bm.verts.ensure_lookup_table()
    shell=list(bm.verts)[:n]
    # The original bow deck kept un-raked X coordinates while the sheer was raked.
    for offset in range(0,n,84):
        for v in shell[offset+80:offset+84]:
            v.co.x=york.stem_x(v.co.x,v.co.z)
    bmesh.ops.remove_doubles(bm,verts=shell,dist=.000015)
    shell=[v for v in shell if v.is_valid]
    points={tuple(round(a,4) for a in v.co):v for v in shell}
    slots={m.name:i for i,m in enumerate(mesh.materials)}
    def row(x):
        h=fleet.interp(york.FREEBOARD,x)
        dep=fleet.interp(((-120,-1.5),(-112,-4.6),(-87,-8.5),(-58,-8.65),(101,-8.65),(116,-8.20),(123.4,-7.42)),x)
        zs=[dep*(1-f) for f in (0,.24,.58,.80)]+[-.52,.04,.42,2.4,4.7,6.5,h]
        return [tuple(points[tuple(round(float(a),4) for a in np.float32([york.stem_x(x,z),sgn*york.hullw(x,z),z]))] for sgn in (-1,1)) for z in zs]
    rings=[row(x) for x in xs]
    for a,b in zip(rings,rings[1:]):
        f=bm.faces.new((a[0][0],a[0][1],b[0][1],b[0][0]))
        f.material_index=slots['CV5 Bottom']
    for side,ring in [(-1,rings[0]),(1,rings[-1])]:
        for j,(lo,hi) in enumerate(zip(ring,ring[1:])):
            f=bm.faces.new((lo[0],lo[1],hi[1],hi[0]));f.normal_update()
            if side<0:f.normal_flip()
            f.material_index=slots['CV5 '+('Bottom' if j<4 else ('Boot' if j==4 else 'Plating'))]
    primary={face for v in shell for face in v.link_faces}
    bmesh.ops.recalc_face_normals(bm,faces=list(primary))
    bad={e for v in shell for e in v.link_edges if not e.is_manifold or not e.is_contiguous}
    if bad:raise ValueError(f'Open or inconsistent carrier shell: {[(tuple(e.verts[0].co),len(e.link_faces)) for e in list(bad)[:8]]}')

    return len(xs)-1+20



def underside(bm,mesh,key):
    if key=='cvhull':return close_carrier(bm,mesh)
    restored=0
    for f in bm.faces:
        n=f.normal;c=f.calc_center_median();m=plain(mesh.materials[f.material_index].name)
        if m=='Haruna | bottom' and c.z<-.2 and n.z>0 and min(v.co.y for v in f.verts)<0<max(v.co.y for v in f.verts):
            f.normal_flip();restored+=1
        elif len(f.verts)>=10 and m in (fleet.STEEL,haruna.S) and abs(c.x)>35 and c.x*n.x<0 and min(v.co.z for v in f.verts)<0:
            f.normal_flip();restored+=1
        elif key=='casing' and len(f.verts)==4 and ((m=='Sub • weather deck' and n.z<-.5) or
                 (m in ('Sub • casing paint','Sub • flooded openings') and c.y*n.y<0 and abs(n.y)>.5)):
            f.normal_flip();restored+=1
        elif key=='fairwater' and len(f.verts)==4:
            outer=(m in ('Sub • fairwater','Sub • flooded openings') and c.y*n.y<0 and abs(n.y)>.5)
            inner=(m=='Sub • shadowed rebate' and c.y*n.y>0 and abs(n.y)>.65)
            top=(m in ('Sub • weather deck','Sub • worn upper edges') and n.z<-.7)
            end=(m=='Sub • fairwater' and abs(n.x)>.97 and abs(c.y)<.001 and c.x*n.x<0)
            if outer or inner or top or end:
                f.normal_flip();restored+=1
    if key=='sub':
        bm.verts.ensure_lookup_table()
        for x in (-56,55.4):
            edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co.x-x)<.00005 for v in e.verts)]
            if len(edges)!=64:raise ValueError(f'Unexpected Nautilus end at {x}: {len(edges)}')
            new=bmesh.ops.holes_fill(bm,edges=edges,sides=64)['faces']
            assert len(new)==1
            cap=new[0];cap.normal_update()
            if x*cap.normal.x<0:cap.normal_flip()
            cap.material_index=0;cap.smooth=False;restored+=1
    return restored


def replace(o,old,new,ship,meta,checks):
    o.data=o.data.copy()
    mesh=o.data;layers=[v.name for v in mesh.uv_layers]
    coords=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',coords.ravel())
    erase=set()
    for group in old:
        found=match_block(coords,group)
        assert erase.isdisjoint(found);erase.update(found)
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    selected=[bm.verts[i] for i in erase]
    if selected:bmesh.ops.delete(bm,geom=selected,context='VERTS')
    fixes=underside(bm,mesh,checks)
    slots={plain(m.name):i for i,m in enumerate(mesh.materials)}
    order=list(new.slots)
    for name in order:
        if name not in slots:
            slots[name]=len(mesh.materials)
            mesh.materials.append(materials[name])
    created=[bm.verts.new(v) for v in new.verts]
    if created:
        for indices,mid,soft in zip(new.faces,new.ids,new.smooth):
            face=bm.faces.new([created[i] for i in indices])
            face.material_index=slots[order[mid]];face.smooth=soft
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    for uv in (finish.UV,finish.MICRO):
        if mesh.uv_layers.get(uv):mesh.uv_layers.remove(mesh.uv_layers[uv])
    if finish.UV in layers:
        kinds=[finish.kind_for(m.name,meta['kinds']) for m in mesh.materials]
        finish.map_uv(mesh,Matrix.Identity(4),meta['ships'][ship],kinds)
    print('REFIT',o.name,'removed',len(erase),'added',len(new.verts),'hull faces',fixes,flush=True)
    return fixes


def loose_timber(p,x,y,h):
    for dy in (-.30,0,.30):box(p,x,y+dy,h+.067,4.55,.21,.07,'Timber • worn ash')
    for j in (-1,1):
        rod(p,(x-2.8,y+j*.34,h+.62),(x+2.6,y+j*.44,h+.64),.027,'Timber • worn ash')
        oval(p,x-2.55,y+j*.39,h+.63,.39,.105,.031,'Timber • worn ash',14,6)


def apply(scene,meta,scratch):
    def find(pre):return next(o for o in scene.objects if o.name.startswith(pre))
    materials.update({m.name:m for m in bpy.data.materials})
    craft.palette()
    names={};num=0
    for key,prefix in [('cvboats','CV-5 | open hangar, boat bays'),('cvhull','CV-5 | flared shell'),('sideboats','17 •'),('quarter','Quarterdeck •'),('haruna','Haruna •'),
                       ('arashi','Arashi •'),('nowaki','Nowaki •'),('northampton','USS Northampton •'),
                       ('hammann','USS Hammann •'),('sub','USS Nautilus SS-168'),('casing','Nautilus | Floodable casing'),('fairwater','Nautilus | April 1942 fairwater')]:
        o=find(prefix);old=[];new=part();ship=key;last=num
        if key in ('sideboats','quarter'):
            ship='ship'
            paints=(craft.PAINT_JP,craft.LINING,craft.TIMBER,'Pale steel','Canvas')
            def carrier(x,y,z,l,covered=False):
                old.append(source(fittings.launch,x,y,z,l,covered))
                craft.boat(new,(x,y,z),l,l*.25,-.29,.80,paints,covered)
            for sign in (-1,1):
                if key=='sideboats':
                    for x,l,covered in [(-78,10.4,False),(-65.5,10,True),(29,9.2,True)]:
                        y=sign*(width(x)+.8);z=10 if x<0 else 10.4
                        carrier(x,y,z,l,covered);num+=1
                        # Join the original offset davit fall to the two gunwales.
                        for t in (-.28,.28):
                            xx=x+t*l
                            for flank in (-1,1):
                                rod(new,(xx,y+.43*sign,z+.51),(xx,y+flank*l*.108,z+.48),.017,'Cable',n=6)
                    for x in (-113,-100):
                        carrier(x,sign*width(x)*.48,sheer(x)+1.02,8.6);num+=1
                else:
                    carrier(-110.35,sign*2.3,12.78,10.7);num+=1
                    for x in (-113,-100,-78):
                        y=sign*(width(x)*.48 if x<-80 else width(x)+.8)
                        old.append(source(loose_timber,x,y,sheer(x)+1.02 if x<-80 else 10))
        elif key=='cvboats':
            ship='yorktown'
            for sign in (-1,1):
                for x,scale in [(-79,1.27),(-63,1.40),(6,1.04),(18,1.02)]:
                    y=sign*(min(york.hullw(x,8.5),11.9)-.21)
                    old.append(source(york.boats,x,y,9.21,scale))
                    l=7.58*scale;w=2.02*scale;d=.66*scale
                    pt=(x,y,9.21+.24*scale)
                    craft.boat(new,pt,l,w,0,d,(craft.PAINT_US,craft.LINING,craft.TIMBER,'CV5 Frame grey','CV5 Canvas'),x in (-63,18))
                    craft.rack(new,*pt,l,w,0,d,9.20,'CV5 Frame grey',craft.TIMBER)
                    craft.davits(new,pt,l,w,0,d,9.20,'CV5 Vertical blue','CV5 Frame grey','CV5 Dark line',craft.TIMBER)
                    for t in (-.245,.245):
                        xx=x+t*l
                        box_at_angle(new,(xx,y-sign*1.47,8.76),(xx,y+sign*w*.49,9.20),.19,.15,'CV5 Shadow steel')
                    num+=1
        elif key=='cvhull':ship='yorktown'
        elif key=='haruna':
            old.append(source(haruna.boats))
            for x,y,l,w in [(-19,8.2,10.4,2.77),(-19,-8.2,10.4,2.77),(-3,9.5,8.7,2.42),(-3,-9.5,8.7,2.42)]:
                pt=(x,y,10.85)
                craft.boat(new,pt,l,w,-.43,.78,(craft.PAINT_JP,craft.LINING,craft.TIMBER,haruna.E,'Haruna | canvas'))
                craft.rack(new,*pt,l,w,-.43,.78,8.78,haruna.S,haruna.W)
                craft.davits(new,pt,l,w,-.43,.78,8.78,haruna.U,haruna.E,haruna.D,haruna.W);num+=1
        elif key in ('arashi','nowaki','hammann','northampton'):
            jp=key in ('arashi','nowaki');cr=key=='northampton'
            s=fleet.KAGERO if jp else (fleet.CRUISER if cr else fleet.SIMS)
            zmid=s.aft+(6.20+.16 if cr else -.20+1.59+.16)
            x=-8 if cr else (1.25 if jp else -1.2)
            l,w=(9.1,2.02) if cr else (6.5,1.61)
            for sign in (-1,1):
                y=sign*(5.45 if cr else s.beam*.373);z=zmid+.78;pt=(x,y,z)
                old.append(source(fleet.boat,s,*pt,l,w))
                craft.boat(new,pt,l,w,-.48,.73,(craft.PAINT_JP if jp else craft.PAINT_US,craft.LINING,craft.TIMBER,fleet.EDGE,'Haruna | canvas'))
                # Destroyer boats are outboard of the deckhouse; the cradle lands on the lower deck.
                craft.rack(new,*pt,l,w,-.48,.73,zmid if cr else s.aft,s.house,'Haruna | lifeboat')
                craft.davits(new,pt,l,w,-.48,.73,zmid,s.house,fleet.EDGE,fleet.DARK,'Haruna | lifeboat');num+=1
            if not cr:
                stations=[(.09,zmid),(-16.25,s.aft)] if jp else [(-9.5,s.aft+.1),(-16.5,s.aft+.1)]
                for i,(xx,zz) in enumerate(stations):
                    old.append(source(fleet.bank,s,xx,zz))
                    # Different stationary display poses within clear deck space. No working mechanism.
                    ang={'arashi':(0,1.52),'nowaki':(math.pi,-.52),'hammann':(-1.43,math.pi+.43)}[key][i]
                    # The after Sims mount now clears the forward edge of its after deckhouse.
                    pos=xx
                    if i==1 and key=='hammann':pos=-13.00
                    if i==1 and key=='nowaki':pos=-15.15
                    craft.display_bank(new,s,pos,zz if jp else s.aft,ang,jp)
        elif key in ('casing','fairwater'):ship='sub'
        fixes=replace(o,old,new,ship,meta,key)
        o['Service craft refit']=1
        names[key]=o.name
        freeze(scene,key,[(o,Matrix.Identity(4))],scratch)
        print('COUNT',key,num-last,flush=True)
    assert num==32,num
    (scratch/'nodes.json').write_text(json.dumps(names,ensure_ascii=False))
    scene['Service craft refit']=1
    scene['Rebuilt ship boats']=num

if __name__=='__main__':
    maps,output,temp=sys.argv[sys.argv.index('--')+1:]
    scene=bpy.context.scene
    if scene.get('Service craft refit'):raise ValueError('Already refitted')
    apply(scene,json.loads(Path(maps).read_text()),Path(temp))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(output).resolve()),compress=True)

