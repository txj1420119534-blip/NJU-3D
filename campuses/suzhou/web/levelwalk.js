// All itineraries snap only the first point. Elevator and level journeys
// always require step-free mode. A separate set of marked stair itineraries
// uses the ordinary walker, with no elevator events or automatic level snaps.
class FloorJourney{
  constructor(spec,surface,bank){
    if(bank.job)throw Error('请到站后再选择带路');
    if(spec.stairs){
      if(surface.stepFree||spec.events.length||!(spec.levels?.length>=2)||
         spec.profile?.length!==spec.route.length||spec.route.some(p=>!Array.isArray(p)))
        throw Error('该行程需走楼梯');
    }else if(!surface.stepFree)throw Error('无法开始无台阶行程');
    this.spec=spec;this.surface=surface;this.bank=bank;
    this.at=0;this.travelled=0;this.budget=0;this.wait=0;
    this.rides=0;this.calls=0;this.maxStep=0;this.count=0;
    surface.cache=null;
    this.eye=surface.snap([...spec.route[0],EYE+spec.start]);
    if(!this.eye)throw Error('未找到入口地面');
    const events=[];
    let last=spec.route[0];
    for(const target of spec.route.slice(1)){
      if(typeof target!=='string'){
        events.push({type:'walk',to:target});
        last=target;continue;
      }
      const [name,level]=target.split('/');
      const car=bank.cars.find(c=>c.spec.key===name);
      const dest=car.spec.labels.indexOf(level);
      if(dest<0)throw Error('层站未开放');
      const [x,y]=car.spec.xy;
      const door=[x+car.c*1.12,y+car.s*1.12];
      events.push({type:'call',car,dest},{type:'enter',to:door},{type:'enter',to:[x,y]},
                  {type:'ride',car,dest},{type:'exit',to:last});
    }
    this.events=events;
    this.ready();
  }
  ready(){
    this.part=this.events[this.at];
    this.done=!this.part;
    const q=this.part;
    if(!q){
      if(Math.abs(this.eye[2]-EYE-this.spec.end)>.004||this.rides!==this.spec.events.length||
         Math.abs(this.travelled-this.spec.metres)>.01)this.error='到站位置待复核';
      return;
    }
    if(q.car){
      this.wait=0;this.budget=0;
    }else{
      this.start=this.eye.slice();
      const r=Math.hypot(q.to[0]-this.eye[0],q.to[1]-this.eye[1]);
      this.steps=Math.max(1,Math.ceil(r/.135));
      this.stride=r/this.steps;
      this.step=0;
    }
  }
  direction(){
    const q=this.part;
    if(!q)return;
    if(q.type==='call')return q.car.spec.xy;
    if(q.type==='ride'){
      const d=this.bank.job?.phase==='开门'?2:-2;
      return [q.car.spec.xy[0]+q.car.c*d,q.car.spec.xy[1]+q.car.s*d];
    }
    return q.to;
  }
  get label(){
    const q=this.part;
    if(!q)return '抵达';
    if(q.type==='enter')return '进入轿厢';
    if(q.type==='exit')return '走出轿厢';
    if(q.type==='call')return '等候电梯';
    if(q.type==='ride')return (this.bank.job?.phase||'前往')+' · '+q.car.spec.labels[q.dest]+' 层';
    return '余 '+Math.ceil(Math.max(0,this.spec.metres-this.travelled))+' m';
  }
  transfer(now){
    // On taking manual control in a moving car the ordinary lift controller
    // resumes from this frame with the same passenger and current height.
    if(this.bank.job)this.bank.job.start=now-this.wait;
  }
  lift(q,seconds,rate){
    const bank=this.bank;
    if(!bank.job){
      const landing=bank.nearby(this.eye);
      const call=q.type==='call';
      if(!landing||landing.car!==q.car||!(call?landing.outside:landing.inside)){
        this.error='未能通过梯门';return;
      }
      if(call&&q.car.at===landing.floor)return true;
      this.wait=0;
      const dest=call?landing.floor:q.dest;
      if(!call)this.expected=this.eye[2]+q.car.spec.levels[q.dest]-q.car.spec.levels[q.car.at];
      if(!bank.request(this.eye,dest,0)){
        this.error='未能启动电梯';return;
      }
      if(call)this.calls++;
    }
    this.wait+=seconds*1000*Math.min(rate,3);
    bank.advance(this.eye,this.wait);
    if(bank.job)return false;
    if(q.type==='ride'){
      this.rides++;
      // A 12 mm terrazzo finish travels on top of the structural deck.
      // Compare the ride displacement and the actual landing contact.
      const z=this.eye[2]-EYE;
      const floor=this.surface.floor(this.eye[0],this.eye[1],z,.035,.028);
      if(q.car.at!==q.dest||Math.abs(this.expected-this.eye[2])>.001||
         !floor||floor.key!==q.car.spec.car||Math.abs(floor.z-z)>.001){
        this.error='请复核层站高度';return;
      }
    }
    return true;
  }
  advance(seconds,rate=1,contact=null){
    if(this.done||this.error)return;
    const q=this.part;
    if(q.car){
      if(this.lift(q,seconds,rate)){this.at++;this.ready();}
      return;
    }
    this.budget+=seconds*rate*1.55;
    while(!this.done&&!this.part.car&&this.budget>=this.stride){
      const f=(this.step+1)/this.steps,point=this.part.to;
      const x=this.start[0]+f*(point[0]-this.start[0]),y=this.start[1]+f*(point[1]-this.start[1]);
      const p=this.eye,n=this.surface.move(p,x-p[0],y-p[1]);
      const dz=Math.abs(n[2]-p[2]);
      if(Math.hypot(n[0]-x,n[1]-y)>.002||dz>(this.spec.stairs ? .181 : .02601)){
        this.error='前方有高差或遮挡';return;
      }
      this.budget-=this.stride;
      this.maxStep=Math.max(this.maxStep,dz);
      this.travelled+=Math.hypot(n[0]-p[0],n[1]-p[1]);
      this.eye=n;this.count++;this.step++;
      if(contact)contact(this);
      if(this.step===this.steps){this.at++;this.ready();}
    }
  }
}
