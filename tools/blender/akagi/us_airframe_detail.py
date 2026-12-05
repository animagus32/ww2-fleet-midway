"""Close-range exterior details for the Midway exhibit's two Douglas aircraft.

SBD-3: NHHC 80-G-312000 and the USMC Museum's restored BuNo 06583.
TBD-1: NHHC 80-G-17525 and the USS Midway Museum's full-scale replica.
Coordinates follow the exhibit airframes in metres, +X forward and +Y port.
"""

from math import cos, pi, sin, sqrt, tau

import bpy
from mathutils import Vector

from forms import MeshPart, loft, material, materials, oval, pipe, rod, sheet
import refit_aircraft as air


FRAME = 'Douglas detail | blue-grey framing'
JOINT = 'Douglas detail | panel seam'
TRACK = 'Douglas detail | dull metal'
RIB = 'Douglas detail | ribbed blue-grey'
LOWER_RIB = 'Douglas detail | ribbed underside'
RECESS = 'Douglas detail | rolled intake shadow'
BRAKE_EDGE = 'Douglas detail | muted red lip'


def palette():
    for name, color, roughness in (
        (FRAME, (.119, .177, .217), .58),
        (JOINT, (.075, .103, .119), .69),
        (TRACK, (.29, .322, .329), .51),
        (RIB, (.124, .185, .220), .61),
        (LOWER_RIB, (.432, .475, .481), .67),
        (RECESS, (.025, .037, .044), .81),
        (BRAKE_EDGE, (.29, .047, .031), .65),
    ):
        if name not in materials:
            source = bpy.data.materials.get(name)
            if source:
                materials[name] = source
            else:
                material(name, color, roughness, .18)


def canopy_position(s, t, a, lift=0):
    front, back, peak = s.cockpit
    u = front + (back - front) * t
    _, sill, _ = air.fuse_at(s, u, pi / 4)
    y = sill * cos(a)
    width, height, center = air.fuse_section(s, u)
    roof = air.column(((0, 0), (.17, .94), (.29, 1), (.56, .98), (.77, .88), (1, 0)), t, 1)
    skin = center + height * sqrt(max(0., 1. - (y / width) ** 2))
    z = skin + (peak - center - height) * roof * sin(a) ** .72
    return air.xat(s, u), y + lift * cos(a), z + lift * sin(a)


def cockpit_details(part, s, long_canopy):
    # Straight lower sliding tracks stop short of the windscreen and rear fairing.
    for side in (-1, 1):
        a = 0.09 if side == 1 else pi - .09
        t0, t1 = (.22, .89) if long_canopy else (.21, .78)
        rail = [canopy_position(s, t0 + (t1 - t0) * i / 14, a, .021) for i in range(15)]
        pipe(part, rail, .014, JOINT, 6)
        pipe(part, [(x, y + side * .003, z + .013) for x, y, z in rail], .006, TRACK, 5)
        for t in ((.28, .47, .64, .78) if long_canopy else (.28, .45, .67)):
            x, y, z = canopy_position(s, t, a, .029)
            oval(part, x, y, z, .026, .020, .015, FRAME, 10, 5)

        # A raked windscreen divider, tapering into the lower sill.
        arc = [canopy_position(s, .056 + .127 * i / 9,
                               (.27 + .68 * i / 9) if side == 1 else pi - (.27 + .68 * i / 9),
                               .018)
               for i in range(10)]
        pipe(part, arc, .012 if long_canopy else .016, FRAME, 6)

        if long_canopy:
            # The Devastator greenhouse has separate tall lower side lights.
            a = .31 if side == 1 else pi - .31
            points = [canopy_position(s, .19 + .595 * i / 27, a, .014) for i in range(28)]
            pipe(part, points, .010, FRAME, 6)
        else:
            # A short handhold inside the rear slide track.
            x, y, z = canopy_position(s, .69, a, .028)
            pipe(part, [(x + .073, y, z), (x + .055, y + side * .026, z + .017),
                        (x - .055, y + side * .026, z + .015), (x - .071, y, z)],
                 .009, TRACK, 5)


def cowling_details(part, s, long_canopy):
    # The cowl faces follow the radii used by the original radial cowling.
    def point(t, a, lift=0):
        ratio = air.column(((.064, 1.055), (.103, 1.07), (s.cowl - .013, 1.035), (s.cowl, .94)), t, 1)
        return (air.xat(s, t), (s.width * ratio + lift) * cos(a),
                (s.height * ratio * .97 + lift) * sin(a))

    for side in (-1, 1):
        angles = tuple(-.74 + 1.53 * i / 20 for i in range(21))
        arc = angles if side == 1 else tuple(pi - a for a in angles)
        t = s.cowl - .016
        pipe(part, [point(t, a, .006) for a in arc], .009, JOINT, 6)
        for a in arc[1:-1:4]:
            point_on_cowl = Vector(point(t - .0048, a, .009))
            normal = Vector((0, cos(a), sin(a)))
            rod(part, point_on_cowl, point_on_cowl + .008 * normal, .011, TRACK, n=7)
        # Fine fore-aft join between the removable upper and side panels.
        a = .77 if side == 1 else pi - .77
        pipe(part, [point(.108 + (t - .109) * i / 8, a, .009) for i in range(9)], .007, JOINT, 5)

    if not long_canopy:
        # Yorktown photo 80-G-312000 shows a small opening on the upper cowl.
        x = air.xat(s, .065)
        def ring(dx, cy, width, height):
            return [(x + dx, width * cos(a), cy + height * sin(a))
                    for a in (tau * i / 28 for i in range(28))]
        rim = ring(.146, .857, .107, .075)
        inner = ring(.152, .857, .083, .055)
        loft(part, [ring(-.37, .787, .036, .023), ring(-.21, .813, .076, .056),
                    ring(-.025, .847, .111, .075), rim, inner], FRAME, True, False)
        back = ring(.087, .858, .073, .044)
        loft(part, [inner, back], RECESS, True, False)
        sheet(part, back, RECESS)


def fuselage_details(part, s, long_canopy):
    # A narrow lap runs below the cockpit rather than scoring every metal panel.
    for side in (-1, 1):
        angle = .30 if side == 1 else pi - .30
        t0, t1 = (.21, .565) if long_canopy else (.194, .539)
        skin = [air.fuse_at(s, t0 + (t1 - t0) * i / 26, angle, .009) for i in range(27)]
        pipe(part, skin, .0055, JOINT, 5)
        for i, (x, y, z) in enumerate(skin):
            if i % 3 == 1:
                oval(part, x, y + .007 * side, z + .018, .008, .005, .008, FRAME, 7, 4)
        # Render the inter-panel gap as a single thin concentric lip on the dark finish.
        center_t, center_angle = (.711, .68) if long_canopy else (.554, -.17)
        a = center_angle if side == 1 else pi - center_angle
        loop = [air.fuse_at(s, center_t + .016 * cos(i * tau / 28),
                            a + .143 * sin(i * tau / 28), .009)
                for i in range(29)]
        pipe(part, loop, .007, JOINT, 5)


def wing_surface(s, side, v, u, lower=False, lift=0):
    x, y, z = air.foil_point(s, s.wing, s.span / 2, s.root, s.tip_rise, v, u, lower)
    return x, side * y, z + (-lift if lower else lift)


def shallow_rib(part, surface, v, u0, u1, width, lower, side, shade):
    # A smooth, low rib follows the loft rather than sitting on it as round wire.
    profile = ((-1, .002), (-.55, .005), (0, .010), (.55, .005), (1, .002))
    stride = len(profile)
    rings = []
    for j in range(16):
        mix = j / 15
        rise = .38 + .62 * min(1., mix * 7, (1 - mix) * 7)
        rings.extend(surface(v + width * dx, u0 + (u1 - u0) * mix, dz * rise)
                     for dx, dz in profile)
    faces = [(i, i + 1, i + stride + 1, i + stride)
             for i in range(15 * stride) if i % stride < stride - 1]
    if (side == 1) == lower:
        faces = [face[::-1] for face in faces]
    part.geom(rings, faces, shade, True)


def dauntless_wing(part, s, deck):
    for side in (-1, 1):
        # Short concentric ring around the upper center-section inspection panel.
        uv_loop = [(0.274 + .025 * sin(a), .37 + .041 * cos(a))
                   for a in (tau * i / 28 for i in range(29))]
        pipe(part, [wing_surface(s, side, v, u, lift=.008) for v, u in uv_loop], .006, JOINT, 5)
        if deck:
            # On the parked airframe the perforated panels are flush.
            pipe(part, [wing_surface(s, side, .24 + .52 * i / 25, .75, lift=.008)
                        for i in range(26)], .009, FRAME, 6)
        else:
            def lip(v, w):
                y = .95 + 3.85 * v
                x, _, z = wing_surface(s, side, y / (s.span / 2), .73)
                return x - .29 * w, side * y, z + .027 + .4 * w
            # Bound the exposed perforations with rails and end caps.
            pipe(part, [lip(i / 26, .08) for i in range(27)], .014, BRAKE_EDGE, 6)
            for v in (.01, .355, .675, .99):
                pipe(part, [lip(v, w) for w in (.04, .36, .69, .96)], .012, BRAKE_EDGE, 5)

    # NACA W-81, fig. 17: a single goose-neck pitot under the port outer wing.
    x, y, z = wing_surface(s, 1, .83, .10, lower=True)
    rings = []
    for dx, dz, half_chord, half_width in (
        (.10, -.152, .043, .023), (.075, -.143, .075, .027),
        (.022, -.096, .104, .030), (-.030, -.034, .137, .035),
        (-.055, .023, .153, .041),
    ):
        rings.append([(x+dx+half_chord*cos(tau*i/20), y+half_width*sin(tau*i/20), z+dz)
                      for i in range(20)])
    loft(part, rings, TRACK, True)
    rod(part, (x+.095, y, z-.137), (x+.385, y, z-.137), .023, TRACK, .014, n=14)


def fold_tbd_verts(part, start):
    # Apply the same display fold as yorktown.parked_mesh.
    for i in range(start, len(part.verts)):
        x, y, z = part.verts[i]
        outer = abs(y) - 2.73
        if outer > 0:
            pivot = z + .18
            side = 1 if y > 0 else -1
            part.verts[i] = (x, side * (2.73 + outer * cos(1.34) - pivot * sin(1.34)),
                             -.18 + outer * sin(1.34) + pivot * cos(1.34))


def devastator_wing(part, s, deck):
    start = len(part.verts)
    for side in (-1, 1):
        # The original upper wing already carries raised ribs. Carry them through
        # the underside and onto the horizontal tailplane instead of adding a duplicate.
        def belly(v, u, lift):
            return wing_surface(s, side, v, u, lower=True, lift=lift)
        for i in range(45):
            v = .17 + i * .0169
            shallow_rib(part, belly, v, .094, .849, .005, True, side, LOWER_RIB)
        # Distinct curved seam across the fold break.
        fraction = 2.73 / (s.span / 2)
        for lower, ink in ((False, JOINT), (True, TRACK)):
            pipe(part, [wing_surface(s, side, fraction, .05 + .9 * i / 21, lower, .009)
                        for i in range(22)], .008, ink, 6)
        for chord in (.28, .54, .72):
            x, y, z = wing_surface(s, side, fraction - .009, chord, lift=.008)
            oval(part, x, y, z, .046, .047, .022, FRAME, 10, 5)
    if deck:
        fold_tbd_verts(part, start)

    for side in (-1, 1):
        for lower, shade in ((False, RIB), (True, LOWER_RIB)):
            def tail(v, u, lift):
                x, y, z = air.foil_point(s, s.tail, s.tailspan,
                                          .17 if deck else .11, .12 if deck else .17,
                                          v, u, lower, tail=True)
                return x, side * y, z + (-lift if lower else lift)
            for i in range(19):
                v = .14 + i * .043
                shallow_rib(part, tail, v, .14, .81, .012, lower, side, shade)


def build_details(collection, kind, *, variant='flight'):
    """Build separate editable detail geometry in the airframe's local axes."""
    if kind == 'SBD-3':
        shape = air.SHAPES[kind]
    elif kind == 'TBD-1':
        from fleet_action import TBD
        shape = TBD
    else:
        raise ValueError(f'Unsupported Douglas display airframe: {kind}')
    if variant not in ('deck', 'flight'):
        raise ValueError(f'Unsupported aircraft detail variant: {variant}')
    palette()
    part = MeshPart(collection, f'{kind} | exterior panel and cockpit details ({variant})')
    long_canopy = kind == 'TBD-1'
    cockpit_details(part, shape, long_canopy)
    cowling_details(part, shape, long_canopy)
    fuselage_details(part, shape, long_canopy)
    if long_canopy:
        devastator_wing(part, shape, variant == 'deck')
    else:
        dauntless_wing(part, shape, variant == 'deck')
    return part.finish()
