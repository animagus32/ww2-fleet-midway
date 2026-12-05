import {MODELS, STEP, stepGame} from './fleet-game.mjs';
import {wreckEffectsUntil} from './fleet-damage.mjs';

// Fixed-step movement is deterministic. Keep a full state every five seconds and
// at external input boundaries, so seeking never needs the decision provider.
const checkpointSteps = Math.round(5 / STEP);
const tickOf = time => Math.round(time / STEP);

export class FleetReplay {
    constructor(game) {
        this.checkpoints = [];
        this.moments = [];
        this.seen = new Set();
        this.duration = 0;
        this.lastTick = 0;
        this.integrity = [];
        this.mark('start', 0, null, '双方出航');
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

    mark(key, time, unit, label) {
        if (this.seen.has(key)) return;
        this.seen.add(key);
        this.moments.push({time, id:unit?.id, side:unit?.side, label});
    }

    noteIntegrity(game) {
        const redFlag = game.units.find(unit => unit.slot === 0 && unit.side === 'red');
        const blueFlag = game.units.find(unit => unit.slot === 0 && unit.side === 'blue');
        const red = redFlag.hp / redFlag.maxHp, blue = blueFlag.hp / blueFlag.maxHp;
        const last = this.integrity.at(-1);
        if (!last || last.red !== red || last.blue !== blue) {
            this.integrity.push({time:game.time, red, blue});
        }
    }

    record(game) {
        this.duration = game.time;
        this.lastTick = tickOf(game.time);
        this.noteIntegrity(game);
        const dodges = game.hits.filter(hit=>hit.evaded && !this.seen.has('evade-'+hit.to))
            .sort((a,b)=>(a.time+a.impactDelay)-(b.time+b.impactDelay));
        for (const hit of dodges) {
            const target = game.units.find(unit=>unit.id===hit.to);
            this.mark('evade-'+hit.to,hit.time+hit.impactDelay,target,MODELS[target.model][0]+'避开鱼雷');
        }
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
                ...game.units.map(wreckEffectsUntil));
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
