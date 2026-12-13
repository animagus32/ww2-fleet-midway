import {displayLength,isAir,WORLD_SCALE} from './fleet-motion.mjs';

export const BURST_COUNT = 3;
export const BURST_SPACING = .11;
export const BURST_FLIGHT = .3;
export const BURST_CONTACT = BURST_FLIGHT+(BURST_COUNT-1)*BURST_SPACING;

export function burstLead(target) {
    const air = isAir(target);
    const speed = air ? target.resupply?.speed ?? target.speed ?? 0 : (target.sailSpeed || 0);
    const travel = speed*BURST_CONTACT;
    const heading = target.heading ?? 0;
    const rise = Math.max(-.8,Math.min(.8,Math.tan(target.pitch || 0)*speed));
    return {
        x:target.x+Math.cos(heading)*travel,
        y:target.y+Math.sin(heading)*travel,
        z:air ? (target.altitude ?? 2.6)+rise*BURST_CONTACT : displayLength(target)*.065/WORLD_SCALE,
    };
}

export function forwardBurst(plane, target, muzzle) {
    const mark = burstLead(target), pitch = plane.pitch || 0;
    const x = Math.cos(plane.heading)*Math.cos(pitch), y = Math.sin(plane.heading)*Math.cos(pitch), z = Math.sin(pitch);
    const dx = mark.x-muzzle.x, dy = mark.y-muzzle.y, dz = mark.z-muzzle.z;
    const forward = dx*x+dy*y+dz*z;
    // The sight is only a narrow window around the fixed barrel axis.
    if (forward < .30 || Math.hypot(dx-forward*x,dy-forward*y,dz-forward*z) > .18*forward) return null;
    const length = z < 0 ? Math.min(forward,muzzle.z/-z) : forward;
    return {x:muzzle.x+x*length,y:muzzle.y+y*length,z:Math.max(0,muzzle.z+z*length)};
}

export function coversAirBurst(pose, point) {
    return Math.hypot(point.x-pose.x,point.y-pose.y,point.z-pose.altitude) <= .52;
}
