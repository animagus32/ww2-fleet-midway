"""Rebuild the Midway moving parts against the published metre-scale miniatures."""
from pathlib import Path
from collections import defaultdict
from math import sin, cos, pi
import json
import subprocess
import struct
import sys
import tempfile
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(HERE))
from native_preview import animate_parts
sys.path.insert(0, str(HERE.parent / 'akagi'))
from forms import MeshPart, box, rod, loft, pipe, material, materials
sys.path.insert(0,str(HERE.parent/'akagi/fleet-detail-refit'))
import submarine
import midway_submarine as hullform
import cv5_island
from refit_aircraft import SHAPES, xat, foil_point, canopy_point
from fleet_action import TBD

PLANES = dict(wildcat=SHAPES['F4F-4'], zero=SHAPES['A6M2'], val=SHAPES['D3A1'],
              dauntless=SHAPES['SBD-3'], devastator=TBD)
# Anchor positions use the local keel and stern profile of each miniature.
STERNS = dict(arashi=(-55.6,-3.0,2.35), nowaki=(-55.6,-3.0,2.35),
              hammann=(-49.4,-3.15,2.4), northampton=(-85.7,-4.6,3.65), haruna=(-108.76,-7.20,4.20))
# Clear the full swept disk against the tapered bottom at these published-mesh stations.
SCREW_CENTRES={
    'arashi':[(-52.17,3.55,-3.25)],'nowaki':[(-52.17,3.55,-3.25)],
    'hammann':[(-46.38,3.63,-3.40)],'northampton':[(-81.61,5.90,-5.57),(-74.68,8.12,-4.99)],
    'haruna':[(-103.70,7.62,-7.00),(-96.56,9.34,-7.68)],
}
# Sketchfab airframes carry their own joints. The legacy triangle cuts are
# valid only for aircraft with separate layers in the selected catalogue.
CATALOG = json.loads((ROOT/'runtime/fleet/catalog.json').read_text())
MODELS = ['sub','ship','yorktown',*STERNS,*(key for key in PLANES if key in CATALOG['articulation'])]
# Coordinates are taken from the original deck outlines. Both middle bays clear the parked wheels.
LIFTS = {'ship': (4,0,20.48,12.75,13.05), 'yorktown': (-24.7,-2.4,16.70,14.33,13.43)}
OUTPUT = ROOT / 'runtime/fleet/exhibit/articulation'


def axis_spec(key, axis, span, mode='turn', offset=None):
    """Store glTF (Y-up) vectors as extras; Blender does not convert custom properties."""
    x,y,z = Vector(axis).normalized()
    return dict(part=key, axis=[x,z,-y], travel=span, mode=mode, view=offset or [5,3,6])


def rig(obj, pivot, spec):
    from mathutils import Matrix
    obj.data.transform(Matrix.Translation(-Vector(pivot)))
    obj.location = pivot
    for key,value in spec.items():
        obj[key] = value
    return obj


def half(poly, axis, boundary, greater):
    """Clip a face and interpolate its original split normals."""
    result = []
    for a,b in zip(poly[-1:]+poly[:-1],poly):
        da,db = (a[axis]-boundary)*greater,(b[axis]-boundary)*greater
        if (da<0)!=(db<0):
            result.append(a+(b-a)*(da/(da-db)))
        if db>=0:
            result.append(b)
    return result


class Layer:
    def __init__(self, scene, key):
        self.col = scene.collection
        self.key = key
        self.parts = {}
        self.geometry = defaultdict(lambda: defaultdict(list))
        self.cuts = {}

    def define(self, name, pivot, key, axis, travel, mode='turn', view=None):
        self.parts[name]=(pivot,axis_spec(key,axis,travel,mode,view))
        return name

    def carve(self, src, faces, row, name, bounds, accept=None):
        """Move the intersection with a box; return crossing faces' outer portions to the fixed skin."""
        mask = ~self.removed
        for axis,lo,hi in bounds:
            mask &= (faces[:,:,axis].max(1)>lo+1e-6)&(faces[:,:,axis].min(1)<hi-1e-6)
        if accept is not None:
            mask &= accept
        for i in np.flatnonzero(mask):
            poly=list(src[self.indices[i]])
            outer=[]
            for axis,lo,hi in bounds:
                for edge,sign in [(lo,1),(hi,-1)]:
                    if not poly:break
                    if all((v[axis]-edge)*sign>=0 for v in poly):continue
                    clipped=half(poly,axis,edge,-sign)
                    if len(clipped)>=3:outer.append(clipped)
                    poly=half(poly,axis,edge,sign)
            if len(poly)<3:continue
            self.removed[i]=True
            self.geometry[name][row['name']].append(poly)
            self.geometry['Fixed margins'][row['name']].extend(outer)

    def whole(self,src,row,name,mask):
        use=mask&~self.removed
        self.geometry[name][row['name']].extend(src[self.indices[use]])
        self.removed |= use

    def read(self,folder):
        for row in json.loads((folder/'meshes.json').read_text()):
            key,mat=row['key'],row['name']
            src=np.fromfile(folder/(key+'.v'),np.float32).reshape(-1,8)
            self.indices=np.fromfile(folder/(key+'.i'),np.uint32).reshape(-1,3)
            self.removed=np.zeros(len(self.indices),dtype=bool)
            if mat not in materials:
                material(mat,row['color'],row['rough'],row['metal'])
            if row.get('image') and not materials[mat].node_tree.nodes.get('Archive paint'):
                image=bpy.data.images.load(str(folder/row['image']),check_existing=True)
                image.pack()
                tree=materials[mat].node_tree
                texture=tree.nodes.new('ShaderNodeTexImage')
                texture.name='Archive paint';texture.image=image
                shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
                if min(row['color'])<.999:
                    tint=tree.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY'
                    tint.inputs[0].default_value=1
                    tint.inputs[2].default_value=(*row['color'],1)
                    tree.links.new(texture.outputs['Color'],tint.inputs[1])
                    tree.links.new(tint.outputs[0],shader.inputs['Base Color'])
                else:
                    tree.links.new(texture.outputs['Color'],shader.inputs['Base Color'])
            if self.key in STERNS and mat=='Haruna | bottom':
                self.bottom=BVHTree.FromPolygons(src[:,:3].tolist(),self.indices.tolist(),all_triangles=True)
            faces=src[self.indices,:3]
            if self.key=='sub':self.submarine(src,faces,row)
            elif self.key in PLANES:self.aircraft(src,faces,row)
            elif self.key in ('ship','yorktown'):self.carrier(src,faces,row)
            if self.removed.any():
                # Run-lengths address triangles in the immutable original GLB.
                changes=np.diff(np.r_[False,self.removed,False].astype(int))
                self.cuts[key]=[len(self.indices),np.flatnonzero(changes).tolist()]
        self.finish()

    def submarine(self,src,faces,row):
        mat=row['name']
        center=faces.mean(1)
        x,y,z=center.T
        for side in (-1,1):
            if 'bronze' in mat:
                name=self.define('Screw '+str(side),(-54.75,side*2.548,-1.193),'screws',(side,0,0),360,'spin',[-7,2,6])
                shaft_end=src.copy()
                shaft_end[:,:3]+=(-1.65,side*.028,.027)
                self.whole(shaft_end,row,name,y*side>0)
        for i,(px,py) in enumerate([(1.18,.19),(-.58,.12)]):
            name=self.define('Optical head '+str(i),(px,py,11.92),'scope',(0,0,-1),1.12,'linear',[4,2,4])
            mask=(faces[:,:,2].min(1)>11.90)&(np.abs(x-px)<.32)&(np.abs(y-py)<.34)
            self.whole(src,row,name,mask)
        if 'casing paint' in mat:
            name=self.define('Stern rudder',(-56.43,0,-.65),'rudder',(0,0,1),22,view=[-11,3,10])
            self.whole(src,row,name,(x<-52)&(np.abs(faces[:,:,1]).max(1)<.16))
        if 'casing paint' in mat or 'edge metal' in mat:
            for px,pz,key in [(-44.8,0,'aftPlanes'),(41.8,.53,'bowPlanes')]:
                name=self.define(key,(px-2.28,0,pz),key,(0,1,0),17,view=[-8,3,10])
                self.whole(src,row,name,(np.abs(x-px)<4.1)&(np.abs(y)>1.8)&(np.abs(faces[:,:,2]-pz).max(1)<.29))

    def aircraft(self,src,faces,row):
        s=PLANES[self.key]
        # Place the hinge across the inboard and outboard foil, excluding the tail cone.
        top=.11 if self.key=='devastator' else .17
        hinge=foil_point(s,s.tail,s.tailspan,top,.12,.48,.69,tail=True)[0]
        for side in (-1,1):
            name=self.define('Elevator '+str(side),(hinge,side*.29,top+.04),'elevator',(0,1,0),17,view=[-3,1.6,3])
            low,high=sorted((side*.27,side*(s.tailspan+.02)))
            self.carve(src,faces,row,name,[(0,-12,hinge),(1,low,high),(2,top-.085,top+.22)])
        fin_x=xat(s,s.fin[2][1]+.64*(s.fin[2][2]-s.fin[2][1]))
        name=self.define('Tail rudder',(fin_x,0,.43),'rudder',(0,0,1),19,view=[-3.1,1.8,3.1])
        self.carve(src,faces,row,name,[(0,-12,fin_x),(1,-.09,.09),(2,.40,3.1)])
        if self.key=='dauntless':
            c=faces.mean(1)
            if 'Brake lacquer' in row['name'] or 'muted red lip' in row['name']:
                self.whole(src,row,'Discarded surfaces',np.ones(len(faces),dtype=bool))
            elif 'Pacific blue grey' in row['name']:
                # The rolled outer rail shared its paint primitive with the wing.
                yy=np.abs(c[:,1])
                span=np.linspace(.95,4.80,121)
                hinge=[foil_point(s,s.wing,s.span/2,s.root,s.tip_rise,y/(s.span/2),.73) for y in span]
                xx,_,zz=np.asarray(hinge).T
                self.whole(src,row,'Discarded surfaces',(yy>.93)&(yy<4.82)&
                    (np.abs(c[:,0]-np.interp(yy,span,xx)+.29)<.028)&
                    (np.abs(c[:,2]-np.interp(yy,span,zz)-.429)<.028))

    def brakes(self,fixed):
        # Each section uses a straight hinge spanning its own portion of the tapered wing.
        # Draft the flush face against the actual foil before articulating it.
        s=PLANES[self.key]
        def wing(y,u):
            return Vector(foil_point(s,s.wing,s.span/2,s.root,s.tip_rise,y/(s.span/2),u))
        skin=next(name for name in materials if name.removeprefix('Web ')==s.paint)
        red=next(name for name in materials if name.removeprefix('Web ')=='Brake lacquer')
        for side in (-1,1):
            for index,(lo,hi) in enumerate(zip((.95,2.24,3.53),(2.24,3.53,4.80))):
                a,b=wing(lo,.73),wing(hi,.73)
                a.z+=.033;b.z+=.033
                def point(v,w,depth=0):
                    hinge=a.lerp(b,v)
                    x=hinge.x-w*.473
                    edge=wing(hinge.y,0).x
                    u=(edge-x)/(edge-wing(hinge.y,1).x)
                    crown=wing(hinge.y,u).z+.033
                    return (x,side*hinge.y,max(crown,hinge.z-.042*w)+depth)
                panel=MeshPart(self.col,'Perforated brake '+str(side)+' '+str(index))
                def face(verts,shade,reverse=False):
                    order=(0,1,2,3) if (side>0)!=reverse else (3,2,1,0)
                    panel.geom(verts,[order],shade)
                for cell in range(8):
                    for row in range(3):
                        inside=[];outside=[]
                        for j in range(12):
                            ang=j*pi/6;xx,yy=cos(ang),sin(ang);m=max(abs(xx),abs(yy))
                            inside.append(((cell+.5+.35*xx)/8,(row+.5+.35*yy)/3))
                            outside.append(((cell+.5+.5*xx/m)/8,(row+.5+.5*yy/m)/3))
                        for j in range(12):
                            k=(j+1)%12
                            ring=[inside[j],outside[j],outside[k],inside[k]]
                            face([point(*uv) for uv in ring],skin)
                            face([point(*uv,-.012) for uv in ring],red,True)
                            face([point(*inside[j]),point(*inside[k]),point(*inside[k],-.012),
                                  point(*inside[j],-.012)],red)
                pipe(panel,[point(i/12,1) for i in range(13)],.009,skin,n=6)
                for v0 in (.012,.97):
                    rod(fixed,point(v0,0),point(v0+.018,0),.026,'Sub • shaft housing',n=10)
                pivot=(a.x,side*a.y,a.z)
                rig(panel.finish(),pivot,axis_spec('brakes',(side*(b.x-a.x),b.y-a.y,side*(b.z-a.z)),53,
                        'deploy',[-3.6,1.9,2.3]))

    def carrier(self,src,faces,row):
        x,y,z,l,w=LIFTS[self.key]
        footprint=[(0,x-l/2,x+l/2),(1,y-w/2,y+w/2)]
        view=[-11,14,-17] if self.key=='yorktown' else [17,14,15]
        name=self.define('Midships lift',(x,y,z),'lift',(0,0,-1),3.25,'linear',view)
        self.carve(src,faces,row,name,[*footprint,(2,z-.78,z+.20)])
        self.carve(src,faces,row,'Discarded surfaces',[*footprint,(2,z-4.80,z-.78)])


    def finish(self):
        for name,by_material in self.geometry.items():
            if name=='Discarded surfaces':continue
            vertices=[]; normals=[]; uvs=[]; faces=[]; ids=[]; slots=[]
            for mat,polys in by_material.items():
                if not polys:continue
                slots.append(materials[mat])
                for poly in polys:
                    if len(poly)<3:continue
                    for k in range(1,len(poly)-1):
                        tri=[poly[0],poly[k],poly[k+1]]
                        coords=[v[:3] for v in tri]
                        if np.linalg.norm(np.cross(coords[1]-coords[0],coords[2]-coords[0]))<1e-10:continue
                        start=len(vertices)
                        vertices.extend(coords);normals.extend(tuple(Vector(v[3:6]).normalized()) for v in tri)
                        uvs.extend(v[6:8] for v in tri)
                        faces.append((start,start+1,start+2));ids.append(len(slots)-1)
            if not faces or (self.key=='sub' and name=='Stern rudder'):continue
            mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces)
            if any(m.node_tree.nodes.get('Archive paint') for m in slots):
                uv=mesh.uv_layers.new()
                uv.uv.foreach_set('vector',np.asarray(uvs,dtype=np.float32).ravel())
            for m in slots:mesh.materials.append(m)
            mesh.polygons.foreach_set('material_index',ids);mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
            mesh.normals_split_custom_set_from_vertices(normals)
            obj=bpy.data.objects.new(name,mesh);self.col.objects.link(obj)
            if name in self.parts:rig(obj,*self.parts[name])

    def add_reference_body(self,folder):
        """Keep the matching fixed skin in the native project, after exporting the small web layer."""
        col=bpy.data.collections.new(self.key+' | fixed original surfaces')
        self.col.children.link(col)
        for row in json.loads((folder/'meshes.json').read_text()):
            key=row['key']
            src=np.fromfile(folder/(key+'.v'),np.float32).reshape(-1,8)
            faces=np.fromfile(folder/(key+'.i'),np.uint32).reshape(-1,3)
            keep=np.ones(len(faces),dtype=bool)
            edges=self.cuts.get(key,(0,[]))[1]
            for a,b in zip(edges[::2],edges[1::2]):keep[a:b]=False
            faces=faces[keep]
            if not len(faces):continue
            mesh=bpy.data.meshes.new(row['name'])
            mesh.vertices.add(len(src));mesh.vertices.foreach_set('co',src[:,:3].ravel())
            mesh.loops.add(faces.size);mesh.loops.foreach_set('vertex_index',faces.ravel().astype(np.int32))
            mesh.polygons.add(len(faces));mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype=np.int32))
            mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
            mesh.materials.append(materials[row['name']])
            mesh.update(calc_edges=True)
            mesh.normals_split_custom_set_from_vertices(src[:,3:6].tolist())
            if row.get('image'):
                uv=mesh.uv_layers.new()
                uv.uv.foreach_set('vector',src[faces.ravel(),6:8].ravel())
            obj=bpy.data.objects.new(row['name'],mesh);col.objects.link(obj)

    def fittings(self):
        p=MeshPart(self.col,'Fixed bearings and edges')
        if self.key in PLANES:
            frame=PLANES[self.key]
            stations=(.16,.33,.50,.66,.83) if self.key in ('val','dauntless','devastator') else (.20,.43,.73)
            # A narrow recessed gasket runs either side of each painted canopy bow.
            for t in stations:
                strip=[]
                for i in range(17):
                    x,y,z=canopy_point(frame,t,pi*i/16)
                    strip.extend([(x-.030,y,z+.004),(x+.030,y,z+.004)])
                p.geom(strip,[(j,j+1,j+3,j+2) for j in range(0,32,2)],'Canopy gasket',True)
            if self.key=='dauntless':self.brakes(p)
        elif self.key in STERNS:
            x,z,h=STERNS[self.key]
            metal='Sub • shaft housing';paint='Immersed blade'
            rod(p,(x,0,z-.18*h),(x,0,z+h*.87),.12*h,metal,n=20)
            for level in (.10,.24):
                rod(p,(x,0,z+h*level),(x,0,z+h*(level+.07)),.15*h,paint,n=20)
            # Axle centres follow the available fairing clearance on each miniature.
            for side in (-1,1):
                for index,(cx,across,cz) in enumerate(SCREW_CENTRES[self.key]):
                    cy=side*across
                    def landing(sx,sy):
                        for factor in (1,.95,.87,.76,.62,.5):
                            hit,*_=self.bottom.ray_cast((sx,sy*factor,-20),(0,0,1),30)
                            if hit is not None:return (hit.x,hit.y,hit.z+.06)
                        raise ValueError('Missing shaft landing on '+self.key)
                    shaft_end=landing(cx+2.9*h,cy*.78)
                    rod(p,(cx+.15*h,cy,cz),shaft_end,.063*h,metal,.085*h,n=14)
                    rod(p,(cx+.18*h,cy,cz),(cx+.52*h,cy*.99,cz+.035*h),.144*h,paint,.115*h,n=16)
                    for dy in (-.31,.20):
                        rod(p,(cx+.43*h,cy,cz),landing(cx+1.08*h,cy+side*dy*h),.060*h,paint,.083*h,n=10)
                    screw=MeshPart(self.col,'Screw '+str(side)+' '+str(index))
                    rod(screw,(cx-.24*h,cy,cz),(cx+.17*h,cy,cz),.035*h,'Weathered bronze',.13*h,n=18)
                    for j in range(3):
                        a=j*2*pi/3+index*.22
                        rows=[]
                        for r,sweep,width,depth in [(.11,0,.063,.025),(.24,.09,.15,.025),
                                (.40,.20,.175,.022),(.50,.34,.13,.015),(.54,.45,.03,.008)]:
                            rows.append([(cx+h*(du+sg*width*.30),cy+h*(r*cos(a+side*sweep)-sg*width*sin(a)),
                                cz+h*(r*sin(a+side*sweep)+sg*width*cos(a)))
                                for sg,du in [(1,0),(.2,depth),(-1,0),(-.2,-depth)]])
                        loft(screw,rows,'Weathered bronze',True)
                    rig(screw.finish(),(cx,cy,cz),axis_spec('screws',(side,0,0),360,'spin',[-2.9*h,1.15*h,3.7*h]))
            blade=MeshPart(self.col,'Balanced stern rudder')
            sections=[]
            for level,nose,tail,thickness in [(-.60,-.06,-.76,.023),(-.51,.10,-.94,.053),
                    (-.27,.22,-1.09,.080),(.05,.23,-1.08,.081),(.22,.16,-.88,.063)]:
                sections.append([(x+(nose+u*(tail-nose))*h,v*thickness*h,z+level*h)
                    for u,v in [(0,0),(.10,-.74),(.32,-1),(.68,-.57),(1,0),(.68,.57),(.32,1),(.10,.74)]])
            loft(blade,sections,'Haruna | bottom',True)
            rig(blade.finish(),(x,0,z),axis_spec('rudder',(0,0,1),22,offset=[-2.4*h,.35*h,2.9*h]))
        elif self.key in ('ship','yorktown'):
            x,yc,z,l,w=LIFTS[self.key]
            for s in (-1,1):
                box(p,x,yc+s*(w/2+.075),z-2.43,l+.21,.15,4.64,'Lift well')
                box(p,x+s*(l/2+.075),yc,z-2.43,.15,w,4.64,'Lift well')
                for y in (-w*.36,w*.36):
                    box(p,x+s*(l/2-.07),yc+y,z-2.44,.14,.19,4.69,'Lift guide')
            box(p,x,yc,z-4.85,l,w,.22,'Lift well')
            beam=MeshPart(self.col,'Lift underside')
            box(beam,x,yc,z-.43,l-.19,w-.19,.67,'Lift guide')
            rig(beam.finish(),(x,yc,z),self.parts['Midships lift'][1])
        elif self.key=='sub':
            # The rising free-flooding bow joins the rounded shell under the deck edge.
            stations=sorted({32.,38.,44.,46.,51.,52.,54.3,55.4,55.6,56.1,*range(33,56)})
            for side in (-1,1):
                rows=[]
                for x in stations:
                    upper=Vector(hullform.casing_side(x,side,0))
                    _,w,h=hullform.skin(min(x,55.4),.50)
                    taper=max(0,min(1,(56.1-x)/.7))
                    rake=2.32*(max(0,x-50.4)/5.7)**2
                    lower=Vector((x-rake,side*w*.98*taper,h*taper+1.75*(1-taper)))
                    chine=upper.lerp(lower,.55)
                    chine.y+=side*.06*min(1,abs(chine.y))
                    rows.append([upper,chine,lower])
                for a,b in zip(rows,rows[1:]):
                    for j in (0,1):
                        face=[a[j],b[j],b[j+1],a[j+1]]
                        p.geom(face,[(0,1,2,3) if side>0 else (3,2,1,0)],'Web Sub • casing paint',True)
            cap=[hullform.casing_side(56.1,s,z) for s,z in [(-1,0),(1,0),(1,1),(-1,1)]]
            p.geom(cap,[(0,1,2,3)],'Web Sub • casing paint')
            # Rolled brows above the four forward openings cast a short, continuous shadow.
            for side in (-1,1):
                brow=[]
                for x,h,w in [(3.82,9.46,1.84),(4.84,9.43,1.78),(6.12,9.31,1.58),(7.12,9.21,1.31)]:
                    brow.append((x,side*(w+.02),h))
                pipe(p,brow,.036,'Web Sub • worn upper edges',n=9)
                for x,w,h in [(3.98,1.85,9.08),(4.83,1.76,8.99),(5.67,1.63,8.92),(6.51,1.46,8.81)]:
                    rod(p,(x,side*w,h-.03),(x+.41,side*(w-.05),h-.03),.033,'Web Sub • edge metal',n=7)
                for x,y in [(-3.74,2.23),(-3.16,2.23)]:
                    if side<0:
                        for z in (5.45,6.86,8.37):
                            rod(p,(x,-y,z),(x,-1.90,z+.025),.040,'Web Sub • edge metal',n=7)
            # Lenticular blade sections taper into the leading edge and heel.
            blade=MeshPart(self.col,'Streamlined stern rudder')
            sections=[]
            for z,leading,trailing,thick in [(-4.05,-54.9,-56.3,.08),(-3.65,-54.3,-56.95,.12),
                    (-2.30,-54.76,-58.66,.16),(-.70,-56.36,-59.08,.18),(.32,-55.85,-58.72,.17),
                    (2.13,-55.4,-57.87,.11),(2.31,-55.82,-56.61,.07)]:
                sections.append([(leading+(trailing-leading)*u,thick*v,z)
                    for u,v in [(0,0),(.08,.64),(.27,1),(.63,.64),(.98,.15),(1,0),
                                (.98,-.15),(.63,-.64),(.27,-1),(.08,-.64)]])
            loft(blade,sections,'Web Sub • casing paint',True)
            rig(blade.finish(),*self.parts['Stern rudder'])
            for side in (-1,1):
                rod(p,(-53.10,side*2.52,-1.22),(-54.75,side*2.548,-1.193),.166,'Web Sub • mast steel',.15,n=18)
                for level in (-.95,-.50):
                    rod(p,(-55.35,side*.16,level),(-56.43,side*.245,level),.080,'Web Sub • casing paint',.067,n=12)
            rod(p,(-56.43,0,-1.03),(-56.43,0,-.40),.081,'Sub • shaft housing',n=16)
            for i,(x,y,h) in enumerate([(1.18,.19,13.78),(-.58,.12,13.14)]):
                head=MeshPart(self.col,'Optical glass and sealing ring '+str(i))
                box(head,x+.181,y,h-.19,.017,.14,.088,'Optical glass')
                box(head,x+.17,y,h-.098,.13,.20,.025,'Sub • shaft housing')
                rod(head,(x,y,h-.42),(x,y,h-.36),.213,'Sub • shaft housing',.205,n=28)
                rig(head.finish(),*self.parts['Optical head '+str(i)])
                for j in range(8):
                    angle=2*pi*j/8
                    bx,by=x+.219*cos(angle),y+.219*sin(angle)
                    rod(p,(bx,by,11.929),(bx,by,11.952),.018,'Sub • shaft housing',n=6)
                rod(p,(x,y,11.82),(x,y,11.94),.253,'Sub • shaft housing',.235,n=32)
            for x,z in [(39.52,.53),(-47.08,0)]:
                for s in (-1,1):
                    rod(p,(x,s*1.66,z),(x,s*2.24,z),.19,'Sub • shaft housing',.15,n=20)
        if p.faces:p.finish()


def retain_colour_factors(raw,folder):
    # Blender previews the texture × paint nodes correctly. Its glTF exporter
    # can omit the constant multiplier on that node graph, washing out the lift.
    rows={row['name']:row['color'] for row in json.loads((folder/'meshes.json').read_text()) if row.get('image')}
    data=raw.read_bytes()
    size=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+size])
    for mat in doc.get('materials',[]):
        pbr=mat['pbrMetallicRoughness']
        if mat['name'] in rows and 'baseColorTexture' in pbr:
            pbr['baseColorFactor']=[*rows[mat['name']],1]
    chunk=json.dumps(doc,separators=(',',':')).encode()
    chunk+=b' '*(-len(chunk)%4)
    binary=data[20+size:]
    raw.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(chunk)+len(binary),len(chunk),b'JSON')+chunk+binary)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material('Canopy gasket',(.044,.050,.048),.77,.015)
    material('Optical glass',(.022,.081,.09),.12,.22)
    material('Lift well',(.062,.071,.073),.80,.10)
    material('Lift guide',(.168,.177,.163),.46,.42)
    material('Sub • shaft housing',(.12,.145,.137),.39,.49)
    material('Weathered bronze',(.244,.162,.071),.43,.58)
    material('Immersed blade',(.115,.077,.062),.53,.15)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    pack=sys.argv[sys.argv.index('--')+1]
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        subprocess.run(['node',HERE/'read_meshes.mjs',work,*MODELS],check=True)
        for key in MODELS:
            scene=bpy.data.scenes.new(key)
            bpy.context.window.scene=scene
            layer=Layer(scene,key);layer.read(work/key);layer.fittings()
            marker=bpy.data.objects.new('Part register',None);scene.collection.objects.link(marker)
            marker['cuts']=json.dumps(layer.cuts,separators=(',',':'))
            raw=work/(key+'.glb')
            bpy.ops.export_scene.gltf(filepath=str(raw),use_active_scene=True,export_extras=True,export_animations=False)
            retain_colour_factors(raw,work/key)
            subprocess.run([pack,'-i',raw,'-o',OUTPUT/raw.name,'-cc','-kn','-km','-ke','-vp','18','-vt','16','-vn','12'],check=True)
            layer.add_reference_body(work/key)
        # Export the static detail layer using the same palette as the submarine.
        # The original procedural material otherwise exports white when its colour isn't baked.
        scene=bpy.data.scenes.new('Submarine deck fittings')
        bpy.context.window.scene=scene
        for row in json.loads((work/'sub'/'meshes.json').read_text()):
            name=row['name'].removeprefix('Web ')
            material(name,row['color'],row['rough'],row['metal'])
        static=MeshPart(scene.collection,'Timber ends, lifelines and bridge fittings')
        submarine.deck_ends(static);submarine.rail_ends(static);submarine.deck_and_bridge_fittings(static)
        static.finish()
        raw=work/'deck-fittings.glb'
        bpy.ops.export_scene.gltf(filepath=str(raw),use_active_scene=True,export_animations=False)
        subprocess.run([pack,'-i',raw,'-o',OUTPUT.parent.parent/'detail_sub.glb','-cc','-km','-vp','19','-vn','12'],check=True)
        raw=work/'island.glb'
        cv5_island.export(raw)
        subprocess.run([pack,'-i',raw,'-o',OUTPUT.parent/'detail_yorktown_island.glb','-cc','-km','-vp','19','-vn','12'],check=True)
    # The same fixed fittings are visible inside the editable submarine scene.
    bpy.data.scenes['sub'].collection.objects.link(static.col.objects.get(static.name))
    for key in MODELS:
        animate_parts(bpy.data.scenes[key])
    bpy.context.window.scene=bpy.data.scenes['sub']
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance=141
            area.spaces.active.region_3d.view_location=(0,0,3)
            area.spaces.active.region_3d.view_rotation=Vector((65,-108,26)).to_track_quat('Z','Y')
            area.spaces.active.shading.color_type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'midway-moving-parts.blend'),compress=True)


if __name__=='__main__':main()
