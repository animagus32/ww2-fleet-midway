"""Mesh drafting primitives. X points towards the bow, Y to port; units are metres."""
import math
import random
from collections import defaultdict
import bpy
from mathutils import Vector

rng = random.Random(194204)
sections = {}
materials = {}
parts = {}


def collection(scene, name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    sections[name] = col
    return col


def material(name, color, rough=.6, metal=0, grain=None):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    if grain:
        coord = tree.nodes.new('ShaderNodeTexCoord')
        # All drafted vertices use scene metres in their local coordinates.
        mapping = tree.nodes.new('ShaderNodeVectorMath')
        mapping.operation = 'MULTIPLY'
        mapping.inputs[1].default_value = grain
        tree.links.new(coord.outputs['Object'], mapping.inputs[0])
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1
        noise.inputs['Detail'].default_value = 3
        tree.links.new(mapping.outputs[0], noise.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        for el, k in zip(ramp.color_ramp.elements, [.64, 1.28]):
            el.color = (*(min(1,c*k) for c in color), 1)
        tree.links.new(noise.outputs['Fac'], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], shader.inputs['Base Color'])
    materials[name] = mat
    return name


class MeshPart:
    def __init__(self, col, name):
        self.col, self.name = col, name
        self.verts, self.faces, self.ids, self.smooth = [], [], [], []
        self.slots = {}

    def geom(self, verts, faces, mat, smooth=False):
        offset = len(self.verts)
        self.verts.extend(verts)
        index = self.slots.setdefault(mat, len(self.slots))
        for face in faces:
            self.faces.append(tuple(offset+i for i in face))
            self.ids.append(index)
            self.smooth.append(smooth)

    def finish(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        for mat in self.slots:
            mesh.materials.append(materials[mat])
        mesh.polygons.foreach_set('material_index', self.ids)
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        mesh.update()
        ob = bpy.data.objects.new(self.name, mesh)
        self.col.objects.link(ob)
        return ob


def part(col, name):
    k = (col.name, name)
    if k not in parts:
        parts[k] = MeshPart(col, name)
    return parts[k]


def sheet(p, pts, mat):
    p.geom(pts, [tuple(range(len(pts)))], mat)


def loft(p, rings, mat, smooth=False, caps=True):
    n, count = len(rings[0]), len(rings)
    faces = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i)
             for j in range(count-1) for i in range(n)]
    if caps:
        faces.extend([tuple(reversed(range(n))), tuple(range((count-1)*n,count*n))])
    p.geom([pt for ring in rings for pt in ring], faces, mat, smooth)


def slab(p, xy, z, top, mat):
    loft(p, [[(x,y,h) for x,y in xy] for h in (z,top)], mat)


def box(p, x,y,z, dx,dy,dz, mat):
    a,b = dx/2,dy/2
    slab(p, [(x-a,y-b),(x+a,y-b),(x+a,y+b),(x-a,y+b)],z-dz/2,z+dz/2,mat)


def rod(p, a,b, r,mat, r2=None,n=8):
    a,b = Vector(a),Vector(b)
    axis = (b-a).normalized()
    if axis.length == 0:
        return
    u = axis.cross(Vector((0,0,1)) if abs(axis.z)<.95 else Vector((0,1,0))).normalized()
    v = axis.cross(u)
    ring = [u*math.cos(i*math.tau/n) + v*math.sin(i*math.tau/n) for i in range(n)]
    loft(p, [[tuple(pt+ray*rad) for ray in ring] for pt,rad in ((a,r),(b,r if r2 is None else r2))],mat,True)


def pipe(p, pts, r, mat, n=7):
    for a,b in zip(pts,pts[1:]):
        rod(p,a,b,r,mat,n=n)


def oval(p, x,y,z, ax,ay,az, mat, n=16, layers=8):
    rings=[]
    for j in range(layers+1):
        ang = (-.498+.996*j/layers)*math.pi
        rings.append([(x+ax*math.cos(ang)*math.cos(i*math.tau/n),
                       y+ay*math.cos(ang)*math.sin(i*math.tau/n),z+az*math.sin(ang)) for i in range(n)])
    loft(p,rings,mat,True)


def rail(p, pts, height=1, spacing=2.0):
    for a,b in zip(pts,pts[1:]):
        a,b = Vector(a),Vector(b)
        count = max(1,math.ceil((b-a).length/spacing))
        for i in range(count+1):
            c=a.lerp(b,i/count)
            rod(p,c,c+Vector((0,0,height)),.043,'Stanchion',n=5)
        for h,r in ((height,.044),(height*.52,.027)):
            d=Vector((0,0,h))
            rod(p,a+d,b+d,r,'Stanchion',n=5)


def interp(points, x):
    if x<=points[0][0]:
        return points[0][1]
    for (a,v),(b,w) in zip(points,points[1:]):
        if x<=b:
            return v+(w-v)*(x-a)/(b-a)
    return points[-1][1]


def clipped(x,y,l,w,cut):
    a,b=l/2,w/2
    return [(x+u,y+v) for u,v in [(-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),
            (a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut)]]


def box_at_angle(p, a,b, width,height,mat):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    across=axis.cross(Vector((0,0,1))).normalized()*width/2
    up=across.normalized().cross(axis)*height/2
    loft(p,[[tuple(pt+u*across+v*up) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]] for pt in (b,a)],mat)
