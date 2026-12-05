"""Ship-local, static flag-deck, bridge, radar, funnel and deck details for the US escorts."""
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mathutils import Vector
from forms import MeshPart, box, clipped, material, materials, pipe, rod, sheet
from fleet_exteriors import CRUISER, SIMS, sheer

LINE = 'Signal deck | weathered manila'
STEEL = 'Signal deck | blue grey'
PIN = 'Signal deck | aged hardwood'
TREAD = 'Signal deck | tread'
CANVAS = 'Signal deck | canvas dodger'
GLASS = 'Signal deck | optical glass'
RIM = 'Signal deck | rubbed grey'


def _bridge_mullions(part, cx, z_wheel, l, b, h):
    contour = clipped(cx, 0, l + .09, b + .09, min(l, b) * .17)
    up = Vector((0, 0, 1))
    sill = z_wheel + h * .44
    wh = min(.65, h * .40)
    for a, c in zip(contour, contour[1:] + contour[:1]):
        sa, sc = Vector((*a, sill)), Vector((*c, sill))
        along = (sc - sa).normalized()
        outer = along.cross(up)
        n = max(1, round((sc - sa).length / .84))
        for j in range(n + 1):
            q = sa.lerp(sc, j / n) + outer * .018
            rod(part, q, q + up * wh, .024, RIM, n=5)
        ta, tc = sa + up * wh + outer * .01, sc + up * wh + outer * .01
        oa, oc = ta + outer * .19 - up * .038, tc + outer * .19 - up * .038
        sheet(part, [ta, oa, oc, tc], STEEL)


def _carley(part, x, y, z, rx=.80, rz=.50):
    pts = [(x + rx * math.cos(math.tau * k / 16), y, z + rz * math.sin(math.tau * k / 16)) for k in range(17)]
    pipe(part, pts, .13, STEEL, 7)


def northampton(part, ship):
    # The foremast spars and open bridge wing are existing mesh geometry.
    base = sheer(CRUISER, 28) - .12
    lower_bridge = base + 3.20 + .16 + 2.89 + .16
    z_wheel = lower_bridge + .12
    mast_base = z_wheel + 2.13 + .16
    high = 36.8

    # Extend tripod legs down cleanly to the deckhouse surface.
    for sign in (-1, 1):
        for bpt, head, radius in (
            ((20.1, sign * 3.1 * 1.48, mast_base - .25), (24.3, sign * .40, high - 4.2), .22),
            ((21.7, sign * 3.18, mast_base), (24.55, 0, high * .79), .217),
        ):
            start = Vector(bpt)
            direction = (start - Vector(head)).normalized()
            found, foot, normal, _ = ship.ray_cast(start + direction * .16, direction, distance=14.0)
            if found and (foot - start).length > .35 and normal.z > .65:
                taper = .092 if radius == .22 else .086
                extension = (start - foot).length / (Vector(head) - start).length
                foot_radius = radius + (radius - taper) * extension
                rod(part, foot, head, foot_radius * 1.085, STEEL, taper * 1.085, 12)
                box(part, foot.x, foot.y, foot.z + .035, radius * 3.4, radius * 3.1, .072, STEEL)

    # Belaying racks, signal halyards, bights & foretop knee brackets (NH 97808).
    for side in (-1, 1):
        rack_y = side * 5.98
        for x in (25.4, 28.5):
            rod(part, (x, rack_y, lower_bridge + .11), (x, rack_y, lower_bridge + .94), .053, STEEL)
        box(part, 26.95, rack_y, lower_bridge + .90, 3.30, .19, .11, PIN)
        for i, reach in enumerate((.50, .72, .94)):
            pin_x = 25.83 + i * 1.09
            yard_z = mast_base + .59 * (high - mast_base)
            outer = side * 3.18 * 2.5 * reach
            block = (24.4, outer, yard_z - .14)
            rod(part, (24.4, outer, yard_z + .01), block, .041, STEEL)
            rod(part, (24.4, outer - .048, yard_z - .18), (24.4, outer + .048, yard_z - .18), .094, PIN)
            for leg in (-.055, .055):
                top = (block[0] + leg, outer, yard_z - .20)
                end = (pin_x + leg, rack_y, lower_bridge + .98)
                mid = ((top[0] + end[0]) * .5 - .14, (outer + rack_y) * .5, (top[2] + end[2]) * .5)
                pipe(part, [top, mid, end], .025, LINE, 6)
            rod(part, (pin_x, rack_y, lower_bridge + .7), (pin_x, rack_y, lower_bridge + 1.05), .035, PIN)
            for j in range(3):
                points = []
                for k in range(25):
                    a = math.tau * k / 24
                    points.append((pin_x + .12 * math.sin(a), rack_y - side * (.11 + .014 * j),
                                   lower_bridge + .65 + (.23 + .014 * j) * math.cos(a)))
                pipe(part, points, .015, LINE, 5)
        for level, width in ((high - 9, 3.1 * 2.2), (high - 6.8, 3.1 * 1.62)):
            for fore in (-1, 1):
                x = 24.65 + fore * width * .20
                pipe(part, [(x, side * .31 * width, level - .78), (x, side * (width * .48), level - .14),
                            (x, side * .31 * width, level - .14)], .064, STEEL, 7)

    # Bridge window mullions, rain eyebrows, canvas spray dodgers & wing signal searchlights.
    _bridge_mullions(part, 28.7, z_wheel, 9.9, 11.1 * .78, 2.13)
    wing_outline = clipped(28.55, 0, 10.9, 11.1 * .91, min(10.9, 11.1 * .91) * .20)
    for a, c in zip(wing_outline, wing_outline[1:] + wing_outline[:1]):
        if max(a[0], c[0]) < 26.0:
            continue
        sheet(part, [(*a, mast_base + .10), (*c, mast_base + .10),
                     (*c, mast_base + .88), (*a, mast_base + .88)], CANVAS)
    for side in (-1, 1):
        sx, sy, sz = 31.2, side * 5.65, lower_bridge + .11
        rod(part, (sx, sy, sz), (sx, sy, sz + .78), .13, STEEL, .10, 10)
        rod(part, (sx - .25, sy, sz + 1.08), (sx + .30, sy + side * .18, sz + 1.14), .30, RIM, .32, 12)
        rod(part, (sx + .30, sy + side * .18, sz + 1.14), (sx + .34, sy + side * .20, sz + 1.15), .27, GLASS, n=12)

    # Early-war 1942 SC air-search mattress radar atop the foretop director (x=24.4, z=34.8..36.7).
    rx, rz = 24.4, high - 2.2
    rod(part, (rx, 0, rz), (rx, 0, rz + .75), .16, STEEL, .12, 8)
    for j in range(9):
        vy = -1.60 + j * .40
        rod(part, (rx + .05, vy, rz + .65), (rx - .05, vy, rz + 2.15), .024 if j % 2 else .038, RIM, n=5)
    for k in range(5):
        vz = rz + .65 + k * .375
        vx = rx + .05 - .10 * k / 4
        rod(part, (vx, -1.60, vz), (vx, 1.60, vz), .028 if k in (0, 4) else .020, STEEL, n=5)
    # Rangefinder end housings on the main bridge director (x=29, z=mast_base+1.36).
    for side in (-1, 1):
        ry = side * 11.1 * .27
        box(part, 29.0, ry, mast_base + 1.36, .46, .30, .42, STEEL)
        rod(part, (29.22, ry, mast_base + 1.36), (29.32, ry, mast_base + 1.36), .11, GLASS, n=8)

    # Twin funnel steam waste pipes & siren climbing both stacks (hangar top = 5.40 + 6.20 + .16 = 11.76).
    hangar = CRUISER.aft + 6.20 + .16
    for fx, ftop, rx_f, flean in ((11.0, 21.7, 3.45, -1.23), (-12.0, 23.5, 3.04, -1.41)):
        for dy in (-.40, .40):
            pipe(part, [(fx + rx_f * 1.04, dy, hangar + .2), (fx + flean + rx_f * .92, dy, ftop - .9),
                        (fx + flean + rx_f * .86, dy, ftop + .12)], .082, RIM, 6)

    # Carley life floats lashed along the aircraft hangar sides.
    for side in (-1, 1):
        for lx in (-16.5, -12.5, 4.5, 8.5):
            _carley(part, lx, side * 7.22, 9.2, .92, .56)


def hammann(part, ship):
    # Vertical ladder alongside the mast (existing detail preserved).
    x = 15.18
    floor = sheer(SIMS, x) + .025
    upper = sheer(SIMS, 17) - .12 + 2.22 + .16
    wall_y = 6.2 * 1.17 * .5
    y = wall_y + .40
    for offset in (-.25, .25):
        xx = x + offset
        pipe(part, [(xx, y, floor + .025), (xx, y, upper + .66), (xx, y - .05, upper + .87),
                    (xx, y - .23, upper + .94), (xx, y - .45, upper + .87),
                    (xx, y - .50, upper + .68), (xx, y - .50, upper + .01)], .038, STEEL)
        for z in (floor + .34, upper - .26):
            box(part, xx, wall_y + .035, z, .14, .065, .18, STEEL)
            rod(part, (xx, wall_y + .05, z), (xx, y, z), .037, STEEL)
    for i in range(8):
        z = floor + .23 + i * (upper - floor - .31) / 7
        rod(part, (x - .25, y, z), (x + .25, y, z), .031, TREAD)
    for sign in (-1, 1):
        outer = x + sign * .98
        yy = wall_y - .04
        rod(part, (outer, yy, upper), (outer, yy, upper + .88), .035, STEEL)
        for z in (.43, .88):
            rod(part, (x + sign * .25, yy, upper + z), (outer, yy, upper + z), .03, STEEL)

    # Bridge window mullions, rain brows, canvas dodgers & Sims-class Mk 37 director with Mk 4 radar.
    z_wheel = upper + 2.12 + .16 + .12
    z_roof = z_wheel + 1.58 + .16
    _bridge_mullions(part, 17.7, z_wheel, 5.40, 6.2 * .78, 1.58)
    wing = clipped(17.55, 0, 6.05, 6.2 * .91, min(6.05, 6.2 * .91) * .20)
    for a, c in zip(wing, wing[1:] + wing[:1]):
        if max(a[0], c[0]) < 16.0:
            continue
        sheet(part, [(*a, z_roof + .10), (*c, z_roof + .10), (*c, z_roof + .84), (*a, z_roof + .84)], CANVAS)

    # Mk 37 director ears, sight hoods & early Mk 4 fire-control radar atop bridge column (x=18.0, z=z_roof+1.36).
    dx, dz = 18.0, z_roof + 1.36
    for side in (-1, 1):
        ry = side * 6.2 * .27
        box(part, dx, ry, dz, .38, .24, .36, STEEL)
        rod(part, (dx + .18, ry, dz), (dx + .26, ry, dz), .09, GLASS, n=8)
    rod(part, (dx, 0, dz + .15), (dx, 0, dz + .68), .14, STEEL, .10, 8)
    for j in range(7):
        vy = -.84 + j * .28
        rod(part, (dx + .04, vy, dz + .58), (dx - .04, vy, dz + 1.36), .020 if j % 2 else .030, RIM, n=5)
    for k in range(4):
        vz = dz + .58 + k * .26
        rod(part, (dx, -.84, vz), (dx, .84, vz), .022, STEEL, n=5)

    # Single raked funnel triple steam waste pipes & siren (x=2.0, zmid..17.1, lean=-1.65).
    zmid = SIMS.aft - .20 + 1.59 + .16
    for dy, r in ((-.32, .062), (0.0, .078), (.32, .062)):
        pipe(part, [(2.0 + 3.04 * 1.05, dy, zmid + .2), (2.0 - 1.65 + 3.04 * .92, dy, 16.15),
                    (2.0 - 1.65 + 3.04 * .84, dy, 17.22)], r, RIM, 6)

    # Carley life floats on midships deckhouse sides (clear of AA wings at x=5.9).
    for side in (-1, 1):
        for lx in (-4.8, -1.8):
            _carley(part, lx, side * 3.38, SIMS.aft + .82, .68, .42)

    # Twin stern depth-charge racks loaded with cylindrical Mk 6 depth charges (well aft of stern turret at -41.4).
    z_aft = SIMS.aft + .04
    for side in (-1, 1):
        ry = side * 1.38
        for dy in (-.26, .26):
            rod(part, (-47.3, ry + dy, z_aft + .46), (-50.8, ry + dy, z_aft + .08), .035, STEEL, n=5)
            rod(part, (-47.3, ry + dy, z_aft), (-47.3, ry + dy, z_aft + .46), .030, STEEL, n=5)
        for k in range(5):
            t = (k + .5) / 5
            cx = -47.4 - t * 3.20
            cz = z_aft + .44 - t * .35
            rod(part, (cx, ry - .22, cz + .18), (cx, ry + .22, cz + .18), .21, TREAD, n=10)
        # K-gun depth-charge thrower flanking the stern deck.
        rod(part, (-45.6, side * 2.55, z_aft), (-45.6, side * 2.55, z_aft + .56), .16, STEEL, .13, 8)
        rod(part, (-45.6, side * 2.45, z_aft + .44), (-45.6, side * 3.08, z_aft + .95), .14, RIM, n=8)


def apply(scene):
    for name, color, rough, metallic in [
        (LINE, (.29, .253, .181), .93, 0), (PIN, (.205, .132, .076), .77, 0),
        (STEEL, (.197, .236, .251), .73, .18), (TREAD, (.104, .128, .141), .68, .25),
        (CANVAS, (.38, .37, .31), .92, .02), (GLASS, (.038, .085, .108), .22, .35),
        (RIM, (.245, .275, .282), .64, .22),
    ]:
        if name in bpy.data.materials:
            materials[name] = bpy.data.materials[name]
        else:
            material(name, color, rough, metallic)
    result = []
    for prefix, detail, build, key in (
        ('USS Northampton •', 'Northampton foremast signal halyards, radar and bridge details', northampton, 'northampton'),
        ('USS Hammann •', 'Hammann bridge ladder, Mk 37 director and stern DC racks', hammann, 'hammann'),
    ):
        ship = next(o for o in scene.objects if o.name.startswith(prefix))
        for old in [o for o in list(ship.children) if o.get('escort_detail') == key]:
            bpy.data.objects.remove(old, do_unlink=True)
        part = MeshPart(ship.users_collection[0], 'Fleet detail | ' + detail)
        build(part, ship)
        obj = part.finish()
        obj.parent = ship
        obj['escort_detail'] = key
        result.append(obj)
    return result
