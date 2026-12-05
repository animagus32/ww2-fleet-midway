"""Fit the CC0 HM08 forearm, hand and original finger weights to the two prism housings."""

from pathlib import Path
import numpy as np
from mathutils import Vector
from forms import MeshPart
from crew_detail_materials import FACE


def basis(axis, across):
    a = axis / np.linalg.norm(axis)
    b = across - a * np.dot(across, a)
    b /= np.linalg.norm(b)
    return np.column_stack((a, b, np.cross(a, b)))


def anatomical_grip(col, frame, pupil, side, elbow):
    data = np.load(Path(__file__).with_name("crew-hand-rest.npz"))
    names = list(data["names"])
    bones = dict(zip(names, data["bounds"]))
    vertices = data["vertices"]
    weights = data["weights"]

    def src(n):
        return bones[n + ".L"]

    def pt(x, y, z):
        return np.array((x, y, z))

    wrist = pt(0.061, 0.099, -0.087)
    little = pt(0.094, 0.092, -0.020)
    index = pt(0.035, 0.089, -0.009)
    paths = {
        1: [pt(0.043, 0.083, -0.058), pt(0.038, 0.072, -0.040), pt(0.040, 0.050, -0.034), pt(0.046, 0.031, -0.022)],
        2: [index, pt(0.034, 0.092, 0.014), pt(0.036, 0.075, 0.025), pt(0.043, 0.058, 0.017)],
        3: [pt(0.054, 0.092, -0.009), pt(0.053, 0.092, 0.018), pt(0.055, 0.071, 0.027), pt(0.061, 0.053, 0.017)],
        4: [pt(0.075, 0.094, -0.014), pt(0.074, 0.092, 0.013), pt(0.075, 0.074, 0.024), pt(0.077, 0.059, 0.016)],
        5: [little, pt(0.094, 0.092, 0.001), pt(0.094, 0.082, 0.016), pt(0.094, 0.067, 0.013)],
    }
    src_wrist = src("wrist")[0]
    spread = src("finger5-1")[0] - src("finger2-1")[0]
    dest_spread = little - index
    palm_from = src("finger3-1")[0] - src_wrist
    palm_to = paths[3][0] - wrist
    orient = basis(palm_to, dest_spread) @ basis(palm_from, spread).T

    def palm(v):
        return wrist + orient @ (v - src_wrist)

    virtual_elbow = np.array(frame.inverted() @ (elbow - pupil))
    virtual_elbow[1] *= side
    halfway = (wrist + virtual_elbow) * 0.5
    targets = {
        "lowerarm01": (virtual_elbow, halfway),
        "lowerarm02": (halfway, wrist),
        "wrist": (wrist, palm(src("wrist")[1])),
    }
    for n in range(1, 5):
        name = "metacarpal%d" % n
        targets[name] = (palm(src(name)[0]), paths[n + 1][0])
    for digit, pts in paths.items():
        for j in range(3):
            targets[f"finger{digit}-{j + 1}"] = (pts[j], pts[j + 1])
    out = np.zeros_like(vertices, dtype="f8")
    for j, key in enumerate(names):
        k = key[:-2]
        a, b = bones[key]
        c, d = targets[k]
        axis = b - a
        target_axis = d - c
        old_width = spread
        new_width = dest_spread
        if k.startswith("finger1-"):
            old_width = palm_from
            new_width = palm_to
        orig = basis(axis, old_width)
        dest = basis(target_axis, new_width)
        stretch = np.diag([np.linalg.norm(target_axis) / np.linalg.norm(axis), 1.0, 1.0])
        out += ((vertices - a) @ (dest @ stretch @ orig.T).T + c) * weights[:, j, None]
    out[:, 1] *= side
    pts = [pupil + frame @ Vector(co) for co in out]
    # Source mesh uses a left-handed view conversion in the earlier head extraction.
    # For this direct right-handed bone rotation only the mirrored hand reverses winding.
    faces = data["faces"]
    uv = data["uv"].reshape(-1, 4, 2)
    if side < 0:
        faces = faces[:, ::-1]
        uv = uv[:, ::-1]
    p = MeshPart(col, "Lookout | anatomical grip " + ("port" if side > 0 else "starboard"))
    p.geom(pts, faces.tolist(), FACE, True)
    ob = p.finish()
    layer = ob.data.uv_layers.new(name="HM08 hand")
    layer.uv.foreach_set("vector", np.ascontiguousarray(uv).ravel())
    mod = ob.modifiers.new("Rounded finger pads and nail folds", "SUBSURF")
    mod.levels = 1
    mod.render_levels = 2
    actual = pupil + frame @ Vector((wrist[0], side * wrist[1], wrist[2]))
    return ob, actual
