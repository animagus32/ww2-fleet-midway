"""Exterior film model based on the April 1942 Bureau of Ships broadside, 19-N-29177."""

import math
import bpy
from forms import MeshPart, box, clipped, interp, loft, material, materials, oval, pipe, rod, sheet, slab


def swatch(name, color, rough, metal):
    material(name, color, rough, metal)
    m = materials[name]
    t = m.node_tree
    new = t.nodes.new
    link = t.links.new
    bs = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    tc = new("ShaderNodeTexCoord")
    st = new("ShaderNodeVectorMath")
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = (1.15, 1.15, 0.34)
    link(tc.outputs["Object"], st.inputs[0])
    n = new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.45
    n.inputs["Detail"].default_value = 4.1
    link(st.outputs[0], n.inputs[0])
    r = new("ShaderNodeValToRGB")
    for el, v, f in zip(r.color_ramp.elements, (0.22, 0.78), (0.77, 1.15)):
        el.position = v
        el.color = (*(x * f for x in color), 1)
    link(n.outputs[0], r.inputs[0])
    link(r.outputs[0], bs.inputs["Base Color"])
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.13
    bump.inputs["Distance"].default_value = 0.024
    link(n.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bs.inputs["Normal"])
    return name


STATIONS = [
    (-56, 0.10, 0.23, -0.80),
    (-54, 0.76, 0.87, -0.66),
    (-51, 1.53, 1.60, -0.55),
    (-46, 2.47, 2.62, -0.39),
    (-38, 3.55, 3.65, -0.30),
    (-27, 4.42, 4.32, -0.22),
    (-13, 4.92, 4.65, -0.12),
    (12, 4.96, 4.62, -0.11),
    (27, 4.61, 4.28, -0.02),
    (38, 3.92, 3.82, 0.11),
    (46, 2.91, 3.17, 0.23),
    (51, 1.94, 2.61, 0.51),
    (54.3, 0.93, 1.89, 0.91),
    (55.4, 0.2, 1.04, 1.28),
]
CASING = [
    (-55.8, 0.12, -0.33),
    (-51, 0.94, 0.31),
    (-43, 2.05, 2.72),
    (-35, 3.30, 4.13),
    (-22, 4.00, 4.85),
    (-10, 4.22, 5.05),
    (18, 4.26, 5.12),
    (32, 3.95, 5.00),
    (44, 3.27, 4.86),
    (52, 1.85, 4.91),
    (55.6, 0.57, 4.99),
    (56.1, 0.14, 5.02),
]


def ordinate(stations, x, i):
    return interp([(s[0], s[i]) for s in stations], x)


def skin(x, a, raise_by=0):
    w, h, z = [ordinate(STATIONS, x, j) for j in (1, 2, 3)]
    c, s = math.cos(a), math.sin(a)
    return (x, (w + raise_by) * math.copysign(abs(c) ** 0.88, c), z + (h + raise_by) * s)


def casing(x):
    return ordinate(CASING, x, 1), ordinate(CASING, x, 2)


def casing_side(x, s, u):
    w, z = casing(x)
    return (x, s * (w - 0.16 * u), z - 1.21 + 1.21 * u)


def pressure_hull(p):
    xs = sorted(set([s[0] for s in STATIONS] + [x for x in range(-54, 56, 2)]))
    n = 64
    rings = [[skin(x, math.tau * j / n) for j in range(n)] for x in xs]
    verts = [v for row in rings for v in row]
    faces = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(len(xs) - 1)
        for j in range(n)
    ]
    p.geom(verts, faces, "Sub • graphite shell", True)
    for x in range(-49, 54, 4):
        pts = [skin(x + 0.028 * math.sin(a), a, 0.007) for a in [math.tau * j / 90 for j in range(91)]]
        pipe(p, pts, 0.014, "Sub • lap joint", 5)
    for sign in (-1, 1):
        for a in (-0.56, -0.04, 0.44):
            theta = a if sign == 1 else math.pi - a
            pipe(p, [skin(x, theta, 0.009) for x in xs[2:-2]], 0.013, "Sub • lap joint", 5)


def deck_casing(p):
    xs = sorted(set([s[0] for s in CASING] + [x for x in range(-55, 57) if x < 56.1]))
    # A through-opening and a recessed shadow wall for each limber slot.
    for s in (-1, 1):
        for a, b in zip(xs, xs[1:]):

            def face(l, r, bot, top):
                sheet(
                    p,
                    [
                        casing_side(l, s, bot),
                        casing_side(r, s, bot),
                        casing_side(r, s, top),
                        casing_side(l, s, top),
                    ],
                    "Sub • casing paint",
                )

            if a < -40 or b > 49 or b - a < 0.65:
                face(a, b, 0, 1)
            else:
                left = a + 0.13
                right = b - 0.10
                face(a, left, 0, 1)
                face(right, b, 0, 1)
                face(left, right, 0, 0.24)
                face(left, right, 0.78, 1)
                outer = [
                    casing_side(left, s, 0.24),
                    casing_side(right, s, 0.24),
                    casing_side(right, s, 0.78),
                    casing_side(left, s, 0.78),
                ]
                inner = [(x, y - s * 0.28, z) for x, y, z in outer]
                for j in range(4):
                    sheet(p, [outer[j], outer[(j + 1) % 4], inner[(j + 1) % 4], inner[j]], "Sub • shadowed rebate")
                sheet(p, inner, "Sub • flooded openings")
            w1, z1 = casing(a)
            w2, z2 = casing(b)
            sheet(
                p,
                [(a, 0, z1 + 0.03), (a, s * (w1 - 0.16), z1), (b, s * (w2 - 0.16), z2), (b, 0, z2 + 0.03)],
                "Sub • weather deck",
            )
        pipe(p, [casing_side(x, s, 0.98) for x in xs], 0.031, "Sub • worn upper edges", 6)
    # Individual wood runs follow the narrowing shoulders of the steel casing.
    for i in range(-18, 19):
        y = i * 0.216
        for j in range(-10, 10):
            a = j * 5.75 + (i % 3) * 1.65
            b = a + 5.714
            if a < -48 or b > 55 or min(casing(a)[0], casing(b)[0]) < abs(y) + 0.30:
                continue

            def top(x, v):
                w, z = casing(x)
                return (x, v, z + 0.044 - 0.024 * abs(v) / w)

            sheet(
                p,
                [top(a, y - 0.099), top(b, y - 0.099), top(b, y + 0.099), top(a, y + 0.099)],
                "Sub • damp teak %d" % ((i + j) % 3),
            )
    for x in (-38, -25, 16.0, 33, 43):
        w, z = casing(x)
        for s in (-1, 1):
            y = s * (w - 0.66)
            box(p, x, y, z + 0.055, 1.24, 0.60, 0.055, "Sub • flooded openings")
            for k in range(10):
                box(p, x - 0.57 + 0.125 * k, y, z + 0.093, 0.042, 0.57, 0.035, "Sub • worn upper edges")
    for x in (-32.8, 25.7, 38.2):
        z = casing(x)[1] + 0.07
        rod(p, (x, 0, z), (x, 0, z + 0.105), 0.64, "Sub • edge metal", n=32)
        rod(p, (x, 0, z + 0.11), (x, 0, z + 0.17), 0.56, "Sub • casing paint", n=32)
        for s in (-1, 1):
            rod(p, (x - 0.20, s * 0.19, z + 0.19), (x + 0.20, s * 0.19, z + 0.19), 0.026, "Sub • worn upper edges")


def fairwater(p):
    # Reference shows a tall plate fairwater, low cut-down ends and a small open mast platform.
    xrows = [
        (-8.55, 0.16, 7.35),
        (-8.20, 0.88, 8.62),
        (-7.51, 1.37, 9.25),
        (-6.73, 1.67, 9.46),
        (-4.52, 1.90, 9.54),
        (-3.05, 1.97, 10.00),
        (1.9, 2.00, 10.13),
        (4.62, 1.85, 10.02),
        (6.35, 1.54, 9.65),
        (7.43, 1.20, 9.48),
        (7.88, 0.70, 9.27),
        (8.06, 0.13, 9.08),
    ]
    cuts = sorted(
        set([r[0] for r in xrows] + [-7.05, -6.04, -4.84, -4.22, 3.98, 4.41, 4.83, 5.26, 5.67, 6.09, 6.51, 6.91])
    )

    def profile(x):
        return ordinate(xrows, x, 1), ordinate(xrows, x, 2)

    def side(x, s, z):
        w, h = profile(x)
        return (x, s * (w - 0.10 * max(0, z - 6.5) / 4), z)

    openings = [
        (-6.04, -4.84, 5.21, 7.36),
        (-4.22, -3.05, 5.32, 6.96),
        (3.98, 4.41, 9.08, 9.36),
        (4.83, 5.26, 8.99, 9.28),
        (5.67, 6.09, 8.92, 9.20),
        (6.51, 6.91, 8.81, 9.10),
    ]
    for s in (-1, 1):
        for a, b in zip(cuts, cuts[1:]):
            ha = profile(a)[1]
            hb = profile(b)[1]

            def strip(za, zb, ta, tb, m):
                sheet(p, [side(a, s, za), side(b, s, zb), side(b, s, tb), side(a, s, ta)], m)

            gap = next((o for o in openings if o[0] <= a + 0.001 and b <= o[1] + 0.001), None)
            if gap:
                _, _, lo, hi = gap
                strip(5.10, 5.10, lo, lo, "Sub • fairwater")
                strip(hi, hi, ha, hb, "Sub • fairwater")
                out = [side(a, s, lo), side(b, s, lo), side(b, s, hi), side(a, s, hi)]
                inside = [(x, y - s * 0.19, z) for x, y, z in out]
                for j in range(4):
                    sheet(p, [out[j], out[(j + 1) % 4], inside[(j + 1) % 4], inside[j]], "Sub • edge metal")
                if hi > 8:
                    sheet(p, inside, "Sub • flooded openings")
            else:
                strip(5.10, 5.10, ha, hb, "Sub • fairwater")
            top = [side(a, s, ha), side(b, s, hb)]
            inn = [(x, y - s * 0.095, z - 0.012) for x, y, z in top]
            sheet(p, [top[0], top[1], inn[1], inn[0]], "Sub • worn upper edges")
            sheet(
                p,
                [inn[0], inn[1], (inn[1][0], inn[1][1], 7.73), (inn[0][0], inn[0][1], 7.73)],
                "Sub • shadowed rebate",
            )
            sheet(
                p,
                [
                    (a, 0, 8.25),
                    (b, 0, 8.25),
                    (b, s * max(0.03, profile(b)[0] - 0.10), 8.25),
                    (a, s * max(0.03, profile(a)[0] - 0.10), 8.25),
                ],
                "Sub • weather deck",
            )
        for a, b in [(-7.6, -6.17), (-2.95, 3.66), (3.8, 7.58)]:
            for h in (6.61, 8.01):
                pipe(p, [side(a + (b - a) * j / 16, s, h) for j in range(17)], 0.025, "Sub • lap joint", 6)
        for x in (-7.31, -2.70, 0.29, 3.39, 7.2):
            h = profile(x)[1]
            for i in range(9):
                px, py, pz = side(x, s, 6.84 + i * (h - 6.94) / 9)
                oval(p, px, py + s * 0.012, pz, 0.032, 0.018, 0.032, "Sub • edge metal", 8, 5)
    for x in (cuts[0], cuts[-1]):
        w, h = profile(x)
        sheet(p, [side(x, -1, 5.1), side(x, 1, 5.1), side(x, 1, h), side(x, -1, h)], "Sub • fairwater")
    x = -3.45
    s = -1
    for dx in (-0.29, 0.29):
        pipe(
            p,
            [(x + dx, -2.23, 5.17), (x + dx, -2.23, 8.58), (x + dx, -2.04, 8.74)],
            0.043,
            "Sub • worn upper edges",
        )
    for j in range(11):
        rod(p, (x - 0.29, -2.23, 5.31 + j * 0.293), (x + 0.29, -2.23, 5.31 + j * 0.293), 0.033, "Sub • edge metal")
    # Mast housing on the open bridge, including eye-level ports and stepped optical heads.
    rod(p, (0.25, 0, 8.23), (0.25, 0, 11.78), 0.74, "Sub • fairwater", 0.66, 48)
    rod(p, (0.25, 0, 11.72), (0.25, 0, 11.86), 0.72, "Sub • edge metal", n=44)
    for x, y, height in [(1.18, 0.19, 13.78), (-0.58, 0.12, 13.14)]:
        for z0, z1, r0, r1, m in [
            (8.35, 10.30, 0.35, 0.31, "Sub • fairwater"),
            (10.3, 11.92, 0.23, 0.21, "Sub • edge metal"),
            (11.92, height - 0.39, 0.141, 0.130, "Sub • mast steel"),
            (height - 0.39, height, 0.22, 0.17, "Sub • fairwater"),
        ]:
            rod(p, (x, y, z0), (x, y, z1), r0, m, r1, n=28)
        box(p, x + 0.172, y, height - 0.19, 0.018, 0.145, 0.105, "Sub • flooded openings")
    platform = clipped(-0.81, 0.07, 3.25, 2.49, 0.48)
    slab(p, platform, 10.56, 10.66, "Sub • weather deck")
    for i, (x, y) in enumerate(platform):
        rod(p, (x, y, 10.66), (x, y, 11.50), 0.045, "Sub • edge metal")
        a, b = platform[(i + 1) % len(platform)]
        for z in (10.99, 11.47):
            rod(p, (x, y, z), (a, b, z), 0.03, "Sub • edge metal")
    for x, y in ((4.2, -0.65), (4.3, 0.62), (-6.0, 0.7)):
        rod(p, (x, y, 8.27), (x, y, 9.40), 0.115, "Sub • edge metal", 0.083)
        oval(p, x + 0.07, y, 9.44, 0.17, 0.11, 0.09, "Sub • charcoal")
    for s in (-1, 1):
        for j in range(4):
            x = 1.91 + j * 0.38
            box(p, x, s * 1.99, 7.09, 0.21, 0.075, 0.29, "Sub • flooded openings")
        for x in (2.0, 5.0):
            rod(p, (x, s * 1.99, 7.67), (x, s * 2.10, 7.76), 0.025, "Sub • edge metal")
        rod(p, (2, s * 2.1, 7.76), (5, s * 2.1, 7.76), 0.027, "Sub • worn upper edges")


def fittings(p):
    for x, direction in [(15.7, 1), (-13.85, -1)]:
        z = casing(x)[1] + 0.06
        rod(p, (x, 0, z), (x, 0, z + 0.21), 1.15, "Sub • edge metal", n=48)
        rod(p, (x, 0, z + 0.21), (x, 0, z + 1.20), 0.66, "Sub • fairwater", 0.50, n=32)
        box(p, x - 0.28 * direction, 0, z + 1.55, 1.95, 0.93, 0.61, "Sub • charcoal")
        for s in (-1, 1):
            box(p, x - 0.28 * direction, s * 0.48, z + 1.30, 1.4, 0.13, 0.48, "Sub • fairwater")
            rod(p, (x, s * 0.48, z + 1.5), (x, s * 0.61, z + 1.5), 0.26, "Sub • edge metal", n=24)
        rod(
            p,
            (x + 0.2 * direction, 0, z + 1.63),
            (x + 2.08 * direction, 0, z + 1.68),
            0.29,
            "Sub • graphite shell",
            0.235,
            n=28,
        )
        rod(
            p,
            (x + 2.08 * direction, 0, z + 1.68),
            (x + 6.54 * direction, 0, z + 1.80),
            0.22,
            "Sub • fairwater",
            0.12,
            n=24,
        )
    for s in (-1, 1):
        for x in [-38, -32, -26, -20, -14, -8, 0, 8, 14, 20, 26, 32, 38]:
            w, z = casing(x)
            y = s * (w - 0.35)
            w2, z2 = casing(x + 4.95)
            rod(p, (x, y, z), (x, y, z + 0.72), 0.032, "Sub • edge metal", n=6)
            for h in (0.40, 0.71):
                rod(p, (x, y, z + h), (x + 4.95, s * (w2 - 0.35), z2 + h), 0.017, "Sub • worn upper edges", n=5)
        for x in (-26, 22):
            z = casing(x)[1]
            rod(p, (x, s * 1.42, z + 0.07), (x - 2, s * 1.18, z + 3.42), 0.063, "Sub • edge metal")
            rod(p, (x - 6, s * 1.55, z + 0.08), (x - 2, s * 1.18, z + 3.42), 0.020, "Sub • mast steel")
        for x in (-28, 21):
            rod(p, (x, s * 1.5, 5.04), (1, 0.26 * s, 12.02), 0.017, "Sub • edge metal", n=5)
        for x in (-44.8, 41.8):
            z = 0 if x < 0 else 0.53
            vane = [
                (x - 3.3, s * 1.9, z),
                (x - 3.58, s * 6.1, z + 0.05),
                (x - 2.37, s * 6.80, z + 0.11),
                (x - 0.46, s * 6.62, z + 0.13),
                (x + 1.8, s * 1.85, z),
            ]
            loft(p, [[(a, b, c + h) for a, b, c in vane] for h in (-0.12, 0.12)], "Sub • casing paint", True)
            rod(p, (x - 2.28, s * 2, z + 0.15), (x - 2.28, s * 5.84, z + 0.15), 0.032, "Sub • edge metal")
    rudder = [
        (-52.3, 0.3),
        (-55.8, 2.36),
        (-57.4, 2.17),
        (-58.1, -2.36),
        (-56.3, -4.09),
        (-54.4, -3.75),
        (-52.1, -0.98),
    ]
    loft(p, [[(x, y, z) for x, z in rudder] for y in (-0.15, 0.15)], "Sub • casing paint", True)


def refine_sub(col, sub):
    for name, rgb, rough, metal in [
        ("Sub • graphite shell", (0.061, 0.094, 0.099), 0.57, 0.31),
        ("Sub • casing paint", (0.105, 0.145, 0.146), 0.61, 0.26),
        ("Sub • fairwater", (0.097, 0.130, 0.126), 0.54, 0.29),
        ("Sub • charcoal", (0.050, 0.066, 0.066), 0.57, 0.23),
        ("Sub • edge metal", (0.128, 0.169, 0.169), 0.49, 0.38),
        ("Sub • worn upper edges", (0.207, 0.247, 0.226), 0.47, 0.42),
        ("Sub • mast steel", (0.29, 0.34, 0.32), 0.40, 0.57),
        ("Sub • lap joint", (0.064, 0.082, 0.084), 0.64, 0.23),
        ("Sub • shadowed rebate", (0.041, 0.061, 0.064), 0.72, 0.16),
        ("Sub • flooded openings", (0.014, 0.023, 0.026), 0.77, 0.08),
        ("Sub • weather deck", (0.060, 0.076, 0.071), 0.78, 0.08),
    ]:
        swatch(name, rgb, rough, metal)
    for i, r in enumerate((0.070, 0.082, 0.091)):
        swatch("Sub • damp teak %d" % i, (r, r * 1.04, r * 0.94), 0.77, 0.07)
    # Keep the animated hull object as the common parent for the new exterior.
    shell = MeshPart(col, "Nautilus • riveted and plated outer hull")
    pressure_hull(shell)
    old = sub.data
    made = shell.finish()
    sub.data = made.data
    bpy.data.objects.remove(made, do_unlink=True)
    if not old.users:
        bpy.data.meshes.remove(old)
    for child in list(sub.children):
        if child.name.startswith("Nautilus • stern rudder"):
            child.hide_render = True
            child.hide_set(True)
    for label, draw in [
        ("Floodable casing, limber slots and timber deck", deck_casing),
        ("April 1942 fairwater, bridge and periscope masts", fairwater),
        ("Deck and stern fittings", fittings),
    ]:
        p = MeshPart(col, "Nautilus | " + label)
        draw(p)
        p.finish().parent = sub
    for s in (-1, 1):
        center = (-53.1, s * 2.52, -1.22)
        shaft = MeshPart(col, "Nautilus | shaft and stern bracket")
        rod(shaft, (-43.8, s * 2.36, -1.37), center, 0.21, "Sub • mast steel", 0.167, n=18)
        rod(shaft, (-50.2, s * 1.04, -0.07), (-51.0, s * 2.50, -1.21), 0.095, "Sub • casing paint")
        shaft.finish().parent = sub
        p = MeshPart(col, "Nautilus | rotating screw " + str(s))
        oval(p, 0, 0, 0, 0.57, 0.30, 0.30, "Propeller bronze", 26, 10)
        for j in range(3):
            a = math.tau * j / 3
            outline = [
                (0.12, -0.27),
                (0.72, -0.41),
                (1.52, -0.20),
                (1.82, 0.08),
                (1.78, 0.27),
                (1.39, 0.45),
                (0.67, 0.35),
                (0.14, 0.24),
            ]
            v = [(-0.18 * r / 1.8, r * math.cos(a + s * b), r * math.sin(a + s * b)) for r, b in outline]
            loft(p, [v, [(x + 0.048, y, z) for x, y, z in v]], "Propeller bronze", True)
        rotor = p.finish()
        rotor.parent = sub
        rotor.location = center
        for f in (1, 960):
            rotor.rotation_euler.x = s * f * 0.16
            rotor.keyframe_insert(data_path="rotation_euler", frame=f)
    for label, location, color, power, size, target in [
        ("surface caustic bounce", (12, -19, 34), (0.64, 0.88, 0.93), 44000, 26, (0, 0, 6)),
        ("far blue rim", (-12, 18, 21), (0.36, 0.74, 0.82), 31000, 20, (-5, 0, 6)),
    ]:
        from mathutils import Vector

        lamp = bpy.data.lights.new("Nautilus | " + label, "AREA")
        lamp.energy = power
        lamp.shape = "DISK"
        lamp.size = size
        lamp.color = color
        o = bpy.data.objects.new(lamp.name, lamp)
        col.objects.link(o)
        o.parent = sub
        o.location = location
        o.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    sub["Reference"] = (
        "19-N-29177 and 19-N-29179, Mare Island, April 1942. Below-water contours and paint approximated."
    )
