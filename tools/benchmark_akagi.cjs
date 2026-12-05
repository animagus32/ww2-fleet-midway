// Pass the local HTTP origins of the two builds. Requires Playwright and Chrome.
const {chromium} = require('playwright');
const {performance} = require('node:perf_hooks');

// Injected into the exhibit module so the production page needs no benchmark API.
function installProbe() {
    window.setFleetCamera = () => {
        playing = false;
        elapsed = 0;
        stepScene(false);
        const aim = viewAnchor().localToWorld(new T.Vector3(0,4,0));
        orbit.target.copy(aim);
        camera.position.copy(aim).add(new T.Vector3(261*.64,261*.20,261*.90));
        camera.fov = 36;
        camera.updateProjectionMatrix();
        orbit.update();
        renderer.shadowMap.needsUpdate = true;
        paint();
    };
    window.carrierDetailReady = () => !!viewAnchor()?.getObjectByName('detail_ship');
    window.measureFleetFrames = moving => {
        window.setFleetCamera();
        playing = moving;
        const gl = renderer.getContext(), pixel = new Uint8Array(4), times = [];
        for (let i = 0; i < 72; i++) {
            const start = performance.now();
            if (moving) {
                elapsed += 1/30;
                stepScene(true);
                currentGroup.userData.deckLaunch?.step(1/30);
            }
            paint();
            gl.readPixels(1,1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
            if (i >= 24) times.push(performance.now()-start);
        }
        playing = false;
        times.sort((a,b) => a-b);
        return {ms:(times[23]+times[24])/2, calls:renderer.info.render.calls,
            triangles:renderer.info.render.triangles};
    };
}

async function main() {
    const origins = process.argv.slice(2);
    if (origins.length !== 2) throw Error('Supply the before and after HTTP origins');
    const browser = await chromium.launch({channel:'chrome', args:['--use-angle=metal']});
    try {
        for (let round = 0; round < 6; round++) {
            for (const index of round%2 ? [1,0] : [0,1]) {
                const context = await browser.newContext({viewport:{width:1100,height:740},
                    deviceScaleFactor:1, reducedMotion:'reduce'});
                const page = await context.newPage();
                await page.route('**/lib/fleet-exhibit/view.js', async route => {
                    const response = await route.fetch();
                    const source = await response.text();
                    const marker = 'function paint(){';
                    if (!source.includes(marker)) throw Error('Cannot find exhibit render function');
                    await route.fulfill({response, body:source.replace(marker, '('+installProbe.toString()+')();\n'+marker)});
                });
                const start = performance.now();
                await page.goto(new URL('/midway-fleet.html?ship=ship',origins[index]).href,
                    {waitUntil:'domcontentloaded'});
                await page.waitForFunction(() => document.querySelector('#stage').dataset.active==='ship');
                const loadMs = Math.round(performance.now()-start);
                await page.evaluate(() => window.setFleetCamera());
                await page.waitForFunction(() => window.carrierDetailReady());
                await page.waitForLoadState('networkidle');
                const paused = await page.evaluate(() => window.measureFleetFrames(false));
                const underway = await page.evaluate(() => window.measureFleetFrames(true));
                console.log(JSON.stringify({round:round+1, build:index?'after':'before', loadMs, paused, underway}));
                await context.close();
            }
        }
    } finally {
        await browser.close();
    }
}

main().catch(error => {console.error(error); process.exitCode=1;});
