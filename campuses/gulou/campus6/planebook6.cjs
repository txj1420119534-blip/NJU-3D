// Build a single local file. No network, CDN, tracking or third-party engine.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {checksum}=require('./gateoffline6.cjs')
const modules=['gatebytes6.cjs','gatecast6.cjs','planeuniform6.cjs','planetree6.cjs','planebark6.cjs',
  'planeasset6.cjs','gatepack6.cjs','gateshade6.cjs','gate4446.cjs','planephoto6.cjs',
  'ashlarlight6.cjs','planemicro6.cjs','gatejpeg6.cjs']
function registrySource(read){
  const code=modules.map(file=>{
    const src=read(file)
    if(!src||/require\('node:/.test(src))throw Error('Non-local module '+file)
    return JSON.stringify('./'+file)+':function(module,require){\n'+src+'\n}'
  }).join(',\n')
  return 'function registry(){\nconst loaders={\n'+code+'\n}\nconst cache=Object.create(null)\n'+
    "function get(k){if(!Object.prototype.hasOwnProperty.call(loaders,k))throw Error('Unknown module')\n"+
    "if(!cache[k]){const m=cache[k]={exports:{}};loaders[k](m,get)}return cache[k].exports}\nreturn get\n}"
}
function startTree(port){
  const req=registry()
  const surface=req('./planebark6.cjs'),tree=req('./planetree6.cjs'),assets=req('./planeasset6.cjs')
  const close=req('./planemicro6.cjs')
  port.onmessage=event=>{
    try{
      const {kind,width}=event.data
      const notify=f=>port.postMessage({percent:Math.floor(f*78)})
      if(!['orbit','model','kit','lime'].includes(kind)||![256,512,1024,2048].includes(width))throw Error('Unexpected preset')
      const s=kind==='lime'?close.macro(notify):surface.skin(width,width*1.5,60922,null,notify)
      if(kind==='orbit'){
        const src=tree.plan(0),part=tree.mesh(src,7),old=surface.legacy(src,512,768)
        tree.audit(src,part)
        const maps=[old,s],send=[]
        for(const p of maps){
          delete p.height
          for(const k of ['a','o','n'])send.push(p[k].buffer)
        }
        for(const k of ['p','n','t','uv','i'])send.push(part[k].buffer)
        port.postMessage({ok:true,kind,part,maps},send)
        return
      }
      let bytes
      if(kind==='model'){
        bytes=assets.build(s).glb
        port.postMessage({percent:87})
        const file=assets.open(bytes)
        for(const k of ['a','o','n'])if(!s[k].every((v,j)=>v===file.model.coat[0][k][j]))throw Error('GLB pixels')
      }
      if(kind==='kit'){
        bytes=assets.packageKit(s).bytes
        port.postMessage({percent:87})
        assets.checkKit(bytes,s)
      }
      if(kind==='lime'){
        bytes=close.detailKit(s)
        port.postMessage({percent:87})
        close.verifyDetail(bytes,s)
      }
      port.postMessage({ok:true,kind,bytes},[bytes.buffer])
    }catch(e){port.postMessage({ok:false,error:e.message||String(e)})}
  }
}
function render(read,plates){
  const names=['Platanus-Lime.jpg','Platanus-Grove.jpg','Platanus-Bole.jpg']
  const checks=['d614276a076badd028d21e0918c3c7abe92e7bf5cd132582f9c4be9fc9f300b7','555e86b7ff2f56515c6e162430128f3b8e51b2205aa2dcc7848180c18eda38e5',
    'c74845648aac26bed3f2f55f9b63ca123b6e9e59aa7e7631a2502bb33929e3ff']
  const data=names.map((name,i)=>{
    const q=plates(name)
    if(checksum(q)!==checks[i])throw Error('Update print '+name)
    return q.toString('base64')
  })
  const worker=registrySource(read)+'\n'+startTree.toString()+'\nstartTree(self)'
  const book=read('planebook6.html')
  if(!book.includes('/*DATA*/')||!book.includes('/*WORK*/'))throw Error('Missing slots')
  return book.replace('/*DATA*/',()=>JSON.stringify(data)).replace('/*WORK*/',()=>worker.replace(/<\/script/gi,'<\\/script'))
}
function main(args){
  if(args.length!==1||fs.existsSync(args[0]))throw Error('node planebook6.cjs NEW_DIR')
  const root=path.resolve(__dirname,'../../../docs/evidence/campus-06')
  const page=render(f=>fs.readFileSync(path.join(__dirname,f),'utf8'),f=>fs.readFileSync(path.join(root,f)))
  fs.mkdirSync(args[0])
  fs.writeFileSync(path.join(args[0],'Platanus.html'),page,{flag:'wx'})
}
if(require.main===module)main(process.argv.slice(2))
module.exports={render,registrySource,startTree}
