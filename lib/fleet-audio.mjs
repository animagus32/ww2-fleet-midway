import {STEP} from './fleet-game.mjs';
import {isAir} from './fleet-motion.mjs';
import {aircraftEngineRate} from './fleet-flight.mjs';
import {BURST_COUNT, BURST_SPACING, exchangeFrame, exchangeLanding} from './fleet-effects.mjs';
import {buildFleetSamples} from './fleet-sound-bank.mjs';
import {SHIP_SINK_TIME, shipDamageAt} from './fleet-damage.mjs';
import {SUB_BUBBLE_TAIL} from './fleet-sub-leaks.mjs';

const clamp = (v, low, high) => Math.max(low, Math.min(high, v));

// Read the same displayed interval as the flashes, drops and impacts. A hit stays
// on screen for several frames; only crossing a cue's timestamp makes it audible.
export function visitFleetCues(hits, after, until, play) {
    function cue(kind, at, point) {
        if (at > after && at <= until) play(kind, at, point);
    }
    for (const h of hits) {
        if (h.kind === 'burst') {
            const gun = h.mount ? 'deckGun' : h.model === 'zero' ? 'airCannon' : 'shot';
            for (let i=0; i<BURST_COUNT; i++) cue(gun,h.time+i*BURST_SPACING,h.fromPoint);
        } else {
            if (h.salvoSize > 1 && h.time > after && h.time <= until) {
                play('cannon',h.time,h.fromPoint,1/Math.sqrt(h.salvoSize));
            } else cue(h.kind === 'shell' ? 'cannon' : 'release', h.time, h.fromPoint);
            if (h.entryPoint && !h.wakeStart) cue('splash', h.time+h.entryDelay, h.entryPoint);
            if (h.kind === 'shell' || h.kind === 'bomb') {
                const at = h.time + h.impactDelay*(h.kind === 'shell' ? .52 : .42);
                if (at > after && at <= until) {
                    const frame = exchangeFrame(h,at);
                    const point = h.kind === 'shell' ? frame.streaks[0]?.head : frame.drop?.head;
                    if (point) play(h.kind === 'shell' ? 'shellFlyby' : 'bombFall',at,point);
                }
            }
        }
        const arrival = h.time+h.impactDelay;
        if (arrival <= after || arrival > until) continue;
        const landing = exchangeLanding(h);
        if (!landing) continue;
        if (landing.kind === 'splash') play('splash',arrival,landing.point);
        else if (h.kind === 'torpedo') play('waterImpact',arrival,landing.point);
        else if (h.kind === 'bomb') play('blastImpact',arrival,landing.point);
        else if (h.kind !== 'burst' || h.surfaceTarget) play('impact',arrival,landing.point);
        else if (h.airContact) play('impact',arrival,landing.point,h.airContact.fatal ? .75 : .36);
    }
}

export function soundPosition(point, focus, yaw) {
    if (!focus) return {pan:clamp((point.x-50)/56,-.9,.9), level:.63, cutoff:6500};
    const dx = point.x-focus.x, dy = point.y-focus.y;
    const distance = Math.hypot(dx,dy,(point.z || 0)-(focus.altitude || 0));
    const side = dx*Math.cos(yaw)-dy*Math.sin(yaw);
    return {pan:clamp(side/(distance+4),-.94,.94), level:1/(1+distance*.085),
        cutoff:1600+8800/(1+distance*.12)};
}

// Scale approach and departure pitch to the board's compressed flight speed.
export function aircraftDoppler(plane, focus) {
    const height = plane.altitude || 0, listenerHeight = focus.altitude || 0;
    const dx = plane.x-focus.x, dy = plane.y-focus.y, dz = height-listenerHeight;
    const distance = Math.hypot(dx,dy,dz);
    if (distance < .15) return 1;
    const vx = dx-((plane.lastX ?? plane.x)-(focus.lastX ?? focus.x));
    const vy = dy-((plane.lastY ?? plane.y)-(focus.lastY ?? focus.y));
    const vz = dz-((plane.lastAltitude ?? height)-(focus.lastAltitude ?? listenerHeight));
    const radial = (dx*vx+dy*vy+dz*vz)/(distance*STEP);
    return 18/(18+clamp(radial,-3.8,4.5));
}

function submarineLeaks(ship,time,source,point,immersion) {
    const underwaterAt = ship.submergedAt ?? (ship.damage.sinkAt ?? Infinity)+SHIP_SINK_TIME;
    const under = Math.max(0,time-underwaterAt);
    if (under >= SUB_BUBBLE_TAIL) return [];
    let first = Infinity, last = -Infinity;
    for (const mark of ship.damage.marks) {
        if (!mark?.shell && !(mark?.airStrike && !mark.dent)) continue;
        for (const at of mark.times) if (at <= time) {
            first = Math.min(first,at);
            last = Math.max(last,at);
        }
    }
    if (first === Infinity) return [];
    // The 3D view already accounts for the moving waterline and the fading bubble trail.
    // On the chart, estimate the mix quietly from the most recent cut and the sinking pose.
    const air = source?.airLeak ?? (1-immersion)*(.045+.5*Math.exp(-.86*(time-last)));
    const water = source?.submergedLeak ?? .52*immersion*(1-under/SUB_BUBBLE_TAIL)**2;
    const voices = [];
    if (air > 0 && time < underwaterAt) voices.push({kind:'subHiss',amount:.12*air,point,offset:-first});
    if (water > 0) voices.push({kind:'subBubbles',amount:.24*water,point,offset:-first});
    return voices;
}

// Continuous cues derive their gain and buffer phase from the same time as the hull pose.
export function hullDamageSounds(ship, time, flame) {
    if (!ship.damage || isAir(ship)) return [];
    const {level,sinking,progress,descent,flooding} = shipDamageAt(ship,time);
    const waterline = {x:ship.x,y:ship.y,z:0};
    const point = flame?.point ?? waterline;
    const sub = ship.model === 'sub';
    const immersion = sub ? clamp(descent*3.4,0,1) : clamp((descent-.08)/.64,0,1);
    const voices = sub ? submarineLeaks(ship,time,flame,point,immersion) : [];
    if (level < 3 || progress >= 1) return voices;
    const exposure = flame?.exposure ?? 1-immersion;
    if (exposure > 0) voices.push({kind:'fire',amount:.37*exposure,point,offset:-ship.damage.listAt});
    if (sinking) {
        const offset = -ship.damage.sinkAt;
        voices.push({kind:'hullCreak',amount:.62*(1-progress)**.8,point:waterline,offset});
        if (flooding > 0) voices.push({kind:'flooding',amount:.76*flooding,point:waterline,offset});
    }
    return voices;
}

const levels = {shot:.48, airCannon:.61, deckGun:.54, cannon:.93, shellFlyby:.41, bombFall:.28,
    splash:.70, impact:.66, blastImpact:.86, waterImpact:.77, release:.34};
const recordings = {
    sea:'../runtime/fleet/sea.mp3',
    propeller:'../runtime/fleet/exhibit/soundscape-propeller.wav',
};

export class FleetSound {
    constructor(onUnavailable) {
        this.onUnavailable = onUnavailable;
        this.volume = .65;
        this.active = false;
        this.loops = new Map();
        this.shots = new Set();
        this.loading = new Set();
    }

    open() {
        const Audio = window.AudioContext || window.webkitAudioContext;
        this.ctx = new Audio();
        const compressor = this.ctx.createDynamicsCompressor();
        compressor.threshold.value = -13;
        compressor.ratio.value = 5;
        this.master = this.ctx.createGain();
        this.master.gain.value = this.volume;
        compressor.connect(this.master).connect(this.ctx.destination);
        this.bus = compressor;
        this.buffers = buildFleetSamples(this.ctx);
    }

    async loadRecording(kind) {
        if (this.buffers[kind] || this.loading.has(kind)) return;
        this.loading.add(kind);
        try {
            const url = new URL(recordings[kind],import.meta.url);
            const response = await fetch(url);
            if (!response.ok) throw Error('Fleet recording unavailable');
            this.buffers[kind] = await this.ctx.decodeAudioData(await response.arrayBuffer());
        } catch {
            // The propeller and wind synthesizers are available while recordings load.
        } finally {
            this.loading.delete(kind);
        }
    }

    setVolume(volume) {
        this.volume = clamp(volume,0,1);
        if (this.master) this.master.gain.setTargetAtTime(this.volume,this.ctx.currentTime,.025);
    }

    setActive(active, time) {
        if (this.active === active) return;
        this.active = active;
        this.cursor = time;
        this.nextMix = undefined;
        if (!active) {
            this.pendingResume = null;
            for (const voice of [...this.loops.values(),...this.shots]) voice.source.stop();
            this.loops.clear();
            this.shots.clear();
            if (this.ctx) void this.ctx.suspend().catch(() => {});
            return;
        }
        try {
            if (!this.ctx) this.open();
            // This call is made directly by the start, resume or unmute gesture.
            const resume = this.ctx.resume();
            this.pendingResume = resume;
            void resume.catch(() => {
                if (this.pendingResume === resume) this.unavailable();
            });
            for (const kind of Object.keys(recordings)) void this.loadRecording(kind);
        } catch { this.unavailable(); }
    }

    unavailable() {
        if (!this.active) return;
        this.setActive(false,this.cursor);
        this.onUnavailable?.();
    }

    voice(kind, looping, at, offset=0) {
        const ctx = this.ctx, source = ctx.createBufferSource(), gain = ctx.createGain();
        const pan = ctx.createStereoPanner(), filter = ctx.createBiquadFilter();
        filter.type = 'lowpass'; filter.Q.value = .65;
        source.buffer = this.buffers[kind]; source.loop = looping;
        gain.gain.value = 0;
        source.connect(filter).connect(gain).connect(pan).connect(this.bus);
        const voice = {source,gain:gain.gain,pan:pan.pan,cutoff:filter.frequency};
        source.onended = () => {
            this.shots.delete(voice);
            source.disconnect(); filter.disconnect(); gain.disconnect(); pan.disconnect();
        };
        source.start(at,offset);
        return voice;
    }

    mixLoop(id, {kind,gain,rate=1,pan=0,cutoff=11000,offset=0,attack=.085}, time) {
        let voice = this.loops.get(id);
        if (!voice) {
            voice = this.voice(kind,true,this.ctx.currentTime,(time+offset)%this.buffers[kind].duration);
            voice.source.playbackRate.value = rate;
            this.loops.set(id,voice);
        }
        voice.silentAt = undefined;
        const now = this.ctx.currentTime;
        voice.gain.setTargetAtTime(gain,now,attack);
        voice.source.playbackRate.setTargetAtTime(rate,now,.10);
        voice.pan.setTargetAtTime(pan,now,.075);
        voice.cutoff.setTargetAtTime(cutoff,now,.12);
    }

    mixLoops(units, focus, yaw, time, speed, fireSources) {
        const listener = focus ?? {x:50,y:32,altitude:0};
        const planes = [], ships = [];
        const propeller = this.buffers.propeller ? 'propeller' : 'plane';
        for (const u of units) {
            if (u.hp <= 0 || u.phase === 'offboard') continue;
            const air = isAir(u), kind = air ? propeller : 'ship';
            const at = soundPosition({x:u.x,y:u.y,z:u.altitude},focus,yaw);
            const throttle = air ? aircraftEngineRate(u) : Math.abs(u.sailSpeed || 0)/u.speed;
            const distance = Math.hypot(u.x-listener.x,u.y-listener.y,(u.altitude || 0)-(listener.altitude || 0));
            const near = 1/(1+(distance/(focus ? 9 : 18))**1.7);
            const level = air ? .29*throttle**2 : .05+.05*throttle;
            const gain = level*near*(focus ? 1 : .48);
            const rate = air ? throttle*aircraftDoppler(u,listener) : .76+.38*throttle;
            const cutoff = air ? 700+near*5100 : 1200+near*1900;
            (air ? planes : ships).push({kind,id:u.id+'-'+kind,gain,rate,pan:at.pan,cutoff,
                offset:u.slot*.37+(u.side === 'blue' ? .59 : 0)});
        }
        const byLoudness = (a,b) => b.gain-a.gain;
        const audible = [...planes.sort(byLoudness).slice(0,4),...ships.sort(byLoudness).slice(0,2)]
            .filter(voice => voice.gain > .007);
        const flying = focus && isAir(focus) && (focus.flightMix ?? 1) > .5;
        const height = flying ? (focus.altitude || 0) : 0;
        const gust = .75+.16*Math.sin(time*.74)+.09*Math.cos(time*1.47+.6);
        audible.push({id:'wind',kind:'wind',gain:gust*(flying ? .46 : focus ? .36 : .27),
            rate:flying ? 1.17 : 1,cutoff:flying ? 6700 : 4500});
        if (this.buffers.sea) audible.push({id:'sea',kind:'sea',gain:flying ? .82/(1+height*.55) : focus ? .96 : .68,
            cutoff:flying ? 3600 : 10000});
        for (const ship of units) {
            for (const cue of hullDamageSounds(ship,time,fireSources?.get(ship.id))) {
                const at = soundPosition(cue.point,focus,yaw);
                const gain = cue.amount*(focus ? at.level**1.75 : .47);
                const cutoff = cue.kind === 'flooding' ? Math.min(at.cutoff,4400) : at.cutoff;
                audible.push({id:ship.id+'-'+cue.kind,kind:cue.kind,gain,rate:speed,
                    pan:at.pan,cutoff,offset:cue.offset,attack:.035});
            }
        }
        for (const voice of audible) this.mixLoop(voice.id,voice,time);

        const now = this.ctx.currentTime;
        const heard = new Set(audible.map(voice => voice.id));
        for (const [id, voice] of this.loops) {
            if (heard.has(id)) continue;
            if (voice.silentAt === undefined) {
                voice.silentAt = now;
                voice.gain.setTargetAtTime(0,now,.055);
            } else if (now-voice.silentAt > .28) {
                voice.source.stop();
                this.loops.delete(id);
            }
        }
    }

    tick(game, time, speed, focus, yaw, fireSources) {
        if (!this.active) return;
        const after = this.cursor;
        this.cursor = time;
        if (this.ctx.state !== 'running') return;
        const now = this.ctx.currentTime;
        if (this.nextMix === undefined || now >= this.nextMix) {
            this.mixLoops(game.units,focus,yaw,time,speed,fireSources);
            this.nextMix = now+.03;
        }
        const play = (kind, at, point, salvoGain = 1) => {
            if (this.shots.size >= 48) return;
            const pos = soundPosition(point,focus,yaw);
            const passing = kind === 'shellFlyby' || kind === 'bombFall';
            const gain = levels[kind]*pos.level*salvoGain*(passing ? focus ? pos.level**2 : .65 : 1);
            if (gain < .014) return;
            const when = now + (at-after)/speed;
            const v = this.voice(kind,false,when);
            v.gain.value = gain;
            v.pan.value = pos.pan; v.cutoff.value = pos.cutoff;
            v.source.playbackRate.value = .96+Math.random()*.08;
            this.shots.add(v);
        };
        visitFleetCues(game.hits,after,time,play);
        for (const unit of game.units) {
            if (unit.airDamage?.splash && unit.submergedAt > after && unit.submergedAt <= time) {
                play('splash',unit.submergedAt,unit.airDamage.splash);
            }
        }
    }
}
