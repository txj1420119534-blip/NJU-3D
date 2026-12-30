// Absolute frame numbers and stereo cue times of the uninterrupted walk.
// The horizontal axis is cumulative plan distance rather than screen time.
const walk=data.walk,ground=walk?.trace
const inWalk=()=>!!walk&&frame>=walk.first&&frame<walk.stop
const previousCanvasLabel=surface.getAttribute('aria-label')
const mNames=['lens','bearing','alt']
const oldNames=mNames.map(k=>$(k).previousElementSibling.textContent)
const plotX=d=>29+(w-48)*d/walk.horizontal_m
const plotY=z=>h-50-(h-103)*(z+2.14)/5.04
const dot=(g,x,y,r,color,outline='')=>{
 g.beginPath();g.arc(x,y,r,0,2*pi)
 g.fillStyle=color;g.fill()
 if(outline){g.lineWidth=1.5;g.strokeStyle=outline;g.stroke()}
}
function facts(a){
 if(!a)return
 $('lens').textContent=a[5].toFixed(1)+' mm'
 $('alt').textContent=a[2].toFixed(1)+' m'
 $('bearing').textContent=(Math.round((-a[3]+3600)%360)%360)+'°'
}
function sectionUI(){
 if(!walk)return
 if(mode==='section'&&!inWalk())mode='track'
 const active=mode==='section',was=$('chart').classList.contains('section')
 const button=$('section')
 button.hidden=false
 pressed('section',active)
 button.textContent=inWalk()?'剖面':'长镜'
 button.title=active?'轻点剖面逐步查看':'第 48 镜 · 北大楼步行剖面'
 if(active===was)return
 $('chart').classList.toggle('section',active)
 surface.setAttribute('aria-label',active?'北大楼步行纵剖面。按水平路程排布，竖向放大。点按或拖动定位。':previousCanvasLabel)
 const labels=active?['水平路程','眼高','脚步']:oldNames
 for(let i=0;i<3;i++)$(mNames[i]).previousElementSibling.textContent=labels[i]
 $('zone').textContent=active?'步行纵剖面':shots[index]?'机位图':'鼓楼校区'
 if(!active)facts(cameras[frame-start])
}
function profile(){
 ink.setTransform(dpr,0,0,dpr,0,0)
 ink.fillStyle='#142721';ink.fillRect(0,0,w,h)
 ink.textAlign='left';ink.font='11px sans-serif';ink.fillStyle='#d6e1d2'
 ink.fillText('竖向放大',13,30)
 for(const a of ['track','entire'])pressed(a,false)
 const slim=h<221
 const text=(x,y,s,c,align='center',font='10px monospace')=>{
   ink.textAlign=align;ink.font=font;ink.fillStyle=c;ink.fillText(s,x,y)
 }
 const hair=(x0,y0,x1,y1,c,delta=.7)=>{
   ink.lineWidth=delta;ink.strokeStyle=c
   ink.beginPath();ink.moveTo(x0,y0);ink.lineTo(x1,y1);ink.stroke()
 }
 // Tick marks refer to the campus datum. The amber polyline is the eye.
 for(let z=-2;z<3;z+=slim?2:1){
   hair(28,plotY(z),w-16,plotY(z),z?'#36504a':'#507065')
   text(22,plotY(z)+3,z<0?'−'+(-z):String(z),'#a4b5a9','end')
 }
 text(22,plotY(2)+(slim?-10:-12),'m','#a4b5a9','end')
 for(const d of [0,10,20,30]){
   const x=plotX(d)
   hair(x,50,x,h-46,'#354d46')
   text(x,h-13,String(d)+'m','#aabcb0')
 }
 const floorPath=(column)=>{
   ink.beginPath();let prev
   for(const [i,row] of ground.entries()){
     const x=plotX(row[0]),y=plotY(row[column])
     if(!i)ink.moveTo(x,y)
     else if(column===1&&walk.risers.includes(i))ink.lineTo(x,prev)
     ink.lineTo(x,y);prev=y
   }
 }
 floorPath(1);ink.lineTo(w-19,h-46);ink.lineTo(29,h-46);ink.closePath()
 ink.fillStyle='#395348';ink.fill()
 floorPath(1);ink.lineWidth=1.45;ink.strokeStyle='#dae2cc';ink.stroke()
 floorPath(2);ink.lineWidth=1.55;ink.strokeStyle='#e8aa59';ink.stroke()
 for(const [a,kind] of walk.strikes){
   const [d,z]=ground[Math.floor(a)]
   dot(ink,plotX(d),plotY(z),kind==='riser'?1.25:1.62,
       kind==='riser'?'#ffca79':'#e4ecda')
 }
 for(const [d,label] of [[4.2,'小径'],[10.4,'八级'],[15.2,'平台'],[19.5,'七级'],[25.6,'门厅']]){
   const step=label.endsWith('级')
   if(step){
     const l=walk.risers[label==='八级'?0:8],r=walk.risers[label==='八级'?7:14]
     hair(plotX(ground[l][0]),h-46,plotX(ground[r][0]),h-46,'#daa958',2)
   }
   text(plotX(d),h-30,label,step?'#f6c57d':'#d7e3d4','center',slim?'10px sans-serif':'11px sans-serif')
 }
 if(!slim&&w>=290){
   const x=plotX(.5),y=(plotY(1)+plotY(2))*.5+3
   hair(x,y-4,x+11,y-4,'#e8aa59',2)
   text(x+17,y,'眼点','#deb574','left','11px sans-serif')
   dot(ink,x+59,y-4,2.15,'#e4ecda')
   text(x+67,y,'落脚','#d9e1d5','left','11px sans-serif')
 }
 camera()
}
function profileEye(){
 const t=frame-walk.first,[along,z0,z,height]=ground[t]
 const x=plotX(along),y=plotY(z)
 const n=walk.strikes.findLastIndex(([f])=>f<t+1)+1
 let flash=0
 if(n)flash=clip((4-(t-walk.strikes[n-1][0]))/4,0,1)
 ctx.setTransform(dpr,0,0,dpr,0,0)
 ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x,plotY(z0))
 ctx.lineWidth=1.4;ctx.strokeStyle='#ffdb99';ctx.stroke()
 dot(ctx,x,plotY(z0),2.7+flash*2.7,'#fad795','#113029')
 dot(ctx,x,y,4.5,'#ffbe69','#10201b')
 dot(ctx,x,y,7.3,'#ffbf5a0d','#ffda936b')
 $('lens').textContent=along.toFixed(2)+' m'
 $('bearing').textContent=height.toFixed(2)+' m'
 $('alt').textContent=n+' / '+walk.strikes.length
 surface.dataset.frame=String(frame)
}
function locateFoot(x){
 const goal=walk.horizontal_m*(x-29)/(w-48)
 let k=0
 for(let i=1;i<ground.length;i++){
    if(Math.abs(ground[i][0]-goal)<Math.abs(ground[k][0]-goal))k=i
 }
 video.pause()
 seek(k+walk.first-start)
}
$('section').onclick=()=>{
 if(!walk)return
 mode='section'
 if(!inWalk())seek(walk.first-start)
 redraw()
}
