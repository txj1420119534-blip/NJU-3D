// Plane bark, lime and weathering. U is the circumference of the seed tree
// and V uses a per-course length along its original platanus.py rings.
// Exfoliation never crosses the material as a painted shadow. Its relief,
// albedo, micro-normal, roughness and ambient occlusion are stored separately.
'use strict'
const {span,top,palette,ringT}=require('./planetree6.cjs')
const {rgb8}=require('./gatebytes6.cjs')
const min=Math.min,max=Math.max,floor=Math.floor,abs=Math.abs
const clamp=(x,a=0,b=1)=>min(b,max(a,x))
const mix=(a,b,v)=>a+(b-a)*v
const blend=x=>x*x*(3-2*x)
const ramp=(a,b,x)=>blend(clamp((x-a)/(b-a)))
function hash(x,y,key){
  let v=Math.imul(x,1597334677)^Math.imul(y,3812015801)^Math.imul(key,1103515245)
  v=Math.imul(v^(v>>>16),0x7feb352d)
  v=Math.imul(v^(v>>>15),0x846ca68b)
  return ((v^(v>>>16))>>>0)/4294967296
}
function field(u,v,n,m,key){
  const x=u*n,y=v*m,a=floor(x),b=floor(y),l=a-n*floor(a/n),r=(l+1)%n
  const fx=blend(x-a),fy=blend(y-b)
  return mix(mix(hash(l,b,key),hash(r,b,key),fx),mix(hash(l,b+1,key),hash(r,b+1,key),fx),fy)-.5
}
const old=palette.map(hex=>[0,1,2].map(i=>parseInt(hex.slice(2*i,2*i+2),16)))
function legacy(data,w,h){
  const raw=new Uint8Array(w*h),base=lab(w,h)
  for(let j=0;j<h;j++){
    const z=clamp(top-(j+.5)*span/h,ringT[0],ringT[8]-.00001)
    const y=ringT.findIndex(v=>v>z)-1
    for(let i=0;i<w;i++)raw[j*w+i]=data.hues[y*17+floor((i+.5)*17/w)]
  }
  for(const p of data.patches){
    const project=([x,y])=>[(p.j+x)*w/17,(top-mix(ringT[p.i],ringT[p.i+1],y))*h/span]
    const P=p.rim.map(project),xs=P.map(q=>q[0]),ys=P.map(q=>q[1])
    const a=floor(min(...xs)),b=floor(max(...xs)),c=max(0,floor(min(...ys))),d=min(h-1,floor(max(...ys)))
    for(let j=c;j<=d;j++)for(let i=a;i<=b;i++){
      let inside=false
      for(let k=0;k<P.length;k++){
        const [x,y]=P[k],[s,t]=P[(k+1)%P.length]
        if((y>j+.5)!==(t>j+.5)&&i+.5<x+(s-x)*(j+.5-y)/(t-y))inside=!inside
      }
      if(inside)raw[j*w+(i+w)%w]=p.col
    }
  }
  // A palette control. The original Blender noise nodes and 5 mm offsets
  // of the separate flake meshes are deliberately excluded.
  for(let i=0;i<raw.length;i++){
    const m=old[raw[i]],p=i*3
    base.a[p]=m[0];base.a[p+1]=m[1];base.a[p+2]=m[2]
    base.o[p]=255;base.o[p+1]=185
    base.n[p]=base.n[p+1]=128;base.n[p+2]=255
  }
  return base
}
function lab(w,h){
  const a=new Uint8Array(w*h*3)
  return {w,h,wrap:true,a,o:new Uint8Array(a.length),n:new Uint8Array(a.length)}
}
function pores(u,z,k){
  const x=u*84,y=z*29,a=floor(x),b=floor(y)
  let nearest=7,next=7
  for(let i=a-1;i<=a+1;i++)for(let j=b-1;j<=b+1;j++){
    const p=(i+168)%84
    const dx=i+.1+.8*hash(p,j,k)-x,dy=j+.1+.8*hash(p,j,k+7)-y
    const d=dx*dx+dy*dy
    if(d<nearest){next=nearest;nearest=d}
    else if(d<next)next=d
  }
  return Math.sqrt(next)-Math.sqrt(nearest)
}
function barkAt(u,z,grain,seed,out){
  const coarse=field(u,z,6,1.9,seed+121)
  const drift=field(u,z,13,3.8,seed+191),flint=field(u,z,123,56,seed+4)
  const spots=field(u,z,372,213,seed+19)
  const x=u+.047*drift+.011*field(u,z,39,17,seed+221)+.0036*flint+.0019*spots
  const y=z+.147*coarse+.021*field(u,z,49,18,seed+408)+.0091*flint+.0026*spots
  const col=field(x,y,10,3.48,seed+31)
  const piece=field(x,y,24,7.9,seed+665)
  const edge=field(x,y,55,18,seed+92)
  const grit=field(x,y,164,67,seed+233)
  const pith=field(x,y,68,3.34,seed+784)
  const skin=field(u,z,916,493,seed+42)
  const fib=field(u+.006*drift+.0017*flint,z,622,54,seed+18)
  const warp=field(x,y,222,9,seed+313)
  const line=field(u+.0028*flint+.006*drift,z,522,25,seed+857)
  const weather=field(x+.21*drift,y,12,2.2,seed+712)
  const speck=grit*.109+spots*.046+grain*.009
  const fresh=col+.36*piece+.25*edge+.26*coarse+speck
  const inlay=field(x,y,16,4.62,seed+177)+.52*edge+.23*pith+.4*weather+.7*speck
  const aged=field(x,y,9,2.8,seed+248)+.58*piece-.29*edge+.28*coarse+.19*pith+speck
  const shell=field(x,y,28,8.4,seed+871)+.23*edge+.28*drift+speck
  const a=ramp(-.174,-.15,fresh),b=ramp(-.071,-.047,inlay)
  const c=ramp(.067,.098,aged),e=ramp(.228,.256,shell)
  const d=.089+.236*a+.27*b+.29*c+.147*e
  const delta=[fresh+.162,inlay+.059,aged-.0825,shell-.242]
  const lip=delta.reduce((p,v)=>abs(p)<abs(v)?p:v,1)
  const q=ramp(.29,.45,drift+.31*coarse+.13*fib)
  const cells=pores(u+.0041*edge+.002*flint+.0016*spots,z+.009*grit+.011*flint,seed+655)
  const fine=ramp(.123,.01,cells)*ramp(-.18,.27,pith+.31*weather+.21*spots)
  const crack=ramp(.041,.006,abs(lip))*(.48+.52*d)
  const split=ramp(.014,.004,abs(lip))*ramp(-.24,.165,grit+.15*spots+.25*pith)
  const curling=ramp(.001,.013,lip)*ramp(.045,.013,lip)
  const pore=ramp(.258,.47,spots+.14*grain+.13*warp)
  const tear=ramp(.25,.46,line+.34*warp+.18*pith)*ramp(.24,.88,d)
  const damp=ramp(.451,-.03,z+.128*drift+.018*edge)
  const stripe=ramp(.28,.46,fib-.17*spots+.05*grain)
  const moss=ramp(.24,.45,weather+.26*grit+.15*pore+.076*grain)*ramp(.53,.82,d)
  const fleck=ramp(.302,.442,skin+.106*grain)
  const mottled=weather*26+piece*6+grit*24+spots*17+skin*23+grain*18
  const value=mottled*.81+fib*11-22*stripe-35*pore-50*tear+23*fleck-11*crack-22*split+8*curling-24*fine
  // Model the edge of diluted lime, dry brush marks and missed low spots.
  const brush=field(u,z,129,4,seed+36)
  const patch=field(u,z,21,6,seed+413)
  const cutoff=1.214+.058*drift+.026*brush+.009*flint+.006*grain
  const dip=ramp(.15,.48,brush+.12*line+.04*grain)
  const crest=ramp(cutoff+.006+dip*.026,cutoff-.006,z)
  const thin=clamp(.869+.22*brush+.106*line+.171*patch-.105*split-.32*tear-.74*damp-.13*pore,.02,.98)
  const lime=crest*thin
  const dirt=damp*(.89+.27*weather+.18*edge)
  for(let k=0;k<3;k++){
    const body=225-37*a-35*b-39*c-19*e-16*d
    const pigment=body+[1,-9,-35][k]+value+(1-k)*(14*pith+14*weather+16*col-11*c+12*e)+(k===1?6*b-4*e:0)+q*8
    const lich=mix(pigment,[124,132,86][k]+mottled,moss*.76)
    const chalk=[216,213,194][k]+brush*19+fib*13+flint*16+skin*21+grain*14-32*pore-21*tear-17*split
    const paint=mix(lich,chalk,lime)
    out[k]=rgb8(mix(paint,paint*(.44-.075*k)+[22,22,9][k],dirt))
  }
  out[3]=rgb8(255-clamp(crack*16+split*42+tear*42+pore*46+fine*24,0,148)*(1-lime*.32))
  out[4]=rgb8(clamp(171+28*coarse+24*flint+grain*16+lime*26+crack*16+tear*17+9*moss-49*dirt,112,237))
  out[5]=(a*.41+b*.52+c*.72+e*.42+curling*.343-split*.48-crack*.12-fine*.233+weather*.68+
    pith*.62+edge*.48+grit*.19-moss*.038+fib*.16+.113*grain+.089*skin-.49*pore-.81*tear-.18*stripe+
    .07*fleck+.38*lime+.21*brush*lime)*.001
}
function skin(w=2048,h=3072,seed=60922,area=null,notify=null){
  const [x0,y0,W,H]=area||[0,0,w,h]
  if(W+x0>w||H+y0>h||x0<0||y0<0||W<1||H<1)throw Error('Texture crop')
  const m=lab(W,H),height=new Float32Array(W*H),v=new Float64Array(6)
  for(let j=0,k=0;j<H;j++)for(let i=0;i<W;i++,k++){
    if(notify&&i===0&&(j&63)===0)notify(j/H)
    const x=i+x0,y=j+y0
    barkAt((x+.5)/w,top-(y+.5)*span/h,hash(x,y,seed+297)-.5,seed,v)
    m.a[k*3]=v[0];m.a[k*3+1]=v[1];m.a[k*3+2]=v[2]
    m.o[k*3]=v[3];m.o[k*3+1]=v[4]
    height[k]=v[5]
  }
  // Central differences in metres. At U=0 sample the opposite side.
  const dx=w/(2*2.17),dy=h/(2*span)
  for(let j=0,k=0;j<H;j++)for(let i=0;i<W;i++,k++){
    const r=(height[i?k-1:area?k:k+W-1]-height[i+1<W?k+1:area?k:k-W+1])*dx
    const s=(height[j+1<H?k+W:k]-height[j?k-W:k])*dy
    const normal=127.5/Math.sqrt(1+r*r+s*s)
    m.n[k*3]=rgb8(127.5+r*normal);m.n[k*3+1]=rgb8(127.5+s*normal)
    m.n[k*3+2]=rgb8(127.5+normal)
  }
  if(notify)notify(1)
  m.seed=seed;m.height=height
  return m
}
module.exports={skin,legacy,barkAt,hash,field,lab}
