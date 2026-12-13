// Long swells in Three.js world coordinates. The sea shader and floating miniatures
// sample the same phases, including when the game clock is paused.
export const SWELLS = [
    {kx:-.112, kz:.050, frequency:.86, height:.28},
    {kx:.059, kz:.174, frequency:1.25, height:.13},
];

export function waterHeightAt(x,z,time) {
    return SWELLS.reduce((sum,w) => sum+w.height*Math.sin(w.kx*x+w.kz*z-w.frequency*time),0);
}

export function hullOnSwell(x, z, heading, length, speed, time) {
    const c = Math.cos(heading), s = Math.sin(heading);
    const span = length*.28, stem = length*.478;
    let heave=0, slope=0, stemWater=0, heaveRate=0, slopeRate=0, waterRate=0;
    for (const wave of SWELLS) {
        const phase = wave.kx*x+wave.kz*z-wave.frequency*time;
        const along = wave.kx*c+wave.kz*s, rate = along*speed-wave.frequency;
        const centre = wave.height*Math.sin(phase), velocity = wave.height*Math.cos(phase)*rate;
        // Average several points along the waterline so the hull bridges short crests.
        const mean = .5+.5*Math.cos(along*span), gradient = .78*Math.sin(along*span)/span;
        heave += centre*mean; heaveRate += velocity*mean;
        slope += wave.height*Math.cos(phase)*gradient;
        slopeRate -= centre*rate*gradient;
        stemWater += wave.height*Math.sin(phase+along*stem);
        waterRate += wave.height*Math.cos(phase+along*stem)*rate;
    }
    const immersion = stemWater-heave-stem*slope;
    const closing = waterRate-heaveRate-stem*slopeRate;
    const contact = Math.max(0, Math.min(1, (immersion+.11)/.33));
    const drive = Math.min(1,speed/4.5);
    const spray = contact*Math.min(1,.055*drive + Math.max(0,closing)*(.65+1.6*drive));
    return {heave, pitch:Math.atan(slope), stemWater, spray};
}
