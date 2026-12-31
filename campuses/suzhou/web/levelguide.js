// Optional edition of the campus viewer. The ordinary tour, indoor guide,
// collision code and scene are inherited from the checked base file.
class LevelGuide extends WalkingGuide {
  constructor(graph,verified){
    super(graph);
    if(this.indoor)previewLandings(this.indoor);
    this.levelPaths=new CampusPaths({stops:graph.stops,edges:verified.edges});
    this.checked=new Map(verified.rows.map(row=>[100*row.a+row.b,row]));
    this.unique=Array.from(new Set(verified.rows.map(v=>v.a))).sort((a,b)=>a-b);
    this.levelRun=false;
    globalThis.addEventListener?.('resize',()=>{
      if(this.levelRun)this.routeTitle();
    });
    this.baseNote=$('routeNote').textContent;
    const kinds=$('walkKind');
    kinds.add(new Option('无台阶 · 室外编号之间','level'),0);
    kinds.value='level';
    const list=(el,title)=>{
      const tag=document.createElement('label');
      tag.append(title,el);
      return tag;
    };
    const field=(id,role)=>{
      const select=document.createElement('select');
      select.id=id;select.setAttribute('aria-label','无台阶行程'+role);
      return select;
    };
    const start=this.startLevel=field('levelFrom','起点');
    const end=this.endLevel=field('levelTo','终点');
    for(const id of this.unique)start.add(this.option(id));
    start.value=verified.default[0];
    this.destinations(verified.default[1]);
    const reverse=$('reverseWalk').cloneNode(true);
    reverse.id='levelReverse';
    reverse.style.cssText='grid-area:1 / 2 / 3 / 3;border:1px solid var(--line);color:var(--wine);padding:5px;height:48px';
    const box=this.box=document.createElement('div');
    box.id='levelEnds';box.className='endpoints';box.hidden=true;
    box.append(list(start,'从'),list(end,'至'),reverse);
    $('walkEnds').after(box);
    start.onchange=()=>{this.destinations(+end.value);this.preview();};
    end.onchange=()=>this.preview();
    reverse.onclick=()=>{
      const previous=+start.value;
      start.value=end.value;this.destinations(previous);
      this.preview();
    };
    const go=$('goWalk'),ordinary=go.onclick;
    go.onclick=e=>this.levelChosen?this.openLevel(+start.value,+end.value,true):ordinary(e);
    const help=$('guideHelp');
    help.append(' 室外无台阶行程只列已连续试走的编号组合。');
  }
  get levelChosen(){return $('walkKind').value==='level';}
  option(id){
    return new Option(number(id)+' '+this.marks.get(id).name+(id===14?' · 北侧铺装':''),id);
  }
  destinations(preferred){
    const a=+this.startLevel.value,to=this.endLevel;
    const list=this.unique.filter(b=>this.checked.has(100*a+b));
    to.replaceChildren(...list.map(b=>this.option(b)));
    if(list.includes(preferred))to.value=preferred;
  }
  choose(){
    if(!this.levelChosen){super.choose();return;}
    const id=selected?.id;
    if(id&&!this.unique.includes(id)){
      this.startLevel.value='';
      this.destinations(0);
    }else if(id&&id!==+this.startLevel.value){
      const old=+this.startLevel.value;
      this.startLevel.value=id;
      this.destinations(+this.endLevel.value===id?old:+this.endLevel.value);
    }
    this.preview();
    $('planner').scrollTop=0;
  }
  verified(a,b){
    if(!Number.isInteger(a)||!Number.isInteger(b)||a<1||b<1||a>59||b>59||a===b)return;
    const check=this.checked.get(100*a+b);
    if(!check)return;
    const plan=this.levelPaths.route(a,b);
    if(!plan||plan.ids.join()!==check.ids.join()||Math.abs(plan.metres-check.metres)>.00001)
      throw Error('无台阶行程与复验记录不一致');
    return {...plan,check};
  }
  preview(){
    this.box.hidden=!this.levelChosen;
    $('routeNote').textContent=this.baseNote;
    if(!this.levelChosen){
      super.preview();
      if(this.levelRun){
        $('goWalk').disabled=true;
        $('walkEstimate').textContent='请先接手当前行程';
      }
      return;
    }
    $('walkEnds').hidden=$('liftNote').hidden=true;
    const a=+this.startLevel.value,b=+this.endLevel.value;
    const plan=this.verified(a,b),go=$('goWalk'),canvas=$('routePreview');
    go.textContent='跟随步行';
    $('levelReverse').disabled=!plan;
    go.disabled=!plan||!!lifts.job;canvas.hidden=!plan;
    $('walkEstimate').textContent=lifts.job?'请先到站':plan?
      Math.round(plan.metres)+' 米 · '+(plan.ids.length-1)+' 段':'暂无已核验行程';
    $('waypoints').textContent=plan?plan.ids.map(id=>number(id)+' '+this.marks.get(id).name).join(' → '):'';
    const note=$('routeNote');
    note.hidden=false;
    const noOrigin=selected&&!a;
    note.textContent=(noOrigin?number(selected.id)+' 号尚无已核验路线，请另选起点。':'')+
      (plan?'模型中步行路线中心距障碍至少 '+Math.floor(100*plan.check.minimum)+' 厘米。':'')+
      '只列已试走的组合，可能含草地或坡面。接手或到站后恢复原模式。不能用于实地导航或判断无障碍合规。';
    if(plan)this.closeup(canvas,plan);
  }
  closeup(canvas,plan){
    const g=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
    const xs=plan.line.map(v=>v[0]),ys=plan.line.map(v=>v[1]);
    const x=Math.min(...xs),X=Math.max(...xs),y=Math.min(...ys),Y=Math.max(...ys);
    const scale=Math.min((w-142)/Math.max(12,X-x),(h-132)/Math.max(10,Y-y));
    const u=p=>w/2+scale*(p-(x+X)/2),v=p=>h/2-scale*(p-(y+Y)/2);
    const stroke=(line,c,size)=>{
      g.beginPath();
      line.forEach(([a,b],i)=>i?g.lineTo(u(a),v(b)):g.moveTo(u(a),v(b)));
      if(size){g.strokeStyle=c;g.lineWidth=size;g.stroke();}
      else {g.fillStyle=c;g.fill();}
    };
    g.save();g.fillStyle='#e5ebdd';g.fillRect(0,0,w,h);
    g.lineJoin='round';g.lineCap='round';
    for(const ring of meta.map.shores)stroke(ring,'#8bb9c2');
    for(const line of meta.map.roads)stroke(line,'#fffef8',Math.max(4,scale*4));
    for(const ring of meta.map.buildings)stroke(ring,'#a3ada8');
    stroke(plan.line,'white',15);stroke(plan.line,'#14766c',8);
    g.textAlign='center';g.textBaseline='middle';g.font='bold 25px sans-serif';
    for(const id of plan.ids){
      const [a,b]=this.paths.stops[id],finish=id===plan.ids.at(-1);
      const end=finish||id===plan.ids[0];
      g.beginPath();g.arc(u(a),v(b),end?25:21,0,Math.PI*2);
      g.strokeStyle='white';g.lineWidth=5;g.stroke();
      g.fillStyle=finish?'#822342':end?'#076256':'#304b4a';g.fill();
      g.fillStyle='white';g.fillText(number(id),u(a),v(b)+1);
    }
    const d=[100,50,20,10,5,2,1].find(m=>scale*m<w*.23)||1;
    g.fillStyle='rgba(255,255,255,.92)';g.fillRect(13,h-54,154,41);
    g.fillStyle='#273939';g.fillRect(24,h-26,d*scale,4);
    g.font='bold 19px sans-serif';g.fillText(d+' m',24+d*scale/2,h-40);
    g.fillStyle='rgba(255,255,255,.92)';g.fillRect(w-64,14,50,45);
    g.fillStyle='#273939';g.font='bold 24px sans-serif';g.fillText('北',w-39,37);
    g.restore();
  }
  openLevel(a,b,start=false){
    const plan=this.verified(a,b);
    if(!plan){toast('这两个编号之间尚无已核验的无台阶行程');return;}
    if(lifts.job){toast('请到站后再选择带路');return;}
    if(study.active)study.leave();
    this.release();stop();closePanel();
    keys.clear();pointers.clear();stick=[0,0];
    $('stick').firstChild.style.transform='';
    lifts.leaveScene();
    this.savedGrade=surface.stepFree;
    this.levelRun=true;
    surface.stepFree=true;
    surface.cache=null;
    const eye=surface.snap(plan.line[0]);
    const patch=[[.285,0],[-.285,0],[0,.285],[0,-.285]];
    if(!eye||V.norm(V.sub(plan.line[0],eye))>.001||
       patch.some(([x,y])=>!surface.floor(eye[0]+x,eye[1]+y,eye[2]-EYE,.047,.047))){
      this.release();
      toast('起点暂时无法落脚');return;
    }
    $('stepFree').setAttribute('aria-pressed','true');
    this.startLevel.value=a;this.destinations(b);
    $('walkKind').value='level';
    this.plan=plan;this.arriving=null;
    this.trip=new GroundTrip(surface,plan.line,eye);
    this.active=true;this.running=start;
    this.destination=this.marks.get(b);
    this.budget=0;this.leg=1;
    this.multiple=1;$('pace').textContent='1×';
    this.last=null;
    camera={eye,target:plan.line[1].slice(),lens:20.8};
    mode='walk';selected=null;
    $('player').hidden=true;$('guidePlayer').hidden=false;
    setTitle('无台阶');
    this.routeTitle();
    this.controls();this.look(0,true);
    canvas.focus({preventScroll:true});
    if(!start)toast('按“出发”开始无台阶行程');
  }
  routeTitle(){
    // Selectors in the drawer may already be previewing a different route.
    const ids=this.plan.ids,a=ids[0],b=ids[ids.length-1],tag=$('title');
    const names=number(a)+' '+this.marks.get(a).name+' → '+number(b)+' '+this.marks.get(b).name;
    tag.title=tag.textContent='无台阶 · '+names;
    if(tag.scrollWidth>tag.clientWidth){
      tag.textContent='无台阶 '+number(a)+'→'+number(b);
      if(tag.scrollWidth>tag.clientWidth)tag.textContent=number(a)+'→'+number(b);
    }
  }
  release(title){
    if(this.levelRun){
      $('title').title='';
      surface.stepFree=this.savedGrade;
      surface.cache=null;
      $('stepFree').setAttribute('aria-pressed',String(surface.stepFree));
      this.levelRun=false;
    }
    super.release(title);
  }
}

function followLevel(hash){
  const m=/^#level\/(\d{2})\/(\d{2})$/.exec(hash);
  if(m&&m[0]===hash){
    guide.openLevel(+m[1],+m[2]);
    return;
  }
  openCatalogueDestination(catalogueDestination(hash,meta));
}
