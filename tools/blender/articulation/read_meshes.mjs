// Read the published (quantized) geometry in Blender's metre coordinate system.
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {GLTFLoader,Vector3,Matrix3} from '../../../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../../../runtime/vendor/meshopt-decoder.mjs';

const root=fileURLToPath(new URL('../../../runtime/fleet/',import.meta.url));
const [dest,...models]=process.argv.slice(2);
const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
// Only geometry is sampled here. Web materials keep their original images.
loader.register(()=>({name:'geometry-only',loadTexture:()=>Promise.resolve(null)}));
for(const id of models){
    const folder=join(dest,id);
    await mkdir(folder,{recursive:true});
    const rows=[];
    for(const [source,path] of [['base',id+'.glb'],['detail','exhibit/airframe-details/'+id+'.glb']]){
        let bytes;
        try { bytes=await readFile(join(root,path)); } catch(e){if(source==='detail'&&e.code==='ENOENT')continue;throw e;}
        const {scene,parser}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
        scene.updateMatrixWorld(true);
        const writes=[], images=new Map();
        scene.traverse(mesh=>{
            if(!mesh.isMesh||mesh.isInstancedMesh)return;
            const association=parser.associations.get(mesh);
            if(association?.primitives===undefined)return;
            const key=[source,association.meshes,association.primitives].join('-');
            if(rows.some(row=>row.key===key))return;
            const g=mesh.geometry, p=new Vector3(), norm=new Matrix3().getNormalMatrix(mesh.matrixWorld);
            const matDef=parser.json.meshes[association.meshes].primitives[association.primitives].material;
            const texture=parser.json.materials[matDef]?.pbrMetallicRoughness?.baseColorTexture;
            const transform=texture?.extensions?.KHR_texture_transform||{};
            let filename=null;
            if(texture&&g.attributes.uv){
                const imageIndex=parser.json.textures[texture.index].source;
                const img=parser.json.images[imageIndex];
                filename=source+'-image-'+imageIndex+(img.mimeType==='image/jpeg'?'.jpg':'.png');
                if(!images.has(filename)){
                    images.set(filename,true);
                    writes.push(parser.getDependency('bufferView',img.bufferView).then(data=>writeFile(join(folder,filename),Buffer.from(data))));
                }
            }
            const data=new Float32Array(g.attributes.position.count*8);
            const [sx,sy]=transform.scale||[1,1], [tx,ty]=transform.offset||[0,0];
            const angle=transform.rotation||0, co=Math.cos(angle), si=Math.sin(angle);
            for(let i=0;i<g.attributes.position.count;i++){
                p.fromBufferAttribute(g.attributes.position,i).applyMatrix4(mesh.matrixWorld);
                data.set([p.x,-p.z,p.y],8*i);
                p.fromBufferAttribute(g.attributes.normal,i).applyNormalMatrix(norm);
                data.set([p.x,-p.z,p.y],8*i+3);
                if(filename){
                    const u=g.attributes.uv.getX(i)*sx, v=g.attributes.uv.getY(i)*sy;
                    data.set([tx+co*u-si*v,1-(ty+si*u+co*v)],8*i+6);
                }
            }
            const indices=Uint32Array.from(g.index.array);
            writes.push(writeFile(join(folder,key+'.v'),Buffer.from(data.buffer)),writeFile(join(folder,key+'.i'),Buffer.from(indices.buffer)));
            const m=mesh.material;
            rows.push({key,name:m.name,color:m.color.toArray(),metal:m.metalness,rough:m.roughness,image:filename});
        });
        await Promise.all(writes);
    }
    await writeFile(join(folder,'meshes.json'),JSON.stringify(rows));
}
