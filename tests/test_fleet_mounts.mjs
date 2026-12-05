import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {MeshoptDecoder} from '../runtime/vendor/meshopt-decoder.mjs';
import {SHIP_GUNS, SHIP_MOUNTS} from '../lib/fleet-mounts.mjs';
import {SWIVELS, poseFittings} from '../lib/fleet-swivels.mjs';
import {defaultLayout, startGame, stepGame} from '../lib/fleet-game.mjs';
import {createExchange, exchangeFrame} from '../lib/fleet-effects.mjs';
import {angleDelta} from '../lib/fleet-motion.mjs';
import {FleetReplay} from '../lib/fleet-replay.mjs';

// The exported GLBs bake sockets into a single mesh. In particular, the old
// lighter export and the export with crewed galleries have different muzzle positions.
test('baked muzzle sockets meet the barrel rims in the shipped web miniatures', async () => {
    await MeshoptDecoder.ready;
    for (const [model, mounts] of Object.entries(SHIP_MOUNTS)) {
        if (model === 'sub') continue; // Scene builds the bow tube meshes from their sockets.
        const data = await readFile(new URL('../runtime/fleet/'+model+'.glb', import.meta.url));
        const jsonEnd = 20 + data.readUInt32LE(12);
        const gltf = JSON.parse(data.subarray(20,jsonEnd));
        const binary = data.subarray(jsonEnd+8);
        const node = gltf.nodes.find(n=>n.mesh !== undefined), decoded = new Map();
        const sockets = [...Object.entries(mounts),...(SHIP_GUNS[model] ?? []).map(mount=>['shell',mount])].flatMap(([kind,mount]) =>
            mount.tips.map(([x,port,y])=>({kind,x,y,z:-port,nearest:Infinity,
                station:SWIVELS[model].findIndex(r=>Math.abs(r.x-mount.stationX)<.001 && (!r.port || r.port*port>0))+1})));
        for (const primitive of gltf.meshes[node.mesh].primitives) {
            const positions = gltf.accessors[primitive.attributes.POSITION];
            const labels = new Uint8Array(positions.count);
            const {sparse} = gltf.accessors[primitive.attributes._SWIVEL];
            if (sparse) {
                const start = gltf.bufferViews[sparse.indices.bufferView].byteOffset;
                const bytes = sparse.indices.componentType===5123 ? 2 : 4;
                const values = gltf.bufferViews[sparse.values.bufferView].byteOffset;
                for (let i=0;i<sparse.count;i++) labels[binary.readUIntLE(start+i*bytes,bytes)] = binary[values+i];
            }
            assert.equal(positions.componentType,5123);
            const view = gltf.bufferViews[positions.bufferView];
            if (!decoded.has(view)) {
                const ext = view.extensions.EXT_meshopt_compression;
                const output = Buffer.alloc(view.byteLength);
                MeshoptDecoder.decodeGltfBuffer(output,ext.count,ext.byteStride,
                    binary.subarray(ext.byteOffset,ext.byteOffset+ext.byteLength),ext.mode,ext.filter);
                decoded.set(view,output);
            }
            const buffer = decoded.get(view);
            for (let i=0; i<positions.count; i++) {
                const offset = (positions.byteOffset || 0) + i*view.byteStride;
                const x = buffer.readUInt16LE(offset)*node.scale[0]+node.translation[0];
                const y = buffer.readUInt16LE(offset+2)*node.scale[1]+node.translation[1];
                const z = buffer.readUInt16LE(offset+4)*node.scale[2]+node.translation[2];
                for (const tip of sockets) {
                    if (!tip.station || labels[i]!==tip.station) continue;
                    tip.nearest = Math.min(tip.nearest,(tip.x-x)**2 + (tip.y-y)**2 + (tip.z-z)**2);
                }
            }
        }
        for (const {kind,nearest} of sockets) {
            const rim = kind === 'burst' ? .08 : .33;
            assert.ok(nearest < rim*rim, model+' '+kind+' is detached from its model');
        }
    }
});

test('miniature fittings turn smoothly inside their stops and hold the pose during pause', () => {
    const g = startGame(defaultLayout()), ship = g.units[0];
    for (const [model,rigs] of Object.entries(SWIVELS)) {
        const hull = {...ship,model,swivels:rigs.map(()=>0)};
        for (let i=0;i<160;i++) {
            const a=i<80 ? 1.8 : -1.8;
            poseFittings(hull,{x:hull.x+Math.cos(a),y:hull.y+Math.sin(a)},i*.1,.1);
            rigs.forEach((rig,j)=>{
                const correction = rig.name==='turret' ? rig.offset : 0;
                assert.ok(Math.abs(hull.swivels[j]+correction)<=rig.traverse+1e-9);
                assert.ok(Math.abs(hull.swivels[j]-hull.lastSwivels[j])<=.05001);
            });
        }
        assert.ok(hull.swivels.some(yaw=>Math.abs(yaw)>.1),model);
    }
    stepGame(g,1);
    const pose = ship.swivels.slice();
    g.paused=true; stepGame(g,2);
    assert.deepEqual(ship.swivels,pose);
});

test('a muzzle cue follows the moving barrel and an obstructed presentation causes no damage', () => {
    const g=startGame(defaultLayout()), ship=g.units.find(u=>u.model==='haruna'), target=g.units[9];
    ship.x=30; ship.y=32; target.x=51; target.y=32;
    const before=createExchange(ship,target,1,0);
    const pivot=SWIVELS.haruna.findIndex(r=>r.x===69);
    ship.swivels[pivot]=.28;
    const after=createExchange(ship,target,2,0);
    assert.ok(Math.abs(after.fromPoint.y-before.fromPoint.y)>.04);
    // Put the other piece behind this turret, with all other pieces on cooldown.
    target.x=9; ship.cooldown=0;
    for (const u of g.units) if (u!==ship) u.cooldown=120;
    ship.gunReadyAt = SHIP_GUNS.haruna.map((_,index)=>index===0 ? 0 : 120);
    assert.equal(createExchange(ship,target,3,0),null);
    stepGame(g,.1);
    assert.equal(target.hp,target.maxHp);
    assert.ok(!g.hits.some(h=>h.from===ship.id));
});

test('four aligned turrets fire together, each barrel traces and each turret reloads on its own', () => {
    const layout = defaultLayout().filter(u=>u.slot===0 || u.model==='haruna');
    const game = startGame(layout), ship = game.units.find(u=>u.model==='haruna'), target = game.units.find(u=>u.id==='blue0');
    for (const unit of game.units) unit.cooldown = 200;
    Object.assign(ship,{x:38,y:23,heading:0,cooldown:0,target:target.id});
    Object.assign(target,{x:38,y:44});
    ship.swivels = SWIVELS.haruna.map(rig=>rig.name==='turret' ? angleDelta(-Math.PI/2-rig.rest)-rig.offset : 0);
    const replay = new FleetReplay(game);
    stepGame(game,.1); replay.record(game);
    const salvo = game.hits.filter(hit=>hit.kind==='shell' && hit.from===ship.id);
    assert.equal(salvo.length,4);
    assert.equal(new Set(salvo.map(shot=>shot.mount)).size,4);
    assert.ok(salvo.every(shot=>shot.time===game.time && shot.salvoSize===4 && shot.to===target.id));
    assert.ok(salvo.every(shot=>shot.muzzles.length===2 && exchangeFrame(shot,shot.time+.2).streaks.length===2));
    const originalSalvo = structuredClone(salvo);
    const ready = ship.gunReadyAt.slice();
    assert.deepEqual(ready,SHIP_GUNS.haruna.slice(0,4).map(mount=>game.time+mount.reload));
    const reloaded = new Map();
    for (let i=0; i<56; i++) {
        stepGame(game,.1); replay.record(game);
        for (const shot of game.hits) if (shot.from===ship.id && shot.time===game.time) {
            reloaded.set(shot.mount,shot.time);
        }
    }
    for (const [i,mount] of SHIP_GUNS.haruna.slice(0,4).entries()) {
        assert.ok(Math.abs(reloaded.get(mount.label)-ready[i])<1e-8,mount.label);
    }
    const rewind = replay.seek(.1);
    assert.deepEqual(rewind.hits,originalSalvo);
});
