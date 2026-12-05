import test from 'node:test';
import assert from 'node:assert/strict';
import {flightState, fly, spaceFlights} from '../lib/fleet-flight.mjs';

const dt = .1;
function plane(id,slot,x,y,heading) {
    const unit = {id,side:'blue',slot,model:'wildcat'};
    return {...unit,...flightState(unit),x,y,heading,speed:2.9,altitude:3};
}
function tick(planes) {
    for (const p of planes) {
        p.lastX = p.x; p.lastY = p.y;
        fly(p,null,{units:planes},dt);
    }
    spaceFlights(planes,dt);
}

test('converging airborne miniatures pass at different heights, then settle back to cruise', () => {
    const a=plane('one',3,30,25,0), b=plane('two',4,37,25,Math.PI);
    let crossed = false;
    for (let i=0;i<80;i++) {
        tick([a,b]);
        assert.ok(Math.abs(b.altitude-b.lastAltitude)<=dt+1e-6);
        if (Math.abs(a.x-b.x)<.4) {
            crossed = true;
            assert.ok(Math.abs(a.altitude-b.altitude)>.42);
        }
    }
    assert.ok(crossed);
    assert.ok(Math.abs(b.altitude-3)<.00001);
});

test('coincident free-flight positions spread consistently, independent of roster order', () => {
    function formation(reverse) {
        const planes = [3,4,5].map(slot => plane('blue'+slot,slot,30,32,0));
        const order = reverse ? planes.slice().reverse() : planes;
        for (let i=0;i<35;i++) tick(order);
        return planes.map(p => p.altitude);
    }
    const heights = formation(false);
    assert.deepEqual(heights,formation(true));
    heights.sort((a,b) => a-b);
    assert.ok(heights[1]-heights[0]>.55 && heights[2]-heights[1]>.55);
});

test('a free airplane gives clearance to a launch or staged pass without changing its pose', () => {
    for (const stage of [{launch:{}},{pass:{}}]) {
        const fixed={...plane('fixed',4,34,25,0),lastX:34,lastY:25,...stage};
        const normal={...plane('normal',3,34,25,0),lastX:34,lastY:25,lastAltitude:3};
        const original=structuredClone(fixed);
        spaceFlights([normal,fixed],dt);
        assert.deepEqual(fixed,original);
        assert.ok(Math.abs(normal.altitude-fixed.altitude)>.05);
    }
});
