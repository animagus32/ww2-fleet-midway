// Exhibition blocking in the local coordinates of the two carrier miniatures.
// Stands face the clear lane. The breaks in each row make room for the island.
const akagi={side:-1,stern:-124.4,bow:123,lane:-3.8,wireX:-90,wireHalf:12.7,stands:[96,82,68,54,40,26,11,-19,-34.8,-50.6,-66.4,-82.2,-98,-113.8]};
const yorktown={side:1,stern:-124,bow:119,lane:-5.5,wireX:-85,wireHalf:11.2,stands:[99,84.5,70,55.5,41,-34,-49,-64,-76,-84.2,-92.4,-100.6,-108.8,-117]};
export const deckLayout=id=>id==='carrier'?akagi:yorktown;
export const deckHeight=(layout,x)=>layout===akagi?20.48-.00015*Math.max(Math.abs(x)-67,0)**2:16.7;
export function standPosition(layout,index){
  const x=layout.stands[index];
  // Yorktown narrows at both ends. Keep the parked tailwheel on the planking.
  const broadDeck=Math.max(0,Math.min(1,(x+68)/38,(76-x)/20));
  const offset=layout===akagi?8.65:6.72+1.45*broadDeck;
  return {x,z:offset*layout.side,yaw:layout.side*Math.PI/2};
}

// A straight or circular segment is sampled by travelled distance. Heading is
// its tangent, including both ends of every turn, so the tyres never slide sideways.
function pose(segment,distance){
  const {x,z,heading,curvature}=segment;
  if(!curvature)return {x:x+distance*Math.cos(heading),z:z+distance*Math.sin(heading),heading};
  const end=heading+curvature*distance;
  return {x:x+(Math.sin(end)-Math.sin(heading))/curvature,
    z:z+(Math.cos(heading)-Math.cos(end))/curvature,heading:end};
}

function path(layout,x,z,heading){
  const segments=[];
  let cursor={x,z,heading},length=0;
  function straight(distance,curvature=0){
    if(distance<=0)return;
    const part={...cursor,curvature,start:length,distance};
    segments.push(part);length+=distance;cursor=pose(part,distance);
  }
  function turn(angle,radius){straight(Math.abs(angle)*radius,Math.sign(angle)/radius);}
  function at(distance){
    const s=Math.max(0,Math.min(length,distance));
    const part=segments.find(p=>s<=p.start+p.distance)||segments.at(-1);
    const point=part?pose(part,s-part.start):cursor;
    return {x:point.x,z:point.z*layout.side,yaw:-point.heading*layout.side};
  }
  return {straight,turn,at,get length(){return length;},get joinX(){return cursor.x;}};
}

function standExit(layout,home,backtrack,radius=5.4){
  const route=path(layout,home.x,home.z*layout.side,-Math.PI/2);
  route.straight(home.z*layout.side-layout.lane-radius);
  route.turn((backtrack?-1:1)*Math.PI/2,radius);
  return route;
}

export function taxiRoute(layout,home){
  const backtrack=layout.bow-home.x<68;
  const route=standExit(layout,home,backtrack);
  if(backtrack){
    route.straight(route.joinX-31);
    // The turning bay is on the broad, clear side of the deck amidships.
    route.turn(Math.PI,3);
    route.turn(Math.PI/3,6);
    route.turn(-Math.PI/3,6);
  }
  return route;
}

// Return along the clear lane and back into the stand, leaving the nose facing out.
export function parkingRoute(layout,home,stopX){
  const aft=home.x+5.4<stopX;
  // Leave standing room ahead of the wing at the sternmost bay.
  const stand=standExit(layout,home,aft,Math.min(5.4,home.x-layout.stern-4.4));
  const lane=path(layout,stopX,layout.lane,0);
  if(aft){
    lane.turn(-Math.PI/3,5);
    lane.turn(Math.PI/3,5);
    lane.turn(Math.PI,2.5);
  }
  lane.straight(Math.abs(stand.joinX-lane.joinX));
  return {lane,stand};
}
