import {Box3, BufferAttribute, BufferGeometry, Vector3} from '../runtime/vendor/fleet-three.mjs';

// Both F4F materials pack painted skin and glazing into one BLEND primitive.
// [total triangles, first glass triangle, exclusive end] from the alpha islands
// in wildcat.glb. A differently packed or already separated model keeps its finish.
const glazing = new Map([
    ['Cabina_MAT', [5504, 0, 384]],
    ['Chasis_MAT', [10410, 8104, 9160]],
]);
const variants = new WeakMap();

function split(source, material, start, end) {
    if (variants.has(source)) return variants.get(source);
    const indices = source.index.array;
    const skin = new indices.constructor(indices.length-(end-start));
    skin.set(indices.subarray(0,start));
    skin.set(indices.subarray(end),start);

    // Only the indices change. Bound each subset separately so the detached
    // wing does not inherit a pane whose shared vertices span the whole plane.
    function subset(index) {
        const geometry = new BufferGeometry();
        geometry.attributes = {...source.attributes};
        geometry.setIndex(new BufferAttribute(index,1));
        const box = new Box3(), point = new Vector3();
        for (const i of index) box.expandByPoint(point.fromBufferAttribute(source.attributes.position,i));
        geometry.boundingBox = box;
        geometry.boundingSphere = box.getBoundingSphere(source.boundingSphere.clone());
        return geometry;
    }
    const paint = material.clone();
    paint.transparent = false;
    paint.depthWrite = true;
    const result = {paint, body:subset(skin), glass:subset(indices.subarray(start,end))};
    variants.set(source,result);
    return result;
}

export function prepareAirframeMaterials(copy, key) {
    if (key !== 'wildcat') return;
    const panes = [];
    copy.traverse(mesh => {
        if (!mesh.isMesh || !mesh.material.transparent) return;
        const range = glazing.get(mesh.material.name);
        if (!range || mesh.geometry.index?.count !== 3*range[0]) return;
        const {paint,body,glass} = split(mesh.geometry,mesh.material,3*range[1],3*range[2]);
        const pane = mesh.clone(false);
        pane.name += ' glass';
        pane.geometry = glass;
        pane.castShadow = false;
        panes.push([mesh.parent,pane]);
        mesh.geometry = body;
        mesh.material = paint;
        mesh.castShadow = true;
    });
    for (const [parent,pane] of panes) parent.add(pane);
}
