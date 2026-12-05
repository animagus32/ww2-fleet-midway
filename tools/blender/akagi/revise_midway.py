"""Create the revised film as a separate .blend from the original Midway release."""

from pathlib import Path
from math import atan2, cos, radians, sin
import sys
import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_launch_film import make_camera, photograph
from forms import materials, MeshPart, loft, pipe
from midway_lookout import lookout
from midway_submarine import refine_sub
from ship import deckwidth
from sortie_aircraft import surface


def find(s, prefix):
    return next(o for o in s.objects if o.name.startswith(prefix))


def park_zero(o, x, y, angle):
    # Rest both main wheels and the tailwheel on the local deck camber.
    m = Euler((0, 0, radians(angle))).to_matrix()

    def ground(lateral, longitudinal):
        off = m @ Vector((longitudinal, lateral, 0))
        return surface(x + off.x, y + off.y)

    a, b = ground(-1.70, 0.94), ground(1.70, 0.94)
    fore = (a + b) / 2
    tail = ground(0, -4.68)
    pitch = -atan2(1.005 + fore - tail, 5.62)
    roll = atan2(b - a, 3.4)
    o.rotation_euler = (roll, pitch, radians(angle))
    # Bottom of the tyre's inclined circular cross section.
    z = 0.94 * (-sin(pitch)) - 1.50 * cos(pitch) - 0.31
    o.location = (x, y, fore - z)


def deck_group(s):
    deck = find(s, "Deck • gentle")
    group = bpy.data.collections.new("18 | Parked Japanese deck aircraft (14)")
    s.collection.children.link(group)

    def in_group(o):
        for col in list(o.users_collection):
            col.objects.unlink(o)
        group.objects.link(o)

    vals = [find(s, "D3A1 %02d " % i) for i in range(1, 9)]
    for o in vals:
        in_group(o)
        o.hide_render = False
        o.hide_set(False)
        o["Film placement"] = "Spotted on deck; dramatized arrangement"
    zeros = [find(s, "A6M2 • deck reserve 1"), find(s, "A6M2 • deck reserve 2")]
    for o in zeros:
        in_group(o)
        for child in o.children:
            in_group(child)
    reference = zeros[1]
    for i in range(3, 7):
        o = bpy.data.objects.new("A6M2 • deck reserve %d" % i, reference.data)
        group.objects.link(o)
        o.parent = deck
        for child in list(reference.children):
            c = child.copy()
            group.objects.link(c)
            c.parent = o
            if c.animation_data:
                c.animation_data_clear()
            c.name = "A6M2 • %s %d" % ("parked propeller" if "prop" in child.name else "extended gear", i)
            if "prop" in child.name:
                c.rotation_euler.x = radians(32 * i)
        zeros.append(o)
    places = [
        (-30.5, 5.5, 3.5),
        (-17.5, -5.1, -3),
        (44, 5.7, 2),
        (57, -4.5, -2.0),
        (87.5, 5.1, 4.0),
        (102, -4.6, -3),
    ]
    for o, (x, y, a) in zip(zeros, places):
        park_zero(o, x, y, a)
        o["Film placement"] = "Spotted on deck; dramatized arrangement"
    p = MeshPart(group, "Wheel chocks and short rope ends")
    for o in (zeros[0], zeros[2], zeros[3], zeros[4], vals[2], vals[5]):
        for side in (-1, 1):
            v = o.matrix_basis @ Vector((0.94, side * 1.72, -1.5) if o in zeros else (1.07, side * 1.65, 0.34))
            x, y = v.x + 0.36, v.y
            z = surface(x, y)
            loft(
                p,
                [
                    [
                        (x - 0.12, yy, z + 0.012),
                        (x + 0.16, yy, z + 0.012),
                        (x + 0.14, yy, z + 0.115),
                        (x + 0.035, yy, z + 0.16),
                    ]
                    for yy in (y - 0.26, y + 0.26)
                ],
                "Gear | chock timber",
            )
            pipe(
                p,
                [(x + 0.10, y + 0.24, z + 0.09), (x + 0.25, y + 0.37, z + 0.03), (x + 0.52, y + 0.24, z + 0.02)],
                0.011,
                "Gear | flax line",
            )
    p.finish().parent = deck
    return vals + zeros


def photograph_keys(camera, start, end, sample):
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    for f in list(range(start, end, 2)) + [end]:
        pos, target, lens = sample((f - start) / (end - start))
        photograph(camera, Vector(pos), Vector(target), lens, f)


def revise(s):
    assert Path(bpy.data.filepath).stem == "akagi-1942-midway"
    mats = bpy.data.materials
    materials.update({m.name: m for m in mats})
    for m in mats:
        if m.name.endswith(".001"):
            materials.setdefault(m.name[:-4], m)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    s.frame_set(1)
    planes = deck_group(s)
    old = find(s, "Bridge watch • binoculars")
    lookout(s, old.users_collection[0], old)
    sub = find(s, "USS Nautilus SS-168")
    refine_sub(sub.users_collection[0], sub)
    cameras = {m.frame: m.camera for m in s.timeline_markers}
    photograph_keys(
        cameras[1], 1, 67, lambda u: ((72 - 26 * u, -230 + 14 * u, 133 - 15 * u), (-4 - 6 * u, 0, 14), 30.7)
    )
    parked = make_camera(cameras[103].users_collection[0], "A2 • across the parked aircraft", planes[0].parent)
    s.timeline_markers.new(parked.name, frame=36).camera = parked
    photograph_keys(
        parked,
        36,
        67,
        lambda u: ((-15.5 - 5 * u, -21.0 + 2.4 * u, 34.5 - 0.75 * u), (-71 - 2 * u, 0.3, 21.3), 37.5),
    )
    # Show the instrument obliquely from close enough to read the hinge and the eye contact.
    photograph_keys(
        cameras[103],
        103,
        144,
        lambda u: ((15.32 + 0.05 * u, -9.61 + 0.18 * u, 22.02 + 0.08 * u), (13.95, -9.30, 21.96 + 0.045 * u), 49.5),
    )
    # The same five-second underwater beat now includes an exterior tracking detail.
    close = make_camera(cameras[313].users_collection[0], "F2 • along the fairwater", sub)
    s.timeline_markers.new(close.name, frame=376).camera = close
    photograph_keys(
        close,
        376,
        432,
        lambda u: ((19.5 - 7.5 * u, -28.8 + 2 * u, 13.5 - 0.75 * u), (0.9 - 1.25 * u, 0, 7.35), 37.0 + 1.0 * u),
    )
    s.name = "Akagi • Midway | revised deck and lookout"
    s["Deck aircraft"] = "8 Aichi D3A1 and 6 Mitsubishi A6M2 on deck; illustrative positioning."
    s["Optics reference"] = (
        "Australian War Memorial REL35602, Oda 7-power Imperial Japanese Navy hand-held binocular."
    )
    s["Submarine reference"] = (
        "19-N-29177 and 19-N-29179, 15 April 1942. The submerged shape and finishes are an interpretation."
    )
    s.render.filepath = "//akagi-1942-midway-revised-edit.mp4"
    s.frame_set(1)
    s.camera = cameras[1]
    for o in planes:
        assert not o.hide_render and o.parent == find(s, "Deck • gentle")
        assert abs(o.location.y) + max(abs(v.co.y) for v in o.data.vertices) < deckwidth(o.location.x) + 0.02, (
            o.name
        )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "akagi-1942-midway-revised.blend"), compress=True)


if __name__ == "__main__":
    revise(bpy.context.scene)
