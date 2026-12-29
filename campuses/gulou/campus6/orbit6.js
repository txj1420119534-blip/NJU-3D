const find=id=>document.getElementById(id)
const data=JSON.parse(find('data').textContent)
find('data').remove()
const {nodes,border,side,plan}=data
const count=nodes.length,tile=side+2*border
const rad=Math.PI/180, clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const pad=n=>String(n).padStart(2,'0')
let sky=find('sky')
let current=-1,ticket=0,ready=false,atlas=null,frame=null
let yaw=0,pitch=0,angle=64,quiet=false,engine=null
let moving=false,lastPoint=0,finish=null
const pointer=new Map()
const recipe=()=>{
 const h=yaw*rad,v=pitch*rad,ca=Math.cos(h),sa=Math.sin(h),cv=Math.cos(v),sv=Math.sin(v)
 return [[sa*cv,ca*cv,sv],[ca,-sa,0],[-sa*sv,-ca*sv,cv],Math.tan(.5*rad*angle)]
}
function compile(gl,type,code){
 const part=gl.createShader(type)
 gl.shaderSource(part,code)
 gl.compileShader(part)
 if(!gl.getShaderParameter(part,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(part))
 return part
}
function hardware(canvas){
 const gl=canvas.getContext('webgl',{alpha:false,depth:false,stencil:false,antialias:false,preserveDrawingBuffer:true})
 if(!gl||gl.getParameter(gl.MAX_TEXTURE_SIZE)<3*tile)return null
 const code=gl.createProgram()
 gl.attachShader(code,compile(gl,gl.VERTEX_SHADER,
 'attribute vec2 a; varying vec2 p; void main(){p=a;gl_Position=vec4(a,0.,1.);}'))
 gl.attachShader(code,compile(gl,gl.FRAGMENT_SHADER,
 'precision highp float;varying vec2 p;uniform vec3 f,r,u;uniform float scale;uniform sampler2D im;\n'+
 'void main(){vec3 d=f+p.x*r+p.y*u;float x=d.x,y=d.y,z=d.z,i;vec3 m=abs(d);vec2 uv;\n'+
 'if(m.y>=m.x&&m.y>=m.z){if(y>=0.){i=0.;uv=vec2(x,-z);}else{i=2.;uv=vec2(-x,-z);}uv/=m.y;}\n'+
 'else if(m.x>=m.z){if(x>=0.){i=1.;uv=vec2(-y,-z);}else{i=3.;uv=vec2(y,-z);}uv/=m.x;}\n'+
 'else{if(z>=0.){i=4.;uv=vec2(x,y);}else{i=5.;uv=vec2(x,-y);}uv/=m.z;}\n'+
 'vec2 cell=vec2(mod(i,3.),floor(i/3.));gl_FragColor=texture2D(im,(cell+vec2(.5)+uv*scale)/vec2(3.,2.));}'))
 gl.linkProgram(code)
 if(!gl.getProgramParameter(code,gl.LINK_STATUS))throw Error('着色器无法载入')
 gl.useProgram(code)
 const a=gl.getAttribLocation(code,'a')
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW)
 gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(a)
 const tex=gl.createTexture()
 gl.bindTexture(gl.TEXTURE_2D,tex)
 for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR)
 for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE)
 const loc=n=>gl.getUniformLocation(code,n)
 const F=loc('f'),R=loc('r'),U=loc('u')
 gl.uniform1i(loc('im'),0);gl.uniform1f(loc('scale'),.5*side/tile)
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false)
 gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE)
 return {name:'WebGL',res:4700000,upload(img){
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img)
   if(gl.getError()!==gl.NO_ERROR)throw Error('无法上传贴图')
 },draw(w,h,f,r,u,t){
   gl.viewport(0,0,w,h);gl.uniform3fv(F,f)
   gl.uniform3fv(R,r.map(x=>x*t*w/h));gl.uniform3fv(U,u.map(x=>x*t))
   gl.drawArrays(gl.TRIANGLES,0,3)
 }}
}
function software(canvas){
 const ctx=canvas.getContext('2d',{alpha:false})
 if(!ctx)throw Error('浏览器无法显示环景')
 let pixels=null,out=null
 return {name:'Canvas',res:2080000,upload(img){
  const box=document.createElement('canvas')
  box.width=tile*3;box.height=tile*2
  const pen=box.getContext('2d',{willReadFrequently:true,alpha:false})
  pen.drawImage(img,0,0)
  pixels=pen.getImageData(0,0,box.width,box.height).data
  box.width=box.height=1
 },draw(w,h,f,r,u,t){
  if(!out||out.width!==w||out.height!==h)out=ctx.createImageData(w,h)
  const dst=out.data,stride=tile*12,b=.5*tile-.5,size=side*.5,unit=2*t/h
  let j=0
  for(let row=0;row<h;row++){
   const y0=(h*.5-row-.5)*unit
   const k0=f[0]+y0*u[0],k1=f[1]+y0*u[1],k2=f[2]+y0*u[2]
   for(let col=0;col<w;col++){
    const x0=(col+.5-w*.5)*unit
    const x=k0+x0*r[0],y=k1+x0*r[1],z=k2+x0*r[2]
    const a=Math.abs(x),c=Math.abs(y),e=Math.abs(z)
    let i,s,v,k
    if(c>=a&&c>=e){if(y>=0){i=0;s=x}else{i=2;s=-x}v=-z;k=size/c}
    else if(a>=e){if(x>=0){i=1;s=-y}else{i=3;s=y}v=-z;k=size/a}
    else{if(z>=0){i=4;v=y}else{i=5;v=-y}s=x;k=size/e}
    const sx=s*k+b+i%3*tile,sy=v*k+b+(i>=3?tile:0)
    const x1=sx|0,y1=sy|0,p=x1*4+y1*stride
    const ax=sx-x1,ay=sy-y1,aa=(1-ax)*(1-ay),ab=ax*(1-ay),ba=(1-ax)*ay,bb=ax*ay
    for(let o=p;o<p+3;o++)dst[j++]=pixels[o]*aa+pixels[o+4]*ab+pixels[o+stride]*ba+pixels[o+stride+4]*bb
    dst[j++]=255
   }
  }
  ctx.putImageData(out,0,0)
 }}
}
function dimensions(){
 const wide=Math.max(1,sky.clientWidth),high=Math.max(1,sky.clientHeight)
 const cap=moving&&engine.name==='Canvas'?268000:engine.res
 const scale=Math.min(window.devicePixelRatio||1,2.2,Math.sqrt(cap/(wide*high)))
 return [Math.max(1,Math.round(wide*scale)),Math.max(1,Math.round(high*scale))]
}
function draw(){
 frame=null
 if(!ready)return
 const [w,h]=dimensions()
 if(sky.width!==w||sky.height!==h){sky.width=w;sky.height=h}
 engine.draw(w,h,...recipe())
 const h0=(Math.round(yaw)%360+360)%360
 find('heading').textContent=String(h0).padStart(3,'0')+'°'
 find('pointer').setAttribute('transform','rotate('+(-yaw)+' 20 20)')
 find('lens').textContent=Math.round(angle)+'°'
 sky.dataset.position=[current+1,yaw.toFixed(3),pitch.toFixed(3),angle.toFixed(2)].join(' ')
 sky.dataset.engine=engine.name
 sky.dataset.ready='1'
}
function refresh(fast=false){
 if(fast){
  moving=true
  clearTimeout(finish)
  finish=setTimeout(()=>{moving=false;refresh()},145)
 }
 if(frame===null)frame=requestAnimationFrame(draw)
}
function fail(msg){
 find('notice').hidden=false
 find('notice').textContent=msg
}
function setCamera(x,y,a=angle,fast=false){
 yaw=(x%360+360)%360;pitch=clamp(y,-90,90);angle=clamp(a,28,97)
 if(find('mapdialog').open)drawMap()
 refresh(fast)
}
function home(){
 if(current<0)return
 const item=nodes[current]
 setCamera(-item.eye[3],item.eye[4],64)
}
function cpu(){
 const fresh=sky.cloneNode(false)
 sky.replaceWith(fresh);sky=fresh
 engine=software(sky)
 controls()
}
function init(){
 try{if(!new URLSearchParams(location.search).has('cpu'))engine=hardware(sky)}catch(e){engine=null}
 if(!engine){cpu();return}
 controls()
 sky.addEventListener('webglcontextlost',ev=>{
  ev.preventDefault()
  cpu()
  if(atlas){engine.upload(atlas);refresh()}
 })
}
function quietMode(flag){
 quiet=flag
 document.body.classList.toggle('quiet',flag)
 find('film').inert=flag
 find('unhide').hidden=!flag
 dismiss()
 sky.focus({preventScroll:true})
}
function dismiss(){find('intro').hidden=true}
function view(node){
 const t=node.frame
 const tc=[Math.floor(t/1440),Math.floor(t/24)%60,t%24]
 find('tc').textContent='正片　'+tc.map(pad).join(' : ')
 find('title').textContent=node.title
 find('num').textContent=pad(node.key)
 find('of').textContent='/ '+pad(count)
 find('remark').textContent=node.text
 find('status').textContent='360°　/　F'+String(t).padStart(4,'0')+'　/　'+engine.name
 find('source').textContent='每面 '+side+' × '+side+' 像素，'+data.samples+' 次采样。共 '+nodes.length+' 个机位。'
 for(const sel of ['list','places']){
  const items=find(sel).children
  for(let i=0;i<count;i++)items[i].setAttribute('aria-current',String(i===current))
 }
 const list=find('list'),here=list.children[current]
 list.scrollLeft=here.offsetLeft-list.firstElementChild.offsetLeft-list.clientWidth/2+here.offsetWidth/2
}
async function choose(index){
 const key=((index%count)+count)%count
 const stamp=++ticket
 sky.dataset.ready='0'
 const node=nodes[key]
 if(find('mapdialog').open)find('mapdialog').close()
 const notice=find('notice')
 notice.hidden=false;notice.textContent=quiet?'正在载入…':'正在载入　'+node.title
 try{
  const im=new Image()
  im.src='data:image/jpeg;base64,'+node.atlas
  await im.decode()
  if(stamp!==ticket)return
  if(im.width!==tile*3||im.height!==tile*2)throw Error('环景尺寸有误')
  try{engine.upload(im)}catch(e){if(engine.name==='Canvas')throw e;cpu();engine.upload(im)}
  const first=current<0
  current=key;atlas=im;ready=true
  pointer.clear()
  view(node);home()
  if(location.hash!=='#'+node.key){
   try{history.replaceState(null,'','#'+node.key)}catch{}
  }
  notice.hidden=true
  if(first){find('intro').hidden=false;setTimeout(dismiss,4700)}
  if(find('mapdialog').open)drawMap()
 }catch(e){
  if(stamp===ticket)fail('无法打开这个机位，请选择其他地点')
 }
}
function zoom(step){setCamera(yaw,pitch,angle+step,true)}
function controls(){
 let wasMoved=false,then=0
 const two=()=>Array.from(pointer.values())
 const dist=p=>Math.hypot(p[1].x-p[0].x,p[1].y-p[0].y)
 sky.onpointerdown=ev=>{
  if(ev.button!==0||!ready)return
  dismiss()
  sky.setPointerCapture(ev.pointerId)
  pointer.set(ev.pointerId,{x:ev.clientX,y:ev.clientY})
  if(pointer.size===1){wasMoved=false;then=performance.now();lastPoint=0}
  else wasMoved=true
 }
 sky.onpointermove=ev=>{
  const old=pointer.get(ev.pointerId)
  if(!old)return
  const prior=two()
  const ax=ev.clientX-old.x,ay=ev.clientY-old.y
  pointer.set(ev.pointerId,{x:ev.clientX,y:ev.clientY})
  lastPoint+=Math.abs(ax)+Math.abs(ay)
  if(lastPoint>4)wasMoved=true
  if(pointer.size===2){
   const a=2*Math.atan(Math.tan(angle*rad/2)*dist(prior)/Math.max(1,dist(two())))/rad
   setCamera(yaw,pitch,a,true)
  }else if(pointer.size===1&&wasMoved){
   const k=angle/Math.max(sky.clientHeight,1)
   setCamera(yaw-ax*k,pitch+ay*k,angle,true)
  }
 }
 sky.onpointerup=ev=>{
  if(!pointer.has(ev.pointerId))return
  pointer.delete(ev.pointerId)
  if(!wasMoved&&performance.now()-then<420&&pointer.size===0)quietMode(!quiet)
 }
 sky.onpointercancel=ev=>pointer.delete(ev.pointerId)
 sky.onlostpointercapture=ev=>pointer.delete(ev.pointerId)
 sky.onwheel=ev=>{
  ev.preventDefault();dismiss()
  zoom(clamp(ev.deltaY*(ev.deltaMode===0?.035:2.5),-12,12))
 }
}
function fullscreen(){
 if(document.fullscreenElement)document.exitFullscreen().catch(()=>{})
 else if(document.fullscreenEnabled)document.documentElement.requestFullscreen().catch(()=>{})
}
function change(d){choose(Math.max(0,current)+d)}
function openMap(){
 if(current<0)return
 dismiss();drawMap();find('mapdialog').showModal()
}
function drawMap(){
 const panel=find('drawing'),ns='http://www.w3.org/2000/svg'
 panel.replaceChildren()
 const add=(p,t,attrs,text)=>{
  const v=document.createElementNS(ns,t)
  for(const [key,x] of Object.entries(attrs))v.setAttribute(key,x)
  if(text!==undefined)v.textContent=text
  p.appendChild(v);return v
 }
 const k={fill:'#eddfc4','font-family':'system-ui','text-anchor':'middle','font-size':12}
 for(const [fill,d] of plan.layers)add(panel,'path',{d,fill,'fill-rule':'evenodd'})
 const s=plan.scale
 add(panel,'path',{d:'M16 542h'+s+'m0 -3v6M16 539v6',fill:'none',stroke:'#d4dfca'})
 add(panel,'text',{...k,x:16+s/2,y:531},'100 m')
 add(panel,'text',{...k,x:513,y:23},'N')
 add(panel,'path',{d:'M513 28l5 19-5-3-5 3Z',fill:'#e0c98d'})
 for(const n of nodes){
  const [x,y,cx,cy]=n.map,live=n.key===current+1
  const color=live?'#ffc174':'#e6edd7'
  add(panel,'path',{d:'M'+x+' '+y+'L'+cx+' '+cy,stroke:color,'stroke-width':1.4})
  add(panel,'circle',{cx:x,cy:y,r:3,fill:color,stroke:'#14382c'})
 }
 const [x,y]=nodes[current].map
 add(panel,'path',{d:'M-6 -8L0 -26L6 -8L0 -11Z',fill:'#ffb769',stroke:'#092f24',transform:'translate('+x+' '+y+')rotate('+yaw+')'})
 for(const n of nodes){
  const [,,cx,cy]=n.map,active=n.key===current+1
  const g=add(panel,'g',{role:'button',tabindex:0,'aria-label':n.title,transform:'translate('+cx+' '+cy+')'})
  const fill=active?'#ffbf78':'#102e28'
  add(g,'circle',{r:15,fill,stroke:active?'#ffe7ac':'#eaf1d5','stroke-width':1.5})
  add(g,'text',{...k,y:4.5,fill:active?'#0c251a':'#ffedcd','font-weight':'600'},pad(n.key))
  g.onclick=()=>choose(n.key-1)
  g.onkeydown=ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();g.onclick()}}
 }
}
for(const n of nodes){
 const i=n.key-1,b=document.createElement('button'),p=document.createElement('button')
 b.className='station';b.title=n.title
 b.setAttribute('aria-label',n.title)
 const img=document.createElement('img')
 img.alt='';img.src='data:image/jpeg;base64,'+n.thumb
 const text=document.createElement('span');text.textContent=n.title
 b.append(img,text)
 const label=document.createElement('small');label.textContent=pad(n.key)
 p.append(label,document.createTextNode(n.title))
 b.onclick=p.onclick=()=>choose(i)
 find('list').appendChild(b);find('places').appendChild(p)
}
find('before').onclick=()=>change(-1)
find('after').onclick=()=>change(1)
find('reset').onclick=home
find('minus').onclick=()=>zoom(8)
find('plus').onclick=()=>zoom(-8)
find('openmap').onclick=openMap
find('openhelp').onclick=()=>{dismiss();find('guide').showModal()}
find('compass').onclick=()=>setCamera(0,0)
find('fs').onclick=fullscreen
if(!document.fullscreenEnabled)find('fs').style.display='none'
find('hide').onclick=()=>quietMode(true)
find('unhide').onclick=()=>quietMode(false)
for(const btn of document.querySelectorAll('dialog .close'))btn.onclick=()=>btn.closest('dialog').close()
addEventListener('resize',()=>refresh())
addEventListener('keydown',ev=>{
 if(!ready||ev.ctrlKey||ev.altKey||ev.metaKey||document.querySelector('dialog[open]'))return
 const d=(ev.shiftKey?13:5)*angle/64
 switch(ev.key.toLowerCase()){
  case 'arrowleft':setCamera(yaw-d,pitch,angle,true);break
  case 'arrowright':setCamera(yaw+d,pitch,angle,true);break
  case 'arrowup':setCamera(yaw,pitch+d,angle,true);break
  case 'arrowdown':setCamera(yaw,pitch-d,angle,true);break
  case '=':case '+':zoom(-5);break
  case '-':case '_':zoom(5);break
  case 'h':quietMode(!quiet);break
  case 'escape':if(quiet)quietMode(false);break
  case 'f':fullscreen();break
  case 'm':openMap();break
  case 'n':setCamera(0,0);break
  case 'r':home();break
  case '[':change(-1);break
  case ']':change(1);break
  default:return
 }
 dismiss();ev.preventDefault()
})
addEventListener('hashchange',()=>{
 const hint=Number(location.hash.slice(1))
 if(Number.isInteger(hint)&&hint>=1&&hint<=count&&hint!==current+1)choose(hint-1)
})
function launch(){
 init()
 const hint=Number(location.hash.slice(1))
 const target=Number.isInteger(hint)&&hint>=1&&hint<=count?hint-1:data.start-1
 choose(target)
}
try{launch()}catch(e){fail('未能启动全景，请换用支持 Canvas 的浏览器')}
