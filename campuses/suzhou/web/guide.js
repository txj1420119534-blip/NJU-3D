// Pair selection within the 59 stops. Dijkstra compares plan lengths along
// tested links, not distances on the ground outside the model.
class WalkingGuide{
  constructor(graph){
    this.paths=new CampusPaths(graph);
    this.marks=new Map(meta.marks.map(p=>[p.id,p]));
    this.active=false;this.running=false;this.multiple=1;
    this.pending=null;
    this.from=$('walkFrom');this.to=$('walkTo');
    for(const el of [this.from,this.to]){
      for(const p of meta.marks){
        const description=number(p.id)+' '+p.name+(p.id===14?' · 北侧铺装':'');
        el.add(new Option(description,p.id));
      }
      el.onchange=()=>this.preview();
    }
    this.from.value=8;this.to.value=9;
    this.indoor=meta.indoor?.length?new IndoorGuide(this,meta.indoor):null;
    $('guideTab').hidden=$('guideHelp').hidden=false;
    $('reverseWalk').onclick=()=>{
      const value=this.from.value;this.from.value=this.to.value;this.to.value=value;
      this.preview();
    };
    $('goWalk').onclick=()=>{
      if(this.indoor?.choice)this.indoor.start(this.indoor.choice.key,true);
      else this.open(+this.from.value,+this.to.value,true);
    };
    $('walkPlay').onclick=()=>this.toggle();
    $('walkEnd').onclick=()=>{this.release();canvas.focus({preventScroll:true});};
    $('pace').onclick=()=>{
      this.multiple=this.multiple>=8?1:2*this.multiple;
      $('pace').textContent=this.multiple+'×';
      canvas.focus({preventScroll:true});
    };
  }
  choose(){
    if(selected&&selected.id!==+this.from.value){
      if(selected.id===+this.to.value)this.to.value=this.from.value;
      this.from.value=selected.id;
    }
    this.preview();
    $('planner').scrollTop=0;
  }
  preview(){
    if(this.indoor?.preview())return;
    const plan=this.paths.route(+this.from.value,+this.to.value);
    const blocked=this.indoor?.active?this.indoor.saved:surface.stepFree;
    const go=$('goWalk'),preview=$('routePreview');
    go.disabled=!plan||blocked||!!lifts.job;
    preview.hidden=!plan;
    $('walkEstimate').textContent=plan?Math.round(plan.metres)+' 米 · '+(plan.ids.length-1)+' 段':'请选择不同地点';
    if(blocked)$('walkEstimate').textContent='请先退出无台阶模式';
    if(lifts.job)$('walkEstimate').textContent='请先到站';
    $('waypoints').textContent=plan?plan.ids.map(i=>number(i)+' '+this.marks.get(i).name).join(' → '):'';
    if(!plan)return;
    if(!baseMap)drawMini(true);
    const c=preview.getContext('2d');
    c.drawImage(baseMap,0,0);
    this.trace(c,plan);
  }
  trace(c,plan){
    const [x,X,y,Y]=mapBounds;
    const u=a=>(a-x)*c.canvas.width/(X-x),v=a=>(Y-a)*c.canvas.height/(Y-y);
    c.save();
    c.lineCap='round';c.lineJoin='round';
    c.beginPath();
    for(const [a,b] of plan.line)c.lineTo(u(a),v(b));
    c.strokeStyle='#fff';c.lineWidth=11;c.stroke();
    c.strokeStyle='#822342';c.lineWidth=6;c.stroke();
    const first=plan.ids[0],last=plan.ids.at(-1);
    for(const id of plan.ids){
      const [a,b]=this.paths.stops[id];
      const end=id===first||id===last;
      c.beginPath();c.arc(u(a),v(b),end?10:5,0,Math.PI*2);
      c.fillStyle=id===first?'#076256':'#822342';c.fill();
      c.lineWidth=3;c.strokeStyle='#fff';c.stroke();
    }
    c.restore();
  }
  open(from,to,start=false){
    if(this.indoor?.active?this.indoor.saved:surface.stepFree){
      toast('带路可能经过台阶，请先退出无台阶模式');return;
    }
    if(lifts.job){toast('请到站后再选择带路');return;}
    const plan=this.paths.route(from,to);
    if(!plan){toast('请选择不同的编号');return;}
    this.release();stop();closePanel();
    keys.clear();pointers.clear();stick=[0,0];
    $('stick').firstChild.style.transform='';
    lifts.leaveScene();
    surface.cache=null;
    const eye=surface.snap(plan.line[0]);
    if(!eye||V.norm(V.sub(plan.line[0],eye))>.001){
      toast('起点暂时无法落脚');return;
    }
    this.plan=plan;
    if(this.indoor)this.indoor.select.value='';
    this.arriving=null;
    this.from.value=from;this.to.value=to;
    this.trip=new GroundTrip(surface,plan.line,eye);
    this.active=true;this.running=start;
    this.destination=this.marks.get(to);
    this.budget=0;this.leg=1;
    this.multiple=1;$('pace').textContent='1×';
    this.last=null;
    camera={eye,target:plan.line[1].slice(),lens:20.8};
    mode='walk';selected=null;
    $('player').hidden=true;$('guidePlayer').hidden=false;
    setTitle(number(from)+' '+this.marks.get(from).name+' → '+number(to)+' '+this.destination.name);
    this.controls();this.look(0,true);
    canvas.focus({preventScroll:true});
    if(!start)toast('按“出发”开始带路，途中可能有台阶或草坡');
  }
  controls(){
    const interior=this.indoor?.active;
    if(interior){
      $('remaining').textContent=this.trip.label;
      const spec=this.trip.spec;
      $('remaining').title=spec.title+' · '+(spec.building?spec.levels.join(' → ')+' 层':
        this.trip.rides+' / '+spec.events.length);
    }else{
      const d=Math.max(0,Math.ceil(this.plan.metres-this.trip.travelled));
      const label=number(this.plan.ids[this.leg]);
      $('remaining').textContent='往 '+label+' · 余 '+d+' m';
      $('remaining').title='下一站 '+this.marks.get(this.plan.ids[this.leg]).name;
    }
    $('walkPlay').textContent=this.running?'暂停':this.trip.travelled?'继续':'出发';
    $('guideProgress').value=clamp(this.trip.travelled/(interior?this.trip.spec.metres:this.plan.metres),0,1);
  }
  toggle(){
    if(!this.active)return;
    if(this.running)this.discard();
    this.running=!this.running;
    this.last=null;
    this.controls();invalidate(false);
    canvas.focus({preventScroll:true});
  }
  pause(){
    if(!this.running)return;
    this.discard();
    this.running=false;this.controls();invalidate(false);
  }
  release(title='自由步行'){
    if(!this.active)return;
    this.discard();
    this.indoor?.finish();
    this.active=false;this.running=false;
    $('guidePlayer').hidden=true;$('player').hidden=false;
    setTitle(title);invalidate(false);
  }
  // Software WebGL can take longer than one animation frame. Never enqueue
  // another walk frame behind one still drawing. Leave the input loop free.
  submitted(){
    if(!renderer.soft||!this.running||this.pending)return;
    const gl=renderer.gl;
    this.pending=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);
    gl.flush();
  }
  discard(){
    if(this.pending)renderer.gl.deleteSync(this.pending);
    this.pending=null;
  }
  busy(){
    if(!this.pending)return false;
    const gl=renderer.gl;
    if(gl.clientWaitSync(this.pending,0,0)===gl.TIMEOUT_EXPIRED)return true;
    this.discard();
    return false;
  }
  look(dt,initial=false){
    const t=this.trip;
    const tail=Math.min(3.25,.72*this.plan.metres);
    const left=Math.max(0,this.plan.metres-t.travelled);
    if(!initial&&(left<tail||t.done)){
      // Ease into the photographed view instead of pointing past the door.
      // Stop 14 stays on the pavement and looks towards the same facade.
      const ref=meta.cameras['At'+number(this.destination.id)];
      const [x,y,z]=V.sub(ref.target,this.plan.line.at(-1));
      if(!this.arriving){
        const delta=Math.atan2(x,y)-yaw;
        this.arriving={yaw,pitch,lens:camera.lens,turn:Math.atan2(Math.sin(delta),Math.cos(delta))};
      }
      const w=this.arriving,f=t.done?1:1-left/tail;
      const mix=f*f*(3-2*f);
      yaw=w.yaw+mix*w.turn;
      pitch=w.pitch+mix*(Math.atan2(z,Math.hypot(x,y))-w.pitch);
      camera.lens=w.lens+mix*(ref.lens-w.lens);
      camera.eye=t.eye.slice();sync();return;
    }
    let p=t.eye,remaining=2.35;
    // Look a little way ahead along the line, keeping the cylinder itself
    // on the validated path even around a sharp corner.
    for(let i=t.segment+1;i<t.line.length&&remaining>0;i++){
      const goal=t.line[i],d=Math.hypot(goal[0]-p[0],goal[1]-p[1]);
      if(d>remaining)p=V.add(p,V.mul(V.sub(goal,p),remaining/d));
      else p=goal;
      remaining-=d;
    }
    const [dx,dy,dz]=V.sub(p,t.eye);
    const a=Math.atan2(dx,dy);
    const change=Math.atan2(Math.sin(a-yaw),Math.cos(a-yaw));
    const b=clamp(.57*Math.atan2(dz,Math.max(.7,Math.hypot(dx,dy)))-.077,-.39,.225);
    const mix=initial?1:1-Math.exp(-dt*6*Math.sqrt(this.multiple));
    yaw+=change*mix;pitch+=(b-pitch)*mix;
    camera.eye=t.eye.slice();sync();
  }
  advance(now){
    if(!this.running)return;
    // Cap the visual jump, without losing most of the allotted walking
    // time at low frame rates. The same collision steps run at every pace.
    const cap=renderer.soft?.6/Math.sqrt(this.multiple):.14;
    const dt=this.last===null?0:clamp((now-this.last)/1000,0,cap);
    this.last=now;
    if(this.indoor?.active){this.indoor.update(dt);return;}
    this.budget+=dt*1.55*this.multiple;
    const t=this.trip;
    while(!t.done&&this.budget>=t.stride){
      this.budget-=t.stride;
      if(!t.next()){
        camera.eye=t.eye.slice();sync();this.release();
        toast('前方无法通过，已原地停下');return;
      }
      if(this.leg+1<this.plan.ids.length&&t.segment>=this.plan.ends[this.leg])this.leg++;
    }
    if(t.done){
      this.look(dt);
      selected=this.destination;
      this.release(number(selected.id)+' '+selected.name+' · '+(selected.id===14?'中庭北侧铺装':selected.stop));
      toast('已到达 '+selected.name+'，可以自由步行');
    }else{
      this.controls();
      this.look(dt);
    }
  }
}
