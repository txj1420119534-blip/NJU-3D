// Build an offline comparison and full six-sided WebGL relief viewer.
// The transform is explicit. Publication does not require a bundler.
'use strict'
const path=require('node:path')
const fs=require('node:fs')
const {extract}=require('./ashlarread6.cjs')
const {checksum}=require('./gateoffline6.cjs')
const {selected}=require('./ashlar6.cjs')
const modules=['gatebytes6.cjs','gateoffline6.cjs','die6.js','ashlarread6.cjs',
  'ashlarcoat6.cjs','ashlarverify6.cjs','ashlar6.cjs']
function registrySource(read){
  const code=modules.map(file=>{
    let src=read(file)
    if(file==='ashlar6.cjs'){
      if(!src.includes('function loadPlate(){'))throw Error('Unexpected command')
      src=src.slice(0,src.indexOf('function loadPlate(){')).replace(/^const (fs|path)=require\('node:.*$/gm,'')+
       'module.exports={make,pinned,selected}\n'
    }
    if(/require\('node:/.test(src))throw Error('Non-local dependency')
    return JSON.stringify('./'+file)+':function(module,require){\n'+src+'\n}'
  }).join(',\n')
  return 'function registry(){\nconst loaders={\n'+code+'\n}\nconst cache=Object.create(null)\n'+
    "function get(k){if(!Object.prototype.hasOwnProperty.call(loaders,k))throw Error('Unknown component')\n"+
    "if(!cache[k]){const m=cache[k]={exports:{}};loaders[k](m,get)}return cache[k].exports}\nreturn get\n}"
}
function startStone(port){
 const req=registry()
 const {make}=req('./ashlar6.cjs')
 port.onmessage=e=>{
   try{
     const report=(pct,label)=>port.postMessage({pct,label})
     const {original,bytes,a,b,record}=make(e.data,3,1,report,true)
     const payload={ok:true,original,bytes,parts:b.parts,finishes:[a.coat,b.coat],record}
     const transfers=new Set([original.buffer,bytes.buffer])
     for(const p of b.parts)for(const attr of ['p','n','t','uv','i'])transfers.add(p[attr].buffer)
     for(const maps of payload.finishes)for(const item of maps)if(item.a){
       for(const k of ['a','o','n'])transfers.add(item[k].buffer)
     }
     port.postMessage(payload,[...transfers])
   }catch(err){port.postMessage({ok:false,error:err.message||String(err)})}
 }
}
function render(read,html,sheet){
  const input=extract(html)
  const tag='<script id="plate" type="application/json">'
  const loc=html.indexOf(tag)
  const {photo,plate}=JSON.parse(html.slice(loc+tag.length,html.indexOf('</script>',loc)))
  const payload={...input,photo,plate,sheet:sheet.toString('base64')}
  const poster=checksum(sheet)
  if(poster!=='929e04a2183e895454925650a2545fdfea734491ccf4a639d1ee6f5d8f2f2b15')throw Error('Check the contact print')
  const engine=registrySource(read)+'\n'+startStone.toString()
  const book=read('grainbook6.html')
  if(!book.includes(selected)||!book.includes('/*BOOK*/')||!book.includes('/*ENGINE*/'))throw Error('Update book')
  return book.replace('/*BOOK*/',()=>JSON.stringify(payload).replace(/</g,'\\u003c'))
    .replace('/*ENGINE*/',()=>engine.replace(/<\/script/gi,'<\\/script'))
}
function main(args){
  if(args.length!==1||fs.existsSync(args[0]))throw Error('node grainbook6.cjs NEW_OUTPUT_DIR')
  const base=path.resolve(__dirname,'../../../docs/evidence/campus-06')
  const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8')
  const page=render(read,fs.readFileSync(path.join(base,'Gulou-1919-S.html'),'utf8'),
                   fs.readFileSync(path.join(base,'Grain.jpg')))
  fs.mkdirSync(args[0])
  fs.writeFileSync(path.join(args[0],'Grain.html'),page,{flag:'wx'})
}
if(require.main===module)main(process.argv.slice(2))
module.exports={render,registrySource}
