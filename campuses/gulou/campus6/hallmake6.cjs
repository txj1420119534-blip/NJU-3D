// Standalone Node 18+ build. The photographs use the same local metre frame
// and the same material algorithms as the exchange model. Never replace files.
'use strict'
const fs=require('node:fs'),path=require('node:path')
const {createHash}=require('node:crypto')
const {build,decode}=require('./hallpack6.cjs')
const {stage,rig,lamps,shoot,sheet,develop,options}=require('./hallprint6.cjs')
const {init}=require('./hallcoat6.cjs')
const {attach}=require('./hallgrove6.cjs')
const checksum=b=>createHash('sha256').update(b).digest('hex')
function shootExchange(bytes){
  const checked=decode(bytes)
  const data=attach(init(checked.scene,checked.doc.asset.extras.width,checked.maps),lamps)
  return data
}
function test(data,seat='Plumb'){
  const opt={width:184,height:102,samples:2,pair:true,aoRays:1}
  const all=shoot(data,seat,opt)
  const small=[[0,37],[37,82],[82,102]].map(rows=>shoot(data,seat,{...opt,rows}))
  for(const key of ['control','pixels']){
    let n=0
    for(const q of small)for(const c of q[key])if(c!==all[key][n++])throw Error('Row overlap '+key)
    if(n!==all[key].length)throw Error('Missing rows')
  }
  return {seat,opt,counts:all.counts,control:checksum(all.control),latest:checksum(all.pixels)}
}
function picture(data,seat,opt,rows=128,notify=()=>{}){
  const {width:w,height:h}=opt
  if(!Number.isInteger(rows)||rows<1||!rig[seat]||opt.pair||opt.rows)throw Error('Strip settings')
  const buf=new Uint8Array(w*h*3),counts={}
  for(let lo=0;lo<h;lo+=rows){
    const end=Math.min(h,lo+rows)
    const result=shoot(data,seat,{...opt,rows:[lo,end]})
    for(const [k,v] of Object.entries(result.counts))counts[k]=(counts[k]||0)+v
    buf.set(result.pixels,3*w*lo)
    notify(seat,lo,end,h)
  }
  return {bytes:develop(buf,w,h),counts}
}
function main(args){
  const [out,task='model',value='512']=args
  if(!out||fs.existsSync(out)||!['model','proof','hero','verify'].includes(task))throw Error(
    'node hallmake6.cjs NEW_DIRECTORY [model|proof|hero|verify] [model width or existing GLB]')
  fs.mkdirSync(out)
  const record={task,files:{}}
  const write=(name,bytes)=>{
    fs.writeFileSync(path.join(out,name),bytes,{flag:'wx'})
    record.files[name]={bytes:bytes.length,sha256:checksum(bytes)}
    console.log(name,record.files[name])
  }
  if(task==='model'){
    const size=Number(value)
    if(![512,1024].includes(size))throw Error('512 or 1024')
    const view=build(size,x=>console.log(x+'%'))
    record.checks=view.result;record.geometry=view.scene.stats
    write('Fanlight-'+size+'.glb',view.bytes)
  }else if(task==='proof'){
    const data=stage(),image=sheet(data,options,k=>console.log(k))
    record.cameras=rig;record.settings=options;record.hits=image.hits
    record.geometry=data.scene.stats;record.grove=data.grove
    write('Fanlight-Materials.jpg',image.bytes)
  }else{
    const source=fs.readFileSync(value)
    const data=shootExchange(source)
    record.source=checksum(source)
    if(task==='verify')record.verification=test(data)
    else{
      const {presets}=require('./halledition6.cjs')
      const name=args[3]||'Fanlight'
      const preset=presets[name]
      if(!Object.hasOwn(presets,name))throw Error('Unknown print')
      if(data.maps.clay.n!==preset.size)throw Error('Wrong source resolution')
      record.preset=preset
      record.camera=rig[preset.seat]
      const {bytes,counts}=picture(data,preset.seat,preset.settings,preset.rows,console.log)
      record.hits=counts
      write(name+'.jpg',bytes)
    }
  }
  fs.writeFileSync(path.join(out,'fanlight-report.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'})
  return record
}
if(require.main===module)main(process.argv.slice(2))
module.exports={main,picture,shootExchange,test}
