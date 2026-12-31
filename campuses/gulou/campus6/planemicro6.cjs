// Close focus insert, re-evaluated from barkAt(), not an enlargement.
'use strict'
const {plan,mesh,audit}=require('./planetree6.cjs')
const {skin}=require('./planebark6.cjs')
const {finalViews,take}=require('./planephoto6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const grid=[8192,16384],area=[4800,9856,2880,1440]
const shot={...finalViews[0],id:'Lime',focus:.802}
const options={width:1728,height:972,samples:8,shadow:3840,aperture:12}
function macro(notify=null){
 const s=skin(...grid,60922,area,notify)
 s.wrap=false
 return s
}
function reframed(s){
 if(s.w!==area[2]||s.h!==area[3])throw Error('Macro tile')
 const src=plan(0),part=mesh(src,7)
 audit(src,part)
 const uv=part.uv
 for(let k=0;k<uv.length;k++){
   const j=k%2
   uv[k]=(uv[k]*grid[j]-area[j])/area[j+2]
 }
 return {parts:[part],coat:[s]}
}
function closeup(s,opt=options,st=shot){
 const q=take([reframed(s)],st,opt)
 if(q.hits[2])throw Error('Macro misses')
 const bytes=jpeg444(opt.width,opt.height,q.pixels[0],96)
 return {bytes,hits:q.hits}
}
function protect(model,st=shot){
 const {view,pass,project}=require('./ashlarlight6.cjs')
 const part=model.parts[0],w=864,h=486,cam=view(st,w,h)
 const prep=project([part],cam)
 const hits=pass(prep,w,h,.5,.5)
 const lo=[1,1],hi=[0,0]
 for(let k=0;k<w*h;k++){
   const p=hits.ix[k]
   if(p<0)throw Error('Missed tile')
   for(let j=0;j<2;j++){
     const v=t=>part.uv[2*part.i[(p>>1)+t]+j]
     const x=v(0)+(v(1)-v(0))*hits.a[k]+(v(2)-v(0))*hits.b[k]
     lo[j]=Math.min(lo[j],x);hi[j]=Math.max(hi[j],x)
   }
 }
 if(Math.min(...lo)<.015||Math.max(...hi)>.985)throw Error('Macro crop too tight')
 return {lo,hi}
}
function detailKit(s){
 const {bundle}=require('./gatepack6.cjs')
 const {png,utf}=require('./gatebytes6.cjs')
 const {w,h}=s
 const note={version:1,seed:60922,tree:0,units:'m',reference:'Platanus.glb TEXCOORD_0',grid,area,
   uvScale:[grid[0]/w,grid[1]/h],uvBias:[-area[0]/w,-area[1]/h],
   sample:'uv * uvScale + uvBias, glTF top left UV. Clamp, feather to parent near border.',
   blender:'v = 1 - ((1 - vBlender) * uvScale.y + uvBias.y)',
   site:'Lower bole lime edge, seed 0. Procedural material only.',
   camera:shot,options}
 const planes=[['Lime-BaseColor_sRGB.png',s.a],['Lime-ORM.png',s.o],['Lime-NormalGL.png',s.n]]
 const files=planes.map(([k,b])=>[k,png(w,h,b)])
 files.push(['Lime.json',utf(JSON.stringify(note,null,2)+'\n')])
 return bundle(files)
}
function verifyDetail(bytes,s){
 const {checkPNG}=require('./planeasset6.cjs')
 const {unutf,crc32}=require('./gatebytes6.cjs')
 const b=new DataView(bytes.buffer,bytes.byteOffset,bytes.length)
 const u=p=>b.getUint32(p,true),v=p=>b.getUint16(p,true)
 let k=0,p=u(bytes.length-6)
 if(v(bytes.length-12)!==4||u(bytes.length-22)!==0x06054b50)throw Error('Tile footer')
 for(let i=0;i<4;i++){
   const a=k+30+v(k+26),payload=bytes.subarray(a,a+u(k+18)),crc=crc32(payload)
   if(u(k)!==0x04034b50||crc!==u(k+14)||crc!==u(p+16)||u(p)!==0x02014b50||
      u(p+42)!==k||u(p+24)!==payload.length||v(k+8))throw Error('Tile CRC')
   if(i<3){
     const raw=checkPNG(payload,s.w,s.h,3),src=[s.a,s.o,s.n][i]
     if(!raw.every((q,k)=>q===src[k]))throw Error('Tile values')
   }else{
     const data=JSON.parse(unutf(payload))
     if(data.area.join()!==area.join()||data.grid.join()!==grid.join())throw Error('UV transform')
   }
   k=a+payload.length;p+=46+v(p+28)
 }
 if(k!==u(bytes.length-6)||p!==bytes.length-22)throw Error('Tile archive length')
 return bytes.length
}
module.exports={protect,detailKit,verifyDetail,macro,reframed,closeup,options,shot,grid,area}
