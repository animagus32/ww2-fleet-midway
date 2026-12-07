// Pose limits belong to the game miniatures. Coordinates use the artwork's bow/port axes.
import {angleDelta} from './fleet-motion.mjs';

const radians = degrees => degrees*Math.PI/180;
function station(name, x, port, rest, swing, offset = 0, slide = 0) {
    const limit = radians(swing);
    return {name, x, port, rest, limit, traverse:name==='turret' ? radians(102) : limit, offset:radians(offset), slide};
}
const carrier = [], battleship = [];
for (const side of [-1,1]) {
    for (const x of side < 0 ? [-84,-71,-58,36,43.5,52,61] : [-80,-71,-61,32,42,53,63]) {
        carrier.push(station('gallery',x,17*side,side*Math.PI/2,43));
    }
    for (const [x, width] of side < 0 ? [[-4,15.54],[-22,15.51],[-50,15.02]] : [[-9,15.53],[-26,15.51],[-43,15.21]]) {
        carrier.push(station('sponson',x,(width+1.65)*side,side*1.06,20));
    }
    for (const [x,width] of [[-87,12.8],[-78,13.484],[-69,14.168]]) {
        carrier.push(station('casemate',x+.09,(width+1.27)*side,side*1.95,12));
    }
    for (const x of [-31,-22.4,-12.6,-2.5,8.2,18.5,32]) {
        const offset = x===32 ? -side*10 : x===18.5 ? -side*4 : 0;
        battleship.push(station('casemate',x,side*11.2,side*1.39,offset ? 7 : 12,offset));
    }
}
for (const [x,rest] of [[69,0],[48.4,0],[-46.3,Math.PI],[-73.1,Math.PI]]) {
    battleship.push(station('turret',x,0,rest,x===48.4 ? 9 : 38,x===48.4 ? 36 : 0));
}
function escorts(japanese) {
    const length = japanese ? 118.5 : 106.15;
    const stations = [station('turret',length*.326,0,japanese ? -.38 : 0,42),
        station('turret',-length*.268,0,Math.PI,28), station('turret',-length*.390,0,Math.PI,42)];
    if (!japanese) stations.push(station('turret',length*.237,0,0,28));
    for (const side of [-1,1]) {
        stations.push(station('light',japanese ? -4.45 : 5.9,3.15*side,1.28*side,36));
        if (!japanese) stations.push(station('light',-length*.205+2.03,1.34*side,1.13*side,25));
    }
    if (japanese) {
        for (const x of [.09,-16.25]) stations.push(station('bank',x,0,0,23));
    } else {
        // Stage both tube banks in the clear space between the two deckhouses.
        stations.push(station('bank',-9.5,0,0,12,90,-.30),station('bank',-16.5,0,0,12,-90,3.15));
    }
    return stations;
}
const cruiser = [station('turret',61,0,0,44),station('turret',45.7,0,.025,28),station('turret',-59.5,0,Math.PI,42)];
for (const side of [-1,1]) {
    cruiser.push(station('light',17.6,3.95*side,.98*side,24),station('light',-45.3,2.62*side,1.26*side,36));
}
const kagero = escorts(true);
export const SWIVELS = {ship:carrier, haruna:battleship, northampton:cruiser, arashi:kagero, nowaki:kagero, hammann:escorts(false)};

export function idleSwivel(rig, i, time) {
    return rig.limit*.68*Math.sin(time*(.24+i%3*.035)+i*2.4);
}

export function poseFittings(unit, focus, time, dt, aircraft) {
    const rigs = SWIVELS[unit.model];
    if (!rigs) return;
    unit.swivels ??= rigs.map(() => 0);
    unit.lastSwivels = unit.swivels.slice();
    for (const [i,rig] of rigs.entries()) {
        const target = aircraft && (rig.name==='light' || rig.name==='gallery') ? aircraft : focus;
        const bearing = target && target !== unit ? unit.heading-Math.atan2(target.y-unit.y,target.x-unit.x) : null;
        const old = unit.swivels[i];
        const correction = rig.name==='turret' ? rig.offset : 0;
        const relative = bearing === null ? 0 : angleDelta(bearing-rig.rest-rig.offset+correction);
        // When the focus passes behind a fitting, retain its side of the stop.
        const goal = bearing === null ? idleSwivel(rig,i,time) : Math.abs(relative) > Math.PI*.85 ? old :
            Math.max(-rig.traverse,Math.min(rig.traverse,relative))-correction;
        const ease = 1-Math.exp(-dt*.85), step = dt*(rig.name === 'turret' ? .28 : .50);
        unit.swivels[i] += Math.max(-step,Math.min(step,(goal-old)*ease));
    }
}

export function swivelAngle(unit, i, blend) {
    const angle = unit.swivels?.[i] ?? 0, last = unit.lastSwivels?.[i] ?? angle;
    return last+(angle-last)*blend;
}
