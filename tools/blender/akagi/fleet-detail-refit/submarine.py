"""Finish the wooden deck margin, lifelines, bridge & deck fittings for Nautilus in ship metres."""
import math
from pathlib import Path
import sys

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from forms import MeshPart, box, pipe, rod, sheet
from midway_submarine import CASING, casing
from surface_finish import MICRO, UV


def half_plane(points, distance):
    result = []
    for previous, current in zip(points[-1:] + points[:-1], points):
        a, b = distance(previous), distance(current)
        if (a < 0) != (b < 0):
            t = a / (a - b)
            result.append(tuple(p + t * (q - p) for p, q in zip(previous, current)))
        if b >= 0:
            result.append(current)
    return result


def deck_ends(part):
    for row in range(-18, 19):
        y = row * .216
        for j in range(-10, 10):
            a = j * 5.75 + (row % 3) * 1.65
            b = a + 5.714
            if a >= -48 and b <= 55 and min(casing(a)[0], casing(b)[0]) >= abs(y) + .30:
                continue  # A full-length original board already occupies this interval.
            for (x0, _, _), (x1, _, _) in zip(CASING, CASING[1:]):
                l, r = max(a, x0, -48), min(b, x1, 55)
                if r - l < .012:
                    continue
                points = [(l, y - .099), (r, y - .099), (r, y + .099), (l, y + .099)]
                for sign in (-1, 1):
                    points = half_plane(points, lambda xy: casing(xy[0])[0] - .20 - sign * xy[1])
                if len(points) < 3:
                    continue
                top = [(x, v, casing(x)[1] + .044 - .024 * abs(v) / casing(x)[0]) for x, v in points]
                part.geom(top, [tuple(range(len(top)))], 'Sub • damp teak %d' % ((row + j) % 3))


def rail_ends(part):
    stations = (-38, -32, -26, -20, -14, -8, 0, 8, 14, 20, 26, 32, 38)
    for s in (-1, 1):
        def point(x, h):
            w, z = casing(x)
            return (x, s * (w - .35), z + h)
        for start, next_post in zip(stations, stations[1:]):
            end = start + 4.95
            for h in (.40, .71):
                rod(part, point(end, h), point(next_post, h), .017, 'Sub • worn upper edges', n=5)
        end = stations[-1] + 4.95
        rod(part, point(end, 0), point(end, .72), .032, 'Sub • edge metal', n=6)


def deck_and_bridge_fittings(part):
    """Add cleats, mooring chocks, hatch handwheels, ready-ammo cylinders & periscope collars."""
    # Paired mooring cleats & fairlead chocks along the narrowing bow & stern timber casing
    # (prominent in the bow-deck close-up lens).
    for x in (48.0, 41.0, 31.0, 21.5, -29.0, -41.0):
        w, z = casing(x)
        if w < 1.35:
            continue
        for s in (-1, 1):
            y = s * (w - .56)
            zz = z + .04 - .02 * abs(y) / w
            box(part, x, y, zz + .045, .64, .22, .09, 'Sub • edge metal')
            for dx in (-.16, .16):
                rod(part, (x + dx, y, zz + .08), (x + dx, y, zz + .24), .068, 'Sub • worn upper edges', n=8)
            rod(part, (x - .34, y, zz + .24), (x + .34, y, zz + .24), .055, 'Sub • worn upper edges', n=8)

    # Escape-hatch locking handwheels atop the three circular deck hatches (-32.8, 25.7, 38.2).
    for hx in (-32.8, 25.7, 38.2):
        hz = casing(hx)[1] + .24
        ring = [(hx + .22 * math.cos(math.tau * k / 14), .22 * math.sin(math.tau * k / 14), hz + .08)
                for k in range(15)]
        pipe(part, ring, .020, 'Sub • worn upper edges', 6)
        for k in range(4):
            a = k * math.pi / 4
            rod(part, (hx - .22 * math.cos(a), -.22 * math.sin(a), hz + .08),
                (hx + .22 * math.cos(a), .22 * math.sin(a), hz + .08), .016, 'Sub • edge metal', n=5)
        rod(part, (hx, 0, hz), (hx, 0, hz + .09), .048, 'Sub • edge metal', n=8)

    # Ready-service 6-inch deck-gun watertight ammunition stowage cylinders near forward gun (x=15.7).
    for s in (-1, 1):
        w, z = casing(19.6)
        rod(part, (19.6, s * 1.42, z + .04), (19.6, s * 1.42, z + .92), .22, 'Sub • fairwater', .22, 12)
        rod(part, (19.6, s * 1.42, z + .90), (19.6, s * 1.42, z + .98), .25, 'Sub • edge metal', .25, 12)

    # Fairwater forward spray deflector lip & periscope optical sun-visors + SD radar cross-mast.
    for s in (-1, 1):
        lip = [(2.0, s * 1.98, 10.16), (4.6, s * 1.84, 10.05), (6.3, s * 1.54, 9.69), (7.5, s * 1.16, 9.50)]
        pipe(part, lip, .048, 'Sub • worn upper edges', 6)
    # Compact SD air-search radar cross-dipole atop the aft mast shear.
    rod(part, (-1.95, 0, 10.66), (-1.95, 0, 13.85), .075, 'Sub • mast steel', .042, 8)
    for dz in (13.25, 13.75):
        rod(part, (-1.95, -.58, dz), (-1.95, .58, dz), .024, 'Sub • worn upper edges', n=5)
        rod(part, (-2.53, 0, dz), (-1.37, 0, dz), .024, 'Sub • worn upper edges', n=5)


def append_mesh(obj, draw):
    if obj.get('1942 deck margin refit'):
        return
    part = MeshPart(None, obj.name)
    draw(part)
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    slots = {m.name: i for i, m in enumerate(mesh.materials)}
    labels = list(part.slots)
    verts = [bm.verts.new(co) for co in part.verts]
    length, beam, low, high = 119, 16, -6, 17
    atlas, grain = (bm.loops.layers.uv.get(name) for name in (UV, MICRO))
    for indices, label, smooth in zip(part.faces, part.ids, part.smooth):
        face = bm.faces.new([verts[i] for i in indices])
        name = labels[label]
        if name not in slots:
            continue
        face.material_index = slots[name]
        face.smooth = smooth
        face.normal_update()
        wooden = 'teak' in name
        top = wooden or abs(face.normal.z) > .735
        for corner in face.loops:
            x, y, z = corner.vert.co
            u = x + (y * .83 if not top and abs(face.normal.x) > .79 else 0)
            v = y if top else z
            band = (3 if wooden else 2) if top else int(y >= 0)
            h = y / beam + .5 if top else (z - low) / (high - low)
            if atlas:
                corner[atlas].uv = (max(.0002, min(.9998, u / length + .5)),
                                    (band + max(.001, min(.999, h))) / 4)
            if grain:
                corner[grain].uv = (u / (3.67 if wooden else 1.31), v / (.83 if wooden else 1.09))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj['1942 deck margin refit'] = True


def apply(scene):
    names = [('Nautilus | Floodable casing', deck_ends), ('Nautilus | Deck and stern fittings', rail_ends)]
    result = []
    for prefix, draw in names:
        obj = next(o for o in scene.objects if o.name.startswith(prefix))
        append_mesh(obj, draw)
        result.append(obj)
    return result
