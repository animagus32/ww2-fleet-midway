import {waterHeightAt} from './fleet-bow-spray.mjs';
import {MAX_HULL_CUTS} from './fleet-damage.mjs';

const MIST = 11, BUBBLES = 15;
export const LEAK_PARTICLES_PER_SUB = MAX_HULL_CUTS*(MIST+BUBBLES);
export const SUB_BUBBLE_TAIL = 2.5;
const smooth = x => {
    const t = Math.min(1,Math.max(0,x));
    return t*t*(3-2*t);
};

// Sample the moving edge of a hole against the local wave, in scene coordinates.
export function subLeak(point,normal,radius,index,born,time,submergedAt = Infinity) {
    const age = time-born;
    if (age < 0 || time >= submergedAt+SUB_BUBBLE_TAIL) return null;
    const height = point.y-waterHeightAt(point.x,point.z,time);
    const wet = smooth((1.35-height/radius)/1.6);
    const tail = time > submergedAt ? smooth(1-(time-submergedAt)/SUB_BUBBLE_TAIL) : 1;
    const pulse = .72+.28*Math.sin(3.7*age+index*2.4);
    const pressure = Math.exp(-age*.86);
    const air = (1-wet)*(.26*pulse+.74*pressure);
    const bubbles = wet*tail*(.72+.28*pulse);
    return {point,normal,radius,index,age,air,bubbles};
}

// Absolute particle ages keep pause, seek and changes in playback speed reversible.
export function visitSubLeakParticles(leak,time,emit) {
    const {point,normal,radius,index,age,air,bubbles} = leak;
    for (let i=0;i<MIST+BUBBLES;i++) {
        const mist = i<MIST, amount = mist ? air : bubbles;
        if (amount<.012) continue;
        const phase = (i*.618034+index*.273)%1;
        const elapsed = age-.25*phase;
        if (elapsed<0) continue;
        const life = (elapsed/((mist ? .54 : .74)+.29*phase))%1;
        const angle = i*2.4+index*3.9+elapsed*.1;
        const dx = Math.cos(angle), dz = Math.sin(angle);
        if (mist) {
            const run = radius*(.2+life*(2.2+3.1*amount)), spread = radius*life*.72;
            emit(point.x+normal.x*run+spread*dx,
                point.y+Math.max(-.1,normal.y)*run+life*life*.8+spread*dz,
                point.z+normal.z*run+spread*dz,
                radius*(.65+life*2.35),amount*.83*Math.sin(Math.PI*life),3);
        } else {
            const spread = radius*(.28+1.64*life)*(.65+phase);
            const x = point.x+normal.x*radius+dx*spread;
            const z = point.z+normal.z*radius+dz*spread;
            const water = waterHeightAt(x,z,time);
            const pop = smooth((life-.56)/.44);
            emit(x,water+.042+.11*Math.sin(Math.PI*life)*(1-pop),z,
                radius*(.2+.3*phase+.75*pop),bubbles*smooth(life/.14)*(1-pop),life>.56 ? 4 : 1);
        }
    }
}
