// Allocate a fresh take directory. A continuous selection may span cuts.
// Reuse the two SHA-pinned assets or reconstruct the needed model in memory.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {build,pinned}=require('./mineral6.cjs')
const {make,selected,loadPlate}=require('./ashlar6.cjs')
const {unpack}=require('./ashlarverify6.cjs')
const {setup}=require('./gateshade6.cjs')
const {checksum}=require('./gateoffline6.cjs')
const {settings,tracks,count,camera,render}=require('./materialrail6.cjs')

function cuts(){
  let n=0
  return tracks.map(r=>{
    const start=n
    n+=r.count
    return {name:r.id,asset:r.resource,start,end:n}
  })
}
function open(id,existing){
  const stone=id==='Grain'
  if(!stone&&id!=='Mineral')throw Error('Unknown asset')
  let data
  if(existing){
    const key=stone?'Gulou-1919-Grain.glb':'Gulou-Hankou-Mineral.glb'
    data=new Uint8Array(fs.readFileSync(path.join(existing,key)))
  }else data=stone?make(loadPlate(),3,1,()=>{},true).bytes:build().finish
  if(checksum(data)!==(stone?selected:pinned))throw Error('Model digest '+id)
  return stone?unpack(data):setup(data)
}
function inspect(){
  const seats=cuts()
  let frames=0
  for(const [k,r] of tracks.entries()){
    const range=seats[k]
    if(range.start!==frames||r.count<2)throw Error('Invalid cut')
    let previous
    for(let i=0;i<r.count;i++,frames++){
      const p=camera(r,i),t=p.target||p.at
      const distance=Math.hypot(...p.eye.map((v,i)=>t[i]-v))
      const shift=previous?Math.hypot(...p.eye.map((v,i)=>v-previous.eye[i])):1
      if(!(distance>.1&&shift>0&&shift<=1&&p.lens>5&&Number.isFinite(p.ev)))throw Error('Camera path')
      previous=p
    }
  }
  if(frames!==228||frames!==count||settings.fps!==24)throw Error('Timeline')
  return {models:{Mineral:pinned,Grain:selected},settings,seats,frames}
}
function take(write,from=0,to=count,existing,read=open){
  const meta=inspect(),results=[],loaded=Object.create(null)
  if(!Number.isInteger(from)||!Number.isInteger(to)||from<0||to>count||from>=to)throw Error('Frame interval')
  for(let j=0;j<tracks.length;j++){
    const r=tracks[j],t=meta.seats[j],a=Math.max(from,t.start),b=Math.min(to,t.end)
    if(a>=b)continue
    const model=loaded[r.resource]??=read(r.resource,existing),cache={}
    for(let k=a;k<b;k++){
      const f=render(model,r,k-t.start,settings,cache)
      if(f.record.clipped>f.pixels.length/300)throw Error('Investigate highlight clipping '+k)
      const name='Frame-'+String(k).padStart(4,'0')+'.jpg'
      write(name,f.jpeg)
      results.push({name,k,...f.record})
    }
  }
  if(results.length!==to-from)throw Error('Timeline gap')
  const report={...meta,from,to,results}
  write('take.json',JSON.stringify(report,null,2)+'\n')
  return report
}
function main(args){
  if(![1,3,4].includes(args.length)||fs.existsSync(args[0]))
    throw Error('node materialshoot6.cjs NEW_OUTPUT_DIR [start end [directory_with_glbs]]')
  const out=path.resolve(args[0]),from=args[1]==null?0:Number(args[1]),to=args[2]==null?count:Number(args[2])
  fs.mkdirSync(out)
  const write=(name,b)=>{
    fs.writeFileSync(path.join(out,name),b,{flag:'wx'})
    console.log(name,b.length)
  }
  take(write,from,to,args[3])
}
if(require.main===module)main(process.argv.slice(2))
module.exports={inspect,take,open,cuts}
