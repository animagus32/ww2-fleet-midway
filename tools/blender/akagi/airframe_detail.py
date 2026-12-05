"""Small, airframe-local exterior fittings for the Wildcat, Zero and Val."""
from math import cos, pi, sin, sqrt, tau

import bpy

from forms import MeshPart, loft, material, materials, oval, pipe, rod
from refit_aircraft import SHAPES, foil_point, fuse_at, fuse_section, xat


PANEL = 'Aircraft detail | painted joints'
EDGE = 'Aircraft detail | rubbed edges'
RECESS = 'Aircraft detail | recess'


def detail_materials():
    for name, rgb, roughness, metal in (
        (PANEL, (.073, .080, .076), .62, .20),
        (EDGE, (.23, .245, .228), .46, .38),
        (RECESS, (.019, .024, .021), .86, .08),
        ('Aircraft detail | blue gray', (.125, .174, .205), .52, .15),
        ('Aircraft detail | olive gray', (.445, .420, .326), .60, .14),
        ('Aircraft detail | cowl lacquer', (.050, .057, .057), .43, .23),
    ):
        existing = bpy.data.materials.get(name)
        if existing:
            materials[name] = existing
        else:
            material(name, rgb, roughness, metal)


def cowl_at(shape, station, ratio, angle):
    return (xat(shape, station), shape.width * ratio * cos(angle),
            shape.height * ratio * .97 * sin(angle))


def cowl_flaps(part, shape, paint, count, start, end):
    """Shallow trailing lips interrupted at the flap boundaries."""
    for index in range(count):
        low = start + (end - start) * index / count
        high = start + (end - start) * (index + 1) / count
        arcs = [low + .028 + (high - low - .056) * j / 6 for j in range(7)]
        rows = [[cowl_at(shape, t, ratio, angle) for angle in arcs]
                for t, ratio in ((shape.cowl-.023, 1.044), (shape.cowl-.010, 1.028),
                                 (shape.cowl+.004, 1.010), (shape.cowl+.008, .975))]
        part.geom([point for row in rows for point in row],
                  [(j*7+k, (j+1)*7+k, (j+1)*7+k+1, j*7+k+1)
                   for j in range(3) for k in range(6)], paint, True)
        pipe(part, rows[-2], .006, PANEL, 5)

    for index in range(12):
        angle = tau * (index + .5) / 12
        x, y, z = cowl_at(shape, shape.cowl-.031, 1.052, angle)
        rod(part, (x, y, z), (x, y+.009*cos(angle), z+.009*sin(angle)), .016, EDGE, n=8)


def side_skin(shape, x, z, side, gap=.007):
    station = .44 - x / shape.length
    width, height, center = fuse_section(shape, station)
    y = width * sqrt(max(0, 1 - ((z - center) / height)**2))
    return x, side * (y + gap), z


def cockpit_rails(part, shape, paint, fractions):
    front, aft, _ = shape.cockpit
    for side in (-1, 1):
        def sill(fraction, drop=0, gap=.011):
            station = front + (aft-front) * fraction
            x, _, z = fuse_at(shape, station, pi/4)
            return side_skin(shape, x, z-drop, side, gap)
        pipe(part, [sill(j/22, .047) for j in range(2, 21)], .019, paint, 7)
        pipe(part, [sill(j/18, .063) for j in range(2, 17)], .008, PANEL, 5)
        for fraction in fractions:
            x, y, z = sill(fraction, .043, .034)
            oval(part, x, y, z, .048, .014, .020, EDGE, 10, 4)


def wing_point(shape, span, chord, side, lower=False, offset=.008):
    x, y, z = foil_point(shape, shape.wing, shape.span/2, shape.root,
                         shape.tip_rise, span, chord, lower)
    return x, side*y, z - offset if lower else z + offset


def wildcat(part, shape):
    paint = 'Aircraft detail | blue gray'
    cowl_flaps(part, shape, paint, 9, -.28, tau-.28)
    cockpit_rails(part, shape, paint, (.24, .48, .72))
    # Outer faces of the retracted main wheels remain visible in the fuselage.
    x, z = xat(shape, .261), -.39
    for side in (-1, 1):
        rim = [side_skin(shape, x+.339*cos(tau*j/36), z+.339*sin(tau*j/36), side)
               for j in range(37)]
        pipe(part, rim, .017, PANEL, 7)
        for angle in (.40, 1.10, 1.83, 2.54):
            xx, yy, zz = side_skin(shape, x+.367*cos(angle), z+.367*sin(angle), side)
            rod(part, (xx, yy, zz), (xx, yy+side*.014, zz), .018, EDGE, n=7)
        # Hinge covers follow the already modeled swept fold boundary.
        for chord, span in ((.19, .346), (.51, .321), (.81, .292)):
            xx, yy, zz = wing_point(shape, span, chord, side, offset=.016)
            oval(part, xx, yy, zz, .066, .036, .014, paint, 12, 5)


def zero(part, shape):
    paint = 'Aircraft detail | olive gray'
    cowl_flaps(part, shape, 'Aircraft detail | cowl lacquer', 8, -.22, tau-.22)
    cockpit_rails(part, shape, paint, (.28, .64))
    # The intake opening sits below the tight forward cowling lip.
    x = xat(shape, .060)
    rows = []
    for dx, width, height, z in ((-.49,.229,.092,-.687),(-.26,.214,.126,-.692),
                                 (-.074,.195,.105,-.676),(.018,.172,.077,-.650),
                                 (.024,.133,.052,-.650),(-.087,.126,.047,-.650)):
        rows.append([(x+dx, width*cos(tau*j/28), z+height*sin(tau*j/28)) for j in range(28)])
    loft(part, rows, 'Aircraft detail | cowl lacquer', True, False)
    part.geom(rows[-1], [tuple(reversed(range(28)))], RECESS)

    # Model 21's short folding tips are visible even with the wings extended.
    fold = 1 - .50/(shape.span/2)
    for side in (-1, 1):
        for lower in (False, True):
            points = [wing_point(shape, fold, .035+.925*j/28, side, lower)
                      for j in range(29)]
            pipe(part, points, .006, PANEL, 5)
        for chord in (.23, .58):
            xx, yy, zz = wing_point(shape, fold, chord, side)
            oval(part, xx, yy, zz, .054, .032, .011, paint, 12, 5)

        # The Model 21 walkaround shows a concave wing-root fairing,
        # broadest aft of the walkway. Fit both edges to the existing skins.
        rows = []
        for i in range(33):
            chord = .014 + .982 * i / 32
            x, _, z = wing_point(shape, .11, chord, side, offset=0)
            taper = max(.035, sin(pi * i / 32) ** .55)
            height = (.075 + .225 * chord) * taper
            width = (.09 + .27 * chord) * taper
            inner = abs(side_skin(shape, x, z + height, side, gap=0)[1])
            outer = abs(side_skin(shape, x, z, side, gap=0)[1]) + width
            row = []
            for step in range(9):
                angle = pi * step / 16
                y = inner + (outer - inner) * (1 - cos(angle))
                span = y / (shape.span / 2)
                lead = wing_point(shape, span, 0, side, offset=0)[0]
                trail = wing_point(shape, span, 1, side, offset=0)[0]
                u = min(1., max(0., (lead - x) / (lead - trail)))
                skin = wing_point(shape, span, u, side, offset=0)[2]
                row.append((x, side * y, skin + height * (1 - sin(angle)) + .004))
            rows.append(row)
        faces = [(j*9+k, j*9+k+1, (j+1)*9+k+1, (j+1)*9+k)
                 for j in range(len(rows)-1) for k in range(8)]
        part.geom([p for row in rows for p in row],
                  faces if side > 0 else [face[::-1] for face in faces], paint, True)


def val(part, shape):
    paint = 'Aircraft detail | olive gray'
    cowl_flaps(part, shape, 'Aircraft detail | cowl lacquer', 8, -.36, tau-.36)
    cockpit_rails(part, shape, paint, (.18, .37, .55, .76, .89))
    # Fixed spats, shaped around the exposed rubber. The equator seam follows
    # the assembled fairing and curves down toward its streamlined tail.
    stations = ((-.78,.037,-1.365),(-.63,.087,-1.34),(-.32,.157,-1.32),
                (.03,.184,-1.36),(.29,.14,-1.40),(.37,.062,-1.419))
    for side in (-1, 1):
        center = side * 1.65
        for out in (-1, 1):
            points = [(1.07+dx, center+out*(width+.006), z) for dx,width,z in stations]
            pipe(part, points, .009, PANEL, 7)
            for xx, yy, zz in points[1:-1]:
                rod(part, (xx, yy, zz+.035), (xx, yy+out*.013, zz+.035), .013, EDGE, n=8)
        for y_offset in (-.080, .080):
            # Paired strut-root covers merge the spats into the wing underside.
            oval(part, .982, center+y_offset, -.545, .227, .072, .165, paint, 20, 8)


def build_details(collection, kind):
    detail_materials()
    part = MeshPart(collection, kind + ' | Aircraft exterior details')
    {'F4F-4':wildcat, 'A6M2':zero, 'D3A1':val}[kind](part, SHAPES[kind])
    return part.finish()
