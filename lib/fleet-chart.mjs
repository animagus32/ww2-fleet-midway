import {displayText} from './i18n/translate.mjs';
import {displayPose, isAir, WORLD_SCALE} from './fleet-motion.mjs';
import {onDeck} from './fleet-deck.mjs';
import {exchangeFrame} from './fleet-effects.mjs';
import {sinkingSurface} from './fleet-sink-effects.mjs';

const painted = new WeakMap();
function contextAtSize(canvas, overlay = false) {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return null;
    const scale = Math.min(window.devicePixelRatio || 1, 2);
    const pixelsX = Math.round(width * scale), pixelsY = Math.round(height * scale);
    const key = [width, height, scale, overlay ? 'overlay' : document.documentElement.lang].join('/');
    // Opening the chart can schedule both a resize and a layout callback.
    // Keep its static pixels, but always clear the separate animation layer.
    if (painted.get(canvas) === key && canvas.width === pixelsX && canvas.height === pixelsY) {
        if (overlay) canvas.getContext('2d').clearRect(0, 0, pixelsX / scale, pixelsY / scale);
        return null;
    }
    canvas.width = pixelsX;
    canvas.height = pixelsY;
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    painted.set(canvas, key);
    return {ctx, width, height};
}

// Save the seabed contours in grid coordinates, so resizing never rescales a bitmap.
const nx = 100, ny = 64;

// Draw and pick in the same CSS pixels. Deck aircraft share their carrier's
// marker so six parked planes cannot mask a tap on the ship.
export function insetContacts(units, selected, time, blend, width, height) {
    const focus = units.find(u => u.id === selected);
    const deck = focus && onDeck(focus);
    const contacts = [];
    for (const u of units) {
        if (u.phase === 'offboard' || onDeck(u) || (!u.hp && !(time < u.submergedAt))) continue;
        const {x,y,heading} = displayPose(u,blend);
        if (x < 0 || y < 0 || x > nx || y > ny) continue;
        contacts.push({id:u.id, side:u.side, slot:u.slot, heading,
            x:7+x*(width-14)/nx, y:7+y*(height-14)/ny,
            active:u.id === selected || (deck && !u.slot && u.side === focus.side)});
    }
    return contacts;
}

export function drawInset(canvas, units, selected, time, blend, yaw) {
    contextAtSize(canvas,true);
    const ctx = canvas.getContext('2d');
    const contacts = insetContacts(units,selected,time,blend,canvas.clientWidth,canvas.clientHeight);
    const active = contacts.find(c => c.active);
    if (active) {
        const {x,y} = active, axis = -Math.PI/2-yaw;
        const fade = ctx.createRadialGradient(x,y,0,x,y,65);
        fade.addColorStop(0,'#ffe3a972'); fade.addColorStop(1,'#ffe3a900');
        ctx.fillStyle = fade;
        ctx.beginPath(); ctx.moveTo(x,y); ctx.arc(x,y,65,axis-.49,axis+.49); ctx.fill();
        ctx.strokeStyle = '#ffe1a2'; ctx.lineWidth = 1.3;
        ctx.beginPath(); ctx.arc(x,y,8,0,2*Math.PI); ctx.stroke();
    }
    for (const c of contacts) {
        ctx.save(); ctx.translate(c.x,c.y); ctx.rotate(c.heading);
        ctx.fillStyle = c.side === 'red' ? '#ff9574' : '#79d6ff';
        ctx.lineWidth = 1.3; ctx.strokeStyle = '#0b1d23';
        ctx.beginPath();
        if (!c.slot) {
            ctx.moveTo(7,0); ctx.lineTo(2,-3.6); ctx.lineTo(-5,-3.6); ctx.lineTo(-5,3.6); ctx.lineTo(2,3.6);
        } else if (isAir(c)) {
            ctx.moveTo(4,0); ctx.lineTo(-3.2,-3.3); ctx.lineTo(-1.5,0); ctx.lineTo(-3.2,3.3);
        } else ctx.rect(-4,-2.5,8,5);
        ctx.closePath(); ctx.stroke(); ctx.fill(); ctx.restore();
    }
    return contacts;
}

export function pickContact(contacts,x,y,radius) {
    let id;
    for (const c of contacts) {
        const distance = Math.hypot(c.x-x,c.y-y);
        if (distance <= radius) { id = c.id; radius = distance; }
    }
    return id;
}

let contours;
function buildContours() {
    const depth = (x, y) => .5 * Math.sin(7 * x + 2 * y + Math.sin(9 * y)) +
        .35 * Math.cos(10 * y - 3 * x + .5 * Math.cos(14 * x)) + .09 * Math.sin(26 * x + 13 * y);
    const nodes = Array.from({length: ny + 1}, (_, y) =>
        Array.from({length: nx + 1}, (_, x) => depth(x / nx, y / ny)));
    const corners = [[0, 0], [1, 0], [1, 1], [0, 1]];
    const lines = Array.from({length:17}, () => []);
    for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) {
        const a = nodes[y][x], b = nodes[y][x+1], c = nodes[y+1][x], d = nodes[y+1][x+1];
        const min = Math.min(a,b,c,d), max = Math.max(a,b,c,d);
        for (let level = -8; level <= 8; level++) {
            const z = level / 10;
            if (min >= z || max < z) continue;
            const line = lines[level+8];
            for (let edge = 0; edge < 4; edge++) {
                const [ax, ay] = corners[edge], [bx, by] = corners[(edge + 1) % 4];
                const low = nodes[y + ay][x + ax], high = nodes[y + by][x + bx];
                if ((low < z) === (high < z)) continue;
                const t = (z - low) / (high - low);
                line.push(x + ax + t * (bx - ax), y + ay + t * (by - ay));
            }
        }
    }
    return lines;
}

function drawContours(ctx, w, h) {
    contours ??= buildContours();
    for (let level = -8; level <= 8; level++) {
        const line = contours[level+8];
        ctx.beginPath();
        for (let i = 0; i < line.length; i += 4) {
            ctx.moveTo(line[i]*w/nx, line[i+1]*h/ny);
            ctx.lineTo(line[i+2]*w/nx, line[i+3]*h/ny);
        }
        ctx.lineWidth = level % 3 === 0 ? 1 : .7;
        ctx.strokeStyle = level % 3 === 0 ? '#97c1b62a' : '#86b6ae17';
        ctx.stroke();
    }
}

export function paintChart(canvas, exchange) {
    const surface = contextAtSize(canvas);
    contextAtSize(exchange, true);
    if (!surface) return;
    const {ctx, width: w, height: h} = surface;
    const gradient = ctx.createLinearGradient(0, h, w, 0);
    gradient.addColorStop(0, '#253f48'); gradient.addColorStop(.44, '#153940'); gradient.addColorStop(1, '#305462');
    ctx.fillStyle = gradient; ctx.fillRect(0, 0, w, h);
    drawContours(ctx, w, h);
    ctx.strokeStyle = '#adc8bd30'; ctx.lineWidth = 1; ctx.beginPath();
    for (let x = 1; x < 10; x++) { ctx.moveTo(x * w / 10, 0); ctx.lineTo(x * w / 10, h); }
    for (let y = 1; y < 8; y++) { ctx.moveTo(0, y * h / 8); ctx.lineTo(w, y * h / 8); }
    ctx.stroke();
    ctx.font = '9px ui-monospace, monospace'; ctx.fillStyle = '#b5cec09c';
    for (let x = 0; x < 10; x++) ctx.fillText(String.fromCharCode(65 + x), (x + .5) * w / 10, 13);
    for (let y = 0; y < 8; y++) ctx.fillText(String(y + 1).padStart(2, '0'), 5, (y + .52) * h / 8);
    ctx.save(); ctx.translate(w / 2, h / 2);
    const r = Math.min(w, h) * .118;
    ctx.strokeStyle = '#cad7bf4a'; ctx.setLineDash([4, 6]);
    ctx.beginPath(); ctx.moveTo(0, -h / 2); ctx.lineTo(0, h / 2); ctx.stroke(); ctx.setLineDash([]);
    for (const radius of [r, r * .79]) {
        ctx.beginPath(); ctx.arc(0, 0, radius, 0, Math.PI * 2); ctx.stroke();
    }
    for (let i = 0; i < 32; i++) {
        ctx.rotate(Math.PI / 16); ctx.beginPath(); ctx.moveTo(0, -r); ctx.lineTo(0, -r + (i % 4 ? 2 : 6)); ctx.stroke();
    }
    for (let i = 0; i < 4; i++) {
        ctx.beginPath(); ctx.moveTo(0, -r * .71); ctx.lineTo(r * .09, 0); ctx.lineTo(0, r * .09); ctx.closePath();
        ctx.fillStyle = '#e8dcaf45'; ctx.fill(); ctx.stroke(); ctx.rotate(Math.PI / 2);
    }
    ctx.fillStyle = '#eee0b899'; ctx.textAlign = 'center'; ctx.fillText('N', 0, -r - 5); ctx.restore();
    ctx.fillStyle = '#dbe1cfaa'; ctx.font = '10px sans-serif';
    ctx.fillText(displayText('红方海域'), 12, h - 10); ctx.textAlign = 'right'; ctx.fillText(displayText('蓝方海域'), w - 12, h - 10);
}

const icons = new Map();
export function tokenIcon(unit) {
    const key = unit.side + ':' + (isAir(unit) ? 'air' : unit.slot ? 'ship' : 'flag');
    if (icons.has(key)) return icons.get(key);
    const c = document.createElement('canvas'); c.width = 96; c.height = 60;
    const ctx = c.getContext('2d');
    const light = unit.side === 'red' ? '#ffd2b5' : '#b7e8fa';
    const dark = unit.side === 'red' ? '#935b47' : '#477186';
    const polygon = (points, fill) => {
        ctx.beginPath(); for (const [i, p] of points.entries()) i ? ctx.lineTo(...p) : ctx.moveTo(...p);
        ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
    };
    ctx.translate(48, 30);
    if (isAir(unit)) {
        polygon([[40,0],[32,-4],[9,-5],[-7,-24],[-15,-24],[-10,-5],[-26,-3],[-33,-12],[-38,-11],[-34,0],[-38,11],[-33,12],[-26,3],[-10,5],[-15,24],[-7,24],[9,5],[32,4]], light);
        polygon([[18,0],[-16,-2],[-27,0],[-16,2]], dark);
    } else {
        polygon([[44,0],[30,-8],[12,-10],[-29,-9],[-40,-6],[-40,6],[-29,9],[12,10],[30,8]], light);
        ctx.fillStyle = dark;
        if (!unit.slot) {
            ctx.fillRect(-30,-6,55,12); ctx.fillStyle = light; ctx.fillRect(-25,-.8,45,1.6); ctx.fillRect(1,-5,10,3);
        } else {
            ctx.fillRect(-23,-4,9,8); ctx.fillRect(-9,-5,12,10); ctx.fillRect(7,-4,9,8);
        }
    }
    const url = c.toDataURL(); icons.set(key, url); return url;
}

export function drawDeparture(canvas, origin, destination) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, w, h);
    const x = origin.x*w/100, y = origin.y*h/64;
    const endX = destination.x*w/100, endY = destination.y*h/64;
    ctx.save();
    ctx.strokeStyle = destination.side === 'red' ? '#ffc5a5' : '#abe1f0';
    ctx.lineWidth = 1.5;
    ctx.setLineDash([4,5]);
    ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(endX,endY); ctx.stroke();
    ctx.setLineDash([]);
    ctx.beginPath(); ctx.arc(x,y,8,0,2*Math.PI); ctx.stroke();
    ctx.restore();
}

export function drawExchanges(canvas, game, time = game?.time ?? 0) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, w, h);
    const px = p => p.x*w/100, py = p => p.y*h/64;
    function dot(p, r, color, alpha) {
        ctx.globalAlpha = alpha; ctx.fillStyle = color;
        ctx.beginPath(); ctx.arc(px(p), py(p), r, 0, 2*Math.PI); ctx.fill();
    }
    ctx.save(); ctx.lineCap = 'round';
    for (const ship of game?.units || []) {
        if (isAir(ship)) continue;
        const wreck = sinkingSurface(ship,time);
        if (!wreck) continue;
        for (const side of [wreck.side,-wreck.side]) {
            const across = side*(.08+.12*wreck.descent+.027*wreck.afterSink);
            const start = wreck.place(-.42,across), mid = wreck.place(-.05,across*1.23);
            const end = wreck.place(.39,across*.87);
            ctx.globalAlpha = wreck.foam*(side === wreck.side ? .72 : .36);
            ctx.strokeStyle = '#c0ddda';
            ctx.lineWidth = 1.4;
            ctx.beginPath();
            ctx.moveTo(start.x*w/(100*WORLD_SCALE),start.z*h/(64*WORLD_SCALE));
            ctx.quadraticCurveTo(mid.x*w/(100*WORLD_SCALE),mid.z*h/(64*WORLD_SCALE),
                end.x*w/(100*WORLD_SCALE),end.z*h/(64*WORLD_SCALE));
            ctx.stroke();
        }
        for (const piece of wreck.debris) {
            dot({x:piece.x/WORLD_SCALE,y:piece.z/WORLD_SCALE},1.25,piece.wood ? '#b9a184' : '#a4b5b1',piece.opacity);
        }
    }
    for (const hit of game?.hits || []) {
        const frame = exchangeFrame(hit, time);
        const color = hit.from.startsWith('red') ? '#ffb66d' : '#b9eaff';
        if (frame.wake) {
            const {head,tail} = frame.wake;
            const dx = px(head)-px(tail), dy = py(head)-py(tail), length = Math.hypot(dx,dy);
            const width = Math.min(2.3, length*.12);
            ctx.globalAlpha = .72; ctx.strokeStyle = '#d5ece8'; ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(px(tail)-dy/length*width, py(tail)+dx/length*width);
            ctx.lineTo(px(head), py(head));
            ctx.lineTo(px(tail)+dy/length*width, py(tail)-dx/length*width); ctx.stroke();
        }
        for (const {head, tail} of frame.streaks) {
            ctx.globalAlpha = .95; ctx.strokeStyle = color; ctx.lineWidth = hit.kind === 'shell' ? 2 : 1;
            ctx.beginPath(); ctx.moveTo(px(tail), py(tail)); ctx.lineTo(px(head), py(head)); ctx.stroke();
        }
        if (frame.drop) {
            dot(frame.drop.head, 2.8, '#d4c5a4', .9); dot(frame.drop.head, 1.7, '#344342', 1);
        }
        if (frame.entrySplash > 0) dot(hit.entryPoint, 3*frame.entrySplash, '#ddedea', frame.entrySplash);
        if (frame.flash > 0) dot(hit.fromPoint, 2.8*frame.flash, '#ffe4a3', frame.flash);
        if (frame.missSplash) {
            const t = frame.impactAge;
            ctx.globalAlpha = .8*(1-t); ctx.strokeStyle = '#b0dfdc'; ctx.lineWidth = 1;
            ctx.beginPath(); ctx.ellipse(px(frame.missSplash),py(frame.missSplash),2+7*t,1+3*t,0,0,Math.PI*2); ctx.stroke();
        }
        if (frame.impact > 0) {
            ctx.globalAlpha = frame.impact; ctx.strokeStyle = hit.kind === 'torpedo' ? '#d2e8e5' : '#ffe0aa'; ctx.lineWidth = 1;
            ctx.beginPath(); ctx.arc(px(hit.toPoint), py(hit.toPoint), 1+frame.impactAge*(hit.kind === 'burst' ? 4 : 8), 0, Math.PI*2); ctx.stroke();
        }
    }
    ctx.restore();
}
