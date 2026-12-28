// Campus and library tour. Keep the solver off the main thread. The map
// only selects points; the fine support grid always determines passage.
function walkGuide() {
 const sheet=$('routeSheet'), start=$('origin'), end=$('destination'), go=$('depart'),save=$('saveRoute');
 const canvas=$('chart'), ctx=canvas.getContext('2d'), info=$('routeStatus');
 const bar=$('journey'), pauseButton=$('pause'), progress=bar.querySelector('progress');
 const storey=$('storey');
 let floorIndex=-1;
 function layer(k){
   floorIndex=k;
   storey.value=String(k)
 }
 const base=new Image(), {x,y,w,h,pitch}=field;
 const groundAt=([u,v])=>[x+u*pitch,y+v*pitch];
 const gridAt=p=>[Math.round((p.x-x)/pitch),Math.round((p.y-y)/pitch)];
 const centre=[(w-1)/2,(h-1)/2];
 const distance=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1]);
 const find=k=>points.find(p=>p.id===k);
 const readingStop=id=>rooms?.list.find(p=>p.id===id);
 const codes=new Map();
 let zoom=1, focus=centre, width=1, height=1, drag=null;
 let route=null, endpoints=[], serial=0, worker=null, path=null;
 let busy=false, speed=1, current=null, pin=null;
 const xy=([a,b])=>[width*.5+(a-focus[0])*zoom,height*.5-(b-focus[1])*zoom];
 const uv=([a,b])=>[focus[0]+(a-width*.5)/zoom,focus[1]-(b-height*.5)/zoom];
 function fit(all){
   layer(!all&&section?.[Number(cursor.value)]?.[4]?rooms.level(section[Number(cursor.value)][2]):-1);
   const bounds=all||!endpoints.length?[[0,0],[w-1,h-1]]:(route?.path||endpoints);
   const a=bounds.map(p=>p[0]),b=bounds.map(p=>p[1]);
   const x0=Math.min(...a),y0=Math.min(...b),x1=Math.max(...a),y1=Math.max(...b);
   focus=[(x0+x1)*.5,(y0+y1)*.5];
   zoom=Math.min((width-60)/Math.max(220,x1-x0),(height-92)/Math.max(155,y1-y0),2);
   focus[1]-=13/zoom;
   drawMap()
 }
 function adjust(f,p=[width*.5,height*.5]){
   const before=uv(p);
   zoom=clamp(zoom*f,Math.min(width/w,height/h)*.62,5.4);
   focus=add(focus,sub(before,uv(p)));drawMap()
 }
 function drawMap(){
   if(!sheet.open||!base.naturalWidth)return;
   ctx.clearRect(0,0,width,height);
   ctx.drawImage(base,...xy([-.5,h-.5]),w*zoom,h*zoom);
   const onFloor=floorIndex>=0;
   const locate=([a,b])=>xy([(a-x)/pitch,(b-y)/pitch]);
   if(onFloor)rooms.draw(ctx,locate,zoom/pitch,floorIndex)
   ctx.lineJoin='round';ctx.lineCap='round';
   if(route){
     // An inactive flight must not read as a route across an open void.
     const striped=onFloor&&route.legs;
     function stroke(muted){
       ctx.beginPath();
       let connected=false;
       for(let i=1;i<route.path.length;i++){
         const leg=route.legs?.[i-1];
         const other=!!(striped&&leg&&rooms.level(rooms.ground(leg))!==floorIndex);
         if(other!==muted){connected=false;continue}
         if(!connected)ctx.moveTo(...xy(route.path[i-1]));
         ctx.lineTo(...xy(route.path[i]));connected=true
       }
       if(muted)ctx.setLineDash([4,6]);
       ctx.lineWidth=muted?4:7;ctx.strokeStyle=muted?'#fffdf5aa':'#fff9ec';ctx.stroke();
       ctx.lineWidth=muted?2:3.7;ctx.strokeStyle=muted?'#514840a8':'#ab4926';ctx.stroke();
       if(muted)ctx.setLineDash([])
     }
     if(striped)stroke(true);
     stroke(false)
   }
   // Declutter labels near selected points, the distance scale and tools.
   const reserved=endpoints.map(p=>{const [a,b]=xy(p);return [a-18,b-18,a+18,b+18]});
   ctx.font='600 12px system-ui,sans-serif';ctx.textBaseline='middle';ctx.textAlign='center';
   ctx.fillStyle='#173b34';ctx.strokeStyle='#fffdf4ed';ctx.lineWidth=3;
   for(const p of points.slice(1,19)){
     if(p.id==='du'&&onFloor)continue;
     if(!p.short&&zoom<.15)continue;
     const [u,v]=xy([(p.centre[0]-x)/pitch,(p.centre[1]-y)/pitch]);
     const label=({'name':'南门','main':'二源广场','du':'杜厦图书馆','entry':'南大站',
       'xing':'星云楼','jw':'敬文','parcel':'菜根潭','weather':'观测平台','lg':'北区教学楼'})[p.id]||p.short||p.name;
     const r=ctx.measureText(label).width*.5+7;
     if(u<r||u>width-r||v<19||v>height-53||(v<60&&(u<122||rooms&&u>width-121)))continue;
     if(reserved.some(([a,b,c,d])=>a<u+r&&c>u-r&&b<v+12&&d>v-12))continue;
     reserved.push([u-r,v-12,u+r,v+12]);
     ctx.strokeText(label,u,v);ctx.fillText(label,u,v)
   }
   if(section&&Number(cursor.value)>0&&Number(cursor.value)<section.length-1){
     const [a,b]=section[Number(cursor.value)];
     ctx.beginPath();ctx.arc(...xy([(a-x)/pitch,(b-y)/pitch]),5,0,Math.PI*2);
     ctx.fillStyle='#163f37';ctx.fill();ctx.stroke()
   }
   endpoints.forEach((p,i)=>{
     const [a,b]=xy(p);
     ctx.beginPath();ctx.arc(a,b,13,0,Math.PI*2);
     ctx.fillStyle=i?'#a74320':'#153f37';ctx.fill();ctx.stroke();
     ctx.fillStyle='#fff';ctx.fillText(i?'终':'起',a,b)
   });
   const size=[1,2,5,10,20,50,100,200,500,1000].filter(z=>z*zoom/pitch<74).at(-1)||1;
   const bar=size*zoom/pitch;
   ctx.fillStyle='#fffdf2e8';ctx.fillRect(9,9,bar+53,35);
   ctx.fillStyle='#163f37';ctx.fillText('N',24,34);
   ctx.beginPath();ctx.moveTo(24,12);ctx.lineTo(29,26);ctx.lineTo(24,24);ctx.lineTo(19,26);ctx.fill();
   ctx.fillText(size+' m',44+bar/2,21);ctx.fillRect(44,33,bar,2);
   ctx.fillRect(44,28,1,6);ctx.fillRect(43+bar,28,1,6)
 }
 function reshape(){
   if(!sheet.open)return;
   width=canvas.clientWidth;height=canvas.clientHeight;
   if(width<80||height<100)return;
   const s=Math.min(devicePixelRatio||1,2);
   canvas.width=width*s;canvas.height=height*s;
   ctx.setTransform(s,0,0,s,0,0);fit(!route)
 }
 new ResizeObserver(reshape).observe(canvas);
 const local=e=>{const r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]};
 canvas.onpointerdown=e=>{
   if(drag)return;
   canvas.setPointerCapture(e.pointerId);
   drag={id:e.pointerId,first:local(e),focus,pan:false}
 };
 canvas.onpointermove=e=>{
   if(drag?.id!==e.pointerId)return;
   const p=local(e);
   if(!drag.pan&&distance(p,drag.first)<4)return;
   drag.pan=true;
   const [a,b]=sub(p,drag.first);
   focus=[clamp(drag.focus[0]-a/zoom,0,w),clamp(drag.focus[1]+b/zoom,0,h)];drawMap()
 };
 canvas.onlostpointercapture=canvas.onpointercancel=()=>{drag=null};
 canvas.onpointerup=e=>{
   if(drag?.id!==e.pointerId)return;
   const click=!drag.pan;drag=null;
   if(!click||!ground||busy)return;
   const [u,v]=uv(local(e));
   const q=groundAt([u,v]);
   const indoors=floorIndex>=0?rooms.pin(...q,floorIndex):null;
   const point=indoors===null?nearest(...q):indoors;
   if(!point||distance(q,[point.x,point.y])>22){
     const text=info.textContent,seq=serial;
     info.textContent='请点选附近可走的地面。当前终点未变。';
     setTimeout(()=>{if(serial===seq&&info.textContent.startsWith('请点选'))info.textContent=text},2300);
     return
   }
   pin=point;
   if(start.value==='pin'){start.value='name'}
   options(start,start.value);options(end,'pin');plan()
 };
 canvas.onwheel=e=>{e.preventDefault();adjust(Math.exp(-clamp(e.deltaY,-170,170)*.003),local(e))};
 $('closer').onclick=()=>adjust(1.68);$('away').onclick=()=>adjust(.59);
 $('whole').onclick=()=>fit(true);$('fitWalk').onclick=()=>fit(false);
 // Sample the same supported positions as the camera, at equal horizontal
 // intervals. The graph is in the local vertical datum, not sea level.
 const cursor=$('chainage'),profile=$('profile'),caption=$('spotHeight');
 let section=null;
 function resetGraph(){section=null;profile.hidden=true;cursor.value=0}
 function explore(){
   if(!section)return;
   const k=Number(cursor.value);
   const [east,north,z,d]=section[k];
   $('vertical').setAttribute('x1',100*k/(section.length-1));
   $('vertical').setAttribute('x2',100*k/(section.length-1));
   layer(section[k][4]?rooms.level(z):-1);
   const floor=section[k][4]?'杜厦 '+(rooms.level(z)+1)+'F · ':'';
   caption.textContent=floor+Math.round(d)+' m  ·  Z '+z.toFixed(1)+' m';
   cursor.setAttribute('aria-valuetext','沿线 '+Math.round(d)+' 米，相对高程 '+z.toFixed(1)+' 米');
   const [a,b]=xy([(east-x)/pitch,(north-y)/pitch]);
   if(a<10||b<10||a>width-10||b>height-46)focus=[(east-x)/pitch,(north-y)/pitch];
   drawMap()
 }
 cursor.oninput=explore;
 function plot(){
   const {total,coords}=route, n=clamp(Math.ceil(total/.37),96,8192);
   section=[];
   let k=0,low=Infinity,high=-Infinity;
   for(let i=1,offset=0;i<coords.length;i++){
     const a=coords[i-1],b=coords[i],len=distance(a,b);
     if(len===0)continue;
     for(;k<=n&&total*k/n<=offset+len+1e-7;k++){
       const d=total*k/n,f=clamp((d-offset)/len,0,1);
       const p=add(a,mul(sub(b,a),f)),leg=route.legs?.[i-1];
       const z=leg?rooms.height(leg,...p):footing(...p);
       if(z===null){resetGraph();return}
       section.push([...p,z,d,!!leg]);low=Math.min(low,z);high=Math.max(high,z)
     }
     offset+=len
   }
   if(k!==n+1){resetGraph();return}
   const step=Math.max(1.5,high-low);
   const curve=section.map((q,i)=>(100*i/n).toFixed(3)+' '+(32-25*(q[2]-low)/step).toFixed(2)).join(' L');
   const d='M'+curve;
   $('outline').setAttribute('d',d);
   $('fillSlope').setAttribute('d',d+' L100 38 L0 38 Z');
   $('spanHeight').textContent='Z '+low.toFixed(1)+' 至 '+high.toFixed(1)+' m';
   cursor.max=n;profile.hidden=false;cursor.value=Math.floor(n/2);explore()
 }
 function options(s,val){
   s.replaceChildren();
   if(current)s.add(new Option('当前站位','here'));
   if(pin)s.add(new Option('地图选点','pin'));
   const stops=document.createElement('optgroup');
   stops.label='校园 · 室外';
   for(const p of points.slice(1))stops.append(new Option(p.name,p.id));
   rooms?.addSites(s);s.append(stops);
   s.value=val
 }
 const site=id=>id==='here'?current:id==='pin'?pin:readingStop(id)?rooms.place(readingStop(id)):codes.get(id);
 const label=id=>id==='here'?'原站位':id==='pin'?'地图选点':readingStop(id)?'杜厦 · '+readingStop(id).name:find(id).name;
 function plan(){
   route=null;go.disabled=save.disabled=true;endpoints=[];resetGraph();
   const id=++serial, from=site(start.value), to=site(end.value);
   if(busy||!worker)return;
   if(!from||!to){info.textContent='无可用站位，请更改地点。';drawMap();return}
   endpoints=[gridAt(from),gridAt(to)];fit(false);
   if(!distance(...endpoints)&&!from.room&&!to.room){
     info.textContent='起点和终点在同一个位置。';return
   }
   info.textContent='正在寻找可走的路线…';
   const a=from.room?rooms.gate.outdoor:endpoints[0];
   const b=to.room?rooms.gate.outdoor:endpoints[1];
   if(!distance(a,b)){result({data:{id,path:[a]}});return}
   worker.postMessage({id,start:a,goal:b})
 }
 async function result({data}){
   const stale=()=>data.id==null||serial!==data.id||!sheet.open;
   if(stale())return;
   if(data.error){info.textContent='没有找到连续的步行路线，请更换地点。';return}
   const from=site(start.value),to=site(end.value),road=data.path.map(groundAt);
   if(start.value==='here'&&!from.room)road.unshift([from.x,from.y]);
   if(end.value==='here'&&!to.room)road.push([to.x,to.y]);
   let coords=road,legs=null;
   if(from.room||to.room){
     try{
       const path=await rooms.join(from,to,road,stale);
       if(stale()||!path)return;
       ({coords,legs}=path)
     }catch(e){
       if(!stale())info.textContent='未能连通杜厦楼层，请换一个站点。';
       return
     }
   }
   let total=0;
   for(let i=1;i<coords.length;i++)total+=distance(coords[i-1],coords[i]);
   if(total<.1){info.textContent='请选择更远的地点。';return}
   const line=coords.map(([a,b])=>[(a-x)/pitch,(b-y)/pitch]);
   route={from,to,coords,total,legs,path:line,goal:end.value,source:start.value};
   const m=Math.floor(total/1.42/60),s=Math.floor(total/1.42)%60;
   info.textContent='约 '+Math.round(total)+' m　·　步行 '+(m?m+' 分 ':'')+(s?s+' 秒':'');
   fit(false);plot();go.disabled=save.disabled=false
 }
 function stopWorker(){serial++;worker?.terminate();worker=null;drag=null}
 function failure(){
   stopWorker();go.disabled=save.disabled=true;busy=false;
   info.textContent='步行图不可用，请返回沙盘手动行走。'
 }
 async function open(){
   if(!draw||$('foot').disabled||busy||sheet.open)return;
   stop();pause();release();stopWorker();busy=true;
   route=null;endpoints=[];pin=null;go.disabled=save.disabled=true;resetGraph();
   current=walking?{x:state.x,y:state.y,z:state.z,azimuth:state.azimuth,tilt:state.tilt,room:rooms?.current}:null;
   const first=current?'here':active==='all'?'name':active;
   options(start,first);options(end,active==='du'?'lake':'du');
   info.textContent='正在读取步行图…';sheet.showModal();reshape();
   try{
     if(!base.src)base.src='data:image/png;base64,'+A.paths.pixels;
     await Promise.all([unroll(),base.decode()]);
     if(!sheet.open)return;
     reshape();codes.clear();for(const p of points)codes.set(p.id,arrivalAt(p));
     const bytes=Uint8Array.from(atob(A.paths.costs),c=>c.charCodeAt(0));
     const gzip=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
     const fee=new Uint8Array(await new Response(gzip).arrayBuffer());
     if(!sheet.open)return;
     const url=URL.createObjectURL(new Blob([$('solver').textContent],{type:'text/javascript'}));
     try{worker=new Worker(url)}finally{URL.revokeObjectURL(url)}
     worker.onmessage=result;worker.onerror=failure;
     worker.postMessage({w,h,ground,fee},[fee.buffer]);
     busy=false;plan()
   }catch(e){failure();console.warn(e)}finally{busy=false}
 }
 if(rooms){
   for(const k of rooms.levels.keys())storey.add(new Option('杜厦 · '+(k+1)+'F',k));
   storey.hidden=false;
   storey.onchange=()=>{
     layer(Number(storey.value));
     if(floorIndex>=0){
       focus=[(rooms.centre[0]-x)/pitch,(rooms.centre[1]-y)/pitch];
       zoom=clamp(Math.min((width-18)/165,(height-38)/150)*pitch,.51,5.4);
       focus[1]-=9/zoom
     }
     drawMap()
   };
   const visit=$('insideGo');visit.hidden=false;
   visit.onclick=()=>{
     end.value=start.value==='dx-4'?'dx-9':'dx-4';plan()
   }
 }
 $('navigate').onclick=open;$('navigate').hidden=false;
 $('dismiss').onclick=()=>sheet.close();
 sheet.addEventListener('close',stopWorker);
 start.onchange=end.onchange=plan;
 $('reverse').onclick=()=>{const s=start.value;start.value=end.value;end.value=s;plan()};
 function status(){
   progress.value=clamp(path.done/path.total,0,1);
   const rest=Math.ceil(Math.max(0,path.total-path.done));
   if(rest!==path.shown){
     path.shown=rest;
     $('remaining').textContent='余 '+rest+' m · '+label(path.goal);
     $('remaining').title=label(path.goal)
   }
 }
 function pause(){
   if(path){path.still=true;path.time=0;pauseButton.textContent='继续'}
 }
 function cancel(){path=null;bar.hidden=true}
 function toggle(){
   if(!path)return false;
   if(path.still){path.still=false;path.time=0;pauseButton.textContent='暂停';request()}
   else pause();
   return true
 }
 function look(){if(path)path.until=performance.now()+2200}
 function bearing(span){
   let here=[state.x,state.y],next=here;
   for(let i=path.index;i<path.coords.length;i++){
     next=path.coords[i];const len=distance(here,next);
     if(len>=span){next=add(here,mul(sub(next,here),span/len));break}
     span-=len;here=next
   }
   return Math.atan2(next[0]-state.x,next[1]-state.y)/tau
 }
 function travel(now){
   if(!path||path.still||sheet.open)return false;
   const dt=path.time?clamp((now-path.time)*.001,0,.135):1/60;
   path.time=now;
   let budget=dt*1.42*speed;
   while(budget>1e-7&&path.index<path.coords.length){
     const [dx,dy]=sub(path.coords[path.index],[state.x,state.y]),len=Math.hypot(dx,dy);
     if(len<1e-7){path.index++;continue}
     const d=Math.min(budget,len),a=d*dx/len,b=d*dy/len;
     const toX=state.x+a,toY=state.y+b;
     advance(a,b,path.legs?.[path.index-1]??null);
     if(Math.abs(state.x-toX)+Math.abs(state.y-toY)>1e-6){
       cancel();say('前方支承面发生变化，已停在可走的地面。');return true
     }
     path.done+=d;budget-=d;if(d===len)path.index++
   }
   status();
   const arrival=path.index===path.coords.length;
   if(arrival&&!path.marked){
     path.marked=true;
     if(find(path.goal))mark(path.goal);
     else if(readingStop(path.goal))mark('du')
   }
   if(now>path.until){
     const az=arrival?path.to.azimuth??state.azimuth:bearing(4.2+speed*.46);
     const tilt=arrival?path.to.tilt??state.tilt:1.68;
     const angle=wrap(az-state.azimuth+180)-180;
     const ease=1-Math.exp(-dt*(arrival?3.8:4.5));
     state.azimuth=wrap(state.azimuth+clamp(angle*ease,-dt*105,dt*105));
     state.tilt+=(tilt-state.tilt)*ease;
     if(arrival&&(Math.abs(angle)>.3||Math.abs(tilt-state.tilt)>.1))return true
   }
   if(arrival){
     say('已到达'+label(path.goal)+'附近 · 本段 '+Math.round(path.done)+' m');cancel()
   }
   return true
 }
 // Record every original corner, with enough intermediate samples to track
 // small changes in ground height. Speed-up while previewing is display only.
 save.onclick=()=>{
   if(!route||save.disabled)return;
   const {coords,source,goal,to,total}=route;
   const floor=[];
   function sample([a,b],index){
     const leg=route.legs?.[index];
     const z=leg?rooms.height(leg,a,b):footing(a,b);
     if(z===null)return false;
     floor.push([a,b,z]);return true
   }
   let ok=sample(coords[0],0);
   for(let i=1;ok&&i<coords.length;i++){
     const a=coords[i-1],b=coords[i],n=Math.ceil(distance(a,b)/.16);
     for(let j=1;j<=n;j++){
       if(!sample(j===n?b:add(a,mul(sub(b,a),j/n)),i-1)){ok=false;break}
     }
   }
   if(!ok||floor.length<2||floor.length>50000||total>6000){
     info.textContent='请选择较短的路线或换一个落脚点。';return
   }
   const target=Number.isFinite(to.azimuth)&&Number.isFinite(to.tilt)?[to.azimuth,to.tilt]:null;
   const payload={
     format:'NJU-3D/Xianlin/Walk-1',coordinates:'EPSG:32650/n1985941955/ENU-m',
     model:A.sha256,frame:A.frame,pixels:[C.width,C.height],
     fov_y_deg:C.width/C.height<.8?79:63,eye_m:1.64,metres:total,
     source,goal,target,floor
   };
   downloadJSON(payload,'Xianlin-Walk-'+source+'-'+goal+'.json')
 };
 go.onclick=()=>{
   if(!route||go.disabled)return;
   if(!walking)firstPerson();
   sheet.close();release();
   if(find(route.source))mark(route.source);
   else if(readingStop(route.source))mark('du');
   path={...route,done:0,index:1,time:0,until:0};
   if(route.source!=='here'){
     const {x,y,z,room}=route.from;
     rooms?.set(room);Object.assign(state,{x,y,z});metres=0
   }
   state.azimuth=wrap(bearing(4.2));state.tilt=1.68;
   bar.hidden=false;pauseButton.textContent='暂停';status();
   C.focus({preventScroll:true});request()
 };
 pauseButton.onclick=toggle;$('endWalk').onclick=cancel;
 $('pace').onclick=()=>{speed=speed>=8?1:speed*2;$('pace').textContent=speed+'×'};
 document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
 return {travel,look,toggle,pause,cancel}
}
guide=walkGuide();
