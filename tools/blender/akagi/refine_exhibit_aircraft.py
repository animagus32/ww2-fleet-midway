"""Add photo-referenced exterior fittings to the packed Midway project and export the same geometry.
Usage: blender -b <fleet.blend> --python-exit-code 1 -P refine_exhibit_aircraft.py -- <output directory>
"""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from airframe_detail import build_details as build_single
from refit_midway import val_stance


KINDS = {
    'wildcat':'F4F-4',
    'dauntless':'SBD-3',
    'zero':'A6M2',
    'val':'D3A1',
    'devastator':'TBD-1',
}
DETAIL = 'Midway exterior detail object'


def export_objects(objects, filename):
    bpy.ops.object.select_all(action='DESELECT')
    for item in objects:
        item.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(filename), export_format='GLB', use_selection=True,
        export_animations=False, export_cameras=False, export_lights=False,
        export_yup=True, export_gpu_instances=True,
    )


def fitted_to(body):
    if body.name.startswith('CV-5 | SBD-3 deck aircraft'):
        return 'SBD-3', 'deck', 'yorktown'
    if body.name.startswith('CV-5 | TBD-1 deck aircraft'):
        return 'TBD-1', 'deck', 'yorktown'
    label = body.data.name
    kind = next((name for name in KINDS.values() if label.startswith(name)), None)
    if not kind or not ('reconstructed airframe' in label or 'corrugated wings' in label):
        return None
    park = 'spotted aft' in body.name or 'deck reserve' in body.name
    variant = 'ground-aligned' if kind == 'D3A1' else 'flight'
    return kind, variant, 'park' if park else None


def follow_visibility(detail, body):
    # Parenting follows the pose but does not propagate Blender visibility keys.
    for prop in ('hide_render', 'hide_viewport'):
        driver = detail.driver_add(prop).driver
        driver.type = 'AVERAGE'
        source = driver.variables.new()
        source.name = 'airframe_hidden'
        source.type = 'SINGLE_PROP'
        source.targets[0].id = body
        source.targets[0].data_path = prop


def build(directory, selected=KINDS):
    scene = bpy.context.scene
    if not scene.get('Wind and spray exhibit'):
        raise ValueError('Open the merged Midway exhibit with animated wind and spray.')
    scene.frame_set(1)
    for item in list(scene.objects):
        if item.get(DETAIL):
            bpy.data.objects.remove(item, do_unlink=True)
    out = directory / 'airframe-details'
    out.mkdir(parents=True, exist_ok=True)

    draft = bpy.data.collections.new('Draft aircraft details')
    scene.collection.children.link(draft)

    templates = {}
    for key in selected:
        kind = KINDS[key]
        if kind in ('SBD-3', 'TBD-1'):
            from us_airframe_detail import build_details as build_us
            templates[kind, 'flight'] = build_us(draft, kind, variant='flight')
            templates[kind, 'deck'] = build_us(draft, kind, variant='deck')
        else:
            templates[kind, 'flight'] = build_single(draft, kind)
        export_objects([templates[kind, 'flight']], out / f'{key}.glb')

    if ('D3A1', 'flight') in templates:
        plane = templates['D3A1', 'flight']
        data = plane.data.copy()
        data.transform(val_stance())
        val = bpy.data.objects.new('D3A1 | Ground-aligned exterior fittings', data)
        draft.objects.link(val)
        templates['D3A1', 'ground-aligned'] = val

    deck_copies = {'park': [], 'yorktown': []}
    installed = 0
    for body in list(scene.objects):
        if body.type != 'MESH':
            continue
        style = fitted_to(body)
        if style is None or style[:2] not in templates:
            continue
        kind, variant, deck = style
        source = templates[kind, variant]
        detail = bpy.data.objects.new(body.name.split('|')[0].strip() + ' | exterior detail', source.data)
        detail[DETAIL] = True
        for collection in body.users_collection:
            collection.objects.link(detail)
        detail.parent = body
        follow_visibility(detail, body)
        installed += 1
        if deck:
            copy = bpy.data.objects.new(detail.name + ' export', detail.data)
            draft.objects.link(copy)
            copy.matrix_world = body.matrix_local
            deck_copies[deck].append(copy)
    for key, objects in deck_copies.items():
        if objects:
            export_objects(objects, out / f'{key}.glb')

    for obj in list(draft.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(draft)
    scene['Aircraft exterior detail edition'] = 1
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.preferences.filepaths.save_version = 0
    path = directory / 'midway-fleet.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('Detailed native aircraft:', installed, flush=True)


if __name__ == '__main__':
    arguments = sys.argv[sys.argv.index('--') + 1:]
    build(Path(arguments[0]), arguments[1:] or KINDS)
