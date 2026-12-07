import {PerspectiveCamera, Vector3, MathUtils} from '../../runtime/vendor/fleet-three.mjs';

// The visitor's orbit camera stays on the vessel. Only the camera used to
// render the main viewport changes during this short cutaway.
export function shellCamera(reducedMotion) {
  const camera=new PerspectiveCamera(40,1,.08,30000),aim=new Vector3();
  const along=new Vector3(),side=new Vector3(),offset=new Vector3();
  let shot=null;
  function follow(next,observer){
    shot=next;
    along.copy(shot.direction);along.y=0;along.normalize();
    side.set(-along.z,0,along.x);
    if(offset.subVectors(observer.position,shot.origin).dot(side)<0)side.negate();
  }
  function frame(observer,orbitTarget){
    if(!shot)return false;
    const {age,impact}=shot,waterTime=age-impact.arrival;
    if(!impact.root.visible||age>=impact.duration){shot=null;return false;}
    const splash=waterTime>=0,subject=splash?impact.position:impact.projectile;
    // Match the visible streak, then let it run ahead of the camera into the
    // water. The extra stand-off leaves room for the crown and spreading foam.
    const approach=MathUtils.smoothstep(age,impact.arrival-.48,impact.arrival);
    const standOff=impact.scale*Math.max(1,.94/observer.aspect);
    offset.copy(along).multiplyScalar(-12-9*approach).addScaledVector(side,8+5*approach);
    offset.y=4.6+4.4*approach;
    camera.position.copy(subject).addScaledVector(offset,standOff);
    aim.copy(subject).addScaledVector(along,-1.5*impact.scale*(1-approach));
    aim.y+=impact.scale*(.18+2.1*approach+1.35*MathUtils.smoothstep(waterTime,0,.45));

    const blend=reducedMotion?Number(age>=.17):MathUtils.smoothstep(age,.13,.43);
    camera.position.lerp(observer.position,1-blend);aim.lerp(orbitTarget,1-blend);
    camera.aspect=observer.aspect;camera.fov=MathUtils.lerp(observer.fov,40,blend);
    camera.zoom=MathUtils.lerp(observer.zoom,1,blend);camera.updateProjectionMatrix();
    camera.lookAt(aim);camera.updateMatrixWorld();
    return true;
  }
  return {camera,aim,follow,frame,get shot(){return shot;},stop(){shot=null;}};
}
