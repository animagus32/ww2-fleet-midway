"""A hand-held Porro binocular and a lookout fitted to its actual optical axes."""

import math
from mathutils import Euler, Vector
from forms import MeshPart, loft, material, materials, oval, rod, sheet
from scramble_crew import body, head, sew_sleeves, tailored_tube, SHIRT, SKIN

TAU = math.tau


def instrument(col):
    enamel = material("Optics • black enamel", (0.024, 0.026, 0.025), 0.31, 0.47)
    leather = material("Optics • pebbled black covering", (0.024, 0.023, 0.019), 0.57, 0.12, (580, 650, 650))
    brass = material("Optics • aged edges", (0.239, 0.169, 0.081), 0.42, 0.55)
    rubber = material("Optics • eyecup", (0.015, 0.014, 0.013), 0.69, 0.02)
    glass = material("Optics • recessed objective glass", (0.036, 0.075, 0.072), 0.13, 0.48)
    lens = next(n for n in materials[glass].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    lens.inputs["Coat Weight"].default_value = 0.65
    p = MeshPart(col, "Lookout | Oda-pattern 7× binocular with two optical channels")

    def ring(x, y, z, r):
        return [(x, y + r * math.cos(TAU * i / 48), z + r * math.sin(TAU * i / 48)) for i in range(48)]

    def turned(y, z, profile, m, caps=False):
        loft(p, [ring(x, y, z, r) for x, r in profile], m, True, caps)

    for s in (-1, 1):
        eye = s * 0.0318
        axis = s * 0.0566
        # The eyepieces are close together; the objectives are laterally offset.
        turned(
            eye, 0, [(0.007, 0.0132), (0.008, 0.0180), (0.011, 0.0184), (0.014, 0.0161), (0.025, 0.0155)], rubber
        )
        turned(
            eye, 0, [(0.019, 0.0152), (0.024, 0.0183), (0.038, 0.0186), (0.042, 0.0165), (0.051, 0.0162)], enamel
        )
        for j in range(36):
            a = TAU * j / 36
            rod(
                p,
                (0.025, eye + 0.0184 * math.cos(a), 0.0184 * math.sin(a)),
                (0.036, eye + 0.0184 * math.cos(a), 0.0184 * math.sin(a)),
                0.00072,
                enamel,
                n=5,
            )
        outline = [
            (0.012, 0.005),
            (0.012, 0.012),
            (0.020, 0.019),
            (0.029, 0.023),
            (0.043, 0.021),
            (0.065, 0.016),
            (0.075, 0.010),
            (0.080, -0.002),
            (0.078, -0.013),
            (0.068, -0.022),
            (0.051, -0.027),
            (0.034, -0.023),
            (0.022, -0.015),
            (0.015, -0.006),
        ]
        for x0, x1, m in [
            (0.041, 0.044, enamel),
            (0.044, 0.047, brass),
            (0.047, 0.099, leather),
            (0.099, 0.102, brass),
            (0.102, 0.106, enamel),
        ]:
            loft(p, [[(x, s * y, z) for y, z in outline] for x in (x0, x1)], m, False)
        turned(axis, -0.004, [(0.096, 0.0225), (0.104, 0.024), (0.128, 0.0238), (0.136, 0.0233)], enamel)
        turned(
            axis,
            -0.004,
            [(0.130, 0.0238), (0.137, 0.0246), (0.139, 0.0241), (0.139, 0.0204), (0.132, 0.0198)],
            enamel,
        )
        turned(axis, -0.004, [(0.134, 0.02385), (0.135, 0.02385)], brass)
        turned(axis, -0.004, [(0.131, 0.0197), (0.1323, 0.0127), (0.1330, 0.0001)], glass, True)
        for x in (0.053, 0.094):
            rod(p, (x, 0, -0.008), (x, s * 0.025, -0.008), 0.0045, enamel, n=12)
        rod(p, (0.0419, s * 0.072, -0.004), (0.0406, s * 0.072, -0.004), 0.0020, brass, n=14)
    turned(
        0,
        -0.009,
        [(0.047, 0.0044), (0.050, 0.0071), (0.058, 0.006), (0.091, 0.0054), (0.098, 0.0073)],
        enamel,
        True,
    )
    return p


def fingers(p, world, s):
    def v(x, y, z):
        return world((x, s * y, z))

    # The heel seats under the prism; the four phalange chains curve onto its upper face.
    wrist = v(0.054, 0.099, -0.063)
    rows = [wrist, v(0.057, 0.094, -0.046), v(0.070, 0.091, -0.023), v(0.067, 0.088, -0.005)]
    tailored_tube(p, rows, [(0.025, 0.019), (0.029, 0.020), (0.035, 0.018), (0.037, 0.015)], SKIN, 0.3, 20, 0.012)
    for j in range(4):
        x = 0.039 + 0.0178 * j
        pts = [
            v(x, 0.092, -0.016),
            v(x + 0.002, 0.091, 0.004),
            v(x + 0.004, 0.081, 0.017),
            v(x + 0.005, 0.068, 0.020),
            v(x + 0.006, 0.060, 0.016),
        ]
        for a, b, r, r2 in zip(pts, pts[1:], (0.009, 0.0088, 0.0079, 0.0068), (0.009, 0.0081, 0.0071, 0.0058)):
            rod(p, a, b, r, SKIN, r2, n=12)
            oval(p, *b, r2, r2, r2, SKIN, 12, 7)
    pts = [v(0.071, 0.083, -0.034), v(0.080, 0.072, -0.037), v(0.083, 0.055, -0.034), v(0.078, 0.043, -0.025)]
    for a, b, r in zip(pts, pts[1:], (0.013, 0.011, 0.009)):
        rod(p, a, b, r, SKIN, r * 0.84, n=12)
        oval(p, *b, r * 0.85, r * 0.85, r * 0.85, SKIN, 12, 7)
    return wrist


def lookout(scene, col, old):
    p = MeshPart(col, "Deck lookout • face, uniform and binocular grip")
    cloth = MeshPart(col, "Lookout • joined working jacket")
    hip, neck = body(p, cloth, "watch", SHIRT)
    pivot = neck - Vector((0.012, 0, 0.026))
    base = Euler(tuple(map(math.radians, (4, -7, -12)))).to_matrix()
    pupil = pivot + base @ Vector((0.094, 0, 0.154))

    def world(pt):
        return pupil + base @ Vector(pt)

    weights = [0.0] * len(p.verts)

    def mark(w):
        weights.extend([w] * (len(p.verts) - len(weights)))

    head(p, pivot, "watch")
    mark(1.0)
    optics = instrument(col)
    optics.verts = [world(pt) for pt in optics.verts]
    strap = material("Optics • brown carrying strap", (0.131, 0.061, 0.024), 0.60, 0.13)
    for s in (-1, 1):
        wrist = fingers(p, world, s)
        mark(1.0)
        # Both leather ends pass the cheek to the neck, leaving the mouth clear.
        start = world((0.077, s * 0.079, -0.019))
        path = [
            start,
            start + Vector((-0.026, s * 0.015, -0.026)),
            Vector((0.175, s * 0.108, neck.z + 0.016)),
            Vector((0.097, s * 0.108, neck.z - 0.011)),
            Vector((0.037, s * 0.080, neck.z + 0.005)),
        ]
        for a, b in zip(path, path[1:]):
            up = Vector((0, 0, 0.0043))
            sheet(p, [a - up, b - up, b + up, a + up], strap)
        mark(0.67)
        elbow = Vector((0.155, s * 0.253, hip + 0.248))
        sh = Vector((neck.x - 0.025, s * 0.177, hip + 0.380))
        cuff = elbow.lerp(wrist, 0.27)
        rows = [
            sh + Vector((-0.024, -s * 0.071, 0.009)),
            sh,
            sh.lerp(elbow, 0.19),
            sh.lerp(elbow, 0.43),
            sh.lerp(elbow, 0.78),
            elbow,
            elbow.lerp(cuff, 0.51),
            cuff,
        ]
        sizes = [
            (0.082, 0.09),
            (0.099, 0.089),
            (0.096, 0.085),
            (0.088, 0.077),
            (0.070, 0.066),
            (0.077, 0.069),
            (0.062, 0.061),
            (0.075, 0.067),
        ]
        oval(cloth, sh.x - 0.014, s * 0.137, hip + 0.375, 0.108, 0.112, 0.089, SHIRT, 20, 11)
        tailored_tube(cloth, rows, sizes, SHIRT, 1 + s * 0.5)
        tailored_tube(
            p,
            [cuff, cuff.lerp(wrist, 0.09), cuff.lerp(wrist, 0.16)],
            [(0.074, 0.067), (0.073, 0.069), (0.058, 0.059)],
            SHIRT,
            2.4,
        )
        mark(0.18)
        start = len(p.verts)
        fore = [cuff.lerp(wrist, 0.10), cuff.lerp(wrist, 0.43), cuff.lerp(wrist, 0.76), wrist]
        tailored_tube(
            p, fore, [(0.053, 0.050), (0.049, 0.043), (0.037, 0.033), (0.026, 0.020)], SKIN, 0.6, 20, 0.012
        )
        for j in range(len(p.verts) - start):
            weights.append((0.18, 0.47, 0.77, 1.0)[j // 20])
    sew_sleeves(scene, p, cloth, SHIRT, hip)
    mark(0.0)
    new = p.finish()
    new.parent = old.parent
    new.matrix_basis = old.matrix_basis.copy()
    optical = optics.finish()
    optical.parent = new
    optical["Reference"] = (
        "Australian War Memorial REL35602. Hand-held instrument, separate eyepieces, brass prism plates and neck strap."
    )
    raised = Euler((0, math.radians(-6.4), math.radians(2.0))).to_matrix()
    for ob, values in [(new, weights), (optical, [1.0] * len(optical.data.vertices))]:
        ob.shape_key_add(name="Horizon")
        k = ob.shape_key_add(name="Lift gaze with binoculars")
        for v, w in zip(k.data, values):
            if w:
                v.co = v.co.lerp(pivot + raised @ (v.co - pivot), w)
        for f, a in [(1, 0), (103, 0.04), (124, 0.56), (144, 1), (600, 0.67), (960, 0.53)]:
            k.value = a
            k.keyframe_insert(data_path="value", frame=f)
    old.hide_set(True)
    old.hide_render = True
    return new
