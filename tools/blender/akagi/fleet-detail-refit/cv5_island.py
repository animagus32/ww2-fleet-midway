"""Exterior weather-deck details for the June 1942 Yorktown exhibit.

Appearance references are NHHC 80-G-312018, 80-G-312019, NH 106006 and
80-G-13065, plus BuShips Midway War Damage Report Plate I.
Small fittings are drafted against the exhibit's local geometry.
"""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import yorktown as cv
from forms import MeshPart, box, box_at_angle, clipped, loft, material, materials, oval, pipe, rod, sheet, slab


COLLECTION = 'CV-5 | Island, gallery and elevator fittings'
TAG = 'June 1942 bridge and gallery'
GRAY = 'CV5 finish | worn haze grey'
SHADOW = 'CV5 finish | blue seams'
RUBBED = 'CV5 finish | rubbed edges'
GLASS = 'CV5 finish | bridge reflection'
WINDOW = 'CV5 finish | rubber window trim'
DECK = 'CV5 finish | dark timber repair'
BRASS = 'CV5 finish | weathered brass'
CANVAS = 'CV5 finish | weathered dodger'
SOOT = 'CV5 Soot'


def palette():
    cv.palette()
    for name, rgb, roughness, metalness in (
        (GRAY, (.173, .207, .222), .75, .10),
        (SHADOW, (.071, .102, .126), .79, .09),
        (RUBBED, (.220, .246, .251), .59, .17),
        (GLASS, (.054, .095, .124), .27, .24),
        (WINDOW, (.030, .045, .057), .63, .056),
        (DECK, (.066, .085, .108), .86, .035),
        (BRASS, (.34, .25, .11), .48, .58),
        (CANVAS, (.148, .152, .136), .94, .01),
    ):
        if name in bpy.data.materials:
            materials[name] = bpy.data.materials[name]
        else:
            material(name, rgb, roughness, metalness)


def mk37_director(p, cx, cy, z_base, yaw=0.0):
    """Mk 37 Gun Fire Control Director with 15-ft rangefinder ears and June 1942 Mk 4 radar."""
    c, s = math.cos(yaw), math.sin(yaw)

    def pt(u, v, dz):
        return (cx + c * u - s * v, cy + s * u + c * v, z_base + dz)

    # Armored rotating pedestal & roller ring.
    rod(p, (cx, cy, z_base), (cx, cy, z_base + .64), 1.06, SHADOW, 1.02, 18)
    rod(p, (cx, cy, z_base + .58), (cx, cy, z_base + .72), 1.12, RUBBED, 1.12, 18)

    # Faceted octagonal-plan Mk 37 armored director housing.
    rings = []
    for dz, lx, wy, cut in ((.70, 2.52, 2.26, .46), (1.42, 2.66, 2.38, .48),
                            (2.24, 2.38, 2.12, .44), (2.40, 2.02, 1.84, .38)):
        rings.append([pt(u, v, dz) for u, v in clipped(0, 0, lx, wy, cut)])
    loft(p, rings, GRAY, False)

    # Front trainer/pointer optical hoods and brow shutters.
    for v in (-.58, .58):
        box(p, *pt(1.24, v, 1.72), .42, .44, .48, SHADOW)
        box(p, *pt(1.42, v, 1.74), .12, .32, .22, WINDOW)
        rod(p, pt(1.10, v, 1.97), pt(1.48, v, 1.95), .035, RUBBED, n=6)

    # Transverse 15-foot Mk 42 stereoscopic rangefinder tube & armored end ears.
    rod(p, pt(-.10, -2.30, 1.66), pt(-.10, 2.30, 1.66), .24, GRAY, n=12)
    for sign in (-1, 1):
        rod(p, pt(-.10, sign * 1.15, 1.66), pt(-.10, sign * 1.48, 1.66), .30, SHADOW, n=12)
        box(p, *pt(-.10, sign * 2.26, 1.66), .54, .36, .52, GRAY)
        rod(p, pt(.14, sign * 2.26, 1.66), pt(.26, sign * 2.26, 1.66), .13, WINDOW, n=10)
        rod(p, pt(.25, sign * 2.26, 1.66), pt(.29, sign * 2.26, 1.66), .10, GLASS, n=10)

    # Top hatch ring & Mk 4 fire-control radar yoke + twin parabolic mesh dishes (Midway fit).
    rod(p, pt(-.12, 0, 2.38), pt(-.12, 0, 2.74), .42, SHADOW, .36, 12)
    rod(p, pt(-.12, -.88, 2.86), pt(-.12, .88, 2.86), .065, RUBBED, n=8)
    for sign in (-1, 1):
        rod(p, pt(-.12, sign * .32, 2.66), pt(-.12, sign * .82, 2.86), .055, GRAY, n=6)
    # Slightly elevated open-frame Mk 4 radar screen (characteristic June 1942 silhouette).
    tilt = .20
    ct, st = math.cos(tilt), math.sin(tilt)
    for j in range(9):
        v = -1.16 + j * .29
        a = pt(-.08 - st * .52, v, 3.38 - ct * .52)
        b = pt(-.08 + st * .52, v, 3.38 + ct * .52)
        rod(p, a, b, .024 if j % 2 else .036, SHADOW, n=5)
    for k in range(5):
        h = -.52 + k * .26
        a = pt(-.08 + st * h, -1.16, 3.38 + ct * h)
        b = pt(-.08 + st * h, 1.16, 3.38 + ct * h)
        rod(p, a, b, .026 if k in (0, 4) else .020, RUBBED, n=5)
    # Dipole feed horn projecting forward of the Mk 4 dish.
    rod(p, pt(-.08, 0, 3.38), pt(.44, 0, 3.49), .028, RUBBED, n=6)
    rod(p, pt(.44, -.26, 3.49), pt(.44, .26, 3.49), .022, RUBBED, n=5)


def signal_searchlight(p, x, y, z, aim_x=1.0, aim_y=-1.0):
    """24-inch naval signal searchlight on trunnion pedestal."""
    rod(p, (x, y, z), (x, y, z + .78), .14, SHADOW, .11, 10)
    ang = math.atan2(aim_y, aim_x)
    c, s = math.cos(ang), math.sin(ang)
    for side in (-1, 1):
        rod(p, (x - s * .34 * side, y + c * .34 * side, z + .68),
            (x - s * .34 * side, y + c * .34 * side, z + 1.18), .045, GRAY, n=6)
    drum_a = (x - c * .34, y - s * .34, z + 1.14)
    drum_b = (x + c * .32, y + s * .32, z + 1.24)
    drum_c = (x + c * .36, y + s * .36, z + 1.25)
    rod(p, drum_a, drum_b, .34, GRAY, .35, 14)
    rod(p, drum_b, drum_c, .31, GLASS, .31, 14)
    rod(p, drum_b, (x + c * .38, y + s * .38, z + 1.25), .36, RUBBED, .36, 14)


def carley_float(p, x, y, z, rx=.82, rz=.54):
    """Elliptical Carley life raft lashed upright against a bulkhead."""
    pts = [(x + rx * math.cos(math.tau * i / 18), y, z + rz * math.sin(math.tau * i / 18)) for i in range(19)]
    pipe(p, pts, .15, GRAY, 8)
    for dx in (-.48, .48):
        rod(p, (x + dx, y - .15, z - rz - .10), (x + dx, y - .15, z + rz + .10), .026, SHADOW, n=5)


def pilot_house(p):
    # Framing wraps the beveled pilothouse in the same position as the base.
    outline = clipped(27.1, -11.5, 8.1, 4.89, 1.09)
    sill, header = 26.32, 27.52
    up = Vector((0, 0, 1))
    for a, b in zip(outline, outline[1:] + outline[:1]):
        start, end = Vector((*a, sill)), Vector((*b, sill))
        along = (end - start).normalized()
        outer = along.cross(up)
        n = max(1, round((end - start).length / .99))
        face = outer * .042
        for j in range(n):
            left = start.lerp(end, j / n) + face
            right = start.lerp(end, (j + 1) / n) + face
            # Matte gasket bands establish the pane inset even in dusk light.
            ll, rr = left + along * .081, right - along * .081
            dark_bottom = up * .10
            dark_top = up * (header - sill - .10)
            sheet(p, [ll + dark_bottom, rr + dark_bottom, rr + dark_top, ll + dark_top], WINDOW)
            ll += along * .037 + up * .042 + outer * .003
            rr -= along * .037
            rr += up * .042 + outer * .003
            top = up * (header - sill - .28)
            sheet(p, [ll + dark_bottom, rr + dark_bottom, rr + top, ll + top], GLASS)
            rod(p, left + outer * .012, left + up * (header - sill) + outer * .012, .048, GRAY, n=6)
        for z, r, shade in ((.02, .071, SHADOW), (.083, .038, RUBBED), (header - sill - .02, .058, GRAY)):
            rod(p, start + face + up * z, end + face + up * z, r, shade, n=6)
        # Projecting anti-glare rain eyebrow over the pilothouse windows.
        brow_in = start + face + up * (header - sill + .01)
        brow_in2 = end + face + up * (header - sill + .01)
        brow_out = brow_in + outer * .22 - up * .04
        brow_out2 = brow_in2 + outer * .22 - up * .04
        sheet(p, [brow_in, brow_out, brow_out2, brow_in2], GRAY)
        rod(p, brow_out, brow_out2, .024, RUBBED, n=5)

    # Pilothouse bridge wings, their round gutter edge, pelorus binnacles, and canvas spray dodgers.
    for side in (-1, 1):
        y = -11.5 + side * 3.04
        outline = clipped(27.07, y, 6.9, 1.54, .36)
        slab(p, outline, 25.76, 25.91, SHADOW)
        roped = [(x, yy, 25.92) for x, yy in outline]
        exposed = [i for i, (_, yy, _) in enumerate(roped) if (yy + 11.5) * side > 2.52]
        for i in exposed:
            a, b = roped[i - 1], roped[i]
            if (a[1] + 11.5) * side > 2.52:
                cv.fence(p, [a, b], .73, 1.21)
                # Canvas weather dodger lashed inside the bridge-wing rail.
                sheet(p, [a, b, (b[0], b[1], b[2] + .68), (a[0], a[1], a[2] + .68)], CANVAS)
        for x in (24.36, 26.17, 28.02, 29.68):
            rod(p, (x, y + side * .55, 25.77), (x, y - side * .77, 25.03), .073, GRAY, n=6)
            box(p, x, y + side * .48, 25.77, .21, .26, .09, RUBBED)
        rod(p, (24.68, y, 26.00), (29.3, y, 26.00), .035, RUBBED, n=6)
        # Compass pelorus stand on the forward corner of each bridge wing (clear of bridge lookout).
        px, py = 30.18, y + side * .24
        rod(p, (px, py, 25.91), (px, py, 26.86), .11, SHADOW, .09, 10)
        oval(p, px, py, 26.94, .18, .18, .15, BRASS, 12, 6)
        rod(p, (px, py - .19, 26.92), (px, py + .19, 26.92), .06, SHADOW, n=8)


def companionway(p, x, y, low, high, direction):
    steps = math.ceil((high - low) / .28)
    for side in (-1, 1):
        xx = x + side * .42
        support = [(xx, y, low), (xx, y + direction * .83, high)]
        pipe(p, support, .041, SHADOW, 6)
        pipe(p, [(a, b, c + .70) for a, b, c in support], .026, GRAY, 6)
        for t in (0., .49, 1.):
            yy = y + direction * .83 * t
            zz = low + (high - low) * t
            rod(p, (xx, yy, zz), (xx, yy, zz + .69), .029, GRAY, n=6)
    for j in range(steps):
        t = (j + .5) / steps
        box(p, x, y + direction * .83 * t, low + (high - low) * t, .77, .19, .053, SHADOW)
        box(p, x, y + direction * (.83 * t + .062), low + (high - low) * t + .031, .73, .022, .018, RUBBED)


def upperworks(p):
    # Mast backing supports, wind screens, Mk 37 directors, funnel pipes & signal gear
    # following NHHC 80-G-312018, 80-G-13065 and BuShips Midway Plate I.
    yc = -11.5

    # Forward & Aft Mk 37 Fire Control Directors with June 1942 Mk 4 radar dishes.
    mk37_director(p, 26.15, yc, 28.33, yaw=-.18)
    # Raised aft armored tub on the aft island deck (clear of funnel at -3.95 and aft mast at -5.15).
    rod(p, (-8.35, yc, 23.30), (-8.35, yc, 25.15), 1.56, GRAY, 1.48, 18)
    rod(p, (-8.35, yc, 25.15), (-8.35, yc, 25.30), 1.64, RUBBED, 1.64, 18)
    mk37_director(p, -8.35, yc, 25.30, yaw=math.pi + .22)

    # Drydock photograph 80-G-13065 shows thin, solid wind screens around the two upper landings.
    for base, width, shade in ((34.75, 5.6, GRAY), (36.92, 4.1, SHADOW)):
        outline = clipped(20.45, yc, 3.86, width + .07, .54)
        for a, b in zip(outline, outline[1:] + outline[:1]):
            if max(a[0], b[0]) <= 20.45:
                continue
            start, end = Vector((*a, base)), Vector((*b, base))
            up = Vector((0., 0., .60))
            sheet(p, [start, end, end + up, start + up], shade)
            rod(p, start + up, end + up, .044, RUBBED, n=6)
            rod(p, start, end, .042, SHADOW, n=6)
            n = max(1, round((end - start).length / .79))
            for j in range(1, n):
                seam = start.lerp(end, j / n)
                rod(p, seam, seam + up, .014, GRAY, n=5)

    for sign in (-1, 1):
        companionway(p, 22.28, yc + sign * 3.00, 23.30, 24.89, -sign)
        for edge, z, top in ((2.64, 34.54, 34.75), (1.92, 36.71, 36.92)):
            for xx in (19.25, 21.18):
                outer = (xx, yc + sign * edge, z + .035)
                inner = (xx + .54, yc + sign * .78, z - .73)
                rod(p, outer, inner, .056, GRAY, n=6)
                rod(p, (xx, yc + sign * edge, top), (xx, yc + sign * edge, top + .59), .024, RUBBED, n=6)
        for z, x in ((37.84, 20.84), (40.16, 20.65)):
            rod(p, (x, yc + sign * 2.56, z), (x, yc, z), .058, GRAY, n=6)
            rod(p, (x, yc + sign * 2.56, z), (20.74, yc + sign * 2.56, 39.02), .057, GRAY, n=6)
        # 24-inch signal searchlights on the lower foretop landing wings.
        signal_searchlight(p, 19.35, yc + sign * 2.15, 34.75, aim_x=.6, aim_y=sign * .8)
        # Signal flag bags along the signal platform wings.
        box(p, 16.8, yc + sign * 2.75, 25.44, 1.65, .44, .76, SHADOW)
        box(p, 16.8, yc + sign * 2.75, 25.86, 1.72, .49, .08, CANVAS)
        # Canvas splinter dodger on the open signal deck (z=24.89).
        dodger_y = yc + sign * 3.55
        sheet(p, [(10.5, dodger_y, 25.08), (22.0, dodger_y, 25.08),
                  (22.0, dodger_y, 25.78), (10.5, dodger_y, 25.78)], CANVAS)

    for x, height in ((18.78, 36.58), (20.88, 37.17)):
        box(p, x, yc, height, .58, .73, .25, SHADOW)
    rod(p, (20.86, yc, 38.00), (19.84, yc, 37.40), .094, GRAY, n=7)

    # Funnel external details: maintenance band, triple steam waste pipes, ship's tyfon siren,
    # spark-arrester cross-grilles inside the three uptakes, and vertical stack ladder.
    for x in (.41, .89):
        rod(p, (x, yc - 2.35, 25.25), (x + .1, yc - 2.25, 30.24), .037, GRAY, n=6)
    for i in range(12):
        t = i / 11
        rod(p, (.41 + .10 * t, yc - 2.35 + .10 * t, 25.44 + 4.55 * t),
            (.89 + .10 * t, yc - 2.35 + .10 * t, 25.44 + 4.55 * t), .027, RUBBED, n=6)

    # Raised funnel cap walkway / maintenance handrail around the upper stack lip.
    lip_ring = clipped(3.45, yc, 16.85, 4.90, .92)
    lip_pts = [(u, v, 30.28) for u, v in lip_ring + lip_ring[:1]]
    pipe(p, lip_pts, .048, SHADOW, 6)
    pipe(p, [(u, v, 30.92) for u, v in lip_ring + lip_ring[:1]], .028, RUBBED, 6)
    for a, b in zip(lip_ring, lip_ring[1:] + lip_ring[:1]):
        va, vb = Vector((*a, 30.28)), Vector((*b, 30.28))
        steps = max(1, round((vb - va).length / 1.85))
        for k in range(steps):
            q = va.lerp(vb, k / steps)
            rod(p, q, q + Vector((0, 0, .64)), .024, GRAY, n=5)

    # Triple forward steam exhaust pipes climbing the raked forward funnel casing + whistle/siren.
    for dy, r in ((-.52, .11), (0.0, .145), (.52, .11)):
        pipe(p, [(13.35, yc + dy, 25.05), (12.15, yc + dy, 30.65),
                 (11.98, yc + dy, 31.18), (11.78, yc + dy, 31.26)], r, RUBBED, 8)
    for z_band in (26.4, 28.1, 29.8):
        t = (z_band - 25.05) / 5.6
        fx = 13.35 - 1.20 * t
        rod(p, (fx, yc - .72, z_band), (fx, yc + .72, z_band), .045, SHADOW, n=6)
    # Tyfon steam whistle horn on forward face of the funnel.
    rod(p, (12.22, yc, 29.55), (12.88, yc, 29.66), .08, BRASS, .18, 10)
    # Internal cross-baffle spark-arrester slats across Yorktown's three smoke uptakes.
    for sx, sy, sz in cv.SMOKE_PORTS:
        for dx in (-.92, -.46, 0.0, .46, .92):
            span = 1.38 * math.sqrt(max(0.0, 1.0 - (dx / 1.56) ** 2))
            rod(p, (sx + dx, sy - span, sz - .05), (sx + dx, sy + span, sz - .05), .036, SOOT, n=5)

    # Masthead rigging stays & signal halyards between foremast, funnel and aft mast.
    for dy in (-1.45, 1.45):
        pipe(p, [(17.15, yc + dy * .15, 44.8), (10.5, yc + dy * .75, 31.0)], .018, SHADOW, 5)
        pipe(p, [(-5.40, yc + dy * .15, 44.5), (-3.8, yc + dy * .85, 30.9)], .018, SHADOW, 5)
    for side in (-1, 1):
        for reach in (.55, .88):
            top = (17.13, yc + side * 2.65 * reach, 41.45)
            bot = (17.85, yc + side * 2.55, 25.75)
            mid = ((top[0] + bot[0]) * .5 - .22, (top[1] + bot[1]) * .5, (top[2] + bot[2]) * .5)
            pipe(p, [top, mid, bot], .016, 'CV5 Rope', 5)

    # Outboard starboard island life floats & watertight doors with framing coamings.
    for fx in (-3.2, 1.2, 5.6, 10.0):
        carley_float(p, fx, yc - 2.66, 18.85)
    for dx in (-10.5, -1.8, 16.5):
        box(p, dx, yc - 2.64, 18.45, .86, .12, 1.72, SHADOW)
        box(p, dx, yc - 2.71, 18.45, .72, .08, 1.56, GRAY)
        for dz in (-.52, .52):
            rod(p, (dx + .24, yc - 2.77, 18.45 + dz), (dx + .34, yc - 2.77, 18.45 + dz), .022, RUBBED, n=5)


def deck_edge(p):
    # The two external parking outriggers read in the 80-G-312019 gallery view.
    for x in (48.72, 68.36):
        y = -cv.deckw(x)
        deck = 16.44
        for dx in (-.72, .72):
            start = (x + dx, y + .12, deck - .10)
            tip = (x + dx, y - 1.76, deck - .15)
            box_at_angle(p, start, tip, .16, .20, GRAY)
            rod(p, (x + dx * .76, y + .01, 15.35), tip, .067, SHADOW, n=7)
            box(p, x + dx, y - 1.53, deck - .027, .30, .32, .084, RUBBED)
        for dy in (-.57, -1.35, -1.73):
            box_at_angle(p, (x - .81, y + dy, deck - .15), (x + .81, y + dy, deck - .15), .128, .12, SHADOW)
        for dx in (-.74, .74):
            rod(p, (x + dx, y - 1.77, deck - .08), (x + dx, y - 1.77, deck + .185), .039, GRAY, n=6)
        rod(p, (x - .74, y - 1.77, deck + .15), (x + .74, y - 1.77, deck + .15), .030, RUBBED, n=6)

    # Ready-use 20mm ammunition clip lockers seated on the catwalk deck between the AA tubs.
    for side in (-1, 1):
        for gx in (57.4, 60.2, 63.0, -51.5, -48.5, -45.5):
            gy = side * (cv.deckw(gx) + .16)
            box(p, gx, gy, 15.92, .62, .38, .40, GRAY)
            box(p, gx, gy, 16.14, .66, .42, .05, RUBBED)
            rod(p, (gx - .22, gy + side * .20, 15.98), (gx + .22, gy + side * .20, 15.98), .020, SHADOW, n=5)

    # Folded horizontal radio whip masts extending outboard from the flight deck catwalks (June 1942 fit).
    for side, stations in ((-1, (45.2, 66.4, 73.5, -55.0, -72.0)), (1, (46.0, 66.0, -56.0, -68.0))):
        for x in stations:
            y0 = side * (cv.deckw(x) + 1.12)
            y1 = side * (cv.deckw(x) + 5.75)
            rod(p, (x, y0, 15.72), (x, y1, 15.05), .055, GRAY, .018, 7)
            rod(p, (x, y0, 15.72), (x, y0 - side * .32, 16.18), .032, SHADOW, n=5)
            rod(p, (x - .16, y0, 15.72), (x + .16, y0, 15.72), .062, SHADOW, n=6)

    # Flight-deck edge safety life-net frames mounted outboard of the catwalk edge (clear of 20mm tubs).
    for side, spans in ((-1, ((41, 52), (67, 74))), (1, ((-75, -57),))):
        for lo_x, hi_x in spans:
            xs = list(range(lo_x, hi_x + 1, 3))
            outer_pts = []
            mid_pts = []
            for x in xs:
                y_in = side * (cv.deckw(x) + 1.12)
                y_out = side * (cv.deckw(x) + 2.02)
                rod(p, (x, y_in, 15.72), (x, y_out, 15.62), .026, GRAY, n=5)
                outer_pts.append((x, y_out, 15.62))
                mid_pts.append((x, (y_in + y_out) * .5, 15.67))
            pipe(p, outer_pts, .024, RUBBED, 5)
            pipe(p, mid_pts, .015, SHADOW, 5)

    # Sub-deck beams and their doubled end faces show under the existing overhang.
    for side, stations in ((-1, range(41, 73, 4)), (1, range(-74, -45, 4))):
        for x in stations:
            deck_y = side * (cv.deckw(x) + .48)
            hull_y = side * (cv.hullw(x, 8) - .30)
            p.geom([(x - .12, hull_y, 15.12), (x + .12, hull_y, 15.12), (x + .12, deck_y, 15.72),
                    (x - .12, deck_y, 15.72), (x - .12, hull_y, 15.58), (x + .12, hull_y, 15.58)],
                   [(0, 1, 2, 3), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2), (4, 3, 2, 5)], SHADOW)
            box(p, x, deck_y, 15.71, .36, .19, .11, GRAY)
            for dx in (-.102, .102):
                rod(p, (x + dx, deck_y, 15.75), (x + dx, deck_y + side * .10, 15.75), .041, RUBBED, n=6)

    # Lift joints and chipped plates keep the timber edge legible in close-up.
    for x, y, length, width in ((-98.4, 0, 13.9, 13.1), (80.4, 0, 12.6, 14.65)):
        rim = clipped(x, y, length - .21, width - .21, .74)
        pipe(p, [(xx, yy, cv.DECK + .019) for xx, yy in rim + rim[:1]], .018, RUBBED, 6)
        for sign in (-1, 1):
            for dx in (-3.13, -2.08, 0., 2.08, 3.13):
                yy = y + sign * (width / 2 - .27)
                box(p, x + dx, yy, cv.DECK + .02, .18, .104, .020, SHADOW)
                rod(p, (x + dx, yy, cv.DECK + .029), (x + dx, yy, cv.DECK + .042), .034, RUBBED, n=6)
        for dx in (-length / 2 + .31, length / 2 - .31):
            for j in range(5):
                yy = y + (j - 2) * .67
                box(p, x + dx, yy, cv.DECK + .010, .18, .43, .016, DECK)


def flight_deck_wind_baffles(p):
    # Plate 6 of the February 1940 general plans, registered against the
    # forward elevator and the bow. Both banks are shown housed in the deck.
    for x in (41.5, 90.1):
        half_span = min(cv.deckw(x - 1.65), cv.deckw(x + 1.65)) - .38
        length = 3.24
        z = cv.DECK
        box(p, x, 0, z + .024, length, half_span * 2, .014, SHADOW)
        for end in (-1, 1):
            box(p, x + end * (length / 2 - .056), 0, z + .039,
                .112, half_span * 2, .018, RUBBED)
        count = round(half_span * 2 / .385)
        pitch = half_span * 2 / count
        for i in range(count):
            y = -half_span + (i + .5) * pitch
            box(p, x, y, z + .039, length - .264, pitch - .041, .018, GRAY)


def build(collection):
    palette()
    details = []
    for label, draw in (
        ('Pilothouse glazing, gutter and bridge wings', pilot_house),
        ('Tripod landings, Mk 37 directors, funnel and ladders', upperworks),
        ('Gallery outriggers, safety nets, ammo lockers and lift fittings', deck_edge),
        ('Two housed flight-deck wind baffles', flight_deck_wind_baffles),
    ):
        part = MeshPart(collection, 'CV-5 exterior | ' + label)
        draw(part)
        details.append(part.finish())
    return details


def install(scene):
    root = next(obj for obj in scene.objects if obj.get('cv5_yorktown_model'))
    # Replace any existing CV-5 exterior detail objects cleanly so updates rebuild in place.
    existing = [obj for obj in list(root.children) if obj.name.startswith('CV-5 exterior | ')]
    col = bpy.data.collections.get(COLLECTION)
    if existing:
        for obj in existing:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
        root.users_collection[0].children.link(col)
    details = build(col)
    for obj in details:
        obj.parent = root
    root[TAG] = 'NHHC 80-G-312018, 80-G-312019, NH 106006, 80-G-13065, BuShips Plate I'
    return details


def export(path):
    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)
    details = build(collection)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in details:
        obj.select_set(True)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True,
                              export_animations=False, export_lights=False, export_cameras=False)


if __name__ == '__main__':
    export(Path(sys.argv[sys.argv.index('--') + 1]))
