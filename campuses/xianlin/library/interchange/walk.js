// The browser needs a user-selected model for 3D. The floor sheets, controls
// and this small geometry-derived index are local to the same release.
function libraryWalk(){
 const info=A.walk,{stops,offset}=info;
 const az=A.angle*D,cs=Math.cos(az),sn=Math.sin(az);
 const ctx=$('radar').getContext('2d'),held=new Set(),arrows=[...$('directions').children];
 let grid=null,walking=false,position,ground,current=0;
 let chart,datum=null,turn=null;
 let timer=0,last=0,planId=0,route=null,paused=false,measuring=false,settling=false;
 const active=()=>walking;
 const driving=()=>!!route&&!paused;
 const moving=()=>walking&&(held.size>0||driving()||!!turn);
 const slot=document.createElement('option');slot.value='walk';
 slot.textContent='步行中 · 选机位可切换';slot.disabled=true;
 $('pose').add(slot);
 const level=z=>A.pages.reduce((a,b)=>Math.abs(z-a.z)<=Math.abs(z-b.z)?a:b).floor;
 const bearing=b=>b*D-az;
 const span=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
 const goal=()=>stops[Number($('goal').value)];
 const label=k=>k===0?'南阶 · 室外起点':k<13?stops[k].label:'五层 · 第 '+(k-12)+' 处梯厅';
 for(let i=0;i<stops.length;i++){
    const storey=1+Math.floor(stops[i].at/(info.width*info.height));
    $('goal').add(new Option(i?storey+'F　'+label(i):label(0),i));
 }
 const status=s=>text('report',s);
 function hint(){
   show('brake',!!route);
   text('brake',paused?'继续带路':'暂停带路');
   text('follow',route?(paused?'继续带路':'暂停带路'):measuring?'停止计算':'带我走过去');
   draw();
 }
 function halt(){
   planId++;route=null;turn=null;paused=false;measuring=false;hint();
 }
 function keycaps(){
   for(const b of arrows)set(b,held.has(b.dataset.key));
 }
 function blur(){
   held.clear();keycaps();
   if(route&&!paused)pause();
 }
 function close(){
   if(!walking)return;
   walking=false;
   if(timer)cancelAnimationFrame(timer);
   timer=0;held.clear();halt();keycaps();
   show('trip',false);show('pedestrian',false);
   show('worldtools',three);show('streetHint',three);
   set($('three'),three);set($('walk'),false);
   touch=false;
 }
 function focusWorld(){
   canvas.focus({preventScroll:true});
 }
 function site(k){
   halt();held.clear();keycaps();
   position=grid.point(stops[k].at);
   ground=grid.metres(position)[2];
   pose.yaw=bearing(stops[k].bearing);
   pose.pitch=k===0?.215:0;
   current=k;
   status('当前位置　'+label(k));
   focusWorld();sync(0);draw();
 }
 function open(){
   if(walking)return;
   grid=grid||aisleGrid(info);
   scene='walk';walking=true;settling=false;
   set($('three'),false);set($('walk'),true);
   show('pedestrian',true);show('trip',true);
   show('streetHint',false);show('worldtools',false);
   $('pose').value='walk';
   upper=42;
   pose={eye:[0,0,0],yaw:0,pitch:0,zoom:Math.min(1.12,.96+.16*canvas.clientWidth/canvas.clientHeight),
         roll:0,offset:[0,0],orbit:false,radius:1};
   site(current);
   $('goal').value=String(current===0?3:0);
 }
 function sync(dt){
   const [x,y,z]=grid.metres(position);
   // Dampen discrete risers without allowing the eye to leave the height
   // interval tested for this cell, even during a long frame on a slow GPU.
   ground=limit(ground+(z-ground)*(1-Math.exp(-dt*10)),z-.108,z+.108);
   settling=Math.abs(ground-z)>.001;
   pose.eye=toGL([cs*x-sn*y+offset[0],sn*x+cs*y+offset[1],ground+1.64]);
   const k=level(z);
   if(floor.floor!==k)go(k);
   const stair=y<-17.5&&x>-18.35&&x<15;
   const label=stair?'南阶':Math.abs(floor.z-z)>.22?'梯段':k+'F';
   text('badge',label+'　'+sign(ground)+' m');
 }
 function locate(){
   if(!walking)return;
   const [left,top,w,h]=A.range,[x,y,z]=grid.metres(position);
   const r=180,s=11;
   ctx.clearRect(0,0,360,360);
   ctx.save();ctx.translate(r,r);
   if($('map').complete&&$('map').naturalWidth){
     ctx.globalAlpha=.83;
     ctx.drawImage($('map'),(left-x)*s,(y-top)*s,w*s,h*s);
     ctx.globalAlpha=1;
   }
   if(datum!==floor.z){
     datum=floor.z;chart=grid.diagram(datum);
   }
   ctx.globalAlpha=.62;
   ctx.drawImage(chart,(left-x)*s,(y-top)*s,w*s,h*s);
   ctx.globalAlpha=1;
   if(route){
     ctx.beginPath();ctx.moveTo(0,0);
     for(let i=route.j;i<route.path.length;i++){
       const [u,v,a]=grid.metres(route.path[i]);
       if(Math.abs(a-z)>2.4)break;
       ctx.lineTo((u-x)*s,(y-v)*s);
     }
     ctx.lineCap='round';ctx.strokeStyle='#fafaf1';ctx.lineWidth=12;ctx.stroke();
     ctx.strokeStyle='#ac4224';ctx.lineWidth=6;ctx.stroke();
   }
   ctx.rotate(pose.yaw+az);
   ctx.beginPath();ctx.moveTo(0,-25);ctx.lineTo(17,19);ctx.lineTo(0,13);ctx.lineTo(-17,19);ctx.closePath();
   ctx.fillStyle='#0b6456';ctx.strokeStyle='#fffdf3';ctx.lineWidth=5;ctx.stroke();ctx.fill();
   ctx.restore();
   ctx.save();
   ctx.fillStyle='#fffdf2ea';ctx.fillRect(116,278,128,44);
   ctx.fillStyle='#153e36';ctx.fillRect(125,287,110,4);
   ctx.font='bold 22px sans-serif';ctx.textAlign='center';ctx.fillText('10 m',180,315);
   ctx.restore();
 }
 function pause(){
   if(!route)return;
   paused=!paused;
   status((paused?'已停下　':'前往　')+route.name);
   hint();
   if(!paused)wake();
 }
 function manual(){
   if(route||measuring){halt();status('已切换至自由步行')}
 }
 function steer(key){
   manual();turn=null;
   if('wasd'.includes(key))status('自由步行');
   held.add(key);keycaps();wake();
 }
 function release(k){held.delete(k);keycaps()}
 function key(e){
   if(!walking)return false;
   const k=e.key.toLowerCase();
   if(['w','a','s','d','arrowleft','arrowright','arrowup','arrowdown'].includes(k)){
     if(!e.repeat)steer(k);
   }else if(e.key==='Shift'){
     held.add('shift');wake();
   }else if(e.key==='Escape'){
     if(!e.repeat)choose('all');
   }else if(e.key===' '){
     if(!e.repeat)pause();
   }else return false;
   e.preventDefault();return true;
 }
 function look(){
   if(walking&&driving())pause();
   turn=null;
 }
 function free(dt){
   const axis=(a,b)=>Number(held.has(a))-Number(held.has(b));
   pose.yaw+=axis('arrowright','arrowleft')*dt*1.59;
   pose.pitch=limit(pose.pitch+axis('arrowup','arrowdown')*dt*1.13,-1.43,1.43);
   const f=axis('w','s'),d=axis('d','a'),angle=pose.yaw+az;
   if(!f&&!d)return;
   const speed=held.has('shift')?2.63:1.36;
   const distance=dt*speed/(grid.step*Math.hypot(f,d));
   const u=distance*(f*Math.sin(angle)+d*Math.cos(angle));
   const v=distance*(f*Math.cos(angle)-d*Math.sin(angle));
   position=grid.slide(position,u,v);
 }
 async function follow(){
   if(route){pause();focusWorld();return}
   if(measuring){manual();return}
   turn=null;
   const token=++planId,dest=goal();
   held.clear();keycaps();measuring=true;
   status('正在查找连续的地面与楼梯…');hint();focusWorld();
   try{
     const path=await grid.plan(position,dest.at,()=>token!==planId);
     if(!path||token!==planId)return;
     measuring=false;
     if(path.length===1){status('已在目的地');hint();return}
     const distance=path.slice(1).reduce((sum,p,i)=>sum+span(p,path[i])*grid.step,0);
     route={path,j:1,distance,name:dest.label,bearing:dest.bearing};
     status('前往　'+dest.label);hint();wake();
   }catch(e){
     if(token===planId){halt();status(e.message)}
   }
 }
 function travel(dt){
   let amount=(held.has('shift')?2.48:1.32)*dt/grid.step;
   const {path}=route;
   while(amount>0&&route.j<path.length){
     const q=path[route.j],d=span(position,q);
     const k=d?Math.min(amount/d,1):1;
     const u=position.x+(q.x-position.x)*k,v=position.y+(q.y-position.y)*k;
     const next=grid.trace(position,u,v);
     if(!next||(k===1&&next.at!==q.at)){
       halt();status('前方有遮挡，请改变方向');return;
     }
     position=next;amount-=d*k;route.distance-=d*k*grid.step;
     if(k===1)route.j++;
     else break;
   }
   let i=route.j;
   if(i===path.length){
     const end=route;current=Number($('goal').value);
     halt();status('已到达　'+end.name);
     turn={yaw:bearing(end.bearing),pitch:current===0?.215:0};return;
   }
   let u=position.x,v=position.y,remaining=1.65/grid.step,z=grid.metres(position)[2],look=z;
   while(remaining>0&&i<path.length){
     const q=path[i++],r=Math.hypot(q.x-u,q.y-v);
     const mix=r?Math.min(1,remaining/r):1;
     u+=(q.x-u)*mix;v+=(q.y-v)*mix;
     look+=(grid.metres(q)[2]-look)*mix;
     remaining-=r;
   }
   const alpha=1-Math.exp(-dt*6.1);
   const delta=Math.atan2(u-position.x,v-position.y)-az-pose.yaw;
   pose.yaw+=alpha*Math.atan2(Math.sin(delta),Math.cos(delta));
   pose.pitch+=alpha*(limit((look-z)*.34-.047,-.32,.22)-pose.pitch);
   text('brake','暂停　'+Math.ceil(Math.max(0,route.distance))+' m');
 }
 function tick(t){
   timer=0;
   if(!walking)return;
   const dt=limit((t-last)*.001,0,.121);last=t;
   if(driving())travel(dt);
   else if(turn){
     const d=turn.yaw-pose.yaw,k=1-Math.exp(-4.6*dt);
     const angle=Math.atan2(Math.sin(d),Math.cos(d)),pitch=turn.pitch-pose.pitch;
     pose.yaw+=angle*k;pose.pitch+=pitch*k;
     if(Math.abs(angle)+Math.abs(pitch)<.002)turn=null;
   }else if(held.size)free(dt);
   sync(dt);draw();
   if(moving()||settling)timer=requestAnimationFrame(tick);
 }
 function wake(){
   if(!timer){last=performance.now();timer=requestAnimationFrame(tick)}
 }
 function interrupt(){
   if(walking){blur();draw()}
 }
 document.addEventListener('keyup',e=>{if(walking)release(e.key.toLowerCase())});
 window.addEventListener('blur',interrupt);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)interrupt()});
 for(const b of arrows){
   b.onpointerdown=e=>{
     e.preventDefault();b.setPointerCapture(e.pointerId);
     focusWorld();steer(b.dataset.key);
   };
   b.onlostpointercapture=()=>release(b.dataset.key);
   b.onclick=e=>{if(!e.detail){steer(b.dataset.key);setTimeout(()=>release(b.dataset.key),225)}};
 }
 $('map').addEventListener('load',()=>{if(walking)locate()});
 $('walk').onclick=()=>walking?choose('all'):enter('walk');
 $('stopWalk').onclick=()=>choose('all');
 $('jumpTo').onclick=()=>site(Number($('goal').value));
 $('follow').onclick=follow;
 $('goal').onchange=manual;
 $('brake').onclick=()=>{pause();focusWorld()};
 show('walk',true);show('onFootNotes',true);
 return {active,moving,open,close,key,look,locate};
}
pedestrian=libraryWalk();
