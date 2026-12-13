import {waterHeightAt} from './fleet-bow-spray.mjs';
import {shipDamageAt, SHIP_SINK_TIME, SINK_DESCENT_START, WRECK_DRIFT_TIME} from './fleet-damage.mjs';
import {displayLength, WORLD_SCALE} from './fleet-motion.mjs';
import {SUB_BUBBLE_TAIL} from './fleet-sub-leaks.mjs';

const cap = n => Math.max(0,Math.min(1,n));
const smooth = n => { const t=cap(n); return t*t*(3-2*t); };
const fract = n => n-Math.floor(n);
const DESCENT_TIME = SHIP_SINK_TIME*SINK_DESCENT_START;
const FOAM_TAIL = 1.15;
const SPRAY_COUNT = 30;
const BUBBLE_COUNT = 18;
export const WRECK_PARTICLES_PER_SHIP = SPRAY_COUNT+BUBBLE_COUNT;

// Surface effects are sampled from the frozen impact pose and match time.
export function sinkingSurface(ship, time, damage) {
    const age = time-ship.damage?.sinkAt;
    const sub = ship.model === 'sub';
    if (!(age > (sub ? 0 : DESCENT_TIME) && age < SHIP_SINK_TIME+(sub ? SUB_BUBBLE_TAIL : WRECK_DRIFT_TIME))) return null;
    const {flooding,descent,progress} = damage ?? shipDamageAt(ship,time);
    const afterSink = Math.max(0,age-SHIP_SINK_TIME);
    const leftover = .34*smooth((progress-.67)/.33)*smooth(1-afterSink/FOAM_TAIL);
    const length = displayLength(ship), side = ship.damage.listSide || 1;
    const seed = ship.slot+(ship.side === 'blue' ? 17 : 1);
    const noise = index => fract(Math.sin(seed*16.31+index*90.17)*43809.17);
    const c = Math.cos(ship.heading), s = Math.sin(ship.heading);
    const x = ship.x*WORLD_SCALE, z = ship.y*WORLD_SCALE;
    const place = (along, across) => ({
        x:x+length*(along*c-across*s), z:z+length*(along*s+across*c),
    });
    const debris = [];
    if (sub) {
        // Water closes over the low casing, leaving a narrow line of bubbles.
        const boil = .65*smooth((progress-.47)/.43)*smooth(1-afterSink/SUB_BUBBLE_TAIL);
        return {sub,age,afterSink,flooding,descent,foam:Math.max(flooding,boil),side,length,noise,place,debris};
    }
    const fade = smooth((WRECK_DRIFT_TIME-afterSink)/1.1);
    for (let i=0; i<8; i++) {
        const n = i*7;
        const drift = age-(3.1+.2*i+.35*noise(n));
        if (drift <= 0) continue;
        const push = i%5 === 0 ? -side : side;
        const at = place(-.36+.72*noise(n+1)+drift*(.021*noise(n+2)-.010),
            push*(.085+.03*noise(n+3)+drift*(.013+.012*noise(n+4))));
        debris.push({...at, turn:ship.heading+noise(n+5)*Math.PI+drift*(.27*noise(n+6)-.13),
            length:length*(.027+.036*noise(n)), width:.19+.18*noise(n+2),
            opacity:fade*smooth(drift/.31), wood:i%3 !== 0});
    }
    return {age, afterSink, flooding, descent, foam:Math.max(flooding,leftover), side, length, noise, place, debris};
}

export function visitSinkingParticles(surface, waterTime, emit) {
    const {age, afterSink, flooding, foam, side, length, noise, place} = surface;
    if (surface.sub) {
        for (let i=0;i<WRECK_PARTICLES_PER_SHIP;i++) {
            const n = 4*i, a = noise(n), b = noise(n+1);
            const life = fract(age/(.55+.52*b)+noise(n+2));
            const offset = (noise(n+3)-.5)*(.071+.05*life+.026*afterSink);
            const {x,z} = place((a-.5)*.72+.12*(1-surface.descent),offset);
            const pop = smooth((life-.58)/.42);
            emit(x,waterHeightAt(x,z,waterTime)+.04+.14*Math.sin(Math.PI*life)*(1-pop),z,
                length*(.003+.006*b+.011*pop),foam*smooth(life/.18)*(1-pop),life>.58 ? 4 : 1);
        }
        return;
    }
    for (let i=0; i<WRECK_PARTICLES_PER_SHIP; i++) {
        const bubble = i>=SPRAY_COUNT;
        const force = bubble ? foam : flooding;
        if (force <= 0) continue;
        const n = 80+i*6, a = noise(n), b = noise(n+1), c = noise(n+2), phase = noise(n+3);
        const period = bubble ? .75+a*.53 : .49+a*.39;
        const first = .27*phase;
        const elapsed = age-DESCENT_TIME-first;
        if (elapsed <= 0) continue;
        const life = fract(elapsed/period);
        const push = i%5 === 0 ? -side : side;
        const foamBand = bubble ? .083+.09*b+afterSink*.025 : .065+.043*b;
        const reach = bubble ? life*(.015+.023*c) : life*(.036+.068*c)*(.6+.4*force);
        const point = place(-.41+.82*a+life*(c-.5)*.06,push*(foamBand+reach));
        const crest = waterHeightAt(point.x,point.z,waterTime);
        if (bubble) {
            const popped = life>.68, pop = popped ? (life-.68)/.32 : 0;
            emit(point.x,crest+.035+(popped ? 0 : .17*life),point.z,
                length*(.0045+.0045*b)*(1+life+pop),force*(popped ? .66*(1-pop) : smooth(life/.17)*.75),
                popped ? 2 : 1);
        } else {
            const arch = 4*life*(1-life);
            emit(point.x,crest+.045+arch*length*(.017+.033*c)*(.34+.66*force),point.z,
                length*(.004+.0045*b),force*arch*(.58+.42*phase),0);
        }
    }
}
