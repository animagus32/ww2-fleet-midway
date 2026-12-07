// A refit only replaces the original triangles listed by its Blender export.
// Untouched primitives keep their original quantization, decals and fitting attributes.
export function installPartLayer(base, detail, layer) {
    let cuts;
    layer.scene.traverse(node=>{if(node.userData.cuts)cuts=JSON.parse(node.userData.cuts);});
    if(!cuts)throw Error('缺少活动件几何清单');
    for(const [source,asset] of [['base',base],['detail',detail]]){
        if(!asset)continue;
        const variants=new Map();
        asset.scene.traverse(mesh=>{
            const a=asset.parser.associations.get(mesh);
            const key=[source,a?.meshes,a?.primitives].join('-');
            const ranges=cuts[key];
            if(!ranges)return;
            if(variants.has(key)){
                mesh.geometry=variants.get(key);
                if(!mesh.geometry.index.count)mesh.visible=false;
                return;
            }
            const original=mesh.geometry.index.array;
            const [count,edges]=ranges;
            if(original.length!==3*count)throw Error('活动件与主体版本不匹配');
            const removed=edges.reduce((sum,edge,i)=>sum+(i%2?edge:-edge),0);
            const kept=new original.constructor(original.length-3*removed);
            let start=0,offset=0;
            for(let i=0;i<edges.length;i+=2){
                kept.set(original.subarray(start,3*edges[i]),offset);
                offset+=3*edges[i]-start;start=3*edges[i+1];
            }
            kept.set(original.subarray(start),offset);
            // Distinct instances of a geometry may share its position attributes.
            const g=new mesh.geometry.constructor();
            g.attributes={...mesh.geometry.attributes};
            g.morphAttributes={...mesh.geometry.morphAttributes};
            g.morphTargetsRelative=mesh.geometry.morphTargetsRelative;
            g.boundingBox=mesh.geometry.boundingBox;g.boundingSphere=mesh.geometry.boundingSphere;
            g.setIndex(new mesh.geometry.index.constructor(kept,1));
            mesh.geometry=g;variants.set(key,g);
            if(!kept.length)mesh.visible=false;
        });
    }
    base.scene.add(layer.scene);
}
