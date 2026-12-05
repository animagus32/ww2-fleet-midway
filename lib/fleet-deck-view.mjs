import {CylinderGeometry, Group, Mesh, MeshStandardMaterial, Vector3} from '../runtime/vendor/fleet-three.mjs';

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
