// Material variant with the original 1919 relief and continuous side coverage.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const die=require('./die6.js')
const {extract,decode,anchor}=require('./ashlarread6.cjs')
const {coat,glb}=require('./ashlarcoat6.cjs')
const {unpack,audit}=require('./ashlarverify6.cjs')
const {checksum}=require('./gateoffline6.cjs')
const pinned='097f8d3a4e0b61409e5857b7cb6b94ac98eef74250c724e00812c9f9d6d93a13'
const selected='0a8d9ddcae90c06285e4da33b0825c845542eba915d6901fa077f30bd1410c7b'
function make(payload,rate=3,finish=1,notify=()=>{},fine=false){
  notify(4,'复建刻石网格')
  const src=decode(payload,false),original=die.glb(src.info,src.parts,src.original)
  if(checksum(original)!==anchor)throw Error('Wrong 1919 sculpture')
  notify(21,'制作石面与转角纹理')
  const data=coat(src,rate,finish,fine)
  notify(59,'写入材质和贴图')
  const bytes=glb(src,data)
  notify(70,'复核几何与展开')
  const a=unpack(original),b=unpack(bytes)
  const record={source:anchor,sha256:checksum(bytes),bytes:bytes.length,...audit(a,b)}
  if(rate===3&&finish===1&&record.sha256!==(fine?selected:pinned))throw Error('Unexpected stone file')
  notify(100,'完成')
  return {original,bytes,a,b,record}
}
function loadPlate(){
  return extract(fs.readFileSync(path.resolve(__dirname,'../../../docs/evidence/campus-06/Gulou-1919-S.html'),'utf8'))
}
function main(args){
  if(!args[0]||args.length>2||(args.length===2&&args[1]!=='grain')||fs.existsSync(args[0]))
    throw Error('node ashlar6.cjs NEW_OUTPUT_DIR [grain]')
  const fine=args[1]==='grain',name=fine?'Grain':'Ashlar'
  const out=path.resolve(args[0]),r=make(loadPlate(),3,1,()=>{},fine)
  fs.mkdirSync(out)
  fs.writeFileSync(path.join(out,'Gulou-1919-'+name+'.glb'),r.bytes,{flag:'wx'})
  fs.writeFileSync(path.join(out,name+'.json'),JSON.stringify(r.record,null,2)+'\n',{flag:'wx'})
  console.log(r.record.sha256,r.record.bytes,'bytes')
}
if(require.main===module)main(process.argv.slice(2))
module.exports={make,loadPlate,pinned,selected}
