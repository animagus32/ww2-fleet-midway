import {SHIP_SINK_TIME} from './fleet-damage.mjs';

// Short original Foley and seamless loops, generated once per audio context.
export function buildFleetSamples(ctx, selected) {
    const rate = 24000, tau = 2*Math.PI;
    function sample(seconds, draw) {
        const buffer = ctx.createBuffer(1, Math.round(seconds*rate), rate);
        const channel = buffer.getChannelData(0);
        for (let i=0; i<channel.length; i++) channel[i] = draw(i/rate);
        return buffer;
    }

    function engine(propeller) {
        // Whole cycles across the loop keep its seam continuous at any playback rate.
        return sample(2, t => {
            const phase = tau*(propeller ? 74 : 43)*t + .18*Math.sin(tau*1.5*t);
            if (propeller) {
                const blades = Math.sin(phase) + .54*Math.sin(2*phase) + .32*Math.sin(4*phase)
                    + .20*Math.sin(7*phase) + .13*Math.sin(11*phase);
                return .45*blades*(.80+.20*Math.sin(phase/2));
            }
            const hull = .62*Math.sin(phase) + .29*Math.sin(phase*2.5) + .16*Math.sin(phase*4);
            return hull*(.83+.13*Math.sin(tau*6.5*t)+.04*Math.sin(tau*14*t));
        });
    }

    function writeLoop(channel, sound, overlap) {
        const length = channel.length;
        // Crossfade the extension into the beginning of the loop.
        for (let i=0; i<overlap; i++) {
            const blend = i/overlap;
            sound[i] = sound[length+i]*(1-blend)+sound[i]*blend;
        }
        channel.set(sound.subarray(0,length));
    }

    function seaWind() {
        const length = rate*8, overlap = Math.round(rate*.22);
        const buffer = ctx.createBuffer(2,length,rate);
        for (let side=0; side<2; side++) {
            const sound = new Float32Array(length+overlap);
            let low = 0, body = 0, air = 0;
            for (let i=0; i<sound.length; i++) {
                const white = Math.random()*2-1;
                low += (white-low)*.008;
                body += (white-body)*.075;
                air += (white-air)*.29;
                const t = i/rate;
                const gust = .66+.21*Math.sin(tau*t/4+side*.67)+.13*Math.sin(tau*t/1.6+side);
                sound[i] = gust*(1.32*(body-low)+.44*(air-body)+.16*low);
            }
            writeLoop(buffer.getChannelData(side),sound,overlap);
        }
        return buffer;
    }

    function fireCrackle() {
        const length = rate*5, overlap = Math.round(rate*.12);
        const sound = new Float32Array(length+overlap);
        let body = 0, edge = 0, pop = 0;
        for (let i=0; i<sound.length; i++) {
            const white = Math.random()*2-1;
            const t = i/rate;
            body += (white-body)*.035;
            edge += (white-edge)*.22;
            if (Math.random() < .0015) pop = .21+Math.random()*.80;
            pop *= .987;
            const draft = .76+.15*Math.sin(tau*t*1.6)+.09*Math.cos(tau*t*2.2);
            sound[i] = Math.tanh(draft*(1.16*body+.70*(edge-body))+(white-edge)*pop);
        }
        const buffer = ctx.createBuffer(1,length,rate);
        writeLoop(buffer.getChannelData(0),sound,overlap);
        return buffer;
    }

    // Use the same leak noise in air and water, with small rising pops in the wet loop.
    function submarineLeak(wet) {
        const length = rate*3, overlap = Math.round(rate*.14);
        const sound = new Float32Array(length+overlap);
        let seed = 8191, body = 0, edge = 0;
        const random = () => ((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
        for (let i=0; i<sound.length; i++) {
            const white = random()*2-1;
            body += (white-body)*.09;
            edge += (white-edge)*.52;
            const flow = .79+.13*Math.sin(tau*3*i/rate)+.08*Math.cos(tau*7*i/rate);
            sound[i] = flow*(wet ? .56*body : .92*(edge-body));
        }
        if (wet) {
            for (let start=0; start<sound.length; start+=Math.round(rate*(.016+.083*random()**2))) {
                const pitch = 240+840*random()**2, gain = .14+.27*random();
                for (let i=0; i<rate*.076 && start+i<sound.length; i++) {
                    const t = i/rate;
                    const pop = Math.sin(tau*pitch*t*(1+2.6*t))*Math.min(1,t*480)*Math.exp(-58*t);
                    sound[start+i] += gain*pop;
                }
            }
        }
        const buffer = ctx.createBuffer(1,length,rate);
        writeLoop(buffer.getChannelData(0),sound,overlap);
        return buffer;
    }

    function effect(kind, seconds) {
        let low = 0, mid = 0;
        return sample(seconds, t => {
            const white = Math.random()*2-1;
            low += (white-low)*.025; mid += (white-mid)*.24;
            const attack = Math.min(1,t*(kind === 'splash' ? 45 : 850));
            const env = decay => Math.exp(-t*decay);
            let value;
            switch (kind) {
                case 'shot':
                    value = ((white-mid)*.65*env(80) + .9*mid + .47*Math.sin(tau*155*t))*env(39);
                    break;
                case 'airCannon':
                    value = (.70*mid+.37*(white-mid))*env(32)
                        + (.63*Math.sin(tau*(128*t-52*t*t))+.72*low)*env(22);
                    break;
                case 'deckGun':
                    value = (1.22*mid+.27*white)*env(41)+.42*Math.sin(tau*185*t)*env(24)
                        + .34*Math.sin(tau*553*t)*env(54);
                    break;
                case 'cannon':
                    value = (.72*Math.sin(tau*46*t+4.3*(1-env(16))) + 2.4*low)*env(5.8)
                        + (mid*1.15+white*.46)*env(33)
                        + .34*low*(t>.19 ? Math.exp(-(t-.19)*7) : 0);
                    break;
                case 'shellFlyby': {
                    const pass = Math.sin(Math.PI*t/seconds)**1.7;
                    const phase = tau*(1480*t-1510*t*t);
                    value = pass*(.23*Math.sin(phase+.20*Math.sin(tau*49*t))+.45*(mid-low)+.18*(white-mid));
                    break;
                }
                case 'bombFall': {
                    const phase = tau*(710*t+370*t*t);
                    const swell = Math.sin(Math.PI*t/seconds)**2;
                    value = swell*(.23*Math.sin(phase)+.26*(mid-low)+.08*white);
                    break;
                }
                case 'splash':
                    value = 1.15*mid*env(4.6) + (white-mid)*.32*env(6.5)
                        + Math.sin(tau*74*t+2*(1-env(12)))*.31*env(13);
                    break;
                case 'impact':
                    value = (2.9*low + .61*Math.sin(tau*39*t+3.8*(1-env(7))))*env(4.6) + .88*mid*env(17);
                    break;
                case 'blastImpact':
                    value = (3.2*low+.91*Math.sin(tau*33*t+3.9*(1-env(11))))*env(3.9)
                        + (1.23*mid+.34*white)*env(23);
                    break;
                case 'waterImpact':
                    value = (3.6*low+.64*Math.sin(tau*(52*t-11*t*t)))*env(4.1) +
                        (1.12*mid+.21*(white-mid))*(1-env(30))*env(7.3);
                    break;
                case 'hullCreak': {
                    const strain = Math.exp(-3.4*(t-.4)**2)+.86*Math.exp(-2.1*(t-1.8)**2)
                        + 1.04*Math.exp(-1.5*(t-3.4)**2);
                    const groan = tau*(98*t-3.5*t*t) + 1.55*Math.sin(tau*t*2.7);
                    const chatter = .63+.30*Math.sin(tau*t*7.5+Math.sin(tau*t*.8));
                    value = strain*(chatter*(.27*Math.sin(groan)+.13*Math.sin(2.61*groan))+.78*low+.24*mid);
                    break;
                }
                case 'flooding': {
                    const gulp = (.49+.32*Math.sin(tau*(2.8*t+.13*t*t))+.19*Math.sin(tau*7.3*t))**2;
                    const bubble = Math.sin(tau*(37*t+1.4*t*t)+1.8*Math.sin(tau*3.3*t));
                    value = 1.1*low+(.59+gulp*.48)*mid+.17*(white-mid)+.11*gulp*bubble;
                    break;
                }
                default: // The short mechanical clack as a load comes free.
                    value = (Math.sin(tau*368*t)*.34 + Math.sin(tau*827*t)*.15)*env(29) + mid*.74*env(48);
            }
            return Math.tanh(value)*attack*Math.min(1,(seconds-t)*100);
        });
    }

    const durations = {shot:.13, airCannon:.19, deckGun:.16, cannon:1.12, shellFlyby:.29,
        bombFall:.49, splash:.9, impact:1.15, blastImpact:1.3, waterImpact:1.3, release:.22,
        hullCreak:SHIP_SINK_TIME, flooding:SHIP_SINK_TIME};
    const loops = {ship:() => engine(false), plane:() => engine(true), wind:seaWind, fire:fireCrackle,
        subHiss:() => submarineLeak(false), subBubbles:() => submarineLeak(true)};
    const names = selected ?? [...Object.keys(loops), ...Object.keys(durations)];
    return Object.fromEntries(names.map(name => [name, loops[name] ? loops[name]() : effect(name, durations[name])]));
}
