"""Create the still-review edition of the Midway scene from the revised deck and submarine."""

from pathlib import Path
import math, sys
import bpy
from mathutils import Matrix, Vector, Euler
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import crew_detail_materials as fabric
from crew_detail_head import face, eyes, cap, hair_shader
from crew_detail_hands import rolled_cuff, neckerchief
from crew_detail_grip import anatomical_grip
from forms import MeshPart, materials
from scramble_crew import head as old_near_head, body as old_shirt
from sortie_life import head as old_distant_head, place_new
from ship import deckz
from build_launch_film import make_camera


def named(s, prefix):
    return next(o for o in s.objects if o.name.startswith(prefix))


def pose_points(o, transform):
    o.data.transform(transform)
    o.data.update()


def follow_pose(child, owner, deform):
    child.parent = owner
    if not deform:
        return
    keys = owner.data.shape_keys
    child.shape_key_add(name="Rest")
    k = child.shape_key_add(name=keys.key_blocks[1].name)
    for vert in k.data:
        vert.co = deform(vert.co)
    curve = k.driver_add("value")
    variable = curve.driver.variables.new()
    variable.name = "pose"
    variable.type = "SINGLE_PROP"
    target = variable.targets[0]
    target.id_type = "KEY"
    target.id = keys
    target.data_path = keys.key_blocks[1].path_from_id("value")
    curve.driver.type = "AVERAGE"


def replace_head_geometry(owner, legacy, arm=False, neck_height=None):
    tree = KDTree(len(legacy.verts))
    for j, v in enumerate(legacy.verts):
        tree.insert(Vector(v), j)
    tree.balance()
    hidden = set()
    for v in owner.data.vertices:
        if tree.find(v.co)[2] < 0.000042:
            hidden.add(v.index)
    if neck_height is not None:
        for p in owner.data.polygons:
            name = owner.data.materials[p.material_index].name
            if (arm and name.startswith(("Dress | skin", "Optics • brown carrying strap"))) or (
                name.startswith("Drill • blue serge") and p.center.z > neck_height + 0.25
            ):
                hidden.update(p.vertices)
    assert len(hidden) > 700, (owner.name, len(hidden))
    group = owner.vertex_groups.new(name="Earlier portrait geometry")
    group.add(list(hidden), 1, "REPLACE")
    mod = owner.modifiers.new("Use refined portrait", "MASK")
    mod.vertex_group = group.name
    mod.invert_vertex_group = True
    print(owner.name, "masked vertices:", len(hidden))


def jacket(owner, dark=False):
    for i, m in enumerate(owner.data.materials):
        n = m.name
        if n.startswith(("Drill • bleached linen", "Dress | faded shirt", "Dress | cotton drill")):
            key = fabric.BLUE if dark else fabric.COTTON
        elif n.startswith(("Dress | faded navy", "Drill • indigo fatigue")):
            key = fabric.BLUE
        elif n.startswith("Drill • blue serge"):
            key = fabric.PANTS
        elif n.startswith("Dress | skin") and not n.startswith("Dress | skin shade"):
            key = fabric.SKIN
        else:
            continue
        owner.data.materials[i] = materials[key]


def portrait(collection, owner, transform, variant, deform, blue=False):
    parts = [
        face(collection, variant),
        eyes(collection),
        cap(collection, variant * 0.31, fabric.BLUE if blue else fabric.COTTON),
    ]
    for ob in parts:
        ob.name = owner.name.split(" •")[0] + " | " + ob.name.split(" | ")[-1]
        pose_points(ob, transform)
        follow_pose(ob, owner, deform)
    return parts


def add_review_camera(col, title, parent, pos, target, lens):
    cam = make_camera(col, title, parent)
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.03
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector(target) - Vector(pos)).length
    cam.data.dof.aperture_fstop = 7.1
    return cam


def main():
    s = bpy.context.scene
    assert Path(bpy.data.filepath).stem == "akagi-1942-midway-revised"
    s.frame_set(1)
    col = bpy.data.collections.new("19 | Deck crew portrait details")
    s.collection.children.link(col)
    fabric.setup()
    hair_shader()
    for m in bpy.data.materials:
        materials.setdefault(m.name, m)
    people = [named(s, n) for n in ["Deck lookout •", "Hose team •", "Deck hand • taking"]]
    for j, owner in enumerate(people):
        watch = j == 0
        mode = "watch" if watch else "carry"
        hip = 0.9 if watch else 0.82
        pivot = Vector((0.080 + (0.045 if watch else 0.15) * 0.494 - 0.012, 0, hip + 0.495 - 0.026))
        rot = Euler(tuple(map(math.radians, (4, -7 if watch else 8, -12 if watch else -61)))).to_matrix()
        trans = Matrix.Translation(pivot) @ rot.to_4x4()
        legacy = MeshPart(col, "Mask source")
        old_near_head(legacy, pivot, mode)
        front = MeshPart(col, "Previous overlays")
        blank = MeshPart(col, "Shirt body")
        old_shirt(front, blank, mode, "Drill • bleached linen")
        legacy.verts.extend(v for v in front.verts if v[2] > hip + 0.032)
        replace_head_geometry(owner, legacy, arm=watch, neck_height=hip)
        bent = Euler((0, math.radians(-6.4), math.radians(2))).to_matrix()

        def deform(point):
            if watch:
                return pivot + bent @ (point - pivot)
            h = max(0, min(1, (point.z - 0.28) / 1.14))
            return point + Vector((0.23 * h, 0, -0.48 * h))

        portrait(col, owner, trans, (0, 1, -1)[j], deform)
        collar = neckerchief(col, owner, hip)
        if j == 2:
            for index, mat in enumerate(collar.data.materials):
                if mat.name in (fabric.COTTON, fabric.SEAM):
                    collar.data.materials[index] = materials[fabric.BLUE]
        follow_pose(collar, owner, None if watch else deform)
        if watch:
            pupil = pivot + rot @ Vector((0.094, 0, 0.154))
            from crew_detail_hands import leather_strap

            strap = leather_strap(col, rot, pupil, pivot)
            follow_pose(strap, owner, lambda pt: pt.lerp(deform(pt), max(0.15, min(1, (pt.z - pivot.z) / 0.14))))
            for side in (-1, 1):
                wrist = pupil + rot @ Vector((0.054, side * 0.099, -0.063))
                elbow = Vector((0.155, side * 0.253, hip + 0.248))
                cuff = elbow.lerp(wrist, 0.27)
                skin, actual_wrist = anatomical_grip(col, rot, pupil, side, elbow)
                roll = rolled_cuff(col, rot, actual_wrist, cuff)
                direction = actual_wrist - cuff

                def move_arm(point):
                    t = max(0, min(1, (point - cuff).dot(direction) / direction.length_squared))
                    weight = 0.16 + 0.84 * t * t * (3 - 2 * t)
                    return point.lerp(deform(point), weight)

                follow_pose(skin, owner, move_arm)
                follow_pose(roll, owner, lambda pt: pt.lerp(deform(pt), 0.18))
        jacket(owner, dark=j == 2)
    background = [
        ("Aft • shielding", -77.40, 13.20, 14, "watch", 1.00),
        ("Aft • watching", -65.8, 12.92, 5, "rest", 0.98),
        ("Island • mechanic", -14.91, 12.05, 58, "kneel", 1.03),
        ("Starboard • tracking", -24.13, -13.70, 11, "watch", 0.995),
        ("Starboard • wingtip", -34.14, -14.02, 162, "rest", 1.015),
    ]
    for k, (name, x, y, heading, mode, scale) in enumerate(background):
        owner = named(s, name)
        kneel = mode == "kneel"
        hip = 0.63 if kneel else 0.93
        neck = Vector((0.22 if kneel else 0.025, 0, hip + (0.46 if kneel else 0.57)))
        center = neck + Vector((0.006, 0, 0.146))
        tilt = -0.28 if kneel else 0.16 if mode == "watch" else 0.015
        legacy = MeshPart(col, "Mask source")
        old_distant_head(
            legacy, center, 0, "Dress | faded shirt" if mode == "watch" else "Dress | faded khaki", tilt
        )
        origin = Vector((x, y, deckz(x) + 0.030))
        place_new(legacy, 0, origin, heading, scale)
        replace_head_geometry(owner, legacy)
        trans = (
            Matrix.Translation(origin)
            @ Matrix.Rotation(math.radians(heading), 4, "Z")
            @ Matrix.Scale(scale, 4)
            @ Matrix.Translation(center)
            @ Matrix.Rotation(-tilt, 4, "Y")
            @ Matrix.Translation((-0.012, 0, -0.118))
        )
        portrait(col, owner, trans, (-1, 0.5, -0.55, 1, 0.75)[k], None, blue=k in (2, 4))
        jacket(owner)
    # Local soft sky bounce keeps eyes readable under the short peak in close-up.
    for owner, pos in [(people[0], (0.71, 0.45, 1.51)), (people[1], (0.76, -0.61, 1.52))]:
        data = bpy.data.lights.new("Portrait | soft daylight return", "AREA")
        data.energy = 1.2
        data.shape = "DISK"
        data.size = 0.88
        data.color = (0.89, 0.94, 1)
        light = bpy.data.objects.new(data.name, data)
        col.objects.link(light)
        light.parent = owner
        light.location = pos
        light.rotation_euler = (Vector((0.12, 0, 1.47)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    add_review_camera(col, "Portrait | lookout at the rail", people[0], (0.87, 0.59, 1.64), (0.14, 0.005, 1.50), 47)
    add_review_camera(
        col, "Portrait | grip from the side", people[0], (0.19, -0.79, 1.62), (0.18, -0.016, 1.53), 56
    )
    add_review_camera(col, "Portrait | canvas hose party", people[1], (0.97, -0.63, 1.49), (0.13, -0.02, 1.39), 52)
    s["Crew revision"] = (
        "Eight deck figures. Three foreground portraits, revised grips, cotton caps and separately editable trim."
    )
    s["Crew references"] = (
        "MakeHuman young_asian_male, CC0; Australian War Memorial REL31006, white cotton naval cap issued in May 1942."
    )
    s.frame_set(125)
    # Keep the original window on the still scene. A linked copy retains the complete camera edit.
    sequence = s.copy()
    sequence.name = "Akagi • Midway | edited camera sequence"
    sequence.use_fake_user = True
    for marker in list(s.timeline_markers):
        s.timeline_markers.remove(marker)
    s.camera = named(s, "Portrait | lookout at")
    s.render.engine = "CYCLES"
    s.cycles.samples = 64
    s.cycles.use_denoising = True
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
    s.render.use_sequencer = False
    s.render.image_settings.media_type = "IMAGE"
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = "//crew-portraits/lookout.png"
    s.name = "Akagi • Midway | deck crew still review"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "akagi-1942-midway-crew.blend"), compress=True)


if __name__ == "__main__":
    main()
