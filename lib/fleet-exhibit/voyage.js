import {hullOnSwell} from '../fleet-bow-spray.mjs';
import {EXHIBIT_SCALE} from '../fleet-ocean.mjs';

export const cruiseSpeed = 5.9;
export const courseFrequency = 2*Math.PI/126;
export const wideHeaveFollow = .12;

export function cruiseTrack(t,bend) {
    const tangent = Math.tan(bend*Math.PI/180);
    const phase = t*courseFrequency;
    return {
        side:cruiseSpeed*tangent*(1-Math.cos(phase))/courseFrequency,
        yaw:-Math.atan(tangent*Math.sin(phase)),
    };
}

// Sample the sea at the absolute position, then return a pose near the camera.
export function surfacePose(t,x,z,yaw,length,origin) {
    const scale = EXHIBIT_SCALE;
    const swell = hullOnSwell(x/scale,z/scale,-yaw,length/scale,cruiseSpeed/scale,t);
    return {x:x-origin,z,y:swell.heave*scale,yaw,roll:0,pitch:swell.pitch};
}
