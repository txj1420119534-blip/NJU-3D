const $=id=>document.getElementById(id);
const meta=JSON.parse($('data').textContent),canvas=$('view'),drawer=$('drawer');
const angle=Math.PI/180,keys=new Set(),pointers=new Map(),modeButtons=[...document.querySelectorAll('[data-mode]')];
const modes={orbit:'鸟瞰',walk:'步行',fly:'飞行',tour:'路线'};
let renderer,surface,frame=1,camera,mode='orbit',yaw=0,pitch=-.53,distance=100,target=null;
let playing=false,dirty=true,redraw=false,playStarted=0,fromFrame=1,idle=0,hintTimer=0,lastTick=0;
let active='',tab='poi',lastShot=null,lower=true,stick=[0,0],selected=null,gesture=0,drawMap=true;
let lifts,liftDisplay='',study,touchMap=false,guide;
const fmt=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
const number=t=>String(t).padStart(2,'0');
const mapBounds=[-940,630,-820,370];
const arrivals=new Map(meta.marks.map(p=>[p.walk,p]));

function toast(text){
  clearTimeout(hintTimer);
  $('toast').textContent=text;$('toast').hidden=false;
  hintTimer=setTimeout(()=>{$('toast').hidden=true;},3500);
}
function invalidate(interactive=true){
  dirty=true;
  if(interactive)idle=performance.now()+220;
  if(!redraw){redraw=true;requestAnimationFrame(tick);}
}
function resetTrack(){
  frame=1;lastShot=null;
  $('seek').value=1;
  $('shot').textContent='播放校园漫游';
  $('time').textContent='0:00 / '+fmt(meta.route.length/meta.fps);
}
function setTitle(title){
  // Returning to free navigation also resets what the next Play will do.
  if(mode!=='tour'&&lastShot)resetTrack();
  $('title').textContent=title;
  $('kind').textContent=modes[mode];
  const pair=$('changeView');
  pair.hidden=!selected||mode==='tour';
  if(!pair.hidden){
    pair.textContent=mode==='walk'?'校图位置':'步行起点';
    pair.title=selected.name+' · '+selected.stop+' (G)';
  }
  for(const b of modeButtons){
    b.classList.toggle('chosen',b.dataset.mode===mode);
    b.setAttribute('aria-pressed',String(b.dataset.mode===mode));
  }
  const touch=navigator.maxTouchPoints>0&&['walk','fly'].includes(mode);
  $('stick').hidden=!touch;
  $('mapBox').hidden=touch?!touchMap:!drawMap;
  $('mapBox').classList.toggle('byStick',touch);
  $('toggleMap').setAttribute('aria-expanded',String(!$('mapBox').hidden));
}
function orient(){
  const a=V.sub(camera.target,camera.eye);
  distance=Math.max(.1,V.norm(a));target=[...camera.target];
  yaw=Math.atan2(a[0],a[1]);pitch=Math.asin(clamp(a[2]/distance,-1,1));
}
function vectors(){
  const D=[Math.sin(yaw),Math.cos(yaw),0],R=[Math.cos(yaw),-Math.sin(yaw),0];
  const F=V.add(V.mul(D,Math.cos(pitch)),[0,0,Math.sin(pitch)]);
  return {D,R,F};
}
function sync(){
  const {F}=vectors();
  if(mode==='orbit'){
    camera.target=[...target];camera.eye=V.sub(target,V.mul(F,distance));
  }else{
    camera.target=V.add(camera.eye,V.mul(F,14));
  }
  camera.ortho=0;
  delete camera.offset;
  delete camera.gate;
  delete camera.roll;
  invalidate();
}
function stop(){
  guide?.pause();
  if(!playing)return;
  playing=false;
  $('play').innerHTML='<svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8Z" fill="currentColor"/></svg>';
  $('play').setAttribute('aria-label','播放路线');
  invalidate(false);
}
function cancelTour(){
  stop();
  if(mode==='tour'){
    mode=camera.eye[2]>38?'orbit':'fly';
    orient();setTitle($('title').textContent);
  }
}
function setCamera(k,opt={}){
  guide?.release();
  lifts.leaveScene();
  stop();
  const src=meta.cameras[k];
  const mark=arrivals.get(k);
  const snap=!src.offset&&!src.roll&&(mark||src.eye[2]<35)?surface.snap(src.eye):null;
  if(mark&&(!snap||Math.abs(snap[2]-src.eye[2])>.001)){
    showMark(mark);
    toast('该起点未找到对应的落脚面，已定位到校图');
    return;
  }
  selected=mark||null;
  camera={...src,eye:[...src.eye],target:[...src.target]};
  mode=opt.mode||(src.eye[2]>55||src.ortho?'orbit':snap?'walk':'fly');
  if(mode==='walk'&&snap)camera.eye=snap;
  orient();setTitle(k==='All'?'两区与庄里山':src.label);invalidate(false);
}
function switchMode(name){
  if(lifts.job)return;
  guide?.release();
  cancelTour();
  if(name===mode)return;
  if(selected&&mode==='orbit'&&name==='walk'){setCamera(selected.walk);return;}
  if(name==='orbit'){
    const {F}=vectors();
    if(camera.eye[2]<72){
      target=V.add(camera.eye,V.mul(F,39));
      target[2]=clamp(target[2],0,52);
      distance=206;pitch=-.667;camera.lens=31;
    }else orient();
  }else if(name==='walk'){
    const p=surface.snap(camera.eye);
    if(!p){
      setCamera('Foyer');
      toast('当前视点附近没有可落脚处，已转至南雍楼入口');
      return;
    }
    camera.eye=p;camera.lens=23;pitch=clamp(pitch,-.36,.36);
  }
  mode=name;setTitle($('title').textContent);sync();
}
function jumpAt(x,y,title='地图定位',dist=232,z=2.6,mark=null){
  guide?.release();
  lifts.leaveScene();
  stop();selected=mark;
  mode='orbit';yaw=-.19;pitch=-.726;
  distance=dist;target=[x,y,z];camera.lens=30;
  setTitle(title);sync();
}
function showMark(p){
  const scale=['landscape','water','sport'].includes(p.kind)?338:212;
  jumpAt(...p.xy,p.name,scale,p.id===58||p.id===57?45:8,p);
}
function changeView(){
  if(!selected||lifts.job)return;
  if(mode==='walk')showMark(selected);
  else setCamera(selected.walk);
  closePanel();canvas.focus({preventScroll:true});
}
function aimRight(dx,dy){
  cancelTour();
  const dir=mode==='orbit'?-1:1;
  yaw+=.00485*dx*dir;
  pitch=clamp(pitch-.00433*dy*dir,-1.56,mode==='orbit'?-.025:1.49);
  sync();
}
function pan(dx,dy){
  if(lifts.job)return;
  guide?.release();
  cancelTour();
  const {R,D}=vectors();
  const k=mode==='orbit'?distance*36/camera.lens/canvas.clientWidth:.018;
  const move=V.add(V.mul(R,-dx*k),V.mul(D,dy*k));
  if(mode==='orbit')target=V.add(target,move);
  else if(mode==='walk')camera.eye=surface.move(camera.eye,move[0],move[1]);
  else camera.eye=V.add(camera.eye,move);
  sync();
}
function zoom(f){
  if(lifts.job)return;
  guide?.release();
  cancelTour();
  const {D,F}=vectors();
  if(mode==='orbit')distance=clamp(distance*Math.exp(f),2.4,5200);
  else if(mode==='walk')camera.eye=surface.move(camera.eye,-D[0]*f*4,-D[1]*f*4);
  else camera.eye=V.add(camera.eye,V.mul(F,-f*clamp(camera.eye[2]*.62,7,200)));
  sync();
}
function placeOnScreen(point,view,w,h){
  const r=V.sub(point,view.e),z=view.ortho?1:V.dot(r,view.f);
  if(z<.01)return null;
  return [w*(.5+.5*(V.dot(r,view.r)/(z*view.sx)+view.ox)),h*(.5-.5*(V.dot(r,view.u)/(z*view.sy)+view.oy))];
}
function setPosition(pos){
  guide?.release();
  lifts.leaveScene();
  selected=null;
  frame=clamp(Math.round(pos),1,meta.route.length);
  mode='tour';const v=meta.route[frame-1];
  camera={eye:v.slice(0,3),target:v.slice(3,6),lens:v[6]};
  orient();
  const shot=meta.chapters.find(c=>frame<=c.last);
  if(shot!==lastShot||$('title').textContent!==shot.title||$('kind').textContent!==shot.kind){
    lastShot=shot;setTitle(shot.title);$('kind').textContent=shot.kind;
    $('shot').textContent=shot.title;
  }
  $('time').textContent=fmt((frame-1)/meta.fps)+' / '+fmt(meta.route.length/meta.fps);
  $('seek').value=frame;invalidate(false);
}
function togglePlay(){
  if(guide?.active){guide.toggle();return;}
  if(playing){stop();return;}
  if(mode!=='tour'||frame>=meta.route.length)setPosition(1);
  fromFrame=frame;playStarted=performance.now();playing=true;
  $('play').innerHTML='<svg viewBox="0 0 24 24"><path stroke-width="3" d="M8 5v14M16 5v14"/></svg>';
  $('play').setAttribute('aria-label','暂停路线');
  selected=null;invalidate(false);
}
function move(dt){
  if(mode==='tour'||lifts.job)return;
  const pressed=k=>+keys.has(k);
  const forward=pressed('KeyW')+pressed('ArrowUp')-pressed('KeyS')-pressed('ArrowDown')-stick[1];
  const side=pressed('KeyD')+pressed('ArrowRight')-pressed('KeyA')-pressed('ArrowLeft')+stick[0];
  const up=pressed('KeyE')-pressed('KeyQ');
  if(!forward&&!side&&!up)return;
  guide?.release();
  const {D,F,R}=vectors();
  const speed=mode==='walk'?2.65:mode==='fly'?clamp(Math.abs(camera.eye[2])*.62,5.5,85):clamp(distance*.52,.8,640);
  const k=speed*dt*(keys.has('ShiftLeft')||keys.has('ShiftRight')?2.38:1)/Math.max(1,Math.hypot(forward,side));
  const v=V.mul(V.add(V.add(V.mul(R,side),V.mul(mode==='fly'?F:D,forward)),V.mul(UP,up)),k);
  if(mode==='orbit')target=V.add(target,v);
  else if(mode==='walk')camera.eye=surface.move(camera.eye,v[0],v[1]);
  else camera.eye=V.add(camera.eye,v);
  sync();
}

let baseMap=null;
function drawMini(force=false){
  if($('mapBox').hidden&&!force)return;
  const m=$('map'),W=m.width,H=m.height,c=m.getContext('2d');
  const [x,X,y,Y]=mapBounds;
  const u=a=>(a-x)*W/(X-x),v=a=>(Y-a)*H/(Y-y);
  if(!baseMap){
    baseMap=document.createElement('canvas');baseMap.width=W;baseMap.height=H;
    const g=baseMap.getContext('2d');
    g.fillStyle='#dce6d2';g.fillRect(0,0,W,H);
    function polygons(parts,color,line){
      g.fillStyle=g.strokeStyle=color;g.lineWidth=line||1;
      for(const points of parts){
        g.beginPath();let i=0;
        for(const p of points){
          if(!i++)g.moveTo(u(p[0]),v(p[1]));else g.lineTo(u(p[0]),v(p[1]));
        }
        line?g.stroke():g.fill();
      }
    }
    polygons(meta.map.shores,'#82adb6');
    polygons(meta.map.roads,'#fffef8',3.1);
    polygons(meta.map.buildings,'#949d98');
    g.fillStyle='#485653';g.font='600 25px sans-serif';g.textAlign='center';
    g.fillText('西区',u(-550),v(-381));g.fillText('东区',u(50),v(-124));
    g.font='20px sans-serif';g.fillText('庄里山',u(-92),v(-490));
  }
  if(guide?.indoor?.active){
    guide.indoor.draw(c,guide.trip.spec,true);
    $('pos').textContent=(guide.trip.spec.stairs?'需走楼梯':'无台阶')+' · '+guide.trip.label;
    return;
  }
  c.drawImage(baseMap,0,0);
  if(guide?.active)guide.trace(c,guide.plan);
  if(selected){
    const [a,b]=selected.xy,[i,j]=meta.cameras[selected.walk].eye;
    c.lineWidth=4;c.strokeStyle='#7b243c';
    c.beginPath();c.moveTo(u(a),v(b));c.lineTo(u(i),v(j));c.stroke();
    c.fillStyle='#fff';c.strokeStyle='#7b243c';
    c.beginPath();c.arc(u(a),v(b),11,0,2*Math.PI);c.fill();c.stroke();
    c.fillStyle='#7b243c';c.strokeStyle='white';c.lineWidth=3;
    c.beginPath();c.arc(u(i),v(j),8,0,2*Math.PI);c.fill();c.stroke();
  }
  const pt=mode==='orbit'||camera.eye[2]>130?camera.target:camera.eye;
  const cx=clamp(u(pt[0]),9,W-9),cy=clamp(v(pt[1]),10,H-10);
  c.save();c.translate(cx,cy);c.rotate(yaw);
  c.beginPath();c.moveTo(0,-20);c.lineTo(12,11);c.lineTo(0,7);c.lineTo(-12,11);c.closePath();
  c.fillStyle='#7b243c';c.fill();c.lineWidth=3;c.strokeStyle='#fff';c.stroke();c.restore();
  $('pos').textContent='相对标高 '+(camera.eye[2]-(mode==='walk'?EYE:0)).toFixed(1)+' m';
}
function selectLanding(dest){
  if(guide?.active)return;
  if(mode!=='walk'||!lifts.request(camera.eye,dest,performance.now()))return;
  keys.clear();stick=[0,0];canvas.focus();invalidate();
}
function liftControls(){
  const panel=$('liftPanel'), q=mode==='walk'?lifts.nearby(camera.eye):null;
  const job=lifts.job;
  if((!job&&!q)||active||guide?.active){panel.hidden=true;liftDisplay='';return;}
  panel.hidden=false;
  const car=job?job.car:q.car, spec=car.spec;
  const signature=[spec.key,q?.floor,q?.inside,q?.outside,car.at,job?.phase,job?.dest].join('/');
  if(signature===liftDisplay)return;
  liftDisplay=signature;
  $('liftTitle').textContent=spec.label+'电梯';
  const label=i=>spec.labels[i].startsWith('B')?spec.labels[i]:spec.labels[i]+' 层';
  const controls=$('liftActions');
  controls.replaceChildren();
  function button(text,dest,disabled=false){
    const b=document.createElement('button');
    b.textContent=text;b.disabled=disabled;
    b.onclick=()=>selectLanding(dest);
    controls.append(b);
  }
  let status;
  if(job)status=(job.passenger?'前往 ':'呼梯至 ')+label(job.dest)+' · '+job.phase;
  else if(q.inside){
    status='当前 '+label(q.floor)+' · 选层或倒退出门';
    spec.labels.forEach((_,i)=>button(label(i),i,i===q.floor));
  }else if(q.outside&&q.floor!==car.at){
    status='当前 '+label(q.floor);
    button('呼梯  L',q.floor);
  }else status=q.outside?'门已开 · 向前进入轿厢':'请移至轿厢中央或退回门外';
  $('liftFloor').textContent=status;
}
function tick(now){
  if(study?.active){
    redraw=false;
    try{study.draw();dirty=false;}catch(e){study.fail(e);}
    return;
  }
  if(guide?.running&&guide.busy()){
    requestAnimationFrame(tick);return;
  }
  const dt=clamp((now-lastTick)*.001,.006,.12);lastTick=now;
  if(playing){
    const targetFrame=fromFrame+(now-playStarted)*meta.fps/1000;
    setPosition(targetFrame);
    if(targetFrame>=meta.route.length)stop();
  }
  const freeRide=lifts.job&&!guide?.indoor?.active;
  if(freeRide){
    lifts.advance(camera.eye,now,true);
    if(!lifts.job)renderer.cache=null;
    const {F}=vectors();
    camera.target=V.add(camera.eye,V.mul(F,14));dirty=true;
  }
  move(dt);
  if(guide?.running)guide.advance(now);
  const low=lower&&(now<idle||playing||keys.size>0||!!freeRide||guide?.running);
  liftControls();
  if(dirty||(!low&&renderer.coarse)){
    renderer.draw(camera,low,freeRide&&!guide?.running?lifts.job:null);
    if(renderer.contact.failed){
      $('contacts').setAttribute('aria-pressed','false');
      $('contacts').disabled=true;
      $('contacts').title='此设备无法提供接触阴影，已恢复直接绘制';
    }
    renderer.coarse=low;guide?.submitted();
    $('north').querySelector('svg').style.transform='rotate('+(-yaw/angle)+'deg)';
    drawMini();
    dirty=false;
  }
  redraw=false;
  if(playing||keys.size||Math.hypot(...stick)>.002||low||freeRide||guide?.running){
    redraw=true;requestAnimationFrame(tick);
  }
}

function closePanel(){
  if(active)$(active).setAttribute('aria-expanded','false');
  drawer.hidden=true;active='';
  if(lifts)liftControls();
}
function fillRows(){
  $('rows').replaceChildren();
  const planning=!!guide&&active==='places'&&tab==='guide';
  $('search').hidden=planning;$('planner').hidden=!planning;$('rows').hidden=planning;
  if(active==='help')return;
  const q=$('search').value.trim().toLowerCase();
  function item(no,title,note,fn,code=''){
    if(q&&active==='places'&&!(title+' '+no+' '+code).toLowerCase().includes(q))return;
    const button=document.createElement('button');
    const n=document.createElement('b'),t=document.createElement('span'),e=document.createElement('small');
    n.textContent=no;t.textContent=title;e.textContent=note;
    button.append(n,t,e);button.onclick=()=>{fn();closePanel();canvas.focus({preventScroll:true});};
    $('rows').appendChild(button);
  }
  if(active==='chapters'){
    meta.chapters.forEach((q,i)=>item(number(i+1),q.title,q.kind+' · '+fmt((q.first-1)/24),()=>{
      stop();setPosition(q.first);selected=null;
    }));
  }else{
    for(const type of ['poi','walk','camera','guide']){
      $(type+'Tab').setAttribute('aria-pressed',String(type===tab));
    }
    if(planning){guide.choose();return;}
    if(tab!=='camera'){
      const confidence={drawing:'图纸',aerial:'影像',provisional:'暂定'};
      for(const p of meta.marks){
        if(/^\d{1,2}$/.test(q)&&+q!==p.id)continue;
        item(number(p.id),p.name,tab==='walk'?p.stop:confidence[p.grade],
             ()=>tab==='walk'?setCamera(p.walk):showMark(p),p.stop+' '+p.walk);
      }
    }else{
      const exact=Object.keys(meta.cameras).some(k=>k.toLowerCase()===q);
      Object.entries(meta.cameras).forEach(([key,c],i)=>{
        if(exact&&key.toLowerCase()!==q)return;
        const kind=arrivals.has(key)?'步行':c.ortho?'正射':c.eye[2]>55?'鸟瞰':c.eye[2]>15?'高位':'近景';
        item(number(i+1),c.label,kind,()=>setCamera(key),key);
      });
    }
  }
  if(!$('rows').children.length)$('rows').innerHTML='<p>没有匹配的名称</p>';
  $('rows').scrollTop=0;
}
function panel(k){
  if(active===k){closePanel();return;}
  stop();closePanel();drawer.hidden=false;active=k;
  liftControls();
  $(k).setAttribute('aria-expanded','true');
  $('searchBox').hidden=k!=='places';$('instructions').hidden=k!=='help';
  $('drawerTitle').textContent={places:'探索校园',chapters:'漫游路线',help:'操作与来源'}[k];
  $('search').value='';fillRows();
  if(k==='places'&&navigator.maxTouchPoints===0)
    (tab==='guide'?$(guide?.indoor?'walkKind':'walkFrom'):$('search')).focus();
}

function bind(){
  study=new BuildingStudy();
  if(meta.guide)guide=new WalkingGuide(meta.guide);
  $('map').width=570;$('map').height=432;
  $('map').onclick=e=>{
    if(guide?.indoor?.active){guide.toggle();return;}
    const b=$('map').getBoundingClientRect(),[x,X,y,Y]=mapBounds;
    jumpAt(x+(X-x)*(e.clientX-b.left)/b.width,Y-(Y-y)*(e.clientY-b.top)/b.height);
  };
  $('toggleMap').onclick=()=>{
    if($('stick').hidden)drawMap=!drawMap;
    else touchMap=!touchMap;
    setTitle($('title').textContent);invalidate(false);
  };
  $('notice').textContent=meta.notice;
  for(const k of ['places','chapters','help'])$(k).onclick=()=>panel(k);
  $('close').onclick=closePanel;
  $('search').oninput=fillRows;
  $('search').onkeydown=e=>{
    if(e.key==='Enter'&&!e.isComposing&&$('rows').querySelectorAll('button').length===1){
      e.preventDefault();$('rows').querySelector('button').click();
    }
  };
  for(const k of ['poi','walk','camera','guide'])$(k+'Tab').onclick=()=>{tab=k;fillRows();};
  $('changeView').onclick=changeView;
  $('home').onclick=()=>setCamera('All');
  for(const [id,key] of Object.entries({liftStart:'LiftLobby',reportLift:'ReportStation',
                                         libraryLift:'LibraryLift',mealLift:'MealCab'})){
    $(id).hidden=!meta.cameras[key];
    $(id).onclick=()=>{closePanel();setCamera(key);canvas.focus();};
  }
  $('stepFree').onclick=()=>{
    const enabled=surface.stepFree;
    guide?.release();
    surface.stepFree=!enabled;
    $('stepFree').setAttribute('aria-pressed',String(surface.stepFree));
    toast(surface.stepFree?'已启用无台阶模式':'已恢复步行模式');
    invalidate(false);
  };
  $('north').onclick=()=>{cancelTour();yaw=0;sync();};
  $('in').onclick=()=>zoom(-.29);$('out').onclick=()=>zoom(.29);
  $('play').onclick=togglePlay;
  $('seek').max=meta.route.length;
  $('seek').oninput=()=>{stop();selected=null;setPosition(+$('seek').value);};
  $('next').onclick=()=>{
    stop();selected=null;
    const q=meta.chapters.find(q=>q.first>frame)||meta.chapters[0];
    setPosition(q.first);
  };
  $('shade').setAttribute('aria-pressed',String(renderer.shadows));
  $('quality').setAttribute('aria-pressed',String(renderer.detailed));
  $('quality').onclick=()=>{
    renderer.setStyle(!renderer.detailed);
    $('quality').setAttribute('aria-pressed',String(renderer.detailed));invalidate(false);
  };
  $('reflection').onclick=()=>{
    renderer.mirror.enabled=!renderer.mirror.enabled;
    $('reflection').setAttribute('aria-pressed',String(renderer.mirror.enabled));invalidate(false);
  };
  $('shade').onclick=()=>{
    renderer.shadows=!renderer.shadows;
    $('shade').setAttribute('aria-pressed',String(renderer.shadows));invalidate(false);
  };
  $('performance').setAttribute('aria-pressed',String(lower));
  $('contacts').onclick=()=>{
    const c=renderer.contact;
    if(c.failed)return;
    c.active=!c.active;
    $('contacts').setAttribute('aria-pressed',String(c.active));
    if(!c.active)c.dispose();
    invalidate(false);
  };
  $('performance').onclick=()=>{
    lower=!lower;$('performance').setAttribute('aria-pressed',String(lower));invalidate(false);
  };
  modeButtons.forEach(b=>b.onclick=()=>switchMode(b.dataset.mode));
  resetTrack();
  window.addEventListener('resize',()=>invalidate(false));
  window.addEventListener('keydown',e=>{
    if(study.active){study.key(e);return;}
    if(e.code==='Escape'){closePanel();stop();return;}
    if(['INPUT','SELECT'].includes(e.target.tagName)||e.ctrlKey||e.altKey||e.metaKey)return;
    if(e.code==='Space'&&e.target.tagName==='BUTTON')return;
    if(e.code==='KeyC'&&!e.repeat){study.open();return;}
    if(e.code==='KeyH'){setCamera('All');return;}
    if(e.code==='KeyG'&&!active&&!e.repeat){changeView();return;}
    if(mode==='walk'&&!active&&!e.repeat&&/^(Key[LB]|Digit[0-8]|Numpad[0-8])$/.test(e.code)){
      const near=lifts.nearby(camera.eye);
      if(!near)return;
      const n=e.code.slice(-1);
      if(e.code==='KeyL'&&near.outside)selectLanding(near.floor);
      else if(near.inside)selectLanding(near.car.spec.labels.indexOf(n==='0'?'B1':n==='B'?'B2':n));
      return;
    }
    if(e.code==='Space'){
      if(e.repeat)return;
      e.preventDefault();togglePlay();return;
    }
    if(!/^(Arrow(Up|Down|Left|Right)|Key[WASDQE]|Shift(Left|Right))$/.test(e.code))return;
    e.preventDefault();cancelTour();keys.add(e.code);invalidate();
  });
  window.addEventListener('keyup',e=>keys.delete(e.code));
  window.addEventListener('blur',()=>{keys.clear();stop();stick=[0,0];});
  canvas.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(clamp(e.deltaY*.00143,-.5,.5));},{passive:false});
  canvas.addEventListener('dblclick',e=>{
    if(mode!=='orbit')return;
    const b=frameBasis(camera,canvas.clientWidth/canvas.clientHeight);
    const x=(e.clientX/canvas.clientWidth*2-1-b.ox)*b.sx,y=(1-e.clientY/canvas.clientHeight*2-b.oy)*b.sy;
    const r=V.add(V.mul(b.r,x),V.mul(b.u,y));
    const base=b.ortho?V.add(camera.eye,r):camera.eye;
    const ray=b.ortho?b.f:V.add(b.f,r);
    if(ray[2]<-.018){
      target=V.add(base,V.mul(ray,-base[2]/ray[2]));
      distance=Math.max(13,distance*.44);sync();
    }
  });
  function pinch(){
    const [a,b]=[...pointers.values()];return Math.hypot(a.x-b.x,a.y-b.y);
  }
  canvas.onpointerdown=e=>{
    closePanel();canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,button:e.button});
    if(pointers.size===2)gesture=pinch();
  };
  canvas.onpointermove=e=>{
    const p=pointers.get(e.pointerId);if(!p)return;
    const dx=e.clientX-p.x,dy=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;
    if(pointers.size>1){
      const n=pinch();if(n>0&&gesture>0)zoom(Math.log(gesture/n));gesture=n;
    }else if(p.button===2||e.shiftKey)pan(dx,dy);
    else aimRight(dx,dy);
  };
  canvas.onpointercancel=canvas.onlostpointercapture=canvas.onpointerup=e=>pointers.delete(e.pointerId);
  const control=$('stick');
  function joystick(e){
    const b=control.getBoundingClientRect();
    const x=e.clientX-b.left-58,y=e.clientY-b.top-58,k=1/Math.max(35,Math.hypot(x,y));
    stick=[x*k,y*k];control.firstChild.style.transform='translate('+x*k*35+'px,'+y*k*35+'px)';
    invalidate();
  }
  control.onpointerdown=e=>{control.setPointerCapture(e.pointerId);joystick(e);};
  control.onpointermove=e=>{if(control.hasPointerCapture(e.pointerId))joystick(e);};
  control.onpointercancel=control.onlostpointercapture=control.onpointerup=()=>{
    stick=[0,0];control.firstChild.style.transform='';
  };
}

async function init(){
  if(typeof DecompressionStream==='undefined')throw new Error('请使用支持 gzip 解包的新版浏览器。');
  const text=$('buffer').textContent;
  let bytes;
  if(Uint8Array.fromBase64)bytes=Uint8Array.fromBase64(text);
  else{
    const src=atob(text);
    bytes=new Uint8Array(src.length);
    for(let i=0;i<src.length;i++)bytes[i]=src.charCodeAt(i);
  }
  $('buffer').remove();
  $('state').textContent='正在展开建筑、坡屋面与地形';
  const src=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const raw=await new Response(src).arrayBuffer();
  if(raw.byteLength!==meta.bytes)throw new Error('场景文件不完整，请重新解压。');
  $('state').textContent='正在校准视点';
  renderer=new Renderer(canvas,raw,meta);surface=new Surface(renderer.groups);
  lifts=new LiftBank(meta.lifts,surface);
  bind();setCamera('All');renderer.draw(camera);dirty=false;
  if(renderer.gl.getError()!==renderer.gl.NO_ERROR)throw new Error('设备无法完成首帧，请更换硬件加速环境。');
  $('wait').hidden=true;$('ui').hidden=false;
  drawMap=innerWidth>650&&innerHeight>500;setTitle('两区与庄里山');drawMini();
  const follow=()=>openCatalogueDestination(catalogueDestination(location.hash,meta));
  window.addEventListener('hashchange',follow);
  if(location.hash)follow();
  else toast(navigator.maxTouchPoints?'单指旋转，双指缩放，轻点地点定位':'拖动旋转 · 滚轮缩放 · 空格开始漫游');
  document.documentElement.dataset.ready='yes';
}
init().catch(e=>{
  $('state').textContent=e.message||String(e);
  document.documentElement.dataset.ready='error';console.error(e);
});
