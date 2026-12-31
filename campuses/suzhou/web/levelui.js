// Presentation of the building itineraries. The plan is a north-up
// projection, with the separate floor sequence below it. It is not a map
// for finding a real stair, platform, exit, or accessible entrance.
class IndoorGuide{
  constructor(owner,items){
    this.owner=owner;
    this.items=new Map(items.map(p=>[p.key,p]));
    this.plan=new IndoorSections(meta.cutmap);
    this.legs=new Map(items.map(p=>[p.key,IndoorSections.legs(p)]));
    this.select=$('walkKind');
    this.liftNote=$('liftNote').textContent;
    const groups=new Map();
    for(const spec of items){
      const name=spec.stairs?'需走楼梯 · 跨层行程':spec.building?'无台阶 · 同层行程':'无台阶 · 乘梯行程';
      if(!groups.has(name)){
        const group=document.createElement('optgroup');
        group.label=name;groups.set(name,group);this.select.append(group);
      }
      groups.get(name).append(new Option(spec.title,spec.key));
    }
    this.select.onchange=()=>owner.preview();
    $('walkKinds').hidden=false;
  }
  get choice(){return this.items.get(this.select.value);}
  get active(){return !!this.run;}
  preview(){
    const spec=this.choice;
    $('walkEnds').hidden=!!spec;
    $('routeNote').hidden=!!spec;
    $('liftNote').hidden=!spec;
    $('goWalk').textContent=spec?'开始带路':'跟随步行';
    if(!spec)return false;
    const blocked=spec.stairs&&(this.active?this.saved:surface.stepFree);
    $('goWalk').disabled=!!lifts.job||!!blocked;
    const mode=spec.building?(spec.stairs?'需走楼梯':spec.levels[0]+' 层 · 无台阶'):'乘梯 '+spec.events.length+' 次';
    $('walkEstimate').textContent=lifts.job?'请先到站':blocked?'请先退出无台阶模式':Math.round(spec.metres)+' 米 · '+mode;
    $('liftNote').textContent=spec.building?
      (spec.stairs?'经模型中的实际踏步上下楼。底图随所在高度换层，虚线为其他楼层的路线。':
        '从所在楼层直接开始，沿途启用无台阶检查。前往起点的通行条件未计入。')+
        '门洞和通行关系含推定，不能用于实地导航。':this.liftNote;
    $('waypoints').textContent=spec.description;
    const canvas=$('routePreview');
    canvas.hidden=false;
    this.draw(canvas.getContext('2d'),spec,false);
    return true;
  }
  draw(c,spec,moving){
    const w=c.canvas.width,h=c.canvas.height,line=spec.dots;
    const xs=line.map(p=>p[0]),ys=line.map(p=>p[1]);
    const left=Math.min(...xs),right=Math.max(...xs),top=Math.max(...ys),bottom=Math.min(...ys);
    const z=moving?this.run.eye[2]-EYE:spec.start;
    const current=lifts.job;
    const landing=moving&&current?.passenger?
      current.car.spec.levels[current.car.display.floor]:z;
    const slice=this.plan.nearest(spec,landing);
    let xm=(left+right)/2,ym=(top+bottom)/2;
    const foot=moving?48:90;
    let scale=Math.min((w-92)/Math.max(12,right-left),(h-foot-105)/Math.max(8,top-bottom));
    if(moving&&scale<7){
      scale=7;
      [xm,ym]=this.run.eye;
    }
    const u=x=>w/2+scale*(x-xm),v=y=>(h-foot)/2+15-scale*(y-ym);
    const step=scale>4?10:scale>2?20:50;
    c.save();
    c.fillStyle='#edf0e9';c.fillRect(0,0,w,h);
    c.strokeStyle='#d9ded6';c.lineWidth=1;
    c.beginPath();
    for(let i=-20;i<=20;i++){
      const a=u(step*(i+Math.round(xm/step))),b=v(step*(i+Math.round(ym/step)));
      c.moveTo(a,0);c.lineTo(a,h);c.moveTo(0,b);c.lineTo(w,b);
    }
    c.stroke();
    this.plan.draw(c,slice,u,v,scale);
    if(slice.label==='1F'&&(spec.key==='courts'||spec.key==='spine'))for(const q of meta.shafts){
      const [x,y]=q.center;
      c.fillStyle='#a6c7aeaa';
      c.beginPath();c.arc(u(x),v(y),Math.max(5,scale*2.7),0,2*Math.PI);c.fill();
    }
    c.lineJoin=c.lineCap='round';
    const legs=this.legs.get(spec.key);
    const chosen=!moving?line:current?.passenger?[]:legs[this.run.rides];
    const stroke=(pts,width,tone)=>{
      c.beginPath();
      for(const [x,y] of pts)c.lineTo(u(x),v(y));
      c.lineWidth=width;c.strokeStyle=tone;c.stroke();
    };
    if(spec.stairs){
      c.setLineDash([9,7]);stroke(chosen,5,'#857660');c.setLineDash([]);
      let same=[];
      const segment=()=>{
        if(same.length>1){stroke(same,11,'white');stroke(same,6,'#0b6c60');}
        same=[];
      };
      for(let i=1;i<chosen.length;i++){
        const z=(spec.profile[i-1]+spec.profile[i])*.5;
        if(this.plan.nearest(spec,z)===slice){
          if(!same.length)same.push(chosen[i-1]);
          same.push(chosen[i]);
        }else segment();
      }
      segment();
    }else{
      stroke(chosen,11,'white');stroke(chosen,6,'#0b6c60');
    }
    const icon=(p,r,fill)=>{
      c.beginPath();c.arc(u(p[0]),v(p[1]),r,0,Math.PI*2);
      c.fillStyle=fill;c.fill();c.strokeStyle='white';c.lineWidth=3;c.stroke();
    };
    for(const id of new Set(spec.route.filter(k=>typeof k==='string').map(k=>k.split('/')[0]))){
      icon(lifts.cars.find(q=>q.spec.key===id).spec.xy,7,'#c28234');
    }
    if(!moving||!this.run.rides)icon(line[0],spec.stairs?16:11,'#076256');
    if(!moving||this.run.rides===spec.events.length)icon(line.at(-1),11,'#85233e');
    c.fillStyle='#f8faf8e8';c.fillRect(0,0,moving?162:222,45);c.fillRect(w-84,0,84,45);
    c.fillStyle='#3e554c';c.textAlign='left';c.font=moving?'600 27px sans-serif':'500 20px sans-serif';
    c.fillText(moving||(spec.building&&!spec.stairs)?slice.label+' 平面':slice.label+' 底图 · 多层投影',16,31);
    c.textAlign='right';c.fillText('北 ↑',w-17,31);
    c.fillStyle='#f8faf8';c.fillRect(0,h-foot,w,foot);
    if(moving){
      const p=this.run.eye;
      c.fillStyle='#263f39';c.textAlign='left';c.font='600 26px sans-serif';
      c.fillText('标高 '+(p[2]-EYE).toFixed(1)+' m',17,h-15);
      c.textAlign='right';
      const next=spec.building?(spec.stairs?'终点 '+spec.levels.at(-1)+'F':'同层行走'):
        '乘梯 '+this.run.rides+' / '+spec.events.length;
      c.fillText(next,w-17,h-15);
      c.translate(u(p[0]),v(p[1]));c.rotate(yaw);
      c.beginPath();c.moveTo(0,-21);c.lineTo(13,12);c.lineTo(0,6);c.lineTo(-13,12);c.closePath();
      c.fillStyle='#81203d';c.fill();c.lineWidth=3;c.strokeStyle='white';c.stroke();
    }else{
      // List levels in actual order, without implying equal travel times.
      const floors=spec.levels||spec.events.map(q=>q.floor);
      const x=i=>w/2+(i-(floors.length-1)/2)*Math.min(66,(w-50)/floors.length);
      c.fillStyle='#3d534c';c.textAlign='center';c.font='500 19px sans-serif';
      c.fillText(spec.stairs?'经楼梯 · 逐层行走':spec.building?'当前楼层':'乘梯到达楼层',w/2,h-61);
      c.beginPath();c.moveTo(x(0),h-29);c.lineTo(x(floors.length-1),h-29);
      c.strokeStyle='#d2bca6';c.lineWidth=2;c.stroke();
      floors.forEach((floor,i)=>{
        c.fillStyle='#f7f1e5';c.beginPath();c.arc(x(i),h-29,18,0,Math.PI*2);c.fill();c.stroke();
        c.fillStyle='#684218';c.font='600 19px sans-serif';c.fillText(floor,x(i),h-22);
      });
    }
    c.restore();
  }
  start(key,go=false){
    const spec=this.items.get(key);
    if(!spec||lifts.job){toast('请到站后再选行程');return;}
    if(spec.stairs&&(this.active?this.saved:surface.stepFree)){
      toast('行程包含楼梯，请先退出无台阶模式');return;
    }
    const g=this.owner;
    g.release();stop();closePanel();
    keys.clear();pointers.clear();stick=[0,0];
    $('stick').firstChild.style.transform='';
    this.saved=surface.stepFree;
    surface.stepFree=!spec.stairs;
    try{this.run=new FloorJourney(spec,surface,lifts);}
    catch(error){surface.stepFree=this.saved;toast(error.message);return;}
    this.select.value=key;
    $('stepFree').setAttribute('aria-pressed',String(surface.stepFree));
    g.trip=this.run;g.active=true;g.running=go;g.last=null;g.multiple=1;
    $('pace').textContent='1×';
    camera={eye:this.run.eye.slice(),target:[0,0,0],lens:21.5};
    mode='walk';selected=null;
    $('player').hidden=true;$('guidePlayer').hidden=false;
    setTitle(spec.title);this.orient(0,true);g.controls();canvas.focus({preventScroll:true});
    if(!go)toast(spec.stairs?'按“出发”开始楼梯行程':'按“出发”开始无台阶行程');
  }
  orient(dt,initial=false){
    const t=this.run;
    const d=t.direction(),p=t.eye;
    if(d){
      const dx=d[0]-p[0],dy=d[1]-p[1];
      const a=Math.atan2(dx,dy);
      const mix=initial?1:1-Math.exp(-dt*6.5*Math.sqrt(this.owner.multiple));
      if(Math.abs(dx)+Math.abs(dy)>.001)yaw+=Math.atan2(Math.sin(a-yaw),Math.cos(a-yaw))*mix;
      let aim=t.part?.type==='ride'?-.014:-.078;
      if(t.spec.stairs){
        const dz=t.spec.profile[t.at+1]-t.spec.profile[t.at];
        aim=dz<-.01?-.31:dz>.01?.084:-.078;
      }
      pitch+=(aim-pitch)*mix;
    }
    camera.eye=p.slice();sync();
  }
  update(dt){
    const g=this.owner,t=this.run;
    const before=!!lifts.job;
    t.advance(dt,g.multiple);
    if(before||lifts.job)renderer.cache=null;
    this.orient(dt);
    if(t.error){g.release();toast(t.error+'，已停止带路');return;}
    if(t.done){g.release(t.spec.title);toast('行程结束，可以继续自由步行');return;}
    g.controls();
  }
  finish(){
    if(!this.run)return;
    this.run.transfer(performance.now());
    this.run=null;
    surface.stepFree=this.saved;
    $('stepFree').setAttribute('aria-pressed',String(this.saved));
  }
}
