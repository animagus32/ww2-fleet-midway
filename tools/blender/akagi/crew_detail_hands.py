"""Sculpted forearms and contact grip, cuffs and a cloth neckerchief."""

from math import sin, cos, tau, pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from forms import MeshPart, loft, pipe
from crew_detail_materials import COTTON, SEAM, THREAD, TIE


def sweep(part, centers, sizes, across, mat, n=24):
    centers = [Vector(v) for v in centers]
    rings = []
    for j, (point, (wide, deep)) in enumerate(zip(centers, sizes)):
        tangent = (centers[min(len(centers) - 1, j + 1)] - centers[max(0, j - 1)]).normalized()
        u = across - tangent * across.dot(tangent)
        if u.length < 0.01:
            u = tangent.cross(Vector((0, 0, 1)))
        u.normalize()
        v = tangent.cross(u).normalized()
        rings.append([point + wide * cos(tau * i / n) * u + deep * sin(tau * i / n) * v for i in range(n)])
    loft(part, rings, mat, True)
    return rings


def rolled_cuff(col, frame, wrist, cuff):
    along = frame @ Vector((1, 0, 0))
    roll = MeshPart(col, "Lookout | folded sleeve edge")
    central = [cuff.lerp(wrist, t) for t in (-0.055, -0.025, 0.015, 0.044, 0.075, 0.105, 0.128, 0.144, 0.155)]
    ring = sweep(
        roll,
        central,
        [
            (0.067, 0.066),
            (0.073, 0.071),
            (0.075, 0.072),
            (0.071, 0.069),
            (0.068, 0.067),
            (0.071, 0.068),
            (0.066, 0.066),
            (0.063, 0.060),
            (0.058, 0.057),
        ],
        along,
        COTTON,
        52,
    )
    for j in (2, 6):
        path = ring[j]
        pipe(roll, path + [path[0]], 0.00095, SEAM, 7)
    for i in range(0, 52, 2):
        pipe(roll, [ring[7][i], ring[7][i].lerp(ring[7][(i + 1) % 52], 0.77)], 0.00065, THREAD, 5)
    return roll.finish()


def neckerchief(col, ob, hip):
    mats = ob.data.materials
    group = ob.vertex_groups["Earlier portrait geometry"].index
    hidden = {v.index for v in ob.data.vertices if any(g.group == group for g in v.groups)}
    faces = [
        tuple(p.vertices)
        for p in ob.data.polygons
        if mats[p.material_index].name.startswith("Drill • bleached linen") and p.vertices[0] not in hidden
    ]
    surf = BVHTree.FromPolygons([v.co for v in ob.data.vertices], faces)

    def chest(y, h, depth):
        hit = surf.ray_cast(Vector((0.64, y, hip + h)), Vector((-1, 0, 0)))[0]
        if hit is None:
            hit = Vector((0.19, y, hip + h))
        return Vector((hit.x + depth, y, hip + h))

    p = MeshPart(col, "Crew | folded neckerchief and collar stitching")
    for side in (-1, 1):
        # A folded lapel is a broad surface. Its outer edge lifts slightly off the jacket.
        stations = [
            (0.046, 0.468, 0.076, 0.467),
            (0.041, 0.451, 0.091, 0.457),
            (0.036, 0.434, 0.102, 0.443),
            (0.030, 0.417, 0.111, 0.423),
            (0.024, 0.405, 0.111, 0.405),
            (0.018, 0.395, 0.103, 0.383),
            (0.014, 0.390, 0.091, 0.365),
            (0.017, 0.390, 0.076, 0.382),
        ]
        rows = []
        for inner, hi, outer, ho in stations:
            row = []
            for i in range(11):
                t = i / 10
                row.append(
                    chest(
                        side * (inner + (outer - inner) * t),
                        hi + (ho - hi) * t,
                        0.003 + 0.004 * sin(pi * t) + 0.002 * t,
                    )
                )
            rows.append(row)
        p.geom(
            [v for row in rows for v in row],
            [
                (k * 11 + i, k * 11 + i + 1, (k + 1) * 11 + i + 1, (k + 1) * 11 + i)
                for k in range(len(rows) - 1)
                for i in range(10)
            ],
            COTTON,
            True,
        )
        edge = [r[-1] for r in rows]
        pipe(p, edge, 0.0009, COTTON, 7)
        for a, b in zip(edge, edge[1:]):
            for k in range(4):
                pipe(p, [a.lerp(b, k / 4), a.lerp(b, (k + 0.46) / 4)], 0.00038, SEAM, 5)
        folds = [
            (0.051, 0.462, 0.003),
            (0.044, 0.447, 0.006),
            (0.037, 0.431, 0.007),
            (0.030, 0.418, 0.007),
            (0.022, 0.408, 0.008),
            (0.014, 0.397, 0.009),
            (0.006, 0.390, 0.010),
        ]
        pts = [chest(side * y, h, d) for y, h, d in folds]
        sweep(
            p,
            pts,
            [(w, 0.0020) for w in (0.006, 0.0075, 0.0075, 0.0080, 0.0075, 0.0065, 0.0055)],
            Vector((0, 1, 0)),
            TIE,
            18,
        )
        tail = [
            chest(side * y, h, d)
            for y, h, d in (
                (0.003, 0.379, 0.011),
                (0.009, 0.367, 0.011),
                (0.017, 0.350, 0.009),
                (0.024, 0.327, 0.007),
                (0.032, 0.310 if side == 1 else 0.321, 0.007),
            )
        ]
        sweep(
            p,
            tail,
            [(0.009, 0.0026), (0.010, 0.0026), (0.010, 0.0022), (0.007, 0.0018), (0.002, 0.001)],
            Vector((0, 1, 0)),
            TIE,
            18,
        )
        # A stitched chest pocket follows the finished surface of the garment.
        outline = [(0.043, 0.334), (0.121, 0.334), (0.119, 0.264), (0.082, 0.244), (0.043, 0.258), (0.043, 0.334)]
        for a, b in zip(outline, outline[1:]):
            for k in range(12):

                def sample(t):
                    return chest(side * (a[0] + (b[0] - a[0]) * t), a[1] + (b[1] - a[1]) * t, 0.0023)

                pipe(p, [sample(k / 12), sample((k + 0.67) / 12)], 0.00053, SEAM, 6)
    for j in range(24):
        h = 0.037 + j * 0.0135
        a = chest(0.009, h, 0.0028)
        b = chest(0.009, h + 0.012, 0.0028)
        pipe(p, [a, b], 0.0008, COTTON, 6)
    center = chest(0, 0.385, 0.013)
    sweep(
        p,
        [
            center + Vector((0, -0.010, 0.001)),
            center + Vector((0.001, -0.005, 0.002)),
            center + Vector((0.001, 0.003, -0.001)),
            center + Vector((0, 0.011, -0.003)),
        ],
        [(0.008, 0.006), (0.012, 0.009), (0.012, 0.009), (0.008, 0.005)],
        Vector((0, 0, 1)),
        TIE,
    )
    return p.finish()


def leather_strap(col, rotation, pupil, pivot):
    from mathutils.geometry import interpolate_bezier

    colmat = "Optics • brown carrying strap"
    p = MeshPart(col, "Lookout | soft leather strap")
    for side in (-1, 1):

        def under_ear(x, y, z):
            return pivot + rotation @ Vector((x, side * y, z))

        lug = pupil + rotation @ Vector((0.049, side * 0.074, -0.015))
        # Both straps trail cleanly outside the lapels, inside the elbows and below the ears.
        bottom = under_ear(0.045, 0.095, 0.024)
        back = under_ear(-0.058, 0.068, 0.014)
        curve = list(
            interpolate_bezier(lug, under_ear(0.125, 0.088, 0.100), under_ear(0.080, 0.098, 0.028), bottom, 26)
        )
        curve.extend(
            list(
                interpolate_bezier(
                    bottom, under_ear(0.012, 0.095, 0.018), under_ear(-0.032, 0.088, 0.018), back, 22
                )
            )[1:]
        )
        rows = []
        for i, point in enumerate(curve):
            tangent = (curve[min(i + 1, len(curve) - 1)] - curve[max(0, i - 1)]).normalized()
            wide = tangent.cross(Vector((0, side, 0))).normalized() * 0.0031
            thickness = tangent.cross(wide).normalized() * 0.00067
            rows.append(
                [
                    point + wide + thickness,
                    point - wide + thickness,
                    point - wide - thickness,
                    point + wide - thickness,
                ]
            )
        loft(p, rows, colmat, True)
    return p.finish()
