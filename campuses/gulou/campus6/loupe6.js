'use strict'
;(() => {
const $ = id => document.getElementById(id)
const {embedded,proof,images,plan} = JSON.parse($('edition').textContent)
const stage=$('stage'),pic=$('image'),reel=$('reel'),panel=$('panel')
const pad=i=>String(i).padStart(2,'0')
const clamp=(n,a,b)=>Math.min(b,Math.max(n,a))
const dpr=()=>window.devicePixelRatio||1
let position=0,ticket=0,zoom=1,dx=0,dy=0,clean=false,blind=false,ready=false
let start=null,pair=null,previousTap=null
const pointers=new Map()
const scale=()=>Math.min(stage.clientWidth/images[position].size[0],stage.clientHeight/images[position].size[1])
const fit=()=>{dx=dy=0;zoom=1;paint()}
function paint(){
 const [w,h]=images[position].size
 const size=scale()*zoom
 const W=stage.clientWidth,H=stage.clientHeight
 const X=Math.max(0,(w*size-W)*.5),Y=Math.max(0,(h*size-H)*.5)
 dx=clamp(dx,-X,X);dy=clamp(dy,-Y,Y)
 const pixel=x=>Math.round(x*dpr())/dpr()
 pic.style.transform='translate3d('+pixel(W*.5-w*size*.5+dx)+'px,'+
                     pixel(H*.5-h*size*.5+dy)+'px,0) scale('+size+')'
 stage.classList.toggle('grab',X>.01||Y>.01)
 const space=(H-h*size)/2
 const fitted=ready&&Math.abs(zoom-1)<.001&&space>149&&panel.hidden
 stage.classList.toggle('fitted',fitted)
 $('bearing').style.setProperty('--half-image',Math.ceil(h*size/2)+'px')
 if(fitted||!panel.hidden)refreshPlan()
 $('vignette').style.setProperty('--half-image',Math.ceil(h*size/2)+'px')
 $('zoom').textContent=Math.round(size*dpr()*100)+'%'
}
// Coordinates in metres, east & north, with yaw measured west of grid north.
// The fan is the horizontal lens angle, not an estimate of visibility.
let pendingMap=0
function refreshPlan(){
 if(!plan||pendingMap)return
 pendingMap=requestAnimationFrame(()=>{
    pendingMap=0
    for(const name of ['location','bearing']){
       const c=$(name)
       c.hidden=false
       if(c.clientWidth)direction(c,images[position])
    }
 })
}
function direction(c,photo){
 const [x,y,z,yaw,pitch,mm]=photo.xyz
 const w=c.clientWidth,h=c.clientHeight,s=Math.min(3,dpr())
 const D=Math.PI/180,a=-Math.PI/2-yaw*D
 const distance=Math.max(122,Math.min(680,photo.focus*1.9+Math.max(z,0)*2.7))
 const k=h/distance,u=w*.5-.12*h*Math.cos(a),v=h*.5-.12*h*Math.sin(a)
 c.width=Math.round(w*s);c.height=Math.round(h*s)
 const pen=c.getContext('2d')
 pen.scale(s,s);pen.lineJoin='round'
 const ink=(color)=>{pen.fillStyle=color;pen.fill('evenodd')}
 const edge=(color,width)=>{pen.strokeStyle=color;pen.lineWidth=width;pen.stroke()}
 const ring=points=>{
    let i=0
    for(const [gx,gy] of points){
       const sx=u+(gx-x)*k,sy=v-(gy-y)*k
       if(i++===0)pen.moveTo(sx,sy);else pen.lineTo(sx,sy)
    }
    pen.closePath()
 }
 pen.fillStyle='#0d1817';pen.fillRect(0,0,w,h)
 pen.beginPath();ring(plan.outline);ink('#152b26');edge('#41564c',1)
 for(const [key,color] of [['lawn','#203a30'],['pond','#204552'],['walk','#354b40'],['asphalt','#43584b']]){
    for(const p of plan.areas[key]){
       pen.beginPath()
       for(const r of p)ring(r)
       ink(color)
    }
 }
 for(const r of plan.sports){pen.beginPath();ring(r);ink('#243c30');edge('#495b4c',.7)}
 for(const r of plan.blocks){pen.beginPath();ring(r);ink('#5c7063');edge('#1a312b',.75)}
 const word=(txt,x,y,align)=>{
    pen.font='11px monospace'
    pen.textAlign=align
    pen.lineWidth=3;pen.strokeStyle='#101a19'
    pen.strokeText(txt,x,y)
    pen.fillStyle='#e4e8df';pen.fillText(txt,x,y)
 }
 const scale=[200,100,50,25,10,5,2].find(n=>n*k<57)
 pen.beginPath();pen.moveTo(12,h-14);pen.lineTo(12,h-10);pen.lineTo(12+k*scale,h-10);pen.lineTo(12+k*scale,h-14)
 edge('#10221c',3);edge('#e4e8df',1.2)
 word(scale+' m',12,h-19,'left')
 word('N',w-15,16,'center')
 pen.beginPath();pen.moveTo(w-15,20);pen.lineTo(w-19,33);pen.lineTo(w-15,30)
 pen.lineTo(w-11,33);pen.closePath();edge('#10221c',3);ink('#e4e8df')
 const r=45,t=Math.atan(18/mm)
 pen.beginPath();pen.moveTo(u,v);pen.arc(u,v,r,a-t,a+t);pen.closePath()
 ink('#eeb36377');edge('#1f241b',2.4);edge('#ffd586',1.1)
 pen.beginPath();pen.moveTo(u,v);pen.lineTo(u+Math.cos(a)*r,v+Math.sin(a)*r)
 edge('#fff2b9',1.4)
 pen.beginPath();pen.arc(u,v,4.3,0,Math.PI*2);ink('#ffcf75');edge('#111a19',1.8)
 const bearing=(360-yaw%360)%360
 c.setAttribute('aria-label','机位朝向为从格网北顺时针 '+bearing.toFixed(1)+' 度')
 c.dataset.index=photo.index
 c.dataset.pin=[u,v].join(',')
}
function magnify(value,x=0,y=0){
 const unity=1/(dpr()*scale())
 const v=clamp(value,Math.min(1,unity),Math.max(3,unity*4))
 dx=x+(dx-x)*(v/zoom);dy=y+(dy-y)*(v/zoom)
 zoom=v
 paint()
}
function native(){magnify(1/(dpr()*scale()))}
function toggle(x=0,y=0){
 if(Math.abs(zoom-1)>.002){fit();return}
 magnify(Math.max(1.8,1/(dpr()*scale())),x,y)
}
function info(yes){
 if(yes){
   if(blind)recognise(false)
   if(clean)minimal(false)
 }
 panel.hidden=!yes
 $('info').setAttribute('aria-expanded',String(yes))
 $('info').textContent=yes?'收起说明':'看说明'
 paint()
}
function recognise(yes){
 blind=yes
 document.body.classList.toggle('blind',yes)
 $('blind').setAttribute('aria-pressed',String(yes))
 $('blind').textContent=yes?'看地名':'认一认'
 if(yes)info(false)
 names()
 refreshPlan()
}
function names(){
 const r=images[position]
 $('title').textContent=blind?'':r.title
 pic.alt=blind?'底片 '+pad(r.index):'鼓楼校区三维重建 · '+r.title
 for(const [i,item] of [...reel.children].entries()){
   item.title=pad(i+1)+(blind?'':'  '+images[i].title)
   item.setAttribute('aria-label',item.title)
 }
}
function minimal(yes){
 clean=yes
 if(yes)info(false)
 document.body.classList.toggle('clean',yes)
 $('show').hidden=!yes
 if(yes)stage.focus({preventScroll:true})
 paint()
}
function readout(r){
 $('count').textContent=pad(r.index)+' / '+images.length
 $('placeid').textContent='Nº '+pad(r.index)+'    /    '+r.region
 $('story').textContent=r.body
 $('vname').textContent=r.region+'   /   '+r.lens+' mm   ·   ƒ/'+r.aperture
 $('vtext').textContent=r.body
 $('heading').textContent=r.title
 $('optics').textContent=r.lens+' mm    ·    ƒ/'+r.aperture+'    ·    '+r.size.join(' × ')
 const rows=[
  ['版本',proof?'低采样试拍':embedded?'屏幕版':'原幅摄影'],
  ['当前图像',r.size.join(' × ')+' px'],
  ['原始渲染',r.native.join(' × ')+' px，'+r.samples+' 次采样'],
  ['镜头',r.lens+' mm  ·  ƒ/'+r.aperture],
  ['焦点',r.focus+' m'],
  ['朝向',((360-r.xyz[3]%360)%360).toFixed(1)+'°　格网北顺时针'],
  ['机位',r.frame===null?'独立摄影':'电影 F'+String(r.frame).padStart(4,'0')],
  ['参考',r.refs.split(' ').join(' · ')]
 ]
 const data=$('data')
 data.replaceChildren()
 for(const [k,v] of rows){
    const dt=document.createElement('dt'),dd=document.createElement('dd')
    dt.textContent=k;dd.textContent=v;data.append(dt,dd)
 }
}
function change(i){
 const target=(i+images.length)%images.length
 const id=++ticket
 position=target
 const r=images[position]
 pointers.clear();pair=null;start=null;previousTap=null
 const items=reel.children
 for(let j=0;j<items.length;j++){
   items[j].setAttribute('aria-current',String(j===position))
   items[j].tabIndex=j===position?0:-1
 }
 const node=items[position]
 if(node)reel.scrollLeft=node.offsetLeft-reel.offsetLeft-(reel.clientWidth-node.offsetWidth)/2
 readout(r)
 names()
 ready=false
 pic.style.opacity='0'
 $('notice').textContent='正在读取第 '+pad(position+1)+' 幅'
 pic.width=r.size[0];pic.height=r.size[1]
 pic.onload=()=>{
    if(ticket!==id)return
    if(pic.naturalWidth!==r.size[0]||pic.naturalHeight!==r.size[1]){pic.onerror();return}
    ready=true
    $('notice').textContent=''
    fit();pic.style.opacity='1'
 }
 pic.onerror=()=>{
    if(ticket!==id)return
    $('notice').textContent=embedded?'图片无法解码，请重新下载完整文件。':'请解压整个图册，保持 Gulou.html 和 30 幅原图在同一文件夹。'
 }
 fit()
 pic.src=r.file
 if(location.hash!=='#'+r.code){
   try{history.replaceState(null,'','#'+r.code)}catch{}
 }
}
function step(k){change(position+k)}
for(const [i,r] of images.entries()){
 const btn=document.createElement('button'),im=new Image(),nr=document.createElement('span')
 im.alt='';im.src=r.thumb;im.draggable=false;nr.textContent=pad(i+1)
 btn.append(im,nr)
 btn.onclick=()=>{change(i)}
 reel.append(btn)
}
$('series').textContent=proof?'CONTACTS  /  30':embedded?'GULOU    06   /   SCREEN':'GULOU    06   /   3840'
$('next').onclick=()=>step(1)
$('prev').onclick=()=>step(-1)
$('blind').onclick=()=>recognise(!blind)
$('info').onclick=()=>info(panel.hidden)
$('close').onclick=()=>{info(false);$('info').focus()}
$('zoom').onclick=()=>Math.abs(scale()*zoom*dpr()-1)<.01?fit():native()
$('plus').onclick=()=>magnify(zoom*1.4)
$('minus').onclick=()=>magnify(zoom/1.4)
$('fit').onclick=fit
$('ratio').onclick=native
$('quiet').onclick=()=>minimal(true)
$('show').onclick=()=>minimal(false)
$('screen').hidden=!document.fullscreenEnabled
async function full(){
 if(!document.fullscreenEnabled)return
 try{await (document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen())}catch{
   minimal(true)
 }
}
$('screen').onclick=full
document.addEventListener('fullscreenchange',()=>{$('screen').textContent=document.fullscreenElement?'退出全屏':'全屏'})
function local(e){
 const a=stage.getBoundingClientRect()
 return [e.clientX-a.left-a.width/2,e.clientY-a.top-a.height/2]
}
stage.addEventListener('wheel',e=>{
 e.preventDefault()
 const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?440:1)
 magnify(zoom*Math.exp(-clamp(delta,-550,550)*.0021),...local(e))
},{passive:false})
stage.addEventListener('dblclick',e=>{if(e.pointerType!=='touch')toggle(...local(e))})
function gesture(){
 const [[x,y],[u,v]]=[...pointers.values()]
 return [(x+u)/2,(y+v)/2,Math.hypot(x-u,y-v)]
}
stage.addEventListener('pointerdown',e=>{
 if(!ready||e.button!==0)return
 e.preventDefault()
 stage.setPointerCapture(e.pointerId)
 const xy=local(e)
 pointers.set(e.pointerId,xy)
 if(pointers.size===1){
    start={xy,dx,dy,time:performance.now(),id:e.pointerId}
 }else{
    start=null;previousTap=null;pair=gesture()
 }
})
stage.addEventListener('pointermove',e=>{
 if(!pointers.has(e.pointerId))return
 const [x,y]=local(e)
 pointers.set(e.pointerId,[x,y])
 if(pointers.size>=2&&pair){
    const p=gesture()
    if(pair[2]>3&&p[2]>3){
       dx+=p[0]-pair[0];dy+=p[1]-pair[1]
       magnify(zoom*p[2]/pair[2],p[0],p[1])
    }
    pair=p;return
 }
 if(!start||start.id!==e.pointerId||zoom<=1)return
 dx=start.dx+x-start.xy[0];dy=start.dy+y-start.xy[1];paint()
})
function end(e){
 if(!pointers.has(e.pointerId))return
 pointers.delete(e.pointerId)
 if(pointers.size<2)pair=null
 if(start&&e.type==='pointerup'&&e.pointerId===start.id){
    const [x,y]=local(e),a=x-start.xy[0],b=y-start.xy[1],now=performance.now()
    if(zoom<=1&&Math.abs(a)>46&&Math.abs(a)>1.5*Math.abs(b))step(a<0?1:-1)
    else if(e.pointerType==='touch'&&Math.hypot(a,b)<10&&now-start.time<360){
       if(previousTap&&now-previousTap.time<340&&Math.hypot(x-previousTap.x,y-previousTap.y)<34){
          toggle(x,y);previousTap=null
       }else previousTap={x,y,time:now}
    }
 }
 start=null
}
for(const t of ['pointercancel','pointerup','lostpointercapture'])stage.addEventListener(t,end)
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey)return
 const key=e.key.toLowerCase()
 if((key===' '||key==='enter')&&e.target.tagName==='BUTTON')return
 switch(key){
   case 'arrowleft':step(-1);break
   case 'arrowright':step(1);break
   case '+':case '=':magnify(zoom*1.4);break
   case '-':magnify(zoom/1.4);break
   case '0':fit();break
   case '1':native();break
   case 'h':recognise(!blind);break
   case 'i':info(panel.hidden);break
   case 'f':full();break
   case ' ':minimal(!clean);break
   case 'escape':if(!panel.hidden)info(false);else if(clean)minimal(false);else fit();break
   case 'home':change(0);break
   case 'end':change(images.length-1);break
   default:return
 }
 e.preventDefault()
})
window.addEventListener('hashchange',()=>{
 const i=images.findIndex(x=>x.code===location.hash.slice(1))
 if(i>=0&&i!==position)change(i)
})
new ResizeObserver(()=>paint()).observe(stage)
new ResizeObserver(refreshPlan).observe($('location'))
change(Math.max(0,images.findIndex(r=>r.code===location.hash.slice(1))))
})()
