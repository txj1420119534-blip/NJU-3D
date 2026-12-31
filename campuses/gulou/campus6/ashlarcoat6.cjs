// An unlit stone finish in metres. The date, ribbing and overall relief are
// inherited. Additional fine aggregate and shallow pits are estimates.
'use strict'
const {concat,utf,unutf,align,png,rgb8}=require('./gatebytes6.cjs')
const die=require('./die6.js')
const {anchor}=require('./ashlarread6.cjs')
const min=Math.min,max=Math.max,floor=Math.floor,clamp=(v,a=0,b=1)=>min(b,max(a,v))
const lerp=(a,b,q)=>a+(b-a)*q
const smooth=x=>x*x*(3-2*x)
const edge=(a,b,v)=>smooth(clamp((v-a)/(b-a)))
function hash(x,y,z,seed){
  let v=(Math.imul(1597334677,x)^Math.imul(3812015801,y)^Math.imul(2798796415,z)^seed)>>>0
  v=Math.imul(v^(v>>>16),0x7feb352d)
  v=Math.imul(v^(v>>>15),0x846ca68b)
  return ((v^(v>>>16))>>>0)/4294967296
}
function stone(x,y,z,f,seed){
  const u=x*f,v=y*f,w=z*f,a=floor(u),b=floor(v),c=floor(w)
  const dx=smooth(u-a),dy=smooth(v-b),dz=smooth(w-c)
  const k=lerp(hash(a,b,c,seed),hash(a+1,b,c,seed),dx)
  const l=lerp(hash(a,b+1,c,seed),hash(a+1,b+1,c,seed),dx)
  const m=lerp(hash(a,b,c+1,seed),hash(a+1,b,c+1,seed),dx)
  const n=lerp(hash(a,b+1,c+1,seed),hash(a+1,b+1,c+1,seed),dx)
  return lerp(lerp(k,l,dy),lerp(m,n,dy),dz)-.5
}
function field2(x,y,seed){
  const a=floor(x),b=floor(y),dx=smooth(x-a),dy=smooth(y-b)
  return lerp(lerp(hash(a,b,0,seed),hash(a+1,b,0,seed),dx),
    lerp(hash(a,b+1,0,seed),hash(a+1,b+1,0,seed),dx),dy)-.5
}
const front={name:'Face',N:[0,0,1],T:[1,0,0],V:[0,-1,0],A:[-.603,.179,0],w:1.206,h:.358}
const rects=[
  {name:'Back',N:[0,0,-1],T:[-1,0,0],V:[0,-1,0],A:[.603,.179,-.159],w:1.206,h:.358,rect:[8,8,1536,456]},
  {name:'Top',N:[0,1,0],T:[1,0,0],V:[0,0,1],A:[-.603,.179,-.159],w:1.206,h:.163,rect:[8,480,1536,208]},
  {name:'Bottom',N:[0,-1,0],T:[1,0,0],V:[0,0,-1],A:[-.603,-.179,.004],w:1.206,h:.163,rect:[8,704,1536,208]},
  {name:'Left',N:[-1,0,0],T:[0,0,1],V:[0,-1,0],A:[-.603,.179,-.159],w:.163,h:.358,rect:[1560,8,216,456]},
  {name:'Right',N:[1,0,0],T:[0,0,-1],V:[0,-1,0],A:[.603,.179,.004],w:.163,h:.358,rect:[1560,480,216,456]}
]
const atlas=[1792,944]
// The second atlas gives the five returns the same nominal density as the face.
const fineLayout=[[8,8,2304,684],[8,708,2304,312],[8,1036,2304,312],[2328,8,312,684],[2328,708,312,684]]
const fineRects=rects.map((r,i)=>({...r,rect:fineLayout[i]})),fineAtlas=[2656,1408]
function projectBack(raw,planes=rects,size=atlas){
  const {p,n}=raw,count=p.length/3,t=new Float32Array(4*count),uv=new Float32Array(2*count)
  for(let i=0;i<count;i++){
    const a=i*3,b=i*2
    const q=planes.find(r=>n[a]===r.N[0]&&n[a+1]===r.N[1]&&n[a+2]===r.N[2])
    if(!q)throw Error('Unexpected plane')
    const dx=p[a]-q.A[0],dy=p[a+1]-q.A[1],dz=p[a+2]-q.A[2]
    const project=v=>dx*v[0]+dy*v[1]+dz*v[2]
    const s=project(q.T)/q.w,r=project(q.V)/q.h
    if(s< -1e-6||r< -1e-6||s>1.000001||r>1.000001)throw Error('Outside unwrap')
    uv[b]=(q.rect[0]+q.rect[2]*s)/size[0]
    uv[b+1]=(q.rect[1]+q.rect[3]*r)/size[1]
    t.set(q.T,i*4);t[4*i+3]=1
  }
  return {...raw,t,uv}
}
function buffers(w,h){
  const a=new Uint8Array(w*h*3),o=new Uint8Array(a.length),n=new Uint8Array(a.length)
  for(let i=0;i<a.length;i+=3){
    a[i]=164;a[i+1]=158;a[i+2]=149;o[i]=255;o[i+1]=187
    n[i]=n[i+1]=128;n[i+2]=255
  }
  return {w,h,a,o,n}
}
function portion(src,target,face,finish=1,fine=false){
  const isFace=face===front
  const [left,top,w,h]=isFace?[0,0,target.w,target.h]:face.rect
  const [baked,orm,bump]=src.images.map(v=>v.data)
  const extra=isFace?0:8
  const pitch=w+2*extra,rows=h+2*extra,rowSize=target.w,geo=src.parts[0].p
  const micro=new Float32Array(pitch*rows),tangent=new Float32Array(2*pitch*rows)
  const {T,V,A}=face
  for(let j=0;j<rows;j++){
    const v=clamp((j-extra+.5)/h)
    for(let i=0;i<pitch;i++){
      const u=clamp((i-extra+.5)/w),k=j*pitch+i,addr=((j-extra+top)*rowSize+i-extra+left)*3
      const X=A[0]+face.w*u*T[0]+face.h*v*V[0]
      const Y=A[1]+face.w*u*T[1]+face.h*v*V[1]
      let Z=A[2]+face.w*u*T[2]+face.h*v*V[2]
      let a=0,b=0,c=0,d=0,fx=0,fy=0
      if(isFace){
        const x=u*1030,y=(1-v)*292,lx=floor(x),ly=floor(y),e=(ly*1031+lx)*3+2
        Z=lerp(lerp(geo[e],geo[e+3],x-lx),lerp(geo[e+3093],geo[e+3096],x-lx),y-ly)
        const s=clamp(768*u-.5,0,766.99999),t=clamp(228*v-.5,0,226.99999)
        const p=floor(s),q=floor(t)
        a=(q*768+p)*3;b=a+3;c=a+2304;d=c+3;fx=s-p;fy=t-q
      }
      const sample=(map,n)=>lerp(lerp(map[a+n],map[b+n],fx),lerp(map[c+n],map[d+n],fx),fy)
      const layer=stone(X+.23*Y,Y,Z,14,402)
      const band=stone(.7*X-.13*Y,1.21*Y,Z,51,661)
      const chips=hash(i,j,face.N[0],913)-.5
      let grit,crystals,pits,lime,banding,pepper,feldspar,swirl
      if(fine){
        // An orthogonal frame through the solid, independent of the six UV planes.
        const p0=.36*X+.48*Y-.8*Z,p1=-.8*X+.6*Y,p2=.48*X+.64*Y+.6*Z
        grit=stone(p0,p1,p2,367,109)*1.24
        crystals=stone(p1,p0,p2,849,571)*1.24
        banding=stone(p0+grit*.0015,p1,p2-crystals*.001,203,379)
        swirl=stone(.77*X+.25*Z,Y+.17*X,Z,34,331)
        pepper=edge(.326,.5,banding+.06*swirl+.16*grit+.065*chips)
        feldspar=edge(.35,.51,grit+.17*chips-.11*banding)
        pits=edge(.30,.46,grit+chips*.13+band*.12);lime=edge(.23,.47,crystals-.12*grit)
      }else{
        grit=field2((X+Z*.8)*361,(Y+Z*.36)*357,102)
        crystals=field2((X+Y*.33+Z*.4)*849,(Y-X*.18+Z*.93)*973,569)
        pits=edge(.30,.46,grit+chips*.11+band*.052);lime=edge(.23,.47,crystals-.12*grit)
      }
      // Restrict the extra grime to the face of the incised date. The
      // original ribbed field on the right has a different cutting depth.
      const recess=isFace&&X<-.025?edge(.010,.019,-Z):0
      const wet=edge(.112,.184,-Y+.026*layer+.008*band)
      const flow=field2((X+Z*.25)*180,Y*7,537)
      const run=edge(.12,.43,flow)*edge(.025,.16,-Y+.04*layer)
      const hue=layer*.59+band*.58
      const weather=wet*(.49+.23*flow)+run*.37
      const mineral=fine?(finish*(chips*23+grit*23+crystals*15+lime*17-pits*39+banding*9+swirl*4-feldspar*17-pepper*(isFace?41:76))):
        finish*(chips*20+grit*16+crystals*14+lime*13-pits*37)
      const mottled=fine?(isFace?layer*6+band*5:layer*54+band*33):
        isFace?layer*6+band*5:layer*57+band*29
      const shade=mottled+mineral-weather*24
      const damp=1-(wet*.058+recess*.05)
      for(let h=0;h<3;h++){
        const raw=isFace?sample(baked,h):174-h*6.1
        const body=raw*(1-.085*recess)
        const tint=(1-h)*(hue*4.5+weather*3.2)
        target.a[addr+h]=rgb8(body*damp+(shade+tint)*(.92-.47*recess))
      }
      const oldAO=isFace?sample(orm,0):253
      target.o[addr]=fine?(rgb8(oldAO*(1-clamp(.17*pits*finish+.22*pepper*finish,0,.87))*(1-.036*weather))):
        rgb8(oldAO*(1-.21*pits*finish)*(1-.036*weather))
      target.o[addr+1]=fine?(rgb8(clamp((isFace?sample(orm,1):180)+6*band+finish*(chips*23+grit*17+pits*32-lime*33-pepper*29)-21*weather,104,239))):
        rgb8(clamp((isFace?sample(orm,1):180)+6*band+finish*(chips*19+grit*13+pits*28-lime*16)-21*weather,104,239))
      target.o[addr+2]=0
      micro[k]=fine?(finish*((chips*.029+grit*.065+crystals*.042-pits*.111+lime*.016-pepper*.129-feldspar*.072)*.001)):
        finish*((chips*.017+grit*.048+crystals*.035-pits*.098+lime*.013)*.001)
      if(isFace){
        const nz=max(.19,sample(bump,2)/127.5-1)
        tangent[2*k]=(sample(bump,0)/127.5-1)/nz*.88
        tangent[2*k+1]=(sample(bump,1)/127.5-1)/nz*.88
      }
    }
  }
  // OpenGL +Y along the upward bitangent, opposite increasing image row.
  for(let j=0;j<rows;j++)for(let i=0;i<pitch;i++){
    const k=j*pitch+i,addr=((j-extra+top)*rowSize+i-extra+left)*3
    const dx=(micro[j*pitch+max(i-1,0)]-micro[j*pitch+min(i+1,pitch-1)])*(.5*w/face.w)
    const dy=(micro[min(j+1,rows-1)*pitch+i]-micro[max(j-1,0)*pitch+i])*(.5*h/face.h)
    const x=tangent[k*2]+dx,y=tangent[k*2+1]+dy
    const scale=127.5/Math.sqrt(x*x+y*y+1)
    target.n[addr]=rgb8(127.5+x*scale);target.n[addr+1]=rgb8(127.5+y*scale)
    target.n[addr+2]=rgb8(127.5+scale)
  }
}
function coat(src,rate=3,finish=1,fine=false){
  if(![1,2,3,4].includes(rate)||finish<0||finish>2)throw Error('Stone finish scale')
  const face=buffers(768*rate,228*rate)
  const size=fine?fineAtlas:atlas,planes=fine?fineRects:rects
  portion(src,face,front,finish,fine)
  const side=buffers(...size)
  for(const rect of planes)portion(src,side,rect,finish,fine)
  return {face,side,parts:[src.parts[0],projectBack(src.parts[1],planes,size)],rate,finish,size,planes,fine}
}
function glb(src,coat){
  const textures=[coat.face,coat.side].flatMap(({w,h,a,o,n})=>[a,o,n].map(p=>png(w,h,p)))
  const base=die.glb(src.info,coat.parts,textures),dv=new DataView(base.buffer)
  const size=dv.getUint32(12,true),m=JSON.parse(unutf(base.subarray(20,20+size)))
  const side=m.materials[1]
  m.asset.generator='NJU-3D / Gulou 06 / Ashlar'
  m.asset.extras={control:anchor,surface:'Estimated stone. Original sculpt and placement retained.',
    front:[coat.face.w,coat.face.h],sides:coat.size,planes:coat.planes,finish:coat.finish,padding:8}
  if(coat.fine){
    m.asset.generator+=' / Grain'
    m.asset.extras.edition='Grain'
  }
  m.images.forEach((im,i)=>{im.name='G06_1919_'+(i<3?'Face_':'Return_')+['Albedo','ORM','NormalGL'][i%3]})
  side.pbrMetallicRoughness={baseColorTexture:{index:3},metallicRoughnessTexture:{index:4},metallicFactor:0,roughnessFactor:1}
  side.occlusionTexture={index:4};side.normalTexture={index:5}
  const j=utf(JSON.stringify(m)),len=align(j.length)
  const header=new Uint8Array(20+len),d=new DataView(header.buffer),body=base.subarray(20+size)
  header.fill(32);header.set(j,20)
  for(const [k,v] of [0x46546c67,2,header.length+body.length,len,0x4e4f534a].entries())d.setUint32(4*k,v,true)
  return concat([header,body])
}
module.exports={front,rects,atlas,fineRects,fineAtlas,projectBack,coat,glb}
