import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {GLTFLoader, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {defaultLayout, FLEETS, startGame, stepGame, STEP} from '../lib/fleet-game.mjs';
import {displayPose} from '../lib/fleet-motion.mjs';

test('each flyable GLB has independent blades centered on the nose shaft', async () => {
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    for (const model of new Set(Object.values(FLEETS).flatMap(side=>side[2]))) {
        const file = await readFile(new URL('../runtime/fleet/'+model+'.glb',import.meta.url));
        const {scene} = await loader.parseAsync(file.buffer.slice(file.byteOffset,file.byteOffset+file.byteLength),'');
        const pivot = scene.getObjectByName('Propeller');
        assert.ok(pivot,model);
        scene.updateMatrixWorld(true);
        const hub = pivot.getWorldPosition(new Vector3()), point = new Vector3();
        let bladeRadius = 0, bodyFront = -Infinity;
        scene.traverse(node => {
            if (!node.isMesh) return;
            let parent = node;
            while (parent && parent !== pivot) parent = parent.parent;
            const {attributes,index} = node.geometry;
            for (let i=0; i<index.count; i++) {
                point.fromBufferAttribute(attributes.position,index.getX(i)).applyMatrix4(node.matrixWorld);
                if (parent === pivot) {
                    assert.ok(Math.abs(point.x-hub.x)<.5,model+' has airframe geometry on the propeller');
                    bladeRadius = Math.max(bladeRadius,Math.hypot(point.y-hub.y,point.z-hub.z));
                } else bodyFront = Math.max(bodyFront,point.x);
            }
        });
        assert.ok(bladeRadius>1.4 && bladeRadius<1.6,model+' blade span');
        assert.ok(bodyFront<hub.x-.1,model+' has fixed geometry at the blades');
    }
});

test('propeller phase interpolates across a full turn and freezes with the flight clock', () => {
    const game = startGame(defaultLayout()), plane = game.units.find(u=>u.model==='zero');
    plane.propellerAngle = 2*Math.PI-.25;
    stepGame(game,STEP);
    assert.ok(plane.propellerAngle>2*Math.PI);
    const mid = displayPose(plane,.5).propellerAngle;
    assert.ok(mid>plane.lastPropellerAngle && mid<plane.propellerAngle);
    game.paused = true;
    stepGame(game,STEP);
    assert.equal(displayPose(plane,.5).propellerAngle,mid);
    game.paused = false;
    stepGame(game,STEP);
    assert.ok(displayPose(plane,.5).propellerAngle>mid);
});
