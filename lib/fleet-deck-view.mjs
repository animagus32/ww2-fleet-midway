import {
    CylinderGeometry, Float32BufferAttribute, Group, Matrix3, Mesh, MeshStandardMaterial, Vector3,
} from '../runtime/vendor/fleet-three.mjs';

// Yorktown's exhibit park has baked bodies and chocks, plus a separate layer
// of instanced airframe fittings. Match units supply the game copy's aircraft.
export function clearYorktownPark(instance) {
    const parked = [];
    instance.traverse(node => {
        const name = node.userData.name || node.name;
        if (node.name === 'Airframe exterior fittings' ||
            /^CV-5 \| (?:SBD-3 deck aircraft|TBD-1 deck aircraft|chocks,)/.test(name)) parked.push(node);
    });
    for (const node of parked) node.removeFromParent();
}

export function clearYorktownWheelCrew(instance) {
    for (const node of [...instance.children]) {
        // The four posed attendants belong to the exhibit's two forward parked SBDs.
        if (/^CV-5 detail \| 0[1-4] /.test(node.userData.name || node.name)) node.removeFromParent();
    }
}

let gearTemplate;
export function deckGearFor(airframe) {
    const original = airframe.getObjectByName('DeckGear');
    if (original) return original;
    if (!gearTemplate) {
        gearTemplate = new Group();
        gearTemplate.name = 'DeckGear';
        const rubber = new MeshStandardMaterial({color:0x282825,roughness:.93});
        const alloy = new MeshStandardMaterial({color:0x909494,roughness:.5,metalness:.44});
        const axle = new CylinderGeometry(1,1,1,16), upright = new Vector3(0,1,0);
        function wheel(x,y,z,radius,width,top) {
            const tire = new Mesh(axle,rubber);
            tire.rotation.x = Math.PI/2;
            tire.position.set(x,y,z); tire.scale.set(radius,width,radius);
            const hub = tire.clone(); hub.material=alloy; hub.scale.set(radius*.53,width*1.08,radius*.53);
            const strut = new Mesh(axle,alloy), delta=top.clone().sub(tire.position);
            strut.position.copy(tire.position).lerp(top,.5);
            strut.scale.set(.075,delta.length(),.075);
            strut.quaternion.setFromUnitVectors(upright,delta.normalize());
            gearTemplate.add(tire,hub,strut);
        }
        for (const side of [-1,1]) wheel(.94,-1.50,side*1.70,.31,.21,new Vector3(.79,-.31,side*1.31));
        wheel(-4.68,-.62,0,.18,.14,new Vector3(-4.44,-.15,0));
    }
    const gear = gearTemplate.clone(true);
    airframe.add(gear);
    return gear;
}

// Measured envelope of the imported three-point stance. The SBD uses the
// existing fleet gear because the artist supplied it with wheels up.
export const deckPose = {
    zero:       {pitch:.2175, height:1.628, axle:1.99, track:2.00},
    val:        {pitch:.191,  height:1.629, axle:2.63, track:1.66},
    wildcat:    {pitch:.1308, height:1.125, axle:1.99, track:.65},
    dauntless:  {pitch:.1778, height:1.615, axle:1.22, track:1.70},
    devastator: {pitch:.2678, height:1.774, axle:1.98, track:1.80},
};

// Pitch about the main wheels as the tail lifts. Axle is the horizontal
// distance from the origin to the wheel contact in the parked stance.
export function wheelHeight(kind, pitch) {
    const pose = deckPose[kind], angle = pose.pitch-pitch;
    return pose.height + pose.axle*Math.sin(angle) + (pose.height-.31)*(Math.cos(angle)-1);
}

// Two relative morphs describe rotation about each wing hinge. The same
// geometry serves all six TBDs; each has independent fold angles and shadows.
export function addWingFold(model){
  model.updateMatrixWorld(true);
  model.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const geometry=mesh.geometry,points=geometry.attributes.position;
    const normals=geometry.attributes.normal;
    const cosine=new Float32Array(points.count*3),sine=new Float32Array(cosine.length);
    const normalCos=new Float32Array(cosine.length),normalSin=new Float32Array(cosine.length);
    const toWorld=new Matrix3().getNormalMatrix(mesh.matrixWorld),toGeometry=toWorld.clone().invert();
    const inverse=mesh.matrixWorld.clone().invert();
    const pos=new Vector3(),world=new Vector3(),offset=new Vector3(),base=new Vector3();let used=false;
    for(let i=0;i<points.count;i++){
      pos.fromBufferAttribute(points,i);
      world.copy(pos).applyMatrix4(mesh.matrixWorld);
      const side=Math.sign(world.z),span=Math.abs(world.z)-2.73;
      if(span<=0||world.x< -2.3||world.x>3.8)continue;
      used=true;
      const up=world.y+.18;
      base.copy(world);
      offset.set(0,up,side*span).add(base).applyMatrix4(inverse).sub(pos).toArray(cosine,i*3);
      offset.set(0,span,-side*up).add(base).applyMatrix4(inverse).sub(pos).toArray(sine,i*3);
      if(normals){
        world.fromBufferAttribute(normals,i).applyMatrix3(toWorld);
        offset.set(0,world.y,world.z).applyMatrix3(toGeometry).toArray(normalCos,i*3);
        offset.set(0,side*world.z,-side*world.y).applyMatrix3(toGeometry).toArray(normalSin,i*3);
      }
    }
    if(!used)return;
    mesh.geometry=geometry.clone();
    mesh.geometry.morphTargetsRelative=true;
    mesh.geometry.morphAttributes.position=[cosine,sine].map(a=>new Float32BufferAttribute(a,3));
    if(normals)mesh.geometry.morphAttributes.normal=[normalCos,normalSin].map(a=>new Float32BufferAttribute(a,3));
    mesh.updateMorphTargets();
    mesh.userData.deckWing=true;
    mesh.frustumCulled=false;
  });
}
