import {Vector3, Quaternion, MathUtils} from '../runtime/vendor/fleet-three.mjs';

const labels = {
    scope:'潜望镜', screws:'艉部螺旋桨', bowPlanes:'艏水平舵', aftPlanes:'艉水平舵',
    rudder:'方向舵', elevator:'升降舵', brakes:'镂孔减速板', lift:'中部升降台',
    bowDoors:'艏门与坡道', hook:'货吊与吊钩', lighter:'近岸小艇',
};
const clamp = MathUtils.clamp;
const smooth = t => MathUtils.smoothstep(t,0,1);

function automatic(part, time, pose) {
    const cycle=(1-Math.cos(time*.24))/2;
    switch (part) {
        case 'screws': return (time*2.2/(2*Math.PI))%1;
        case 'scope': return smooth((1-Math.cos(time*.19))/2);
        case 'lift': return pose?.deckBusy ? 0 : smooth(clamp((cycle-.18)/.70,0,1));
        case 'brakes': return pose?.cruise ? 0 : smooth(cycle);
        case 'hook': case 'bowDoors': return cycle;
        case 'rudder': return .5+.5*clamp(pose?.turn ?? .45*Math.sin(time*.21),-1,1);
        case 'elevator': return .5+.5*clamp(pose?.pitch ?? .32*Math.sin(time*.29),-1,1);
        case 'lighter': return .5+.5*Math.sin(time*.85);
        default: return .5+.16*Math.sin(time*.27+(part==='aftPlanes'?Math.PI:0));
    }
}

// Re-evaluate from the authored rest transform for every frame and seek.
export function bindParts(root) {
    const parts=new Map(), axis=new Vector3(), rotation=new Quaternion();
    function collect(node) {
        if (node.userData.stowed) return;
        const {part} = node.userData;
        if (Object.hasOwn(labels,part)) {
            if (!parts.has(part)) parts.set(part,[]);
            parts.get(part).push({node,home:node.position.clone(),rest:node.quaternion.clone(),
                scale:node.scale.clone(),axis:new Vector3().fromArray(node.userData.axis)});
        }
        for (const child of node.children) collect(child);
    }
    collect(root);
    let selected='', manual=0, caught=0, lastTime=0, lastPose;
    function update(time,pose) {
        lastTime=time;lastPose=pose;
        for (const [key,items] of parts) {
            const value=key===selected ? manual : automatic(key,time,pose);
            for (const {node,home,rest,scale,axis:local} of items) {
                const {mode,travel,phase} = node.userData;
                let t=value;
                if (mode==='linear') node.position.copy(home).addScaledVector(local,t*travel);
                else if (mode==='rope') node.scale.y=scale.y*(1+t*travel/1.24);
                else if (mode==='heave') {
                    let wave=Math.sin(time*.85+phase);
                    if(key===selected){
                        const start=Math.sin(caught*.85+phase), center=automatic('lighter',caught);
                        wave=t<center ? MathUtils.lerp(-1,start,t/Math.max(center,1e-8)) :
                            MathUtils.lerp(start,1,(t-center)/Math.max(1-center,1e-8));
                    }
                    node.position.copy(home).addScaledVector(local,wave*travel);
                    node.quaternion.copy(rest).multiply(rotation.setFromAxisAngle(axis.set(1,0,0),wave*.026));
                } else {
                    if (mode==='turn') t=2*t-1;
                    if (mode==='open') t=1-t;
                    if (mode==='door') t=smooth(t/.54);
                    if (mode==='ramp') t=smooth((t-.54)/.46);
                    node.quaternion.copy(rest).multiply(rotation.setFromAxisAngle(local,MathUtils.degToRad(travel*t)));
                }
            }
        }
    }
    return {
        keys:[...parts.keys()], update,
        select(key) {
            selected=parts.has(key)?key:'';
            caught=lastTime;manual=selected?automatic(selected,lastTime,lastPose):0;
            update(lastTime,lastPose);
            return manual;
        },
        set(value){ manual=clamp(value,0,1);update(lastTime,lastPose); },
        lens(key,relative=root) {
            const items=parts.get(key);
            if (!items) return null;
            // Follow one tackle or lighter; average twin screws or paired control surfaces.
            const group=key==='hook'?[items.find(i=>i.node.userData.mode==='linear')??items[0]]:
                key==='lighter'?items.slice(0,1):key==='brakes'?items.filter(i=>i.home.z>0):items;
            const aim=new Vector3(),p=new Vector3();
            for (const item of group) {
                item.node.parent.localToWorld(p.copy(item.home));
                aim.add(relative.worldToLocal(p));
            }
            aim.divideScalar(group.length);
            const delta=new Vector3().fromArray(items[0].node.userData.view);
            if(key==='scope')aim.y+=.48;
            return {aim:aim.toArray(),eye:delta.clone().add(aim).toArray(),fov:36,shadow:Math.max(2,delta.length()*1.3)};
        },
    };
}

export function partControls(select, slider, change) {
    let rig=null;
    function describe(){slider.setAttribute('aria-valuetext',Math.round(slider.valueAsNumber/10)+'%');}
    select.onchange=()=>{
        slider.hidden=!select.value;
        slider.value=Math.round((rig?.select(select.value)??0)*1000);
        describe();change(true);
    };
    slider.oninput=()=>{describe();rig?.set(slider.valueAsNumber/1000);change(false);};
    return {
        get key(){return select.value;},
        bind(next){
            if(rig===next)return;
            rig?.select('');rig=next;
            select.replaceChildren(new Option('部件检查',''),
                ...Object.keys(labels).filter(k=>rig?.keys.includes(k)).map(k=>new Option(labels[k],k)));
            select.hidden=!rig?.keys.length;slider.hidden=true;
        },
        clear(){if(select.value){rig.select('');select.value='';slider.hidden=true;}},
    };
}
