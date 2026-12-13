import * as T from '../../runtime/vendor/fleet-three.mjs';

const length=10.06, semispan=6.325, wingStation=.62, wingRadius=.60;
const section=[[.53,.79,.82,-.035],[.63,.58,.62,-.045],[.80,.32,.37,0]];
const lerp=T.MathUtils.lerp;

function fuselagePoint(side, horizontal, vertical){
  const station=.637-horizontal/length;
  const a=station<.63?section[0]:section[1],b=station<.63?section[1]:section[2];
  const fraction=(station-a[0])/(b[0]-a[0]);
  const width=.76*lerp(a[1],b[1],fraction),height=.84*lerp(a[2],b[2],fraction);
  const y=lerp(a[3],b[3],fraction)+vertical;
  const z=-side*(width*Math.sqrt(Math.max(.04,1-(vertical/height)**2))+.018);
  return [(.44-station)*length,y,z];
}

// These are the two SBD wing stations that bracket the whole marking in
// refit_aircraft.py. Project each point onto the wing camber in aircraft axes.
function wingEdges(station){
  const f=(station-.46)/(.72-.46);
  return [lerp(.195,.211,f),lerp(.490,.426,f)];
}
const wingCenter=(.44-lerp(...wingEdges(wingStation),.47))*length;

function wingPoint(side, lower, forward, outward){
  const span=wingStation+outward/semispan;
  const [leading,trailing]=wingEdges(span),chord=(trailing-leading)*length;
  const x=wingCenter+forward,u=((.44-leading)*length-x)/chord;
  const thickness=.054*chord*Math.max(0,Math.sin(Math.PI*u**.69))**.66;
  const camber=.012*chord*Math.sin(Math.PI*u);
  const y=-.37+.59*Math.max(0,(span-.18)/.82)+camber+(lower?-1:1)*(thickness+.017);
  return [x,y,-side*span*semispan];
}

function roundels(includeWings){
  const mesh=new T.BufferGeometry(),positions=[],white=[],blue=[];
  const count=80,whiteRings=7,allRings=12;
  function stamp(radius, project, front, noseForward=false){
    function vertex(r,theta){
      const sin=r*Math.sin(theta),cos=r*Math.cos(theta);
      positions.push(...project(noseForward?cos:sin,noseForward?sin:cos));
      return positions.length/3-1;
    }
    function triangle(indices,a,b,c){if(front)indices.push(a,b,c);else indices.push(a,c,b);}
    const center=vertex(0,0),rings=Array.from({length:allRings},()=>[]);
    const sector=Math.PI/5;
    for(let j=0;j<count;j++){
      const theta=2*Math.PI*j/count,k=Math.floor(j/8),f=theta-k*sector;
      const [a,b]=k%2?[.36,.94]:[.94,.36];
      const edge=radius*a*b*Math.sin(sector)/(b*Math.sin(sector-f)+a*Math.sin(f));
      for(let i=1;i<=allRings;i++){
        const r=i<=whiteRings?edge*i/whiteRings:edge+(radius-edge)*(i-whiteRings)/(allRings-whiteRings);
        rings[i-1].push(vertex(r,theta));
      }
    }
    for(let j=0;j<count;j++){
      const next=(j+1)%count;
      triangle(white,center,rings[0][j],rings[0][next]);
      for(let i=1;i<allRings;i++){
        const dst=i<whiteRings?white:blue;
        triangle(dst,rings[i-1][j],rings[i][j],rings[i][next]);
        triangle(dst,rings[i-1][j],rings[i][next],rings[i-1][next]);
      }
    }
  }
  for(const side of [-1,1]){
    stamp(.355,(horizontal,vertical)=>fuselagePoint(side,horizontal,vertical),side>0);
    if(includeWings){
      for(const lower of [false,true]){
        stamp(wingRadius,(forward,outward)=>wingPoint(side,lower,forward,outward),
          lower?side<0:side>0,true);
      }
    }
  }
  mesh.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  mesh.setIndex(white.concat(blue));mesh.addGroup(0,white.length,0);mesh.addGroup(white.length,blue.length,1);
  mesh.computeVertexNormals();return mesh;
}

function removeOld(geo,materials,frame,includeWings){
  const pos=geo.attributes.position,index=geo.index;
  const groups=geo.groups.length?geo.groups:[{start:0,count:index?index.count:pos.count,materialIndex:0}];
  const keep=[],updated=[],p=new T.Vector3(),q=new T.Vector3(),r=new T.Vector3();
  let removed=0;
  for(const group of groups){
    const start=keep.length;
    const mark=isBadge(materials[group.materialIndex]);
    for(let i=group.start;i<group.start+group.count;i+=3){
      const a=index?index.getX(i):i,b=index?index.getX(i+1):i+1,c=index?index.getX(i+2):i+2;
      if(mark){
        p.fromBufferAttribute(pos,a);q.fromBufferAttribute(pos,b);r.fromBufferAttribute(pos,c);
        p.add(q).add(r).multiplyScalar(1/3).applyMatrix4(frame);
        const fuselage=p.x> -2.48&&p.x< -1.47&&Math.abs(p.z)<1.15&&Math.abs(p.y)<.55;
        const wing=includeWings&&Math.hypot(p.x-wingCenter,Math.abs(p.z)-wingStation*semispan)<wingRadius+.05;
        if(fuselage||wing){removed++;continue;}
      }
      keep.push(a,b,c);
    }
    updated.push([start,keep.length-start,group.materialIndex]);
  }
  if(removed){
    geo.setIndex(keep);
    if(geo.groups.length){geo.clearGroups();updated.forEach(g=>geo.addGroup(...g));}
  }
  return removed;
}

function isBadge(m){
  const n=m?.name.replace(/^Web /,'').replace(/(?:\.\d{3})+$/,'');
  return n==='US stencil white'||n==='Insignia blue'?n:null;
}

const mirrorWingFrames={
  wildcat:{semispan:5.79,rootHeight:.03,tipRise:.40},
  devastator:{semispan:7.62,rootHeight:-.34,tipRise:.80},
};

// These standalone meshes retained only one national insignia per wing face.
// Copy the surviving paint geometry across the actual aircraft centreline.
export function restoreWingRoundels(key,root){
  const wing=mirrorWingFrames[key];
  if(!wing||root.userData.mirroredWingRoundels)return;
  root.updateMatrixWorld(true);
  const rootFrame=root.matrixWorld.clone().invert();
  const patches=Array.from({length:4},()=>new Map());
  const pts=[new T.Vector3(),new T.Vector3(),new T.Vector3()];
  const cross=new T.Vector3(),edge=new T.Vector3(),center=new T.Vector3();
  root.traverse(node=>{
    if(!node.isMesh)return;
    const materials=[].concat(node.material);
    if(!materials.some(isBadge))return;
    const {geometry:g}=node,position=g.attributes.position,index=g.index;
    const frame=rootFrame.clone().multiply(node.matrixWorld);
    const groups=g.groups.length?g.groups:[{start:0,count:index?index.count:position.count,materialIndex:0}];
    for(const {start,count,materialIndex} of groups){
      const material=materials[materialIndex],color=isBadge(material);
      if(!color)continue;
      for(let i=start;i<start+count;i+=3){
        for(let j=0;j<3;j++)pts[j].fromBufferAttribute(position,index?index.getX(i+j):i+j).applyMatrix4(frame);
        center.copy(pts[0]).add(pts[1]).add(pts[2]).multiplyScalar(1/3);
        const span=Math.abs(center.z)/wing.semispan;
        if(span<.49||span>.75||center.x<.3||center.x>2.5)continue;
        const mid=wing.rootHeight+wing.tipRise*Math.max(0,(span-.18)/.82)+.018;
        const lower=center.y<mid,patch=patches[(lower?2:0)+(center.z<0?0:1)];
        if(!patch.has(color))patch.set(color,{material,vertices:[]});
        const {vertices}=patch.get(color);
        cross.copy(pts[1]).sub(pts[0]).cross(edge.copy(pts[2]).sub(pts[0]));
        const order=(lower?cross.y<0:cross.y>0)?[0,2,1]:[0,1,2];
        for(const j of order)vertices.push(pts[j].x,pts[j].y,-pts[j].z);
      }
    }
  });
  const colors=['US stencil white','Insignia blue'];
  for(const face of [0,2]){
    const [a,b]=patches.slice(face,face+2);
    const candidate=a.size===0?b:b.size===0?a:null;
    if(!candidate||!colors.every(color=>candidate.has(color)))continue;
    const positions=[],materials=[],geometry=new T.BufferGeometry();
    for(const color of colors){
      const {material,vertices}=candidate.get(color);
      geometry.addGroup(positions.length/3,vertices.length/3,materials.length);
      for(const n of vertices)positions.push(n);
      materials.push(material);
    }
    geometry.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    geometry.computeVertexNormals();
    const marks=new T.Mesh(geometry,materials);
    marks.name=face===0?'Upper mirrored wing roundel':'Lower mirrored wing roundel';
    marks.receiveShadow=true;root.add(marks);
  }
  root.userData.mirroredWingRoundels=true;
}

export function repairSbdBadges(key,root){
  if(root.getObjectByName('GEO-dauntless')||root.userData.sbdRoundels||!['dauntless','yorktown'].includes(key))return;
  const includeWings=key==='dauntless'; // The deck models already carry all four wing roundels.
  root.updateMatrixWorld(true);
  const owners=new Map(),geometries=new Map();
  root.traverse(node=>{
    if(!node.isMesh)return;
    const materials=Array.isArray(node.material)?node.material:[node.material];
    if(!materials.some(isBadge))return;
    let owner;
    for(let p=node.parent;p;p=p.parent){
      if(/SBD.?3/i.test(p.name)&&/(deck[\s_]+aircraft|master[\s_]+airframe)/i.test(p.name)){owner=p;break;}
    }
    if(!owner&&key==='dauntless')owner=root;
    if(!owner)return;
    const frame=owner.matrixWorld.clone().invert().multiply(node.matrixWorld);
    if(!geometries.has(node.geometry))geometries.set(node.geometry,removeOld(node.geometry,materials,frame,includeWings));
    if(!geometries.get(node.geometry))return;
    if(!owners.has(owner))owners.set(owner,{});
    const pair=owners.get(owner);
    for(const mat of materials){const code=isBadge(mat);if(code)pair[code]=mat;}
  });
  const decal=roundels(includeWings);let count=0;
  for(const [owner,colors] of owners){
    if(!colors['US stencil white']||!colors['Insignia blue'])continue;
    const marks=new T.Mesh(decal,[colors['US stencil white'],colors['Insignia blue']]);
    marks.name=includeWings?'SBD wing and fuselage roundels':'SBD fuselage roundels';
    marks.receiveShadow=true;owner.add(marks);count++;
  }
  root.userData.sbdRoundels=count;
}
