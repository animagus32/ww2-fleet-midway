"""Keep the exhibit and materials intact; substitute the revised mesh payloads."""
import argparse
import base64
import json
from pathlib import Path
import re
import struct
import subprocess


def unpack(path):
    raw=path.read_bytes();length=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+length]),raw[28+length:]


def write(path,doc,blob):
    doc['buffers'][0]['byteLength']=len(blob)
    hdr=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    hdr+=b' '*(-len(hdr)%4)
    path.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(hdr)+len(blob),len(hdr),0x4e4f534a)+hdr+struct.pack('<II',len(blob),0x004e4942)+blob)


def stem(name):return re.sub(r'(\.\d{3})+$','',name.removeprefix('Web '))


def pack(original,page,resources,scratch,sub,cv,packer):
    names=json.loads((scratch/'nodes.json').read_text())
    targets={'ship':['sideboats','quarter'],'haruna':['haruna'],'arashi':['arashi'],'nowaki':['nowaki'],
             'hammann':['hammann'],'northampton':['northampton'],'sub':['sub','casing','fairwater'],'yorktown':['cvboats','cvhull']}
    contents=original.read_text()
    found=re.search(r'(<script[^>]*id="resources"[^>]*>)(.*?)(</script>)',contents,re.S)
    embedded=json.loads(found[2])
    for key,parts in targets.items():
        doc,blob=unpack({'sub':sub,'yorktown':cv}.get(key,resources/(key+'.raw.glb')))
        palette={stem(m['name']):i for i,m in enumerate(doc['materials'])}
        for patch in parts:
            obj=names[patch]
            old=next(n for n in doc['nodes'] if n.get('name','') in (obj,obj+' display','Exhibit '+obj))
            addition,extra=unpack(scratch/(patch+'.raw.glb'))
            assert len(addition['meshes'])==len(addition['nodes'])==1
            mesh=addition['meshes'][0]
            views=len(doc['bufferViews']);acc=len(doc['accessors'])
            for v in addition['bufferViews']:v['byteOffset']=v.get('byteOffset',0)+len(blob)
            for a in addition['accessors']:a['bufferView']+=views
            for prim in mesh['primitives']:
                prim['indices']+=acc
                prim['attributes']={k:v+acc for k,v in prim['attributes'].items()}
                mat=addition['materials'][prim['material']]
                label=stem(mat['name'])
                if label not in palette:
                    assert label.startswith('Small craft |') and not any('Texture' in str(v) for v in mat.values())
                    palette[label]=len(doc['materials'])
                    doc['materials'].append(dict(mat,name=label))
                prim['material']=palette[label]
            doc['meshes'][old['mesh']]=mesh
            doc['bufferViews']+=addition['bufferViews'];doc['accessors']+=addition['accessors'];blob+=extra
        raw=scratch/(key+'.merged.glb');out=scratch/(key+'.web.glb');write(raw,doc,blob)
        subprocess.run([packer,'-i',str(raw),'-o',str(out),'-cc','-vp','18','-vn','12','-vt','14','-km']+(['-kn'] if key=='yorktown' else []),check=True,stdout=subprocess.DEVNULL)
        embedded['models'][key]=base64.b64encode(out.read_bytes()).decode()
    page.write_text(contents[:found.start(2)]+json.dumps(embedded,separators=(',',':'),ensure_ascii=False)+contents[found.end(2):])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for arg in ('original','page','resources','scratch','sub','cv','packer'):ap.add_argument(arg,type=Path)
    args=ap.parse_args();pack(args.original,args.page,args.resources,args.scratch,args.sub,args.cv,str(args.packer))

