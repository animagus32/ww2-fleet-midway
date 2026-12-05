import test from 'node:test';
import assert from 'node:assert/strict';
import {hullOnSwell, SWELLS, waterHeightAt} from '../lib/fleet-bow-spray.mjs';

test('bow spray follows relative crest motion and is repeatable at a paused clock', () => {
    const x=170, z=320, length=46, speed=3.8;
    let peak=0, followingPeak=0, dry=0;
    for (let i=0;i<400;i++) {
        const time=i/10;
        const pose=hullOnSwell(x,z,0,length,speed,time);
        assert.deepEqual(pose,hullOnSwell(x,z,0,length,speed,time));
        const stem=x+.478*length;
        const height=SWELLS.reduce((total,w)=>total+w.height*Math.sin(w.kx*stem+w.kz*z-w.frequency*time),0);
        assert.ok(Math.abs(pose.stemWater-height)<1e-10);
        assert.ok(Math.abs(waterHeightAt(stem,z,time)-height)<1e-10);
        assert.ok(Math.abs(pose.pitch)<.06 && Math.abs(pose.heave)<.42);
        if (pose.spray===0) dry++;
        peak=Math.max(peak,pose.spray);
        followingPeak=Math.max(followingPeak,hullOnSwell(x,z,Math.PI,length,speed,time).spray);
    }
    assert.ok(peak>.45 && followingPeak<peak);
    assert.ok(dry>50);
});
