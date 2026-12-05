import {CanvasTexture, SRGBColorSpace} from '../runtime/vendor/fleet-three.mjs';

export const GUN_SMOKE_LIFE = 2.15;
export const GUN_SMOKE_PUFFS = 8;
export const GUN_SMOKE_SPACING = .015;
export const GUN_SMOKE_END = GUN_SMOKE_LIFE+(GUN_SMOKE_PUFFS-1)*GUN_SMOKE_SPACING;

export function recoilAmount(age) {
    return age >= 0 ? Math.max(0,1-age/.38)**2 : 0;
}

export const barrelTravel = length => Math.min(.85,.068*length);
export const BARREL_CONTACT = [.52,.78];

export function muzzlePuff(age, index, size, twist) {
    const u = age-index*GUN_SMOKE_SPACING;
    if (u <= 0 || u >= GUN_SMOKE_LIFE) return null;
    const roll = index*2.40+twist;
    return {
        reach:size*(1-Math.exp(-u*3.4))*(.7+index*.37),
        x:size*Math.cos(roll)*(.14+.31*u)-.48*u*u,
        z:size*Math.sin(roll)*(.14+.38*u)+.31*u*u,
        y:size*(.15*u+.48*u*u+.19*Math.sin(roll*.7)),
        diameter:size*(.48+index*.12+1.62*u),
        opacity:Math.min(1,u*16)*(1-u/GUN_SMOKE_LIFE)*.66,
        rotation:roll+u*(index%2 ? .33 : -.22),
    };
}

let mistMap;
export function gunSmokeTexture() {
    if (mistMap) return mistMap;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 128;
    const ctx = canvas.getContext('2d');
    let state = 9462;
    const rand = () => ((state=(1664525*state+1013904223)>>>0)/4294967296);
    for (let n=0; n<76; n++) {
        const angle = rand()*Math.PI*2, radius = Math.sqrt(rand())*35, r = 6+rand()*18;
        const x = 64+Math.cos(angle)*radius, y = 64+Math.sin(angle)*radius;
        const gradient = ctx.createRadialGradient(x,y,0,x,y,r);
        gradient.addColorStop(0,'rgba(244,251,251,.37)');
        gradient.addColorStop(1,'rgba(209,226,230,0)');
        ctx.fillStyle = gradient;
        ctx.fillRect(x-r,y-r,2*r,2*r);
    }
    mistMap = new CanvasTexture(canvas);
    mistMap.colorSpace = SRGBColorSpace;
    return mistMap;
}
