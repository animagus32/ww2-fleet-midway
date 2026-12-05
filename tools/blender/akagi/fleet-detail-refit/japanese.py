"""Four ship-local detail meshes for the edited Midway fleet, in metres."""
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fleet_exteriors import KAGERO, sheer
from forms import MeshPart, box, clipped, loft, material, materials, oval, pipe, rod, sheet, slab
from sortie_funnel import section as akagi_funnel_section


GOLD = '1942 detail | warm gilt'
OLD_GOLD = '1942 detail | shaded gilt'
STEEL = '1942 detail | Japanese grey'
RIM = '1942 detail | rubbed grey'
LINE = '1942 detail | tarred line'
FLAX = '1942 detail | flag halyard'
CANVAS = '1942 detail | weathered canvas'
GLASS = '1942 detail | optical glass'
DARK = '1942 detail | soot shadow'


def palette():
    for name, colour, roughness, metal in (
        (GOLD, (.53, .34, .104), .46, .53),
        (OLD_GOLD, (.304, .185, .058), .54, .47),
        (STEEL, (.186, .206, .215), .63, .36),
        (RIM, (.264, .282, .279), .66, .28),
        (LINE, (.057, .064, .061), .86, .08),
        (FLAX, (.26, .227, .172), .84, .03),
        (CANVAS, (.48, .44, .35), .92, .02),
        (GLASS, (.038, .085, .108), .22, .35),
        (DARK, (.042, .048, .050), .88, .15),
    ):
        if name in bpy.data.materials:
            materials[name] = bpy.data.materials[name]
        else:
            material(name, colour, roughness, metal)


def _akagi_deckz(x):
    return 20.45 - .00015 * max(abs(x) - 67, 0) ** 2


def _akagi_deckw(x):
    pts = [(-124.4, 12.6), (-123.8, 13.3), (-111, 13.65), (-91, 14.7), (-52, 15.25),
           (42, 15.25), (73, 14.55), (100, 13.45), (121.8, 12.25), (124.6, 11.65)]
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def _chrysanthemum(p, x, z, radius_scale=1.0):
    oval(p, x + .175 * radius_scale, 0, z, .070 * radius_scale, .687 * radius_scale, .687 * radius_scale, OLD_GOLD, 64, 8)
    for rear in (True, False):
        for j in range(16):
            a = tau * (j + (.5 if rear else 0)) / 16
            stations = ((.115, .021), (.29, .068), (.44, .095), (.56, .114),
                        (.638, .102), (.678, .063), (.694, .008))
            rings = []
            for r, half in stations:
                radius = r * (1.055 if rear else .98) * radius_scale
                half_s = half * radius_scale
                t = (r - .115) / .579
                offset = (.189 if rear else .249) * radius_scale
                depth = (.020 if rear else .045) * (.52 + .48 * sin(pi * t)) * radius_scale
                centre = x + offset + (.047 * sin(pi * t) - .012 * t) * radius_scale
                rings.append([
                    (centre + depth * cos(v * tau / 10),
                     radius * sin(a) + half_s * sin(v * tau / 10) * cos(a),
                     z + radius * cos(a) - half_s * sin(v * tau / 10) * sin(a))
                    for v in range(10)])
            loft(p, rings, OLD_GOLD if rear else GOLD, True)
    oval(p, x + .280 * radius_scale, 0, z, .079 * radius_scale, .184 * radius_scale, .184 * radius_scale, OLD_GOLD, 32, 10)
    oval(p, x + .323 * radius_scale, 0, z, .071 * radius_scale, .149 * radius_scale, .149 * radius_scale, GOLD, 32, 10)


def lowered_aerial_frames(p):
    # Register to the two existing upper chords in fittings.galleries.
    for side in (-1, 1):
        for x in (-100, -56, 40, 84):
            y = side * _akagi_deckw(x)
            z = _akagi_deckz(x)
            head = Vector((x - 2.9, y + side * 7.1, z + .21))
            heels = [Vector((x + dx, y, z - .48)) for dx in (-.68, .68)]
            lower = Vector((x, y, z - 1.12))
            rod(p, lower, head, .077, STEEL, .030, 7)
            for heel in heels:
                rod(p, heel, lower, .070, STEEL, n=7)
                for i in range(4):
                    # Both braced faces meet the same keel. The openings get
                    # smaller toward the pin at the end of the tapered spar.
                    t0, t1 = i / 5, (i + 1) / 5
                    rod(p, heel.lerp(head, t0), lower.lerp(head, t1), .039, RIM, n=6)
                    rod(p, lower.lerp(head, t1), heel.lerp(head, t1), .032, STEEL, n=6)
            rod(p, head + Vector((0, 0, -.66)), head + Vector((0, 0, .69)), .047, STEEL, n=7)
            rod(p, head + Vector((-.36, 0, 0)), head + Vector((.36, 0, 0)), .039, RIM, n=7)


def crest(p):
    # 1. Bow chrysanthemum relief (original fixture provides timber backing).
    _chrysanthemum(p, 130.65, 8.35, 1.0)
    lowered_aerial_frames(p)

    # 2. Akagi port island bridge details (fittings.py island centered at x=-4.4, y=14.55).
    ix, iy = -4.4, 14.55
    up = Vector((0, 0, 1))
    # Window mullions, sill bars and anti-glare rain eyebrows across both bridge window bands.
    for z, l, w in ((23.15, 8.94, 4.48), (25.23, 8.24, 4.37)):
        contour = clipped(ix, iy, l + .09, w + .09, .65)
        for a, b in zip(contour, contour[1:] + contour[:1]):
            sa, sb = Vector((*a, z)), Vector((*b, z))
            along = (sb - sa).normalized()
            outer = along.cross(up)
            n = max(1, round((sb - sa).length / .71))
            for j in range(n + 1):
                q = sa.lerp(sb, j / n) + outer * .018
                rod(p, q, q + up * .65, .026, RIM, n=5)
            rod(p, sa + outer * .022, sb + outer * .022, .030, STEEL, n=5)
            # Projecting rain eyebrow above the glazing band.
            top_a = sa + up * .66 + outer * .01
            top_b = sb + up * .66 + outer * .01
            out_a = top_a + outer * .20 - up * .045
            out_b = top_b + outer * .20 - up * .045
            sheet(p, [top_a, out_a, out_b, top_b], STEEL)
            rod(p, out_a, out_b, .020, RIM, n=5)

    # 4.5-metre optical rangefinder director on the open lookout roof (between mast at -5.7 and compass at -3.07).
    rx, ry, rz = ix - .08, iy, 28.32
    rod(p, (rx, ry, rz), (rx, ry, rz + .74), .42, STEEL, .36, 14)
    rod(p, (rx, ry, rz + .68), (rx, ry, rz + .78), .48, RIM, .48, 14)
    box(p, rx, ry, rz + 1.05, .92, .88, .54, STEEL)
    rod(p, (rx, ry - 2.15, rz + 1.08), (rx, ry + 2.15, rz + 1.08), .14, RIM, n=10)
    for sign in (-1, 1):
        box(p, rx, ry + sign * 2.10, rz + 1.08, .34, .26, .34, STEEL)
        rod(p, (rx + .15, ry + sign * 2.10, rz + 1.08), (rx + .24, ry + sign * 2.10, rz + 1.08), .09, GLASS, n=8)
    # Signal flag locker on aft roof corner.
    box(p, ix - 2.35, iy - .95, 28.62, .78, .44, .60, STEEL)
    box(p, ix - 2.35, iy - .95, 28.94, .82, .48, .06, CANVAS)

    # 3. Starboard downturned funnel refit details registered directly to sortie_funnel.SPINE.
    # Water-spray cooling quench manifold hugging the outer downturned mouth lip + spray risers.
    quench_angles = [(-pi * .12 + pi * 1.24 * k / 22) for k in range(23)]
    quench_pts = [tuple(akagi_funnel_section(.955, a, .21)) for a in quench_angles]
    pipe(p, quench_pts, .072, RIM, 8)
    for k in range(1, len(quench_angles) - 1, 3):
        a = quench_angles[k]
        p_in = akagi_funnel_section(.955, a, .015)
        p_out = akagi_funnel_section(.955, a, .21)
        p_lip = akagi_funnel_section(.998, a, .16)
        rod(p, tuple(p_in), tuple(p_out), .036, STEEL, n=6)
        rod(p, tuple(p_out), tuple(p_lip), .032, DARK, n=5)
    # Stand-off cooling feed riser running down the outer crown of the funnel into the quench ring.
    feed_path = [tuple(akagi_funnel_section(.18 + .775 * k / 18, pi * .52, .22)) for k in range(19)]
    pipe(p, feed_path, .064, STEEL, 7)
    for u in (.26, .46, .66, .84):
        rod(p, tuple(akagi_funnel_section(u, pi * .52, .015)),
            tuple(akagi_funnel_section(u, pi * .52, .22)), .034, DARK, n=5)

    # 4. Flight deck edge safety-net outrigger frames on forward & aft overhangs + aft approach lights.
    for span in ((90, 120), (-120, -90)):
        xs = list(range(span[0], span[1] + 1, 4))
        for side in (-1, 1):
            outer, mid = [], []
            for x in xs:
                w = _akagi_deckw(x)
                z = _akagi_deckz(x) - .12
                p0 = (x, side * (w + .05), z)
                p1 = (x, side * (w + 1.25), z - .10)
                rod(p, p0, p1, .028, STEEL, n=5)
                outer.append(p1)
                mid.append((x, side * (w + .65), z - .05))
            pipe(p, outer, .024, RIM, 5)
            pipe(p, mid, .016, LINE, 5)
    # Aft landing approach guide lamp brackets (port & starboard aft quarter).
    for side in (-1, 1):
        lx = -102.0
        ly = side * (_akagi_deckw(lx) + .65)
        lz = _akagi_deckz(lx) - .24
        rod(p, (lx, side * _akagi_deckw(lx), lz), (lx, ly, lz), .045, STEEL, n=6)
        box(p, lx, ly, lz + .14, .48, .32, .30, DARK)
        rod(p, (lx - .24, ly, lz + .14), (lx - .30, ly, lz + .14), .10, GLASS, n=8)


def _inclined_ladder(p, a, b, width=.58):
    a, b = Vector(a), Vector(b)
    side = Vector((0, width * .5, 0)) if abs(a.y - b.y) < abs(a.x - b.x) else Vector((width * .5, 0, 0))
    up = Vector((0, 0, .74))
    for s in (-1, 1):
        rod(p, a + side * s, b + side * s, .034, STEEL, n=5)
        rod(p, a + side * s + up, b + side * s + up, .022, RIM, n=5)
        for t in (0.0, .5, 1.0):
            q = a.lerp(b, t) + side * s
            rod(p, q, q + up, .022, STEEL, n=5)
    steps = max(4, round((b - a).length / .34))
    for i in range(1, steps):
        q = a.lerp(b, i / steps)
        rod(p, q - side, q + side, .024, RIM, n=5)


def bridge(p):
    # 1. Existing three rounded, glazed Haruna bridge fronts + eyebrows + mullions.
    for x, z, length, width in ((24.9, 14.0, 16.4, 19.5),
                                (25.8, 27.55, 11.7, 9.35),
                                (26.25, 33.9, 10.2, 8.45)):
        def point(i, height, lip=0):
            a = i * tau / 32
            return (x + .45 + (length * .323 + lip) * cos(a),
                    (width * .285 + lip) * sin(a), z + .07 + height)
        for i in range(-10, 10):
            inside_a, inside_b = point(i, 1.57, .005), point(i + 1, 1.57, .005)
            outside_a, outside_b = point(i, 1.53, .165), point(i + 1, 1.53, .165)
            sheet(p, [inside_a, outside_a, outside_b, inside_b], STEEL)
            rod(p, outside_a, outside_b, .036, RIM, n=6)
            rod(p, point(i, 1.025, .030), point(i + 1, 1.025, .030), .036, STEEL, n=6)
        for i in range(-10, 11):
            rod(p, point(i, 1.04, .027), point(i, 1.53, .027), .032, RIM, n=6)

    # 2. Tier-4 (z=24.1) armored observation shutters & visors (fills the smooth curved wall visible in close-up).
    x4, z4, l4, w4 = 25.8, 24.1, 13.7, 11.8
    for i in range(-8, 8):
        a0, a1 = i * tau / 32, (i + 1) * tau / 32
        p0 = (x4 + .45 + (l4 * .324) * cos(a0), (w4 * .286) * sin(a0), z4 + 1.18)
        p1 = (x4 + .45 + (l4 * .324) * cos(a1), (w4 * .286) * sin(a1), z4 + 1.18)
        p2 = (p1[0], p1[1], z4 + 1.48)
        p3 = (p0[0], p0[1], z4 + 1.48)
        sheet(p, [p0, p1, p2, p3], DARK)
        rod(p, p3, p2, .038, RIM, n=5)
        rod(p, p0, p3, .028, STEEL, n=5)
        # Projecting shutter eyebrow.
        e0 = (x4 + .45 + (l4 * .324 + .16) * cos(a0), (w4 * .286 + .16) * sin(a0), z4 + 1.44)
        e1 = (x4 + .45 + (l4 * .324 + .16) * cos(a1), (w4 * .286 + .16) * sin(a1), z4 + 1.44)
        sheet(p, [p3, e0, e1, p2], STEEL)

    # 3. Pagoda mast architectural details: under-platform structural knee brackets, canvas splinter dodgers,
    #    inclined inter-tier companionways, and 12cm lookout binocular pedestals.
    edge_shape = [(-.51, -.28), (-.35, -.42), (-.13, -.42), (-.10, -.53), (.07, -.54), (.16, -.43),
                  (.31, -.32), (.46, -.20), (.52, 0), (.46, .20), (.31, .32), (.16, .43), (.07, .54),
                  (-.10, .53), (-.13, .42), (-.35, .42), (-.51, .28)]
    levels = [(24.2, 10.9, 19.5, 17.3), (24.9, 14.0, 16.4, 19.5), (26.7, 17.4, 15.8, 15.3),
              (24.4, 20.9, 13.5, 16.4), (25.8, 24.1, 13.7, 11.8), (25.8, 27.55, 11.7, 9.35),
              (24.7, 30.8, 12.2, 11.25), (26.25, 33.9, 10.2, 8.45)]
    for i, (lx, lz, ll, lw) in enumerate(levels):
        outline = [(lx + u * ll, v * lw) for u, v in edge_shape]
        # Triangular structural brackets beneath overhanging pagoda wings, anchored cleanly into the central core.
        if i >= 1:
            core_rx = max(1.6, 4.8 - i * .42)
            core_ry = max(1.3, 4.0 - i * .35)
            for idx in (4, 12):
                ox, oy = outline[idx]
                sx = 1.0 if ox >= 24.5 else -1.0
                sy = 1.0 if oy >= 0 else -1.0
                ix_ = 24.5 + sx * min(abs(ox - 24.5), core_rx)
                iy_ = sy * min(abs(oy), core_ry)
                rod(p, (ox, oy, lz - .22), (ix_, iy_, lz - 1.35), .075, STEEL, n=6)
        # Canvas splinter dodgers along the open lookout railings (tiers 1, 3, 6).
        if i in (1, 3, 6):
            pts = [(a, b, lz + .08) for a, b in outline]
            for a, b in zip(pts[4:13], pts[5:14]):
                sheet(p, [a, b, (b[0], b[1], b[2] + .70), (a[0], a[1], a[2] + .70)], CANVAS)
                rod(p, (a[0], a[1], a[2] + .70), (b[0], b[1], b[2] + .70), .028, RIM, n=5)
        # 12cm binocular stands on lookout wings (tiers 3, 5, 6).
        if i in (3, 5, 6):
            for side in (-1, 1):
                bx, by = lx + ll * .28, side * lw * .26
                rod(p, (bx, by, lz + .06), (bx, by, lz + 1.04), .075, STEEL, .055, 8)
                for dy in (-.08, .08):
                    rod(p, (bx - .14, by + dy, lz + 1.12), (bx + .24, by + dy, lz + 1.18), .058, DARK, n=7)

    # Inclined companionways connecting staggered pagoda tiers along the aft flanks.
    for idx in range(len(levels) - 1):
        lx0, lz0, ll0, lw0 = levels[idx]
        lx1, lz1, ll1, lw1 = levels[idx + 1]
        side = -1 if idx % 2 == 0 else 1
        y_lad = side * min(lw0, lw1) * .37
        _inclined_ladder(p, (lx0 - ll0 * .34, y_lad, lz0 + .06), (lx1 - ll1 * .22, y_lad, lz1 + .06), .54)

    # 4. Main 10m rangefinder optical hoods, end lenses & sighting cupola atop pagoda (x=21.7, z=37.32).
    for side in (-1, 1):
        ry = side * 4.94
        rod(p, (22.24, ry, 37.32), (22.42, ry, 37.32), .22, GLASS, n=12)
        box(p, 22.15, ry, 37.78, .66, .84, .10, RIM)
    # Top rangefinder cupola & safety handrail.
    rod(p, (21.7, 0, 37.45), (21.7, 0, 38.05), .68, STEEL, .58, 16)
    for j in range(12):
        a0, a1 = j * tau / 12, (j + 1) * tau / 12
        r0 = (21.7 + 1.18 * cos(a0), 1.18 * sin(a0), 37.45)
        r1 = (21.7 + 1.18 * cos(a1), 1.18 * sin(a1), 37.45)
        rod(p, (r0[0], r0[1], 37.98), (r1[0], r1[1], 37.98), .024, RIM, n=5)
        if j % 2 == 0:
            rod(p, r0, (r0[0], r0[1], 37.98), .024, STEEL, n=5)

    # 5. 110cm searchlight louver shutters & wiring conduits on the 6 midships searchlight towers.
    for side in (-1, 1):
        for sx, stop, soff in ((8.2, 17.7, 0), (-1.0, 16.1, 1.1), (-11.8, 14.7, 0)):
            sy = side * (5.75 + soff)
            for dz in (-.24, -.08, .08, .24):
                span = sqrt(max(.01, .42 ** 2 - dz ** 2))
                rod(p, (sx - span, sy + side * .47, stop + 1.05 + dz),
                    (sx + span, sy + side * .47, stop + 1.05 + dz), .022, RIM, n=5)
            rod(p, (sx, sy, stop + 1.05), (sx, sy, stop + 1.62), .035, STEEL, n=6)

    # 6. Twin funnel steam exhaust pipes & whistle + bow chrysanthemum.
    for fx, ftop, flean in ((6.9, 22.6, -.8), (-11.65, 21.2, -.85)):
        for dy in (-.42, .42):
            pipe(p, [(fx + 3.45, dy, 10.5), (fx + flean + 2.82, dy, ftop - 1.1),
                     (fx + flean + 2.68, dy, ftop + .15)], .095, RIM, 7)
    _chrysanthemum(p, 111.30, 8.95, .74)


def halyard(p, top, deck):
    top, deck = Vector(top), Vector(deck)
    mid = top.lerp(deck, .53)
    mid.x -= .18
    for dx in (-.040, .040):
        gap = Vector((dx, 0, 0))
        pipe(p, [top + gap, mid + gap, deck + gap * .55], .020, FLAX, n=6)
    oval(p, *top, .085, .059, .112, LINE, 12, 6)
    oval(p, *deck, .080, .070, .052, STEEL, 10, 5)


def kagero_common(p):
    """Shared 1942 Kagero-class bridge mullions, dodgers, funnel steam pipes, life rafts & stern DC racks."""
    bx = 22.0
    b = 6.2
    z0 = sheer(KAGERO, bx) - .12
    z1 = z0 + 2.22 + .16
    z2 = z1 + 2.12 + .16
    z_wheel = z2 + .12
    z_roof = z_wheel + 1.58 + .16
    # Bridge window mullions & projecting sun visors around the glazed wheelhouse.
    wl, wb = 5.40, b * .78
    contour = clipped(bx + .7, 0, wl + .09, wb + .09, min(wl, wb) * .17)
    up = Vector((0, 0, 1))
    sill = z_wheel + 1.58 * .44
    top_h = .65
    for a, c in zip(contour, contour[1:] + contour[:1]):
        sa, sc = Vector((*a, sill)), Vector((*c, sill))
        along = (sc - sa).normalized()
        outer = along.cross(up)
        n = max(1, round((sc - sa).length / .78))
        for j in range(n + 1):
            q = sa.lerp(sc, j / n) + outer * .018
            rod(p, q, q + up * top_h, .022, RIM, n=5)
        ta, tc = sa + up * top_h + outer * .01, sc + up * top_h + outer * .01
        oa, oc = ta + outer * .18 - up * .035, tc + outer * .18 - up * .035
        sheet(p, [ta, oa, oc, tc], STEEL)
    # Compass-bridge open wing canvas dodgers & binocular stands.
    wing = clipped(bx + .55, 0, 6.05, b * .91, min(6.05, b * .91) * .20)
    for a, c in zip(wing, wing[1:] + wing[:1]):
        if max(a[0], c[0]) < bx - .4:
            continue
        sheet(p, [(*a, z_roof + .11), (*c, z_roof + .11), (*c, z_roof + .86), (*a, z_roof + .86)], CANVAS)
    for side in (-1, 1):
        rod(p, (bx + 2.35, side * 1.65, z_roof + .11), (bx + 2.35, side * 1.65, z_roof + 1.02), .062, STEEL, n=7)
        rod(p, (bx + 2.25, side * 1.65, z_roof + 1.08), (bx + 2.55, side * 1.65, z_roof + 1.12), .068, DARK, n=7)
    # Rangefinder end hoods atop the bridge director column (x=bx+1=23.0, z=z_roof+1.36).
    for side in (-1, 1):
        ry = side * b * .27
        box(p, bx + 1.0, ry, z_roof + 1.36, .34, .22, .34, STEEL)
        rod(p, (bx + 1.16, ry, z_roof + 1.36), (bx + 1.24, ry, z_roof + 1.36), .085, GLASS, n=8)
    # Twin funnel steam waste pipes climbing the forward faces of both funnels.
    zmid = KAGERO.aft - .20 + 1.59 + .16
    for fx, ftop, rx, flean in ((9.0, 15.65, 2.65, -1.03), (-7.55, 13.8, 1.86, -.63)):
        for dy in (-.28, .28):
            pipe(p, [(fx + rx * 1.05, dy, zmid + .2), (fx + flean + rx * .92, dy, ftop - .9),
                     (fx + flean + rx * .85, dy, ftop + .10)], .062, RIM, 6)
    # Carley life floats lashed along midships deckhouse sides (clear of AA sponsons at x=-4.45).
    for side in (-1, 1):
        for lx in (2.8, 6.2):
            pts = [(lx + .68 * cos(tau * k / 14), side * 3.08, KAGERO.aft + .82 + .42 * sin(tau * k / 14))
                   for k in range(15)]
            pipe(p, pts, .11, STEEL, 6)
    # Stern Type 95 depth-charge drop rails & loaded cylindrical depth charges (clear of aft turret at -46.2).
    z_aft = KAGERO.aft + .04
    for side in (-1, 1):
        ry = side * 1.35
        for dy in (-.26, .26):
            rod(p, (-51.6, ry + dy, z_aft + .48), (-55.1, ry + dy, z_aft + .08), .036, STEEL, n=5)
            rod(p, (-51.6, ry + dy, z_aft), (-51.6, ry + dy, z_aft + .48), .032, STEEL, n=5)
        for k in range(5):
            t = (k + .5) / 5
            dx = -51.7 - t * 3.25
            dz = z_aft + .46 - t * .37
            rod(p, (dx, ry - .22, dz + .18), (dx, ry + .22, dz + .18), .21, DARK, n=10)


def foremast(p):
    # Arashi's December 1940 trial photograph shows spreading signal yards and vertical falls.
    x = 18.7
    base = sheer(KAGERO, 22) - .12 + 2.4
    bridge_deck = sheer(KAGERO, 22) - .12 + 2.22 + .16 + 2.12 + .16 + .11
    for side in (-1, 1):
        for fraction, span, xx, yy in ((.59, 3.8, 20.10, 3.42), (.79, 3.45, 20.84, 3.49)):
            h = base + (23.1 - base) * fraction
            u = (x - .60, side * span, h - .07)
            v = (xx, side * yy, bridge_deck + .20)
            halyard(p, u, v)
        h = base + (23.1 - base) * .59
        end = (x - .60, side * 4.45, h)
        rod(p, end, (x - .64, side * 4.44, h - .38), .032, STEEL, n=7)
        rod(p, (x - .60, side * 4.45, h + .01), (x - .60, side * 4.94, h - .08), .044, RIM, .024, 8)
    brace_mast(p, x, base, 23.1, 1.78)
    kagero_common(p)


def brace_mast(p, x, base, high, spread):
    collar = Vector((x - .45, 0, high * .79))
    feet = [Vector((x - 3.3, s * spread, base)) for s in (-1, 1)]
    for t in (.36, .64):
        left, right = (f.lerp(collar, t) for f in feet)
        rod(p, left, right, .068, STEEL, n=8)
        if t == .36:
            rod(p, left, feet[1].lerp(collar, .64), .043, STEEL, n=7)
            rod(p, right, feet[0].lerp(collar, .64), .043, STEEL, n=7)


def stern(p):
    # Stern ensign staff & aftermast braces reconstructed from Nowaki's 1941 trial photos.
    z = sheer(KAGERO, -57.62)
    heel = (-57.62, 0, z + .08)
    foot = (-57.67, 0, z + .52)
    head = (-58.43, 0, z + 3.49)
    rod(p, (-57.62, 0, z + .012), heel, .205, STEEL, .16, 12)
    rod(p, heel, foot, .098, STEEL, .078, 10)
    rod(p, foot, head, .070, RIM, .036, 10)
    oval(p, *head, .066, .066, .068, RIM, 12, 6)
    for side in (-1, 1):
        a = (-56.74, side * .62, z + .042)
        b = (-57.89, 0, z + 1.37)
        rod(p, a, b, .034, STEEL, n=7)
        oval(p, *a, .093, .063, .043, STEEL, 10, 6)
    halyard(p, (-58.38, .022, z + 3.38), (-57.46, .19, z + .38))
    brace_mast(p, -20.6, KAGERO.aft + 1.8, 15.75, 1.38)
    brace_mast(p, 18.7, sheer(KAGERO, 22) - .12 + 2.4, 23.1, 1.78)
    kagero_common(p)


def apply(scene, only=None):
    """Return new meshes by web vessel ID, each in its vessel's local space."""
    palette()
    parts = {}
    for key, root_name, name, builder in (
        ('ship', 'Deck • gentle pitch and roll', 'Akagi | chrysanthemum, bridge and funnel details', crest),
        ('haruna', 'Haruna • Kongo-class battleship and foaming wake', 'Haruna | pagoda bridge, optics and funnel details', bridge),
        ('arashi', 'Arashi • Japanese escort', 'Arashi | foremast yards, bridge and stern details', foremast),
        ('nowaki', 'Nowaki • Japanese escort', 'Nowaki | stern staff, bridge and deck details', stern),
    ):
        if only is not None and key != only:
            continue
        root = scene.objects[root_name]
        existing = [o for o in list(root.children) if o.get('period_detail_mesh') == key]
        for old in existing:
            mesh = old.data
            bpy.data.objects.remove(old, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        draft = MeshPart(root.users_collection[0], name)
        builder(draft)
        ob = draft.finish()
        ob.parent = root
        ob['period_detail_mesh'] = key
        parts[key] = [ob]
    return parts
