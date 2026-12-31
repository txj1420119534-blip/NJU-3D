'use strict';
// There is no fetch, storage or external script. All keys are looked up in
// the local catalogue. In particular a fragment is never used as a file name.
(()=>{
const $=id=>document.getElementById(id);
const D=JSON.parse($('index').textContent);
const {places,assets,chapters,pictures}=D;
const tabs=[...document.querySelectorAll('#tabs button')];
const num=n=>String(n).padStart(2,'0');
const step=(n,by,size)=>(n+size+by)%size;
const clamp=(x,a,b)=>Math.min(b,Math.max(x,a));
const format=new Intl.NumberFormat('zh-CN');
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const match=(str,q)=>str.toLowerCase().includes(q.trim().toLowerCase());
const kind={gate:'校门',landmark:'公共建筑',landscape:'景观与山林',research:'科研',
  residence:'生活园区',service:'服务与餐饮',sport:'体育',transit:'交通',water:'水系'};
const grade={drawing:'图纸定位',aerial:'影像估计',provisional:'暂定位置'};
const relation={primary:'查看分栋',host:'查看所在建筑',nearby:'查看邻近建筑'};
const planes={iso:'轴测',face:'立面',plan:'平面',cross:'横剖',long:'纵剖'};
const sx='http://www.w3.org/2000/svg';
const scene=key=>'Suzhou.html#'+key;
function set(node,attrs){
  for(const [key,value] of Object.entries(attrs)){
    if(value===null)node.removeAttribute(key);
    else node.setAttribute(key,value);
  }
  return node;
}
function svg(parent,tag,attrs={}){
  const node=document.createElementNS(sx,tag);
  parent.append(node);
  return set(node,attrs);
}
function make(parent,tag,text,cls){
  const el=document.createElement(tag);
  if(text!=null)el.textContent=text;
  if(cls)el.className=cls;
  parent.append(el);
  return el;
}
function action(parent,text,fn,cls){
  const el=make(parent,'button',text,cls);
  el.onclick=fn;
  return el;
}
function current(el,value){
  set(el,{'aria-current':value?'true':null});
}
function fields(parent,rows){
  parent.replaceChildren();
  for(const [label,value] of rows){
    const row=make(parent,'div');
    make(row,'dt',label);
    make(row,'dd',value);
  }
}
function showPhoto(btn,img,url,title){
  $(btn).disabled=!url;
  $(img).alt=url?title:'此图还在校对中';
  if(url)$(img).src=url;
  else $(img).removeAttribute('src');
  $(btn).setAttribute('aria-label','放大查看　'+title);
}
function trackIntoView(node){
  // Scroll only the list, never the document around it.
  const list=node.parentElement, a=node.getBoundingClientRect(), b=list.getBoundingClientRect();
  if(!b.width||!b.height)return;
  if(a.top<b.top || a.bottom>b.bottom)list.scrollTop+=(a.top+a.bottom-b.top-b.bottom)*.5;
  if(a.left<b.left || a.right>b.right)list.scrollLeft+=(a.left+a.right-b.left-b.right)*.5;
}
function choices(parent,pick){
  for(const node of parent.children){
    const active=node===pick;
    current(node,active);
    if(active)trackIntoView(node);
  }
}
function buttonRow(parent,first,name,last,fn){
  const btn=action(parent,null,fn,'choice');
  make(btn,'small',first);
  make(btn,'span',name);
  make(btn,'small',last);
  return btn;
}

let section='',placeIndex=7,pictureIndex=0,assetIndex=assets.findIndex(a=>a.key==='nanyong');
let angleIndex=0,chapterIndex=0;
const walks=D.guide?new CampusPaths(D.guide):null;
const inside=D.indoor?new FloorReader(D,()=>remember()):null;
$('insideTab').hidden=!inside;
if(D.north)$('moreJourneys').textContent='天枢楼和文正楼另有四条同层路线和三条楼梯路线。';
const openInside=()=>sectionTo('inside');
const measure=new SurfaceDialog(D,key=>{
  const i=assets.findIndex(a=>a.key===key);
  if(i<0)return;
  $('findAsset').value='';assetIndex=i;angleIndex=0;
  listAssets();sectionTo('assets');
});
const compare=new PairViewer(pictures,i=>goPicture(i));
let goalIndex=43,outing=null;
function address(){
  if(section==='map')return 'map/'+places[placeIndex].id+
    (walks&&$('between').open?'/'+places[goalIndex].id:'');
  if(section==='views')return 'views/'+num(pictureIndex+1);
  if(section==='assets')return 'assets/'+assets[assetIndex].key+'/'+(angleIndex+1);
  if(section==='route')return 'route/'+num(chapterIndex+1);
  if(section==='inside'&&inside)return inside.address;
  return 'read';
}
function remember(push=false){
  const hash='#'+address();
  if(location.hash!==hash){
    try{history[push?'pushState':'replaceState'](null,'',hash);}
    catch(_){location.hash=hash;}
  }
}
function sectionTo(id,push=true){
  const changed=section!==id;
  if(measure.box.open)measure.close();
  if(compare.box.open)compare.box.close();
  if(changed&&section==='route')$('movie').pause();
  if(changed)closeFind();
  for(const button of tabs){
    const active=button.dataset.section===id;
    current(button,active);
    $(button.dataset.section).hidden=!active;
  }
  section=id;
  if(id==='map')showPlace(placeIndex,true);
  if(id==='assets')showAsset(assetIndex,angleIndex);
  if(id==='views')showPicture(pictureIndex);
  if(id==='route')loadMovie();
  if(id==='inside'&&inside)inside.show();
  remember(push);
  if(changed&&window.scrollY)window.scrollTo(0,0);
}
function restore(){
  if(location.hash==='#content')return;
  const parts=location.hash.slice(1,100).split('/');
  const [id,key,ix]=parts;
  const valid=n=>/^\d{1,3}$/.test(n);
  if(id==='map'&&valid(key)&&places[+key-1]){
    placeIndex=+key-1;
    if(walks){
      const show=valid(ix)&&!!places[+ix-1]&&+ix!==+key;
      $('between').open=show;
      if(show)goalIndex=+ix-1;
    }
  }
  if(id==='views'&&valid(key)&&pictures[+key-1])pictureIndex=+key-1;
  if(id==='assets'){
    const i=assets.findIndex(a=>a.key===key);
    if(i>=0){
      assetIndex=i;
      angleIndex=valid(ix)&&assets[i].images[+ix-1]?+ix-1:0;
    }
  }
  if(id==='route'&&valid(key)&&chapters[+key-1])chapterIndex=+key-1;
  if(id==='inside'&&inside)inside.choose(key,valid(ix)?+ix:1);
  const known=tabs.some(t=>t.dataset.section===id&&!t.hidden);
  sectionTo(known?id:'map',false);
  if(id==='route')seekChapter(chapterIndex);
}

// The small line drawing uses the north-to-south ridge samples.
{
  const points=D.profile.map(([x,z])=>[3+76*x/D.profile.at(-1)[0],38-2.24*z]);
  svg($('profile'),'polyline',{points:points.join(' '),fill:'none',stroke:'currentColor','stroke-width':2.4});
  for(let i=0;i<points.length-1;i+=2){
    const [x,y]=points[i];
    svg($('profile'),'path',{d:'M'+x+','+y+'V39',stroke:'currentColor','stroke-width':1.2});
  }
  svg($('profile'),'path',{d:'M2 38H81',stroke:'currentColor','stroke-width':2});
}

// X grows east, SVG y south. Printed labels can move, survey coordinates cannot.
const [width,height]=D.plan.view;
const view={x:width/2,y:height/2,z:1};
const [x0,y0,w0,h0]=D.plan.image;
const plan=$('plan');
set($('base'),{x:x0,y:y0,width:w0,height:h0,href:D.plan.src,preserveAspectRatio:'none'});
const marks=places.map((p,i)=>{
  const [x,y]=p.point,[tx,ty]=p.tag;
  const leader=svg($('leaders'),'g');
  svg(leader,'line',{x1:x,y1:y,x2:tx,y2:ty,stroke:'#771638','stroke-width':2.5});
  const centre=svg(leader,'circle',{cx:x,cy:y,r:5,fill:'#771638',stroke:'white','stroke-width':2});
  const g=svg($('pins'),'g',{class:'pin',role:'button',tabindex:0,'aria-label':p.id+' '+p.name,'data-id':p.id});
  svg(g,'title').textContent=p.id+'　'+p.name;
  const ring=svg(g,'circle',{r:26});
  const text=svg(g,'text',{y:9.8});
  text.textContent=p.id;
  g.onkeydown=e=>{
    if(e.key==='Enter'||e.key===' '){e.preventDefault();goPlace(i);}
  };
  g.onfocus=()=>{if(g.matches(':focus-visible'))framePoint(p.tag);};
  g.onclick=e=>{if(e.detail===0||!dragged)goPlace(i);};
  return {g,ring,text,leader,centre};
});
const aim=svg($('aim'),'path',{d:'M0 -23L14 14 0 7 -14 14Z',fill:'#94173e',
  stroke:'white','stroke-width':3,'stroke-linejoin':'round','pointer-events':'none'});
plan.append($('aim'));
function drawMap(){
  const ww=width/view.z,hh=height/view.z;
  view.x=clamp(view.x,ww/2,width-ww/2);
  view.y=clamp(view.y,hh/2,height-hh/2);
  set(plan,{viewBox:[view.x-ww/2,view.y-hh/2,ww,hh].join(' ')});
  const ppm=plan.clientWidth/ww;
  if(!ppm)return;
  const metres=[500,200,100,50,20,10,5,2,1].find(d=>ppm*d<Math.min(112,plan.clientWidth*.21))||1;
  $('scale').style.width=(metres*ppm)+'px';
  $('length').textContent=metres+' m';
  const p=places[placeIndex];
  const [u,v]=p.standing;
  // Keep a readable foreground and retain true point dots for nearby places
  // on small displays. The list always has all 59 places.
  const size=clamp(29*ppm,10.5,16)/26/ppm;
  // Some numbered map positions and entrances are less than 1 m apart.
  // Move the active label away from the eye, retaining both true points.
  let selected=p.tag;
  if(dist(p.standing,p.tag)<51*size){
    let best=Infinity;
    for(let j=0;j<24;j++){
      const a=j*Math.PI/12,r=54*size;
      const b=[u+r*Math.cos(a),v+r*Math.sin(a)];
      if(b[0]<30*size||b[1]<30*size||width-b[0]<30*size||height-b[1]<30*size)continue;
      const neighbours=places.filter(q=>q!==p&&dist(q.tag,b)<55*size).length;
      const fee=dist(p.tag,b)+neighbours*77*size+Math.max(0,32*size-dist(p.point,b))*2;
      if(fee<best){best=fee;selected=b;}
    }
  }
  const positions=[];
  let compressed=false;
  const priority=outing?[placeIndex,goalIndex]:[placeIndex];
  for(const i of [...priority,...marks.map((_,i)=>i).filter(i=>!priority.includes(i))]){
    const m=marks[i],a=places[i];
    const active=i===placeIndex;
    const tag=active?selected:a.tag;
    const packed=!active&&(positions.some(b=>dist(b,tag)<55*size)||
      dist(p.standing,a.tag)<45*size);
    if(!packed)positions.push(tag);
    const [x,y]=packed?a.point:tag;
    const k=packed?size*.35:size;
    set(m.g,{transform:'translate('+x+' '+y+') scale('+k+')','aria-pressed':String(active)});
    m.g.classList.toggle('active',active);
    m.g.classList.toggle('goal',!!outing&&i===goalIndex);
    set(m.text,{display:packed?'none':null});
    set(m.leader,{display:packed?'none':null});
    set(m.leader.firstChild,{x2:x,y2:y,'stroke-width':2.7*size});
    set(m.centre,{r:Math.max(size*5,2)});
    compressed=compressed||packed;
  }
  set(aim,{transform:'translate('+u+' '+v+') rotate('+p.bearing_deg+') scale('+size+')'});
  if(outing){
    set(outing.dot,{r:size*14,'stroke-width':size*3});
    for(const end of outing.ends)set(end,{r:size*8,'stroke-width':size*3});
  }
  $('planText').textContent=compressed?'放大查看密集编号':'格网北向上';
  $('zoomIn').disabled=view.z>=8;
  $('zoomOut').disabled=view.z===1;
}
function framePoint([x,y]){
  if(Math.abs(view.x-x)<width*.436/view.z&&Math.abs(view.y-y)<height*.407/view.z)return;
  view.x=x;view.y=y;drawMap();
}
function framePlace(p){
  const mid=p.tag.map((x,i)=>(x+p.standing[i])*.5);
  for(const [i,length] of [width,height].entries()){
    view.z=Math.min(view.z,length*.72/Math.max(1,Math.abs(p.tag[i]-p.standing[i])));
  }
  view.z=Math.max(1,view.z);
  if([p.tag,p.standing].some(([x,y])=>
    Math.abs(view.x-x)>width*.435/view.z||Math.abs(view.y-y)>height*.41/view.z)){
    [view.x,view.y]=mid;
  }
  drawMap();
}
function zoom(by,pos=[0,0],previous=pos){
  const scale=plan.clientWidth/width;
  if(!scale)return;
  const z=clamp(view.z*by,1,8);
  view.x+=(previous[0]/view.z-pos[0]/z)/scale;
  view.y+=(previous[1]/view.z-pos[1]/z)/scale;
  view.z=z;
  drawMap();
}
function local(e){
  const r=plan.getBoundingClientRect();
  return [e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2];
}
let dragged=false,initial=null;
const fingers=new Map();
function gesture(){
  const [a,b]=fingers.values();
  return {centre:b?[(a[0]+b[0])/2,(a[1]+b[1])/2]:a,span:b?dist(a,b):0};
}
plan.onpointerdown=e=>{
  if(e.button!==0||fingers.size>=2)return;
  if(!fingers.size){dragged=false;initial=local(e);}
  else dragged=true;
  // Capture to the actual hit target to preserve a pin's click on touch.
  e.target.setPointerCapture(e.pointerId);
  fingers.set(e.pointerId,local(e));
  plan.classList.add('hold');
};
plan.onpointermove=e=>{
  if(!fingers.has(e.pointerId))return;
  const prev=gesture();
  fingers.set(e.pointerId,local(e));
  const now=gesture();
  if(!dragged&&dist(initial,now.centre)<5)return;
  dragged=true;
  zoom(prev.span>2?now.span/prev.span:1,now.centre,prev.centre);
};
function drop(e){
  fingers.delete(e.pointerId);
  if(!fingers.size)plan.classList.remove('hold');
}
plan.onpointerup=plan.onpointercancel=plan.onlostpointercapture=drop;
plan.addEventListener('wheel',e=>{
  e.preventDefault();
  zoom(Math.exp(-clamp(e.deltaY*(e.deltaMode?16:1),-235,235)*.002),local(e));
},{passive:false});
$('zoomIn').onclick=()=>zoom(1.55);
$('zoomOut').onclick=()=>zoom(1/1.55);
$('fit').onclick=()=>{view.z=1;drawMap();};
$('labels').onclick=()=>set($('labels'),{'aria-pressed':String(!plan.classList.toggle('quiet'))});
new ResizeObserver(drawMap).observe(plan);

// Keep the viewed camera, the survey mark, and the start of a ground route
// distinct. Vertical profiles come from running the viewer's collision code.
function onPage([x,y]){
  return [x-D.plan.west,D.plan.north-y];
}
function frameWalk(){
  const pts=[...outing.points,places[placeIndex].tag,places[goalIndex].tag];
  const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
  view.x=(Math.min(...xs)+Math.max(...xs))/2;
  view.y=(Math.min(...ys)+Math.max(...ys))/2;
  view.z=clamp(.72*Math.min(width/Math.max(1,Math.max(...xs)-Math.min(...xs)),
                             height/Math.max(1,Math.max(...ys)-Math.min(...ys))),1,6);
  drawMap();
}
function profilePoint(){
  if(!outing)return;
  const {points,stations,metres,levels,dot}=outing;
  const t=+$('chainage').value/1000;
  const d=metres*t;
  let i=1;
  while(i+1<stations.length&&stations[i]<d)i++;
  const k=clamp((d-stations[i-1])/(stations[i]-stations[i-1]),0,1);
  const q=points[i].map((x,j)=>x*k+points[i-1][j]*(1-k));
  set(dot,{cx:q[0],cy:q[1]});
  const first=levels.findIndex(p=>p[0]>=d);
  const [u,a]=levels[Math.max(0,first-1)];
  const [v,b]=levels[first<0?levels.length-1:first];
  const z=a+(b-a)*clamp((d-u)/(v-u||1),0,1);
  $('crosshair').style.left=(t*100)+'%';
  const text=d.toFixed(1)+' m　标高 '+z.toFixed(2)+' m';
  $('readout').textContent=text;
  set($('chainage'),{'aria-valuetext':text});
}
function traceWalk(){
  const section=$('between');
  const start=places[placeIndex],end=places[goalIndex];
  $('shortTrip').textContent=section.open?start.id+' → '+end.id:'选终点，查看路线与沿途标高';
  $('walkLine').replaceChildren();
  plan.classList.toggle('following',section.open);
  outing=null;
  if(!section.open)return;
  const from=+start.id,to=+end.id;
  for(const [name,selected,other] of [['origin',start,end],['goal',end,start]]){
    const el=$(name);
    for(const opt of el.options)opt.disabled=opt.value===other.id;
    el.value=selected.id;
  }
  const path=walks.route(from,to);
  const points=path.line.map(onPage);
  const stations=[0],levels=[];
  for(let i=1;i<points.length;i++)stations.push(stations.at(-1)+dist(points[i],points[i-1]));
  for(let i=1;i<path.ids.length;i++){
    const a=path.ids[i-1],b=path.ids[i];
    const z=D.sections?.[a+'_'+b];
    if(!z)continue;
    const u=stations[path.ends[i-1]],v=stations[path.ends[i]];
    for(let j=i===1?0:1;j<z.length;j++)levels.push([u+(v-u)*j/(z.length-1),z[j]/1000]);
  }
  // Development previews may have the line before the measured profile.
  if(!levels.length)for(let j=0;j<points.length;j++)
    levels.push([stations[j],path.line[j][2]-1.63]);
  const g=$('walkLine');
  for(const [stroke,width] of [['white',7.5],['#7e1437',4]]){
    svg(g,'polyline',{points:points.join(' '),fill:'none',stroke,
       'stroke-linejoin':'round','stroke-linecap':'round','stroke-width':width,
       'vector-effect':'non-scaling-stroke'});
  }
  const ends=path.ends.map((n,i)=>svg(g,'circle',{cx:points[n][0],cy:points[n][1],
    fill:i?'#7e1437':'#135946',stroke:'white'}));
  const dot=svg(g,'circle',{stroke:'white',fill:'#0a4743'});
  const names=path.ids.map(n=>num(n)+' '+places[n-1].name);
  $('itinerary').textContent=names.join('　→　')+
      (path.ids.includes(14)?'　·　14 号走中庭北侧铺装':'');
  $('takeWalk').href=scene('journey/'+start.id+'/'+end.id);
  const metres=stations.at(-1);
  $('metres').textContent='水平里程 '+format.format(Math.round(metres))+' m　·　'+(path.ids.length-1)+' 段';
  const z=levels.map(p=>p[1]);
  const lo=Math.min(...z),hi=Math.max(...z),min=Math.floor(lo-.04),max=Math.ceil(hi+.04);
  $('levels').textContent='地面相对标高 '+lo.toFixed(2)+' 至 '+hi.toFixed(2)+' m';
  const plot=$('vertical');
  plot.replaceChildren();
  const profile=levels.map(([d,e])=>[(680*d/metres).toFixed(2),(4+84*(max-e)/(max-min)).toFixed(2)]);
  for(const x of path.ends){
    const s=stations[x]/metres*680;
    svg(plot,'line',{x1:s,x2:s,y1:0,y2:90,stroke:'#a8b6b0','stroke-dasharray':'3 3'});
  }
  svg(plot,'polygon',{points:'0,90 '+profile.join(' ')+' 680,90',fill:'#dfe8e3'});
  svg(plot,'polyline',{points:profile.join(' '),fill:'none',stroke:'#265e51',
        'stroke-linejoin':'round','stroke-width':2,'vector-effect':'non-scaling-stroke'});
  outing={...path,metres,points,stations,levels,ends,dot};
  $('chainage').value=0;
  profilePoint();
}
if(walks){
  $('between').hidden=false;
  for(const p of places)for(const key of ['origin','goal'])
    $(key).add(new Option(p.id+' '+p.name,p.id));
  $('between').ontoggle=()=>{
    if(section!=='map')return;
    traceWalk();
    if(outing)frameWalk();
    else{view.z=1;drawMap();}
    remember();
  };
  $('chainage').oninput=profilePoint;
  $('origin').onchange=()=>goPlace(+$('origin').value-1);
  $('goal').onchange=()=>{
    goalIndex=+$('goal').value-1;traceWalk();frameWalk();remember();
  };
  $('swap').onclick=()=>goPlace(goalIndex);
}
function closeFind(){
  $('results').hidden=true;
  set($('choose'),{'aria-expanded':'false'});
}
function identifyPlace(q){
  if(/^\d{1,2}$/.test(q))return places.findIndex(a=>+a.id===+q);
  return places.findIndex(a=>match(a.name+' '+a.view+' '+a.camera+' '+kind[a.kind],q));
}
function listPlaces(){
  const list=$('results');
  list.replaceChildren();
  const q=$('find').value.trim();
  places.forEach((p,i)=>{
    if(!match([p.id,p.name,p.view,p.camera,kind[p.kind]].join(' '),q))return;
    const button=buttonRow(list,p.id,p.name,kind[p.kind],()=>goPlace(i));
    current(button,i===placeIndex);
    button.onkeydown=e=>{
      if(e.key==='ArrowDown'){e.preventDefault();(button.nextElementSibling||list.firstChild).focus();}
      if(e.key==='ArrowUp'){e.preventDefault();(button.previousElementSibling||$('find')).focus();}
    };
  });
  if(!list.firstChild)make(list,'p','没有匹配地点。可试试“朴园”、08 或“科研”。');
  list.hidden=false;
  list.scrollTop=0;
  set($('choose'),{'aria-expanded':'true'});
}
function showPlace(i,recenter){
  const p=places[i];
  if(walks&&goalIndex===i)goalIndex=i===placeIndex?(i+1)%59:placeIndex;
  placeIndex=i;
  $('placeKicker').textContent=p.id+'　/　'+kind[p.kind]+'　·　'+grade[p.map_confidence];
  $('placeName').textContent=p.name;
  $('arrivalName').textContent=p.view;
  $('arrivalKey').textContent=p.camera;
  showPhoto('arrivalZoom','arrival',p.photo,p.name+'　·　'+p.view);
  fields($('placeStats'),[
    ['站位 X / m',p.x_m.toFixed(2)],['站位 Y / m',p.y_m.toFixed(2)],
    ['眼高程 Z / m',p.eye_z_m.toFixed(2)],['方位角',p.bearing_deg.toFixed(1)+'°']
  ]);
  $('walk').href=scene('walk/'+p.id);
  $('orbit').href=scene('map/'+p.id);
  const k=assets.findIndex(a=>a.key===p.study);
  inside?.link($('startInside'),p.study,openInside);
  $('related').textContent=relation[p.relation]+'　'+assets[k].title+' →';
  $('related').onclick=()=>{
    assetIndex=k;angleIndex=0;
    $('findAsset').value='';listAssets();sectionTo('assets');
  };
  if(walks)traceWalk();
  if(recenter&&outing)frameWalk();
  else if(recenter)framePlace(p);
  else drawMap();
}
function goPlace(i){
  closeFind();$('find').value='';
  showPlace(i,true);
  remember();
  updateZoom();
}
$('find').oninput=listPlaces;
$('find').onfocus=listPlaces;
$('find').onclick=()=>{if($('results').hidden)listPlaces();};
$('find').onkeydown=e=>{
  if(e.isComposing)return;
  if(e.key==='ArrowDown'){
    e.preventDefault();
    if($('results').hidden)listPlaces();
    $('results').querySelector('button')?.focus();
  }
  if(e.key==='Enter'){
    const k=identifyPlace($('find').value.trim());
    if(k>=0){goPlace(k);$('find').blur();}
  }
};
$('choose').onclick=()=>{
  if(!$('results').hidden)return closeFind();
  $('find').value='';listPlaces();
  const active=$('results').querySelector('[aria-current]');
  if(active)trackIntoView(active);
};
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.finder'))closeFind();});
document.addEventListener('focusin',e=>{if(!e.target.closest('.finder'))closeFind();});
$('prevPlace').onclick=()=>goPlace(step(placeIndex,-1,places.length));
$('nextPlace').onclick=()=>goPlace(step(placeIndex,1,places.length));

const buttons=[];
function listAssets(){
  const q=$('findAsset').value.trim();
  const list=$('registry');
  list.replaceChildren();
  buttons.length=0;
  assets.forEach((a,i)=>{
    const number=a.map_id?num(a.map_id):'—';
    const tag=a.alternate_of.length?'单栋':a.contains.length?'组团':'';
    if(!match([number,a.title,a.key,a.id,tag].join(' '),q))return;
    const b=buttonRow(list,number,a.title,tag,()=>selectAsset(i));
    b.dataset.key=a.key;
    current(b,i===assetIndex);
    buttons[i]=b;
  });
  if(!list.firstChild)make(list,'p','没有匹配建筑。试试“食堂”或“南雍”。');
}
$('findAsset').oninput=listAssets;
$('findAsset').onkeydown=e=>{
  if(e.isComposing)return;
  const first=buttons.findIndex(Boolean);
  if(e.key==='Enter'&&first>=0){selectAsset(first);$('findAsset').blur();}
  if(e.key==='ArrowDown'&&first>=0){e.preventDefault();buttons[first].focus();}
};
function showAngle(i){
  const a=assets[assetIndex];
  const photo=a.images[i];
  angleIndex=i;
  const group=photo?.group;
  $('assetTabs').replaceChildren();
  $('angles').replaceChildren();
  const groups=[...new Set(a.images.map(r=>r.group))];
  for(const key of groups){
    current(action($('assetTabs'),key,()=>goAngle(a.images.findIndex(r=>r.group===key))),key===group);
  }
  const members=a.images.map((r,j)=>r.group===group?j:-1).filter(j=>j>=0);
  if(members.length>1)for(const j of members){
    current(action($('angles'),a.images[j].label,()=>goAngle(j)),i===j);
  }
  if(!a.images.length)make($('assetTabs'),'p','独立图版待校对');
  const caption=[a.title,group,photo?.label].filter(Boolean);
  showPhoto('plateZoom','plate',photo?.src,[...new Set(caption)].join('　·　'));
}
function goAngle(i){
  showAngle(i);remember();updateZoom();
}
function showAsset(i,j){
  assetIndex=i;
  const a=assets[i],n=a.map_id;
  choices($('registry'),buttons[i]);
  const [x,y,z,rad]=a.anchor;
  const size=a.bounds_m[1].map((v,k)=>(v-a.bounds_m[0][k]).toFixed(2));
  const isUnit=a.alternate_of.length>0;
  $('assetNo').textContent=(n?'校图 '+num(n):'北渠附属建筑')+'　/　'+
      (isUnit?'可替换单栋':a.contains.length?'组团':'独立资产');
  $('assetName').textContent=a.title;
  $('assetCode').textContent=a.id;
  fields($('assetStats'),[
    ['局部范围 / m',size.join(' × ')],
    ['锚点 X / m',x.toFixed(4)],['Y / m',y.toFixed(4)],['Z / m',z.toFixed(4)],
    ['绕 +Z', (rad*180/Math.PI).toFixed(5)+'°'],
    ['正面朝向',a.forward.map((v,j)=>v?((v<0?'−':'+')+'XYZ'[j]):'').join(' ')],
    ['放置次数',format.format(a.instances)],['展开三角面',format.format(a.triangles)],
    ...(a.levels?.length?[['平面层位',a.levels.join(' · ')]]:[])
  ]);
  const note=$('assetNote');
  const related=isUnit?a.alternate_of:a.contains;
  note.textContent=isUnit?'下列组团已含此栋或其中一部分。分开编辑后，放回组团前请先移除重叠对象。':
    a.contains.length?'此组团包含下列单栋的几何。需要单独修改时可取出查看。':
    a.key==='nanyong'?'正立面右侧、背立面左侧的小红块是虎丘大道车库口的临时路障。分栋保留了路障和导引牌，路面在整校场景中。':
    a.key==='west_garden'&&a.images.some(r=>r.group==='水榭近景')?'从「水榭近景」可看桥、石岸与园路。正背面的短横条是远端入口铺地。整栋图版保留了它与园内水面的间距。':
    '正面方向按本栋局部坐标。轴测与分面图移除了其他建筑和树木。';
  if(related.length){
    const siblings=make(note,'span',null,'siblings');
    for(const ref of related){
      const k=assets.findIndex(row=>row.id===ref);
      action(siblings,assets[k].title,()=>{
        $('findAsset').value='';listAssets();selectAsset(k);
      },'textlink');
    }
  }
  const downloadable=D.full&&a.blend&&a.glb;
  $('formats').hidden=!downloadable;
  set($('assetBlend'),{href:downloadable?a.blend:null});
  set($('assetGlb'),{href:downloadable?a.glb:null});
  $('cuts').replaceChildren();
  inside?.link($('assetInside'),a.key,openInside);
  for(const [mode,title] of Object.entries(planes)){
    make($('cuts'),'a',title).href=scene('asset/'+a.key+'/'+mode);
  }
  const prior=places[placeIndex];
  const linked=prior.study===a.key?prior.id:n?num(n):null;
  $('locate').hidden=!linked;
  if(linked){
    const k=+linked-1;
    $('locate').textContent='回到 '+linked+' '+places[k].name+' →';
    $('locate').onclick=()=>{placeIndex=k;sectionTo('map');};
  }
  showAngle(j);
  $('assetStats').parentElement.scrollTop=0;
}
function selectAsset(i){
  showAsset(i,0);
  remember();updateZoom();
}
const pictureButtons=pictures.map((p,i)=>{
  const b=action($('pictures'),null,()=>goPicture(i),'choice');
  set(make(b,'img'),{alt:'',loading:'lazy',decoding:'async','src':p.thumb||p.src});
  const text=make(b,'span');
  make(text,'small',p.category+(p.earlier?' · 对照':''));
  text.append(document.createTextNode(p.title));
  return b;
});
function showPicture(i){
  const p=pictures[i];
  pictureIndex=i;
  $('pictureCategory').textContent=num(i+1)+' / '+pictures.length+'　·　'+p.category+
    (p.camera&&D.renderer?'　·　'+D.renderer:'');
  $('pictureTitle').textContent=p.title;
  $('pictureNote').textContent=p.note;
  $('viewCamera').hidden=!p.camera;
  $('measurePicture').hidden=!D.measures?.[p.camera];
  $('comparePicture').hidden=!compare.rows.length;
  $('comparePicture').textContent=p.earlier?'同机位对照':'东门对照';
  $('measurePicture').textContent=D.calibration?.[p.camera]?'量距与校准':'识别与量距';
  set($('viewCamera'),{href:p.camera?scene('view/'+p.camera):null});
  showPhoto('pictureZoom','picture',p.src,p.title);
  choices($('pictures'),pictureButtons[i]);
}
$('measurePicture').onclick=()=>measure.open(pictures[pictureIndex],$('picture'));
$('comparePicture').onclick=()=>compare.open(pictureIndex);
function goPicture(i){
  showPicture(i);remember();updateZoom();
}
$('prevPicture').onclick=()=>goPicture(step(pictureIndex,-1,pictures.length));
$('nextPicture').onclick=()=>goPicture(step(pictureIndex,1,pictures.length));

const movie=$('movie'),fps=24,total=chapters.at(-1).last;
let pending=null;
const clock=seconds=>num(Math.floor(seconds/60))+':'+num(Math.floor(seconds%60));
const code=frame=>clock((frame-1)/fps)+':'+num((frame-1)%fps);
const shotButtons=chapters.map((p,i)=>{
  const btn=buttonRow($('shots'),num(i+1),p.title,clock((p.first-1)/fps),()=>seekChapter(i));
  btn.dataset.first=p.first;
  btn.title=p.kind+'　'+p.first+'–'+p.last+' 帧';
  return btn;
});
function markShot(i){
  chapterIndex=i;
  const p=chapters[i];
  $('shotKicker').textContent='第 '+num(i+1)+' 章　·　'+p.kind;
  $('shotTitle').textContent=p.title;
  $('shotLink').href=scene('shot/'+num(i+1));
  choices($('shots'),shotButtons[i]);
}
function syncFrame(t){
  if(pending!=null||!Number.isFinite(t))return;
  const f=clamp(Math.floor(t*fps+.0001)+1,1,total);
  const i=chapters.findIndex(a=>f<=a.last);
  if(chapterIndex!==i){
    markShot(i);
    if(section==='route')remember();
  }
  $('frameNo').textContent=format.format(f)+' / '+format.format(total)+' 帧';
  $('timecode').textContent=code(f)+'　24 fps';
  $('match').href=scene('frame/'+f);
}
function seekChapter(i){
  const p=chapters[i];
  markShot(i);
  const t=(p.first-1)/fps;
  pending=null;
  syncFrame(t);
  if(movie.readyState>=1){
    if(Math.abs(movie.currentTime-t)>.0001)movie.currentTime=t;
  }else pending=t;
  if(section==='route')remember();
}
function loadMovie(){
  $('filmCount').textContent=chapters.length+' 章';
  $('aboutFilm').textContent='章节号按影片顺序排列，与校图编号独立。时间码显示分、秒、帧，按每秒 24 帧换算。可暂停后进入同一机位。沙盘材质和光照与影片有差异。';
  if(!movie.hasAttribute('src')){
    movie.poster=D.movie.poster;
    movie.src=D.movie.src;
    movie.preload='metadata';
    seekChapter(chapterIndex);
  }else{
    markShot(chapterIndex);
    syncFrame(movie.currentTime);
  }
}
movie.onloadedmetadata=()=>{
  if(Math.abs(movie.duration-total/fps)>.05){
    $('movieError').hidden=false;
    $('movieError').textContent='影片时长与章节索引不一致，请核对 SHA256SUMS。';
  }
  if(pending!=null){
    const t=pending;
    pending=null;
    movie.currentTime=t;
    syncFrame(t);
  }
};
movie.onerror=()=>{
  $('movieError').hidden=false;
  $('movieError').textContent='此浏览器未能播放 H.264 视频。可以在本地播放器中打开 Suzhou.mp4，或从下方章节机位进入沙盘。';
};
if('requestVideoFrameCallback' in movie){
  const readFrame=(time,details)=>{
    if(!movie.seeking&&!movie.paused)syncFrame(details.mediaTime);
    movie.requestVideoFrameCallback(readFrame);
  };
  movie.requestVideoFrameCallback(readFrame);
}else movie.ontimeupdate=()=>syncFrame(movie.currentTime);
movie.onseeked=()=>syncFrame(movie.currentTime);
// A dropped presentation callback must not leave a stale link on pause.
movie.onpause=()=>syncFrame(movie.currentTime);
for(const id of ['match','shotLink']){
  $(id).addEventListener('click',()=>{
    movie.pause();
    syncFrame(movie.currentTime);
  });
}
movie.onended=()=>syncFrame(movie.duration);
$('prevShot').onclick=()=>seekChapter(step(chapterIndex,-1,chapters.length));
$('nextShot').onclick=()=>seekChapter(step(chapterIndex,1,chapters.length));

const box=$('lightbox');
function sizeMode(native){
  $('large').classList.toggle('native',native);
  $('actual').textContent=native?'适合窗口':'原大';
  $('actual').setAttribute('aria-label',native?'适合窗口':'查看原大');
  $('large').scrollTo(0,0);
}
function updateZoom(){
  if(!box.open)return;
  const preview=$(section==='map'?'arrival':section==='views'?'picture':'plate');
  $('enlargedTitle').textContent=preview.alt;
  $('enlarged').alt=preview.alt;
  $('enlarged').src=$('original').href=preview.src;
  sizeMode(false);
}
function modal(){
  box.showModal();
  document.body.style.overflow='hidden';
  updateZoom();
}
for(const name of ['arrivalZoom','pictureZoom','plateZoom'])$(name).onclick=modal;
$('actual').onclick=()=>sizeMode(!$('large').classList.contains('native'));
$('dismiss').onclick=()=>box.close();
box.onclose=()=>{
  document.body.style.overflow='';
  $('enlarged').removeAttribute('src');
};
box.onclick=e=>{if(e.target===box)box.close();};
function advance(by){
  if(section==='map')goPlace(step(placeIndex,by,places.length));
  if(section==='inside')inside.shift(by);
  if(section==='views')goPicture(step(pictureIndex,by,pictures.length));
  if(section==='route')seekChapter(step(chapterIndex,by,chapters.length));
  if(section==='assets'&&assets[assetIndex].images.length){
    goAngle(step(angleIndex,by,assets[assetIndex].images.length));
  }
}
$('last').onclick=()=>advance(-1);
$('following').onclick=()=>advance(1);
document.addEventListener('keydown',e=>{
  if(e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey||e.isComposing||measure.box.open||compare.box.open)return;
  if(e.key==='Escape'&&!box.open){closeFind();return;}
  if(e.target.matches('input,select,video')||section==='read')return;
  if(['ArrowLeft','ArrowRight'].includes(e.key)){
    if(box.open&&$('large').classList.contains('native'))return;
    e.preventDefault();
    advance(e.key==='ArrowLeft'?-1:1);
  }
  if(section==='map'&&!box.open&&['+','=','-','0'].includes(e.key)){
    e.preventDefault();
    if(e.key==='0')$('fit').click();else zoom(e.key==='-'?1/1.55:1.55);
  }
});

function information(){
  for(const [n,title] of [[places.length,'校图编号与人眼站位'],[assets.length,'独立资产与组团'],
      [D.summary.instances,'实例放置'],[D.summary.triangles,'展开三角面']]){
    const span=make($('facts'),'div');
    make(span,'b',format.format(n));make(span,'span',title);
  }
  const {E0,N0,epsg}=D.frame;
  $('basis').textContent='采用米制局部坐标。X 向东，Y 向北，Z 向上。原点在南雍楼北门，接入 EPSG:'+epsg+
    ' 时，平面加上东距 '+E0.toFixed(3)+' m、北距 '+N0.toFixed(3)+' m。高度是相对值。方位角从格网北顺时针量取。';
  $('packageNote').textContent=D.full?
    '整校工程是 Blender/Suzhou.blend。分栋文件与 catalog.json 在同一目录。打开 GLB/Suzhou.glb 可导入其他场景。建议先测试一个分栋。':
    '此浏览版含沙盘、实渲和摄影路线。可编辑工程和交换资产另存于完整版。';
  $('proof').textContent=D.proof;
  for(const f of D.files){
    const a=make($('files'),'a',f.label);
    a.href=f.file;
    if(f.download)a.download='';
    make(a,'small',f.size);
  }
  for(const a of D.sources){
    const ref=make($('sources'),'a',a.label);
    set(ref,{href:a.href,rel:'noopener noreferrer',target:'_blank'});
  }
  if(D.preview){
    $('incomplete').textContent='校样　·　仅供检查排版与定位。影片为已验收片段，部分图像和工程仍在生成。';
    $('incomplete').hidden=false;
  }
}
information();
listAssets();
for(const t of tabs)t.onclick=()=>sectionTo(t.dataset.section);
window.addEventListener('popstate',()=>{if(box.open)box.close();restore();});
window.addEventListener('hashchange',()=>{if(location.hash!=='#'+address())restore();});
restore();
})();
