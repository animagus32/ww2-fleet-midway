import test from 'node:test';
import assert from 'node:assert/strict';
import {GLTFLoader, Group, TextureLoader} from '../runtime/vendor/fleet-three.mjs';
import {fleetModel} from '../lib/fleet-assets.mjs';

test('fleet materials start with the GLBs and share pending textures across templates', async t => {
    const catalog = {
        models:{sub:'hull', detail_sub:'detail', zero:'plane', val:'second-plane'},
        surfaceFinish:{ships:{sub:[119,16,-6,17]},images:{sub:'paint'},grain:'grain'},
        airWear:'wear',
    };
    globalThis.document = {getElementById:()=>null};
    t.after(()=>{delete globalThis.document;});
    const manifest = t.mock.method(globalThis,'fetch',async () => ({ok:true,json:async()=>catalog}));
    const requests = [];
    let release;
    const geometry = new Promise(resolve=>{release=resolve;});
    t.mock.method(GLTFLoader.prototype,'loadAsync',async url=>{
        requests.push(url);
        await geometry;
        return {scene:new Group()};
    });
    let failPaint = true;
    t.mock.method(TextureLoader.prototype,'loadAsync',async url=>{
        requests.push(url);
        if (url==='paint' && failPaint) throw new Error('texture offline');
        return {};
    });
    // A transient image error must not poison the shared model or image cache.
    await assert.rejects(fleetModel('sub'),/texture offline/);
    failPaint = false;
    requests.length = 0;
    const hull = fleetModel('sub');
    assert.equal(fleetModel('sub'),hull);
    const models = [hull, fleetModel('detail_sub'), fleetModel('zero'), fleetModel('val')];
    await new Promise(resolve=>setImmediate(resolve));
    assert.deepEqual(requests.sort(),['detail','hull','paint','plane','second-plane','wear']);
    assert.equal(manifest.mock.callCount(),1);
    release();
    const loaded = await Promise.all(models);
    assert.equal(loaded.length,4);
    assert.equal(await fleetModel('sub'),loaded[0]);
    assert.equal(requests.length,6);
});
