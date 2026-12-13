// Socket coordinates are in the Blender artwork's axes: bow, port, up.
// fleet_exteriors.py, fittings.py and refit_haruna.py bake these fittings into the GLBs.
import {SWIVELS, swivelAngle} from './fleet-swivels.mjs';
import {MODELS} from './fleet-models.mjs';
import {displayLength, WORLD_SCALE} from './fleet-motion.mjs';

// Station X identifies the matching pivot, with port/starboard resolved by the selected socket.
const fitting = (label, stationX, ...tips) => ({label, stationX, tips});
const kagero = {
    shell:fitting('舰艏双联炮塔', 118.5*.326, [45.324,-3.284,8.695], [45.745,-2.231,8.695]),
    burst:fitting('舷侧机枪座', -4.45, [-3.759,4.864,7.15], [-3.759,-4.864,7.15]),
    torpedo:fitting('后部鱼雷管', -16.25, [-13.91,.795,4.14], [-13.91,-.795,4.14]),
};
export const SHIP_MOUNTS = {
    ship:{
        shell:fitting('舰尾舷炮', -86.91, [-88.65,18.43,6.4], [-88.65,-18.43,6.4]),
        burst:fitting('舷侧双联机枪座', -71, [-70.85,18.58,19.01], [-70.85,-18.58,19.01]),
    },
    northampton:{
        shell:fitting('舰艏三联炮塔', 61, [76.24,-1.894,14.061], [76.24,1.894,14.061]),
        burst:fitting('后甲板机枪座', -45.3, [-44.90,4.424,11.12], [-44.90,-4.424,11.12]),
    },
    arashi:kagero, nowaki:kagero,
    hammann:{
        shell:fitting('舰艏炮塔', 106.15*.326, [42.039,0,8.695]),
        burst:fitting('舷侧机枪座', 5.9, [6.428,4.913,7.17], [6.428,-4.913,7.17]),
        torpedo:fitting('甲板鱼雷管', -9.5, [-7.16,.795,4.26], [-7.16,-.795,4.26]),
    },
    haruna:{shell:fitting('前主炮塔', 69, [85.59,2,11.57], [85.59,-2,11.57])},
    // The web miniature adds the two visible bow tube mouths using these very same tips.
    sub:{torpedo:fitting('艇艏鱼雷管', null, [55.55,.77,1.5], [55.55,-.77,1.5])},
};

// Points are the rims on the shipped miniatures before their fittings turn.
const gun = (label, stationX, reload, share, tips, reach=1) => ({label,stationX,reload,share,tips,reach});
const destroyerGuns = [
    gun('舰艏双联炮塔',118.5*.326,3.6,.40,kagero.shell.tips),
    gun('后部双联炮塔',-118.5*.268,3.9,.40,[[-38.944,-.548,7.79],[-38.944,.548,7.79]]),
    gun('舰尾双联炮塔',-118.5*.390,4.2,.40,[[-53.402,-.548,5.73],[-53.402,.548,5.73]]),
];
export const SHIP_GUNS = {
    ship:SWIVELS.ship.flatMap(rig => {
        const side = Math.sign(rig.port), bank = side > 0 ? '左舷' : '右舷';
        if (rig.name === 'casemate') return [gun(bank+'舰尾舷炮',rig.x,4.1,.18,[[rig.x-1.74,rig.port+side*4.36,6.4]])];
        if (rig.name === 'sponson') return [gun(bank+'副炮',rig.x,3.5,.16,[[rig.x+1.96,rig.port+side*3.10,13.9]],.8)];
        return [];
    }),
    haruna:[
        gun('前主炮塔',69,5.0,.52,SHIP_MOUNTS.haruna.shell.tips),
        gun('第二主炮塔',48.4,5.4,.52,[[64.963,2,13.66],[64.963,-2,13.66]]),
        gun('第三主炮塔',-46.3,5.2,.52,[[-62.864,2,11.92],[-62.864,-2,11.92]]),
        gun('舰尾主炮塔',-73.1,5.6,.52,[[-89.664,2,8.97],[-89.664,-2,8.97]]),
        ...SWIVELS.haruna.filter(r=>r.name==='casemate').map(r=>gun('舷侧副炮',r.x,3.8,.10,
            [[r.x+.7,Math.sign(r.port)*15.1,7.27]],.69)),
    ],
    northampton:[
        gun('舰艏三联炮塔',61,4.45,.43,[[76.244,-1.894,14.041],[76.244,0,14.041],[76.244,1.894,14.041]]),
        gun('第二三联炮塔',45.7,4.8,.43,[[60.986,-1.513,17.447],[60.939,.381,17.447],[60.891,2.275,17.447]]),
        gun('舰尾三联炮塔',-59.5,5.15,.43,[[-74.743,-1.894,10.039],[-74.743,0,10.039],[-74.743,1.894,10.039]]),
    ],
    arashi:destroyerGuns, nowaki:destroyerGuns,
    hammann:[
        gun('舰艏炮塔',106.15*.326,3.45,.45,SHIP_MOUNTS.hammann.shell.tips),
        gun('前部炮塔',106.15*.237,3.75,.45,[[31.972,0,10.318]]),
        gun('后部炮塔',-106.15*.268,3.95,.45,[[-35.634,0,7.809]]),
        gun('舰尾炮塔',-106.15*.390,4.2,.45,[[-48.585,0,5.749]]),
    ],
    yorktown:[-1,1].flatMap(side => [[85,12.51],[77,12.51],[-91,12.06],[-98,12.06]].map(([x,width],i)=>
        gun((side>0?'左舷':'右舷')+'舰炮',null,3.6+i*.15,.24,[[x+2.55,side*width,15.88]],.86))),
};

export function socketRig(model,mount,left) {
    return SWIVELS[model]?.findIndex(r => Math.abs(r.x-mount.stationX)<.001 && (!r.port || r.port*left>0)) ?? -1;
}

export function mountPose(unit, target, mount) {
    const c = Math.cos(unit.heading), s = Math.sin(unit.heading);
    const port = (target.x-unit.x)*s - (target.y-unit.y)*c;
    const tip = mount.tips.reduce((best, tip) => tip[1]*port > best[1]*port ? tip : best);
    return muzzlePose(unit,mount,tip,c,s);
}

export function gunMuzzles(unit, target, mount) {
    const c = Math.cos(unit.heading), s = Math.sin(unit.heading);
    const dx = target.x-unit.x, dy = target.y-unit.y;
    const index = socketRig(unit.model,mount,mount.tips[0][1]);
    const rig = SWIVELS[unit.model]?.[index];
    const bearing = Math.atan2(dy,dx);
    if (rig?.name==='turret' && Math.cos(bearing-unit.heading+rig.rest)<Math.cos(rig.traverse)) return [];
    // Side stations never shoot through the ship to its opposite side.
    const side = rig?.port ?? mount.tips[0][1];
    if (side && (dx*s-dy*c)*side < -.015) return [];
    const bores = mount.tips.map(tip=>muzzlePose(unit,mount,tip,c,s));
    const x = bores.reduce((sum,bore)=>sum+bore.point.x,0)/bores.length;
    const y = bores.reduce((sum,bore)=>sum+bore.point.y,0)/bores.length;
    return Math.cos(Math.atan2(target.y-y,target.x-x)-bores[0].heading)>=.955 ? bores.map(bore=>bore.point) : [];
}

function muzzlePose(unit,mount,tip,c,s) {
    let [bow, left, up] = tip, facing = 0;
    const i = socketRig(unit.model,mount,left);
    const rig = SWIVELS[unit.model]?.[i];
    if (rig) {
        const angle = rig.offset+swivelAngle(unit,i,1), dx = bow-rig.x, dy = left-rig.port;
        bow = rig.x+rig.slide+dx*Math.cos(angle)-dy*Math.sin(angle);
        left = rig.port+dx*Math.sin(angle)+dy*Math.cos(angle);
        facing = rig.rest+angle;
    }
    const scale = displayLength(unit)/WORLD_SCALE/MODELS[unit.model][2];
    const point = {x:unit.x+(bow*c+left*s)*scale, y:unit.y+(bow*s-left*c)*scale, z:up*scale-.08/WORLD_SCALE};
    return {point, heading:unit.heading-facing};
}
