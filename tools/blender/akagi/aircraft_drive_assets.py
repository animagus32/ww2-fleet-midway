"""Preserve independently rotatable shafts in the existing offline aircraft models.

Usage: python3 aircraft_drive_assets.py page.html refitDir fleetDir gltfpack outputDir
The standalone and carrier meshes use the original reviewed geometry and materials.
"""
import argparse
import base64
import json
from pathlib import Path
import re
import struct
import subprocess


def unpack(blob):
    end = 20 + struct.unpack_from('<I',blob,12)[0]
    return json.loads(blob[20:end]), blob[end:]


def pack(doc,binary):
    chunk = json.dumps(doc, ensure_ascii=False, separators=(',',':')).encode()
    chunk += b' ' * (-len(chunk) % 4)
    return struct.pack('<4sIIII',b'glTF',2,20+len(chunk)+len(binary),len(chunk),0x4e4f534a)+chunk+binary


def yorktown(doc):
    # The compressed model already keeps the three-blade enamel and yellow-tip
    # primitives separate from the body, although all three share its origin.
    # Move only that branch to a new hub without repacking its binary payload.
    nodes = doc['nodes']
    for number, name in enumerate(('CV-5 | SBD-3 deck aircraft','CV-5 | SBD-3 deck aircraft.001')):
        plane = next(n for n in nodes if n.get('name') == name)
        def blade_mesh(node_id):
            prims = doc['meshes'][nodes[node_id]['mesh']]['primitives']
            return {doc['materials'][p['material']]['name'] for p in prims} == {'Air | blade enamel','Air | safety yellow'}
        child = next(i for i in plane['children'] if blade_mesh(i))
        hub_x = 4.08436012
        nodes[child]['translation'][0] -= hub_x
        rotor = {'name':f'air_drive_deck_us_sbd_{number}', 'translation':[hub_x,0,0],'children':[child]}
        plane['children'][plane['children'].index(child)] = len(nodes)
        nodes.append(rotor)


def park(doc, raw):
    nodes = doc['nodes']
    def is_blade_batch(node):
        attrs = node.get('extensions',{}).get('EXT_mesh_gpu_instancing',{}).get('attributes',{})
        if not attrs or doc['accessors'][attrs['TRANSLATION']]['count'] != 14:
            return False
        prims = doc['meshes'][node['mesh']]['primitives']
        return all('warm metal' in doc['materials'][p['material']]['name'] for p in prims)
    next(n for n in nodes if is_blade_batch(n))['name'] = 'deck_park_original_three_blade_batch'
    for kind,match in [('zero','reserve prop 1'),('val','D3A1 08 | parked propeller')]:
        source = next(n for n in raw['nodes'] if match in n.get('name',''))
        hub = {a:source[a] for a in ('translation','rotation','scale') if a in source}
        hub['name'] = 'air_drive_deck_jp_'+kind
        doc['scenes'][0]['nodes'].append(len(nodes))
        nodes.append(hub)


def prepare(page, refit, fleet, gltfpack, output):
    output.mkdir(parents=True,exist_ok=True)
    markup = page.read_bytes()
    resources = json.loads(re.search(rb'<script type="application/json" id="resources">(.+?)</script>',markup,re.S)[1])
    for key in ('wildcat','dauntless','zero','val','devastator','park','yorktown'):
        packed = key in ('wildcat','dauntless','yorktown','park')
        src = (fleet/'devastator.raw.glb') if key=='devastator' else refit/(key+'.fixed.glb')
        blob = base64.b64decode(resources['models'][key]) if packed else src.read_bytes()
        doc,binary = unpack(blob)
        if key == 'park':
            raw,_=unpack(src.read_bytes())
            park(doc,raw)
        elif key == 'yorktown':
            yorktown(doc)
        else:
            for node in doc['nodes']:
                name = node.get('name','')
                active = 'prop' in name.lower()
                if active:
                    country = 'jp' if key in ('park','zero','val') else 'us'
                    node['name'] = f'air_drive_air_{country}_{key}'
                elif not packed:
                    node.pop('name',None)
        target = output/(key+'.glb')
        if packed:
            target.write_bytes(pack(doc,binary))
        else:
            intermediate=output/(key+'.source.glb')
            intermediate.write_bytes(pack(doc,binary))
            subprocess.run([str(gltfpack),'-i',str(intermediate),'-o',str(target),'-cc','-kn','-km','-vp','16','-vn','12'],check=True)
            intermediate.unlink()
        after,_=unpack(target.read_bytes())
        axes=[n['name'] for n in after['nodes'] if n.get('name','').startswith('air_drive_')]
        if len(axes)!=(2 if key in ('park','yorktown') else 1):
            raise ValueError(f'{key} has unexpected propeller hierarchy: {axes}')
        print(key,target.stat().st_size,axes,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('page','refit','fleet','gltfpack','output'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    prepare(a.page,a.refit,a.fleet,a.gltfpack,a.output)

