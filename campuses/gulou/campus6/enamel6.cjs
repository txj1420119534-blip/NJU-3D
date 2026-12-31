// Run with Node.js 18+ from a clean checkout. No npm packages and no network.
// The small, embedded model is recovered without running code from the HTML.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {createHash}=require('node:crypto')
const {inflateSync}=require('node:zlib')
const {readGate}=require('./gatebytes6.cjs')
const {retouch}=require('./gatelacquer6.cjs')
const hash=b=>createHash('sha256').update(b).digest('hex')
const pins={
  page:'5d2345895cb4ba05ce3f3307b90535ed68e08beaa518a5524e28d16d5e9217d3',
  source:'9fbbc5c02bc1b5ebb803a9a04a63adc4eaea5fde3f6fe42a44b55c2f7a78d79e',
  output:'a6ce177244254d70a6ed101245a15efbd757362f620ee2477e65a5a32342416b'
}
function recover(){
  const p=path.resolve(__dirname,'../../../docs/evidence/campus-06/Hankou.html')
  const page=fs.readFileSync(p)
  if(hash(page)!==pins.page)throw Error('Need the published Hankou.html at 933289f, with LF line endings')
  const row=page.toString('utf8').split('\n').find(x=>x.startsWith('const DATA='))
  const data=JSON.parse(row.slice(11).trim().replace(/;$/,''))
  const bytes=inflateSync(Buffer.from(data.asset,'base64'),{maxOutputLength:4243040})
  if(bytes.length!==4243040||hash(bytes)!==pins.source)throw Error('Hankou GLB digest')
  return {bytes,stations:data.stations.map(({id,lens,matrix})=>({id,lens,matrix}))}
}
function audit(source,output,n) {
  const a=readGate(source),b=readGate(output)
  const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
  if(!same(a.m.nodes,b.m.nodes)||!same(a.m.scenes,b.m.scenes)||a.m.meshes.length!==b.m.meshes.length||
     !a.data.every((v,i)=>v===b.data[i]))throw Error('Original buffers or placement changed')
  if(!same(a.m.bufferViews,b.m.bufferViews.slice(0,a.m.bufferViews.length))||
     !same(a.m.accessors,b.m.accessors.slice(0,a.m.accessors.length)))throw Error('Original accessor declarations')
  const changed=[],seen=new Set(),files=[]
  let faces=0,recoated=0,tinted=0,letters=0
  for(const [i,mat] of b.m.materials.entries()){
    if(!same(mat,a.m.materials[i]))changed.push(i)
    if(!mat.normalTexture)continue
    const p=mat.pbrMetallicRoughness
    for(const x of [p.baseColorTexture,mat.normalTexture,p.metallicRoughnessTexture,mat.occlusionTexture]){
      const id=b.m.textures[x.index].source
      if(!b.m.images[id])throw Error('Missing texture')
      seen.add(id)
    }
  }
  if(!same(changed,[5,13,18,19,20])||seen.size!==24||b.m.images.length!==24)throw Error('Unexpected finish set')
  for(const [i,image] of b.m.images.entries()){
    const raw=b.view(image.bufferView)
    if(i>=12){
      const d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength)
      if(image.mimeType!=='image/png'||d.getUint32(16)!==n||d.getUint32(20)!==n)throw Error('Texture size')
      files.push({name:image.name,bytes:raw.length,sha256:hash(raw)})
    }
  }
  for(const [i,mesh] of b.m.meshes.entries()){
    if(mesh.primitives.length!==a.m.meshes[i].primitives.length)throw Error('Section count')
    for(const [j,p] of mesh.primitives.entries()){
      const attrs={...p.attributes},col=attrs.COLOR_0
      delete attrs.COLOR_0
      if(!same({...p,attributes:attrs},a.m.meshes[i].primitives[j]))throw Error('Geometry changed')
      const ids=b.attr(p.indices),num=b.m.accessors[attrs.POSITION].count
      if(ids.length%3||ids.some(k=>k>=num))throw Error('Triangle indices')
      faces+=ids.length/3
      if(changed.includes(p.material))recoated+=ids.length/3
      if(col!==undefined){
        const q=b.m.accessors[col]
        if(![19,20].includes(p.material)||!q.normalized||q.type!=='VEC4'||q.count!==num||
            b.attr(col).length!==4*num)throw Error('Letter tint')
        letters++;tinted+=ids.length/3
      }
    }
  }
  if(faces!==44200||letters!==12)throw Error('Triangle or letter count')
  const sha256=hash(output)
  if(n===1024&&sha256!==pins.output)throw Error('Unexpected default build. Check code, JS runtime and texture inputs')
  return {source:hash(source),sha256,bytes:output.length,faces,recoated,tinted,letters,changed,textureSize:n,files}
}
function main(args) {
  if(args.length<1||args.length>2)throw Error('Usage: node enamel6.cjs NEW_OUTPUT_DIR [512|1024|2048]')
  const out=path.resolve(args[0]),n=Number(args[1]||1024)
  if(![512,1024,2048].includes(n)||fs.existsSync(out))throw Error('Use a supported size and a new directory')
  const {bytes}=recover(),glb=retouch(bytes,n),record=audit(bytes,glb,n)
  fs.mkdirSync(out)
  fs.writeFileSync(path.join(out,'Gulou-Hankou-Enamel.glb'),glb,{flag:'wx'})
  fs.writeFileSync(path.join(out,'finish.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'})
  console.log(record.sha256,record.bytes,'bytes')
}
if(require.main===module)main(process.argv.slice(2))
module.exports={pins,recover,audit,main}
