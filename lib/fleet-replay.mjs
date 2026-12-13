import {AIR_SPLASH_TIME, LIMIT, MODELS, STEP, stepGame} from './fleet-game.mjs';
import {wreckEffectsUntil} from './fleet-damage.mjs';
import {recordShot} from './fleet-director.mjs';

// Fixed-step movement is deterministic. Keep a full state every five seconds and
// at external input boundaries, so seeking never needs the decision provider.
const checkpointSteps = Math.round(5 / STEP);
const tickOf = time => Math.round(time / STEP);
const strikeLabels = {bomb:'遭到航空轰炸',torpedo:'被航空鱼雷击中',burst:'遭到飞机扫射'};
export function styleLabel(game) {
    if (game.style === 'push') return game.pushSide === 'red' ? '红方旗舰前出' : '蓝方旗舰前出';
    if (game.style === 'patrol') return '中路巡航';
    return game.style === 'escort' ? '护航争先' : '自定方针';
}

// Edit the recorded camera track, never the simulation or its replay cursor.
// Adjacent clips share a boundary: [start, end) always shows the original cut.
export function highlightClips(recording) {
    if (!recording?.shots?.length || !Number.isFinite(recording.duration) || recording.duration <= 0) return [];
    const {shots, duration, moments = []} = recording;
    const clips = [];
    for (const [i, shot] of shots.entries()) {
        const {time, kind, id, until} = shot;
        const stop = Math.min(duration, shots[i+1]?.time ?? duration);
        // A flagship loss can interrupt an earlier fall. Skip its incomplete splash.
        if (stop <= time || (stop < duration && until > stop + 1e-8)) continue;
        // Sparse tracks may hold a wide shot for a long time. Retain the finish.
        let start = time, end = stop;
        if (duration > 55 && stop-time > 8) {
            if (until) end = Math.min(stop, Math.max(time+10, until));
            else if (stop === duration) start = stop-8;
            else end = time+8;
        }
        clips.push({start, end, kind, id});
    }
    if (!clips.length || (clips.length <= 8 && duration <= 55)) return clips;

    const picked = new Set();
    let length = 0;
    function take(clip) {
        if (!clip || picked.has(clip) || picked.size >= 8) return;
        const next = length + (clip.end - clip.start);
        if (next > 55) return;
        length = next;
        picked.add(clip);
    }
    take(clips.find(c => c.kind === 'launch' && c.start < 15) ?? clips[0]);
    take(clips.at(-1));
    if (duration - clips.at(-1).start < 2) take(clips.at(-2));
    const turn = moments.findLast(m => m.turningPoint) ?? recording.integrity?.at(-1);
    if (turn?.time) take(clips.find(c => c.start <= turn.time && turn.time < c.end));

    // Aim for a progression from early flight to the late fleet action. Choose
    // a full take over a cut interrupted almost immediately by another event.
    const beats = {duel:.12, dive:.28, fall:.4, impact:.55, sink:.75, skim:.35, landing:.8, fleet:.6};
    for (const [kind, fraction] of Object.entries(beats)) {
        if ([...picked].some(c => c.kind === kind)) continue;
        const options = clips.filter(c => c.kind === kind);
        const distance = c => Math.abs(c.start - duration*fraction);
        options.sort((a,b) => distance(a)-distance(b));
        take(options.find(c => c.end-c.start >= (kind === 'fall' ? 1.5 : 3)) ?? options[0]);
    }
    for (const clip of clips) {
        if (picked.size >= 5 && length >= 30) break;
        if (clip.end-clip.start >= 3) take(clip);
    }
    return clips.filter(c => picked.has(c));
}

export class FleetReplay {
    constructor(game) {
        this.checkpoints = [];
        this.moments = [];
        this.seen = new Set();
        this.duration = 0;
        this.lastTick = 0;
        this.integrity = [];
        this.shots = [];
        this.leadChanges = 0;
        this.mark('start', 0, null, game.style ? '双方出航 · '+styleLabel(game) : '双方出航');
        recordShot(this.shots,game);
        this.noteIntegrity(game);
        this.checkpoint(game);
    }

    checkpoint(game) {
        const tick = tickOf(game.time);
        const saved = {tick, state:structuredClone(game)};
        saved.state.paused = false;
        if (this.checkpoints.at(-1)?.tick === tick) this.checkpoints.pop();
        this.checkpoints.push(saved);
    }

    mark(key, time, unit, label, view) {
        if (this.seen.has(key)) return;
        this.seen.add(key);
        this.moments.push({time, id:unit?.id, side:unit?.side, label, ...view});
    }

    noteIntegrity(game) {
        const redFlag = game.units.find(unit => unit.slot === 0 && unit.side === 'red');
        const blueFlag = game.units.find(unit => unit.slot === 0 && unit.side === 'blue');
        const red = redFlag.hp / redFlag.maxHp, blue = blueFlag.hp / blueFlag.maxHp;
        const last = this.integrity.at(-1);
        if (!last || last.red !== red || last.blue !== blue) {
            this.integrity.push({time:game.time, red, blue});
            // A tie between two samples neither awards nor erases the lead.
            if (red === blue) return;
            const leader = red > blue ? redFlag : blueFlag;
            if (this.leader && this.leader !== leader.side) {
                this.leadChanges++;
                this.mark('lead-'+this.leadChanges,game.time,leader,MODELS[leader.model][0]+'反超',{turningPoint:true});
            }
            this.leader = leader.side;
        }
    }

    record(game) {
        this.duration = game.time;
        this.lastTick = tickOf(game.time);
        recordShot(this.shots,game);
        const contacts = game.hits.filter(hit=>hit.evaded || hit.airContact || hit.hullContact?.index>=0)
            .sort((a,b)=>(a.time+a.impactDelay)-(b.time+b.impactDelay));
        for (const hit of contacts) {
            const target = game.units.find(unit=>unit.id===hit.to);
            const time = hit.time+hit.impactDelay, name = MODELS[target.model][0];
            if (hit.evaded) this.mark('evade-'+hit.to,time,target,name+'避开鱼雷');
            else if (hit.airContact) {
                const {index,fatal} = hit.airContact;
                const {heading,across} = target.airDamage.marks[index];
                const label = name+' '+(target.slot-2)+' 号机'+(fatal ? '开始坠落' : '首次受损');
                this.mark(fatal ? 'fall-'+target.id : 'air-hit-'+target.side,time,target,label,
                    {aircraft:{id:target.id,heading,across,fatal}});
                if (fatal) this.seen.add(target.side+'-loss');
            } else {
                const {along,across,height} = target.damage.marks[hit.hullContact.index];
                const {airStrike} = hit.hullContact;
                const breach = {id:target.id,along,across,height};
                if (airStrike) breach.airStrike = airStrike;
                this.mark((airStrike || 'breach')+'-'+hit.to,time,target,name+(strikeLabels[airStrike] || '被舰炮击中'),{breach});
            }
        }
        this.noteIntegrity(game);
        if (!game.winner && game.time >= LIMIT-60-1e-8) this.mark('last-minute',LIMIT-60,null,'最后一分钟');
        for (const unit of game.units) {
            const side = unit.side;
            if (unit.phase === 'launchClimb' && !this.seen.has(side + '-launch')) {
                const carrier = game.units.find(ship => ship.id === unit.launch?.carrier);
                if (carrier) this.mark(side + '-launch', game.time, unit, MODELS[carrier.model][0] + '首架飞机离舰');
            }
            if (unit.loadedAt === game.time && !this.seen.has(side + '-resupply')) {
                this.mark(side + '-resupply', game.time, unit, MODELS[unit.model][0] + ' ' + (unit.slot-2) + ' 号机完成补弹');
            }
            if (unit.slot === 0) {
                const name = MODELS[unit.model][0];
                if (unit.hp < unit.maxHp) this.mark(side + '-hit', game.time, unit, name + '首次受损');
                if (unit.hp > 0 && unit.hp <= unit.maxHp / 2) {
                    this.mark(side + '-half', game.time, unit, name + '耐久降至一半');
                }
                if (unit.hp > 0 && unit.hp <= unit.maxHp / 4) {
                    this.mark(side + '-critical', game.time, unit, name + '告急',{turningPoint:true});
                }
            } else if (unit.model === 'sub' && unit.damage?.sinkAt !== undefined) {
                this.mark('sink-'+unit.id, unit.damage.sinkAt, unit, MODELS[unit.model][0]+'开始下沉',
                    {sinking:{id:unit.id,across:unit.damage.listSide || 1}});
                this.seen.add(side+'-loss');
            } else if (unit.hp === 0 && !this.seen.has(side + '-loss')) {
                const name = MODELS[unit.model][0] + (unit.slot >= 3 ? ' ' + (unit.slot-2) + ' 号机' : '');
                this.mark(side + '-loss', game.time, unit, name + '退场');
            }
        }
        if (game.winner) {
            const flag = game.units.find(u => u.slot === 0 && u.side === game.winner);
            const label = flag ? MODELS[flag.model][0].replace(/号$/, '') + '舰队获胜' : '双方战平';
            this.mark('finish', game.time, flag, label);
            // Let the last visible effects finish on both the live and replay clocks.
            const lastCue = Math.max(game.time, ...game.hits.map(hit => hit.time + hit.duration),
                ...game.units.map(unit=>unit.airDamage?.splash ? unit.submergedAt+AIR_SPLASH_TIME : wreckEffectsUntil(unit)));
            this.duration = Math.ceil(lastCue / STEP - 1e-8) * STEP;
        }
        if (game.winner || tickOf(game.time) % checkpointSteps === 0) this.checkpoint(game);
    }

    seek(time) {
        const tick = Math.min(this.lastTick, Math.ceil(Math.max(0, time) / STEP - 1e-8));
        const checkpoint = this.checkpoints.findLast(entry => entry.tick <= tick);
        if (!this.cursor || this.cursor.checkpoint !== checkpoint || this.cursor.tick > tick) {
            this.cursor = {checkpoint, tick:checkpoint.tick, state:structuredClone(checkpoint.state)};
        }
        while (this.cursor.tick < tick) {
            stepGame(this.cursor.state, STEP);
            this.cursor.tick++;
        }
        return this.cursor.state;
    }
}
