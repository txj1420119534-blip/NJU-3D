// Heading only. Do not round the path taken by FloorJourney. Sum signed
// changes of bearing in increasing plan distance to blend the turns on
// a landing, including a U turn represented by two separate right angles.
class LandingBearing {
  constructor(spec){
    const l=spec.route;
    this.turns=[];
    let distance=0,last;
    for(let i=1;i<l.length;i++){
      const dx=l[i][0]-l[i-1][0],dy=l[i][1]-l[i-1][1];
      const a=Math.atan2(dx,dy);
      if(i===1)this.first=a;
      else {
        const change=Math.atan2(Math.sin(a-last),Math.cos(a-last));
        if(Math.abs(change)>.00001)this.turns.push([distance,change]);
      }
      distance+=Math.hypot(dx,dy);
      last=a;
    }
    this.metres=distance;
  }
  heading(s,ahead,behind,arc=ahead){
    let yaw=this.first;
    for(const [p,delta] of this.turns){
      if(p-s>=ahead)break;
      // Closely spaced small turns accumulate on a spiral stair. A shorter
      // preview keeps the sight line closer to the tangent of its handrail.
      const lead=Math.abs(delta)<Math.PI/3?Math.min(ahead,arc):ahead;
      if(p-s>=lead)continue;
      const t=Math.min(1,(s-p+lead)/(lead+behind));
      yaw+=t*t*(3-2*t)*delta;
    }
    return yaw;
  }
}

function previewLandings(indoor){
  const allowed=new Set(['bridge','canopy','spiral','folds','return']);
  const cache=new WeakMap(),orient=indoor.orient;
  indoor.orient=function(dt,initial=false){
    const t=this.run;
    if(!t?.spec.building||!allowed.has(t.spec.key)||t.spec.events.length||!t.part)
      return orient.call(this,dt,initial);
    let guide=cache.get(t.spec);
    if(!guide){
      guide=new LandingBearing(t.spec);
      if(Math.abs(guide.metres-t.spec.metres)>.0001)throw Error('行程长度与转向数据不一致');
      cache.set(t.spec,guide);
    }
    // At accelerated playback offset a fraction of the lag of orient's
    // exponential smoother. A paused or snapped view keeps its exact bearing.
    const speed=this.owner.multiple;
    const carry=initial||speed<=1||dt<=0?0:
      Math.min(.64,1.55*speed*dt/Math.expm1(6.5*dt*Math.sqrt(speed)));
    const a=guide.heading(t.travelled+carry*.38,2.2,.25,1.85);
    // Only supply a new XY gaze to the existing pitch/turn easing function.
    // No change to the real journey, walking position, clock, step or landing.
    const view=Object.create(t);
    view.direction=()=>[t.eye[0]+Math.sin(a),t.eye[1]+Math.cos(a)];
    return orient.call({owner:this.owner,run:view},dt,initial);
  };
}
