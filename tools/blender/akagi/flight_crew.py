"""Seated Midway aircrew. Local X points forward and Z up, in metres."""
from functools import lru_cache
from math import cos, sin, pi, tau, radians

import bpy
import numpy as np
from mathutils import Matrix, Vector

from forms import MeshPart, box, loft, material, oval, pipe, rod
from scramble_crew import head_surface

# Seat by the helmet crown, not the aircraft origin. Rear observers look aft.
# X, crown height, head yaw relative to shoulders (degrees).
SEATS = {
    'zero': ((.65, .94, -10),),
    'wildcat': ((.39, 1.14, -16),),
    'val': ((1.38, .92, -8), (.35, .85, 23)),
    'dauntless': ((1.50, 1.08, -12), (-.06, 1.00, 30)),
    'devastator': ((1.53, 1.15, -7), (-.67, .86, 18)),
}

LEATHER = (.080, .038, .020)
BAND = (.042, .030, .022)
RUBBER = (.021, .019, .016)
METAL = (.49, .435, .33)
WEBBING = (.56, .48, .30)
SKIN = (.62, .308, .161)
FABRIC = 'Air | flight crew'


class Figure(MeshPart):
    """One primitive per person, with vertex colours shared across all views."""
    def __init__(self, role):
        super().__init__(bpy.context.collection, 'GEO-' + role)
        self.colours = []

    def geom(self, verts, faces, colour, smooth=False):
        super().geom(verts, faces, FABRIC, smooth)
        # Soft occlusion under the collar and down in the footwell. The
        # vertex tint stays with the figure even in instanced deck rows.
        for x, y, z in verts:
            factor = min(1, max(.45, 1 + z))
            if colour == SKIN and x > .086 and abs(y) < .025 and .095 < z < .106:
                self.colours.append((.40, .148, .090, 1))
            else:
                self.colours.append((*[value * factor for value in colour], 1))

    def finish(self):
        obj = super().finish()
        colours = obj.data.color_attributes.new(name='Uniform', type='BYTE_COLOR', domain='POINT')
        colours.data.foreach_set('color', np.asarray(self.colours, np.float32).ravel())
        obj.data.color_attributes.active_color = colours
        return obj


@lru_cache(maxsize=1)
def face_mesh():
    # The same CC0 HM08 head as the deck crew. Reduce it once for all aircraft.
    vertices, faces = head_surface()
    mesh = bpy.data.meshes.new('Head study')
    mesh.from_pydata(vertices, [], [tuple(reversed(f)) for f in faces])
    head = bpy.data.objects.new('Head study', mesh)
    bpy.context.collection.objects.link(head)
    head.modifiers.new('Cockpit distance', 'DECIMATE').ratio = .15
    small = head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    points = []
    for vertex in small.vertices:
        x, y, z = vertex.co
        t = min(1, max(0, (z - .172) / .065))
        points.append((x * (1 - .15*t) - .003*t, y * (1 - .13*t), z - .023*t))
    triangles = [tuple(f.vertices) for f in small.polygons]
    bpy.data.objects.remove(head, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return points, triangles


def sections(p, levels, colour, n=12):
    """Tailored horizontal sections (height, centre x/y, depth and width radii)."""
    loft(p, [[(x + a*cos(i*tau/n), y + b*sin(i*tau/n), z) for i in range(n)]
             for z, x, y, a, b in levels], colour, True)


def helmet(p, japanese, yaw):
    start = len(p.verts)
    p.geom(*face_mesh(), SKIN, True)
    cap = (.186, .084, .037) if japanese else (.64, .50, .28)
    welt = (.34, .183, .082) if japanese else (.40, .287, .145)
    levels = [(.17, .003, 0, .107, .094), (.204, .002, 0, .105, .094),
              (.239, -.004, 0, .088, .081), (.263, -.009, 0, .063, .057),
              (.277, -.010, 0, .033, .032), (.28, -.010, 0, .009, .008)]
    sections(p, levels, cap, 20)
    # A low nape, with the sides of the helmet cut away around the jaw.
    sections(p, [(.057, -.048, 0, .044, .064), (.10, -.032, 0, .069, .091),
                 (.148, -.025, 0, .085, .096), (.19, -.020, 0, .084, .090)], cap, 16)
    sections(p, [(.145, 0, 0, .111, .098), (.173, 0, 0, .110, .098)], BAND, 20)
    rod(p, (.109, -.019, .157), (.109, .019, .157), .006, METAL)
    for sign in (-1, 1):
        # Stitched crown panels and a chin strap down from the ear pad.
        seam = [(x + sign*a, 0, z) for z, x, _, a, b in levels]
        pipe(p, seam, .0022, welt, n=5)
        pipe(p, [(x, sign*b, z) for z, x, _, a, b in levels], .0022, welt, n=5)
        pipe(p, [(.013, sign*.083, .13), (.042, sign*.065, .075),
                 (.062, sign*.034, .054), (.062, 0, .051)], .008, LEATHER, n=6)
        oval(p, -.009, sign*.090, .131, .054, .023, .063, LEATHER, 12, 6)
        rod(p, (-.006, sign*.105, .132), (-.006, sign*.117, .132), .042, RUBBER, .039, 16)
        rod(p, (-.006, sign*.116, .132), (-.006, sign*.121, .132), .029, welt, .026, 14)
        rod(p, (-.006, sign*.119, .132), (-.006, sign*.123, .132), .019, BAND, n=12)
        # Separate smoked lenses seated in low, padded metal rims.
        lens = len(p.verts)
        oval(p, 0, 0, 0, .018, .045, .033, RUBBER, 16, 6)
        oval(p, .011, 0, 0, .011, .041, .029, METAL, 16, 6)
        oval(p, .015, 0, 0, .011, .038, .026, (.016, .053, .064), 16, 6)
        oval(p, .024, -.005, .009, .0014, .013, .002, (.40, .60, .62), 8, 4)
        angle = sign*.42
        rotate = Matrix.Rotation(angle, 3, 'Z')
        centre = Vector((.092, sign*.040, .155))
        p.verts[lens:] = [tuple(rotate @ Vector(v) + centre) for v in p.verts[lens:]]
    turn = Matrix.Rotation(radians(yaw), 3, 'Z')
    p.verts[start:] = [tuple(turn @ Vector(v)) for v in p.verts[start:]]


def seated(p, japanese, aft):
    cloth = (.22, .144, .072) if japanese else (.296, .283, .168)
    vest = (.72, .387, .065) if japanese else (.95, .595, .075)
    sections(p, [(-.53, -.04, 0, .12, .165), (-.34, -.04, 0, .119, .153),
                 (-.17, -.027, 0, .138, .187), (-.064, -.024, 0, .124, .205),
                 (-.012, -.020, 0, .10, .16), (.016, -.018, 0, .074, .089)], cloth)
    rod(p, (-.015, 0, -.023), (.005, 0, .101), .069, SKIN, .058, 12)
    oval(p, -.024, 0, .002, .112, .136, .05, WEBBING, 14, 6)
    oval(p, -.093, 0, -.017, .076, .175, .069, vest, 14, 6)
    for s in (-1, 1):
        # Seat, bent sleeves, gauntlet cuffs and a relaxed grip.
        rod(p, (-.048, s*.09, -.486), (.29, s*.122, -.456), .094, cloth, .073)
        wrist = (.225, s*.112, -.374) if aft else (.303, s*.073, -.221)
        elbow = (.018, s*.20, -.318)
        sections(p, [(-.369, .018, s*.20, .031, .029), (-.333, .017, s*.20, .063, .058),
                     (-.243, .004, s*.195, .066, .061), (-.228, -.002, s*.193, .060, .056),
                     (-.215, -.004, s*.19, .068, .063), (-.103, -.022, s*.17, .081, .072),
                     (-.052, -.024, s*.162, .078, .067), (-.017, -.025, s*.15, .047, .041)], cloth)
        rod(p, elbow, wrist, .063, cloth, .042)
        rod(p, Vector(elbow).lerp(Vector(wrist), .76), wrist, .053, LEATHER, .043)
        x, y, z = wrist
        oval(p, x+.036, y, z, .064, .041, .048, LEATHER, 10, 5)
        oval(p, x+.034, y-s*.033, z+.017, .037, .020, .022, BAND, 8, 4)
        # The collar and two rounded flotation panels wrap over the shoulders.
        sections(p, [(-.308, .089, s*.079, .039, .057), (-.235, .103, s*.085, .047, .072),
                     (-.103, .097, s*.092, .060, .077), (-.047, .038, s*.123, .099, .064),
                     (.016, -.008, s*.123, .096, .051), (.036, -.041, s*.119, .064, .034)], vest)
        # Turn the webbing over the crown of the shoulder without twisting it.
        strap = [(.128, .042, -.305), (.158, .074, -.18), (.157, .098, -.093),
                 (.146, .111, -.047), (.093, .123, .010), (.037, .127, .033),
                 (-.026, .127, .041), (-.081, .125, .034), (-.125, .12, .019),
                 (-.151, .114, -.019), (-.149, .111, -.050), (-.10, .104, -.110)]
        rings = []
        for i, (x, y, z) in enumerate(strap):
            dx, _, dz = (Vector(strap[min(i+1, len(strap)-1)]) - Vector(strap[max(i-1, 0)])).normalized()
            rings.append([(x+a*dz, s*y+b, z-a*dx) for a, b in
                          [(-.005,-.019), (.005,-.019), (.005,.019), (-.005,.019)]])
        loft(p, rings, WEBBING)
        box(p, .165, s*.082, -.147, .015, .052, .040, METAL)
        box(p, .174, s*.082, -.147, .006, .033, .023, BAND)


def add_aircrew(key, body):
    material(FABRIC, (1, 1, 1), rough=.72)
    japanese = key in ('zero', 'val')
    for index, (x, top, yaw) in enumerate(SEATS[key]):
        role = 'observer' if index else 'pilot'
        figure = Figure(role)
        seated(figure, japanese, index)
        helmet(figure, japanese, yaw)
        obj = figure.finish()
        obj.parent = body
        obj.location = (x, 0, top-.28)
        obj.rotation_euler.z = pi if index else 0
        obj['crewRole'] = role
