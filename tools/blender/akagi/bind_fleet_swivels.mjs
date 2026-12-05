// Bake rigid vertex labels onto the original web exports without rebuilding their compressed geometry.
// Usage: node tools/blender/akagi/bind_fleet_swivels.mjs INPUT_DIRECTORY OUTPUT_DIRECTORY [MODEL ...]
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import {join} from 'node:path';
import {MeshoptDecoder} from '../../../runtime/vendor/meshopt-decoder.mjs';
import {SWIVELS} from '../../../lib/fleet-swivels.mjs';

const [input, output, ...models] = process.argv.slice(2);
if (!input || !output || input === output) throw Error('Supply separate input and output directories');
await MeshoptDecoder.ready;
await mkdir(output,{recursive:true});

function sheer(model,x) {
    const [length,aft,bow,step] = model==='northampton' ? [182.96,5.40,8.8,-.14] :
        model==='hammann' ? [106.15,3.32,5.72,.105] : [118.5,3.30,5.75,.145];
    const t=x/length, base=aft+.85*(Math.max(t,0)*2)**2;
    const rise = t < step ? (bow-aft-.22)*Math.max(0,(t-step+.027)/.027) :
        bow-aft-.22+.60*(t-step)/(.5-step);
    return base+rise;
}

// Select complete connected pieces in the authored shape's local box. Fixed platforms and pedestals stay on the hull.
function boxes(model,rig) {
    const {name,x,port} = rig;
    if (model==='ship') {
        if (name==='casemate') return [[-.35,4.98,-.26,.26,5.93,6.65]];
        if (name==='gallery') return [[-.68,1.68,-.45,.45,18.17,19.09]];
        return [[-1.95,1.95,-2.02,2.02,11.70,14.18],[-.1,3.76,-.75,.75,13.20,14.18]];
    }
    if (model==='haruna') {
        if (name==='casemate') return [[-.20,4.17,-.23,.23,6.83,7.49]];
        const z = x===69 ? 8.25 : x===48.4 ? 10.34 : x===-46.3 ? 8.6 : 5.65;
        return [[-6.4,6.4,-5.35,5.35,z+.95,z+5.13],[4.10,16.95,-2.95,2.95,z+1.90,z+3.76]];
    }
    const cruiser = model==='northampton', sims = model==='hammann';
    if (name==='turret') {
        const raised = cruiser && x===45.7 ? 3.65 : sims && x>0 && x<30 ? 2.10 : !cruiser && x<0 && x> -36 ? 2.06 : 0;
        const z = (x>0 ? sheer(model,x) : cruiser ? sheer(model,x) : sims ? 3.32 : 3.30)+raised;
        const b = cruiser ? 8.61 : x<0 ? 4.06 : raised ? 3.85 : 4.2;
        return [[-.64*b,.64*b,-.52*b,.52*b,z+.32,z+b*.49+.66],
            [.34*b,1.80*b,-.34*b,.34*b,z+.28*b+.02,z+.49*b+.68]];
    }
    if (name==='light') {
        const z = cruiser ? x>0 ? sheer(model,28)-.12+3.20+.16 : 5.40-.12+3.48+.16 :
            sims && x<0 ? 3.32-.12+2.1+.16+.11 : (sims ? 3.32 : 3.30)-.20+1.59+.16+.10;
        return [[-1.20,1.95,-.91,.91,z+.37,z+2.30]];
    }
    const z = sims ? 3.42 : x>0 ? 3.30-.20+1.59+.16 : 3.30;
    return [[-2.40,2.40,-1.13,1.13,z+.49,z+1.51],
        ...(rig.slide ? [[-1.09,1.09,-1.09,1.09,z-.02,z+.58]] : [])];
}

function encode(g,bin,model) {
    const root = g.nodes[0], mesh = g.meshes[root.mesh], rigs = SWIVELS[model];
    if (mesh.primitives.some(p=>p.attributes._SWIVEL !== undefined)) throw Error(model+' already bound');
    const bounds = rigs.map(rig=>boxes(model,rig));
    const counts = rigs.map(()=>0), chunks=[bin], decoded=new Map();
    let size=bin.length;
    function append(bytes) {
        const index=g.bufferViews.push({buffer:0,byteOffset:size,byteLength:bytes.length})-1;
        const padding=Buffer.alloc((-bytes.length)&3);
        chunks.push(bytes,padding); size+=bytes.length+padding.length;
        return index;
    }
    function view(i) {
        if (decoded.has(i)) return decoded.get(i);
        const v=g.bufferViews[i], e=v.extensions.EXT_meshopt_compression, data=Buffer.alloc(v.byteLength);
        MeshoptDecoder.decodeGltfBuffer(data,e.count,e.byteStride,bin.subarray(e.byteOffset,e.byteOffset+e.byteLength),e.mode,e.filter);
        decoded.set(i,data);return data;
    }
    for (const p of mesh.primitives) {
        const pos=g.accessors[p.attributes.POSITION], ix=g.accessors[p.indices];
        const xyz=view(pos.bufferView), triangles=view(ix.bufferView), stride=g.bufferViews[pos.bufferView].byteStride;
        const candidates = [], parents=new Int32Array(pos.count), welded=new Map();
        for (let i=0;i<pos.count;i++) {
            const at=(pos.byteOffset||0)+i*stride;
            const a=xyz.readUInt16LE(at), b=xyz.readUInt16LE(at+2), c=xyz.readUInt16LE(at+4);
            const key=a+b*65536+c*4294967296;
            parents[i]=welded.get(key) ?? i; welded.set(key,parents[i]);
            const x=root.translation[0]+root.scale[0]*a, y=root.translation[1]+root.scale[1]*b;
            const port=-(root.translation[2]+root.scale[2]*c);
            const fits=[];
            for (const [j,r] of rigs.entries()) {
                const dx=x-r.x, dy=port-r.port, cs=Math.cos(r.rest), sn=Math.sin(r.rest);
                const u=dx*cs+dy*sn, v=dy*cs-dx*sn;
                if (bounds[j].some(([a,b,c,d,lo,hi])=>u>=a && u<=b && v>=c && v<=d && y>=lo && y<=hi)) fits.push(j);
            }
            candidates.push(fits);
        }
        function group(i) {
            while (parents[i]!==i) {parents[i]=parents[parents[i]];i=parents[i];}
            return i;
        }
        const bytes=ix.componentType===5125 ? 4 : 2;
        for (let i=0;i<ix.count;i+=3) {
            const at=(ix.byteOffset||0)+i*bytes;
            const a=group(triangles.readUIntLE(at,bytes)), b=group(triangles.readUIntLE(at+bytes,bytes));
            const c=group(triangles.readUIntLE(at+2*bytes,bytes));parents[b]=a;parents[c]=a;
        }
        const labels=new Map();
        for (let i=0;i<pos.count;i++) {
            const id=group(i), list=candidates[i];
            labels.set(id,labels.has(id) ? labels.get(id).filter(j=>list.includes(j)) : list);
        }
        const indices=[], values=[];
        for (let i=0;i<pos.count;i++) {
            const [j]=labels.get(group(i));
            if (j!==undefined) {counts[j]++;indices.push(i);values.push(j+1);}
        }
        const attr={componentType:5121,type:'SCALAR',count:pos.count};
        if (values.length) {
            const wide=pos.count>65536, packed=Buffer.alloc(indices.length*(wide?4:2));
            indices.forEach((v,i)=>packed.writeUIntLE(v,i*(wide?4:2),wide?4:2));
            attr.sparse={count:values.length,indices:{bufferView:append(packed),componentType:wide?5125:5123},
                values:{bufferView:append(Buffer.from(values))}};
        }
        p.attributes._SWIVEL=g.accessors.push(attr)-1;
    }
    for (const [j,n] of counts.entries()) if (n<12) throw Error(model+' empty fitting '+JSON.stringify(rigs[j])+' '+n);
    g.buffers[0].byteLength=size;
    const json=Buffer.from(JSON.stringify(g)), pad=Buffer.alloc((-json.length)&3,32);
    const header=Buffer.alloc(20), chunk=Buffer.alloc(8);
    header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+json.length+pad.length+size,8);
    header.writeUInt32LE(json.length+pad.length,12);header.write('JSON',16);
    chunk.writeUInt32LE(size);chunk.write('BIN\0',4);
    console.log(model,counts.join(' '));
    return Buffer.concat([header,json,pad,chunk,...chunks]);
}

for (const model of models.length ? models : Object.keys(SWIVELS)) {
    const file=await readFile(join(input,model+'.glb')), end=20+file.readUInt32LE(12);
    await writeFile(join(output,model+'.glb'),encode(JSON.parse(file.subarray(20,end)),file.subarray(end+8),model));
}
