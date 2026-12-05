"""Face, a five-piece cotton cap, its visor and a stitched rating's anchor."""

from math import sin, cos, pi, tau
from pathlib import Path
import numpy as np
from mathutils import Vector
from forms import MeshPart, loft, oval, pipe
from scramble_crew import head_surface
from crew_detail_materials import FACE, COTTON, SEAM, THREAD, INK, EYE, materials

HERE = Path(__file__).resolve().parent


def face(col, variant):
    verts, faces = head_surface()
    geom = []
    hair = []
    stubble = []
    brows = []
    lips = []
    portrait = np.load(HERE / "crew-face-uv.npz")
    adult = 0.17 if variant >= 0 else 0.34
    shaped = np.asarray(verts) + 0.77 * ((1 - adult) * portrait["young"] + adult * portrait["older"])
    for x, y, z in shaped:
        t = max(0, min(1, (z - 0.172) / 0.065))
        # Narrow the crown under the cap; leave the sockets and eye relief in place.
        jaw = max(0, 1 - abs(z - 0.075) / 0.065)
        # Gently close the slightly slack lower lip for an alert naval expression.
        mouth_lift = 0.0020 * np.exp(-((z - 0.097) / 0.0085) ** 2 - (y / 0.022) ** 2) * np.clip((x - 0.082) / 0.015, 0, 1)
        # Subtle supraorbital brow ridge fullness (sits cleanly at z~0.166 below cap visor brim!)
        ay = abs(y)
        brow_arch = 0.1662 + 0.0038 * np.sin(np.clip((ay - 0.011) / 0.044, 0, 1) * pi) - 0.0018 * ((ay - 0.030) / 0.024) ** 2
        brow_x = np.clip((x - 0.070) / 0.016, 0, 1)
        brow_y = np.clip((ay - 0.010) / 0.006, 0, 1) * np.clip((0.055 - ay) / 0.010, 0, 1)
        brow_z = np.exp(-((z - brow_arch) / 0.0040) ** 2)
        brow_w = float(np.clip(0.92 * brow_x * brow_y * brow_z, 0, 0.92))
        brows.append(brow_w)

        # Subtle natural lip warmth attribute
        lip_w = float(np.exp(-((z - 0.102) / 0.0075) ** 2 - (y / 0.023) ** 2) * np.clip((x - 0.088) / 0.014, 0, 1))
        lips.append(lip_w)

        geom.append(
            (
                x * (1 - 0.15 * t) - 0.003 * t + 0.0009 * brow_w,
                y * (1 - 0.13 * t) * (1 + 0.022 * variant * jaw),
                z - 0.023 * t + mouth_lift,
            )
        )
        hairline = 0.09 + 0.104 / (1 + np.exp(-(x - 0.012) / 0.019))
        weight = np.clip((z - hairline) / 0.015, 0, 1)
        # Keep the entire pinna and ear concha cleanly free of hair pigment.
        if abs(y) > 0.075 and -0.028 < x < 0.028 and 0.078 < z < 0.168:
            weight = 0.0
        hair.append(weight)
        beard = np.exp(-(((z - 0.061) / 0.032) ** 2)) * np.clip((x + 0.009) / 0.047, 0, 1)
        lip = np.exp(-(((z - 0.095) / 0.013) ** 2) - ((abs(y) - 0.010) / 0.020) ** 2)
        stubble.append(min(0.40, (0.17 + 0.045 * variant) * beard + 0.08 * lip))
    p = MeshPart(col, "Crew | UV portrait")
    p.geom(geom, [tuple(reversed(f)) for f in faces], FACE, True)
    ob = p.finish()
    uv = portrait["uv"].reshape(-1, 4, 2)[:, ::-1, :].copy()
    layer = ob.data.uv_layers.new(name="HM08 face")
    layer.uv.foreach_set("vector", uv.ravel())
    fade = ob.data.attributes.new("Hairline", "FLOAT", "POINT")
    fade.data.foreach_set("value", np.asarray(hair, "f4"))
    five = ob.data.attributes.new("Beard shadow", "FLOAT", "POINT")
    five.data.foreach_set("value", np.asarray(stubble, "f4"))
    brow_attr = ob.data.attributes.new("Eyebrow", "FLOAT", "POINT")
    brow_attr.data.foreach_set("value", np.asarray(brows, "f4"))
    lip_attr = ob.data.attributes.new("Lip tint", "FLOAT", "POINT")
    lip_attr.data.foreach_set("value", np.asarray(lips, "f4"))
    smooth = ob.modifiers.new("Soften ears, lips and lids", "SUBSURF")
    smooth.levels = 1
    smooth.render_levels = 2
    return ob


def hair_shader():
    tree = materials[FACE].node_tree
    bs = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    skin = bs.inputs["Base Color"].links[0].from_socket
    weight = tree.nodes.new("ShaderNodeAttribute")
    weight.attribute_name = "Hairline"
    brow = tree.nodes.new("ShaderNodeAttribute")
    brow.attribute_name = "Eyebrow"
    combine = tree.nodes.new("ShaderNodeMath")
    combine.operation = "MAXIMUM"
    tree.links.new(weight.outputs["Fac"], combine.inputs[0])
    tree.links.new(brow.outputs["Fac"], combine.inputs[1])
    tc = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 620
    tree.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    shades = tree.nodes.new("ShaderNodeValToRGB")
    for el, c in zip(shades.color_ramp.elements, ((0.018, 0.015, 0.013), (0.062, 0.048, 0.038))):
        el.color = (*c, 1)
    tree.links.new(noise.outputs[0], shades.inputs[0])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(combine.outputs["Value"], mix.inputs[0])
    grade = tree.nodes.new("ShaderNodeHueSaturation")
    grade.inputs["Saturation"].default_value = 0.88
    grade.inputs["Value"].default_value = 0.94
    tree.links.new(skin, grade.inputs["Color"])
    beard = tree.nodes.new("ShaderNodeAttribute")
    beard.attribute_name = "Beard shadow"
    variation = tree.nodes.new("ShaderNodeMixRGB")
    variation.blend_type = "MULTIPLY"
    tree.links.new(beard.outputs["Fac"], variation.inputs[0])
    tree.links.new(grade.outputs["Color"], variation.inputs[1])
    variation.inputs[2].default_value = (0.38, 0.44, 0.50, 1)
    tree.links.new(variation.outputs[0], mix.inputs[1])
    tree.links.new(shades.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], bs.inputs["Base Color"])


def eyes(col):
    p = MeshPart(col, "Crew | inset eyes")
    data = np.load(HERE / "crew-eyes.npz")
    p.geom(data["vertices"].tolist(), data["faces"].tolist(), EYE, True)
    ob = p.finish()
    layer = ob.data.uv_layers.new(name="HM08 iris")
    layer.uv.foreach_set("vector", data["uv"].ravel())
    return ob


LEVELS = [
    (0.175, 0.006, 0.096, 0.086),
    (0.180, 0.007, 0.097, 0.087),
    (0.198, 0.005, 0.099, 0.088),
    (0.212, 0.003, 0.097, 0.088),
    (0.236, -0.003, 0.094, 0.086),
    (0.253, -0.007, 0.085, 0.077),
    (0.265, -0.009, 0.064, 0.058),
    (0.273, -0.011, 0.037, 0.037),
    (0.274, -0.011, 0.002, 0.002),
]


def crown(a, t, off=0, seed=0):
    t = max(0, min(1, t))
    v = t * (len(LEVELS) - 1)
    i = min(int(v), len(LEVELS) - 2)
    q = v - i
    z, cx, rx, ry = [(1 - q) * n + q * m for n, m in zip(LEVELS[i], LEVELS[i + 1])]
    fold = (0.00155 * sin(5 * a + seed) + 0.00115 * cos(8 * a - 3 * t + seed)) * (0.3 + 0.7 * sin(pi * t))
    return Vector(
        (
            cx + (rx + fold + off) * cos(a),
            (ry + fold + off) * sin(a),
            z + 0.0032 * sin(2 * a + 0.31 + seed) * sin(pi * t) + 0.0018 * sin(3 * a) * t,
        )
    )


def visor(a, v):
    ca, sa = cos(a), sin(a)
    edge = 0.010 + 0.041 * max(0, ca) ** 1.3
    return Vector(
        (
            0.006 + (0.091 + edge * v) * ca,
            (0.082 + 0.009 * v) * sa,
            0.192 - 0.009 * (1 - ca) - 0.016 * v - 0.0075 * v * (1 - ca) + 0.002 * sin(2 * a),
        )
    )


def patchpoint(y, z, seed):
    return crown(y / 0.099, 0.40 + z / 0.132, 0.0018, seed)


def cap(col, seed=0, cloth=COTTON):
    p = MeshPart(col, "Crew | sewn cotton cap")
    angles = [tau * j / 80 for j in range(80)]
    loft(p, [[crown(a, t / 24, seed=seed) for a in angles] for t in range(25)], cloth, True)
    # Five crown gores. Tiny saddle stitches run just outside the raised seam.
    for k in range(5):
        angle = 2 * pi * (k + 0.5) / 5
        pipe(p, [crown(angle, 0.21 + 0.73 * j / 26, 0.00058, seed) for j in range(27)], 0.00057, SEAM, 6)
        for j in range(19):
            lo = 0.23 + 0.70 * j / 19
            pipe(
                p,
                [crown(angle + 0.014, lo, 0.00066, seed), crown(angle + 0.014, lo + 0.016, 0.00066, seed)],
                0.00032,
                THREAD,
                5,
            )
    for level in (0.115, 0.255):
        ring = [crown(a, level, 0.00046, seed) for a in angles]
        pipe(p, ring + [ring[0]], 0.00055, SEAM, 6)
    # Cambered cloth-covered visor with a folded underside and edge stitching.
    rows = [[visor(-1.17 + 2.34 * j / 50, k / 9) for j in range(51)] for k in range(10)]
    verts = [v for row in rows for v in row]
    quads = [
        (k * 51 + j, k * 51 + j + 1, (k + 1) * 51 + j + 1, (k + 1) * 51 + j) for k in range(9) for j in range(50)
    ]
    p.geom(verts, [q[::-1] for q in quads], cloth, True)
    p.geom([v - Vector((0, 0, 0.0028)) for v in verts], quads, SEAM, True)
    edge = rows[-1]
    pipe(p, edge, 0.00135, cloth, 8)
    for q in (0.76, 0.89):
        for j in range(44):
            a = -1.12 + j * 2.24 / 44
            pipe(
                p,
                [visor(a, q) + Vector((0, 0, 0.00018)), visor(a + 0.024, q) + Vector((0, 0, 0.00018))],
                0.00018,
                THREAD,
                5,
            )
    for side in (-1, 1):
        for a in (1.15, 1.48, 1.80):
            pos = crown(side * a, 0.515, 0.0008, seed)
            oval(p, *pos, 0.0021, 0.0019, 0.0020, SEAM, 12, 7)
            oval(
                p,
                *(pos + Vector((cos(a) * 0.0010, sin(side * a) * 0.0010, 0))),
                0.0012,
                0.0011,
                0.00116,
                INK,
                12,
                6,
            )
    # Small circular patch and black embroidered anchor, as on AWM REL31006.
    border = [patchpoint(0.014 * cos(a), 0.0142 * sin(a), seed) for a in angles]
    center = patchpoint(0, 0, seed) + Vector((0.00045, 0, 0))
    p.geom([center] + border, [(0, j + 1, (j + 1) % len(border) + 1) for j in range(len(border))], cloth, True)
    pipe(p, border + [border[0]], 0.00048, THREAD, 6)

    def stitches(path, r):
        pipe(p, [patchpoint(y, z, seed) + Vector((0.00093, 0, 0)) for y, z in path], r, INK, 8)

    stitches([(0.0023 * cos(a), 0.008 + 0.0023 * sin(a)) for a in [tau * j / 24 for j in range(25)]], 0.00086)
    stitches([(0, 0.0058), (0, -0.0095)], 0.00105)
    stitches([(-0.006, 0.0048), (0.006, 0.0048)], 0.0009)
    stitches([(-0.008, -0.0035), (-0.0066, -0.007), (0, -0.0105), (0.0066, -0.007), (0.008, -0.0035)], 0.00106)
    for side in (-1, 1):
        stitches([(side * 0.0053, -0.0049), (side * 0.008, -0.0034), (side * 0.0085, -0.0064)], 0.00082)
    return p.finish()
