import {SIDES, snapshot, applyDecisions} from './fleet-game.mjs';

export async function requestFleetDecision(board, signal) {
    const response = await fetch('/api/fleet/decide', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(board), signal,
    });
    if (!response.ok) throw new Error('本轮使用本地 AI');
    return response.json();
}

export class FleetAI {
    constructor(request = requestFleetDecision) {
        this.request = request;
        this.reset();
    }

    reset() {
        for (const channel of Object.values(this.channels || {})) channel.controller?.abort();
        this.channels = Object.fromEntries(SIDES.map(side => [side, {next: 0, controller: null, reply: null}]));
    }

    update(game, now) {
        if (!game || game.paused || game.winner) return false;
        let applied = false;
        for (const side of SIDES) {
            const channel = this.channels[side];
            if (channel.reply) {
                const {decisions, time, deadline} = channel.reply;
                if (now < deadline && game.time - time <= 32 && decisions?.length) {
                    applyDecisions(game, side, decisions);
                    applied = true;
                }
                channel.reply = null;
            }
            if (channel.controller || now < channel.next) continue;
            channel.next = now + 12000;
            const controller = new AbortController();
            channel.controller = controller;
            const time = game.time;
            const timer = setTimeout(() => controller.abort(), 18000);
            this.request(snapshot(game, side), controller.signal).then(reply => {
                if (this.channels[side] === channel && !controller.signal.aborted && reply.provider !== 'local') {
                    channel.reply = {time, deadline: now + 20000, decisions: reply.decisions};
                }
            }).catch(() => { /* Local decisions continue while the provider is unavailable. */ })
                .finally(() => { clearTimeout(timer); channel.controller = null; });
        }
        return applied;
    }
}
