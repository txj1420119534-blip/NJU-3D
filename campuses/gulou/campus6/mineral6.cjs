// Produce the material-only gate and verify its draw order against the source.
// Requires Node 18+. Keep the earlier enamel edition as a separate control.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {createHash}=require('node:crypto')
const {readGate}=require('./gatebytes6.cjs')
const {recover,audit}=require('./enamel6.cjs')
const {retouch}=require('./gatelacquer6.cjs')
const {separate}=require('./gatecoat6.cjs')
const digest=x=>createHash('sha256').update(x).digest('hex')
const pinned='3146d41b583bed5ba2401e80f0b98aa3949560f0fa11b399e3c85e9d05af8a0b'
function validate(source,bytes,n=1024){
  const a=readGate(source),b=readGate(bytes),m=b.m
  const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
  if(!equal(a.m.nodes,m.nodes)||!equal(a.m.scenes,m.scenes)||!a.data.every((x,i)=>x===b.data[i])||
     a.m.meshes.length!==m.meshes.length||m.materials.length!==26||m.images.length!==30)throw Error('Placement or source changes')
  const used=new Set(),bins=Array(26).fill(0),applied=new Set([5,7,13,18,19,20,24,25])
  let triangles=0,treatment=0,vertices=0
  const positions=new Set()
  for(let i=0;i<m.meshes.length;i++){
    const before=a.m.meshes[i],after=m.meshes[i]
    let q=0,k=0
    for(const p of after.primitives){
      const old=before.primitives[q],id=p.material,attr=p.attributes
      const from=id===24?5:id===25?13:id
      if(!old||from!==old.material||(p.mode??4)!==4)throw Error('Primitive sequence')
      for(const key of ['POSITION','NORMAL','TANGENT']){
        if(attr[key]!==old.attributes[key])throw Error('Attribute '+key)
        if(attr[key]!==undefined){
          const d=m.accessors[attr[key]]
          if(!equal(d,a.m.accessors[attr[key]])||!equal(m.bufferViews[d.bufferView],a.m.bufferViews[d.bufferView]))
            throw Error('Source accessor')
        }
      }
      const idx=b.attr(p.indices),original=a.attr(old.indices)
      if(!positions.has(attr.POSITION)){
        positions.add(attr.POSITION)
        vertices+=m.accessors[attr.POSITION].count
      }
      const uv=attr.TEXCOORD_0==null?null:b.attr(attr.TEXCOORD_0)
      const uv0=uv?a.attr(old.attributes.TEXCOORD_0):null
      const scale=id===24?2:id===25?16:1
      const pos=b.attr(attr.POSITION)
      for(const j of idx){
        if(j!==original[k++]||3*j>=pos.length)throw Error('Triangle indices or winding changed')
        if(uv&&(uv[2*j]!==scale*uv0[2*j]||uv[2*j+1]!==scale*uv0[2*j+1]))throw Error('UV scale')
        if(from===5&&(id===24)!==(pos[3*j+2]<0))throw Error('Wheel range')
        if(from===13&&(id===25)!==(pos[3*j+1]>.4))throw Error('Sleeve range')
      }
      if(k===original.length){q++;k=0}
      if(idx.length%3)throw Error('Triangle count')
      bins[id]+=idx.length/3;triangles+=idx.length/3
      if(applied.has(id))treatment+=idx.length/3
      const mat=m.materials[id],mr=mat.pbrMetallicRoughness
      if(!mat.normalTexture)continue
      if(!uv||attr.TANGENT==null||attr.NORMAL==null)throw Error('Tangent space')
      for(const p of [mr.baseColorTexture,mr.metallicRoughnessTexture,mat.normalTexture,mat.occlusionTexture]){
        if(!m.images[m.textures[p.index].source])throw Error('Missing image')
        used.add(m.textures[p.index].source)
      }
    }
    if(q!==before.primitives.length||k)throw Error('Unmatched source primitive')
  }
  if(vertices!==79660||triangles!==44200||treatment!==9584||used.size!==30||
     !equal([...applied].map(id=>bins[id]),[360,504,72,84,5008,1972,864,720]))throw Error('Inventory')
  const textures=m.images.map((im,i)=>{
    const raw=b.view(im.bufferView),d=new DataView(raw.buffer,raw.byteOffset,raw.length)
    const size=i>=24?512:i>=12?1024:i>=3&&i<=5?n:512
    if(im.mimeType==='image/png'&&(d.getUint32(16)!==size||d.getUint32(20)!==size))throw Error('Image size')
    return {name:im.name,mime:im.mimeType,size,bytes:raw.length,sha256:digest(raw)}
  })
  const sha256=digest(bytes)
  if(n===1024&&sha256!==pinned)throw Error('Unexpected default GLB')
  return {source:digest(source),bytes:bytes.length,sha256,vertices,triangles,treatment,
    units:'glTF Y up, -Z north, metres. Original site placement. No collision or lightmap UV.',
    faces:bins,materials:m.materials.map((r,i)=>({index:i,name:r.name,kind:r.extras.gulouSurface,
      tileMetres:r.extras.metresPerTile})),textures}
}
function build(n=1024){
  const {bytes,stations}=recover(),paint=retouch(bytes)
  audit(bytes,paint,1024)
  const finish=separate(paint,n),record=validate(bytes,finish,n)
  return {bytes,stations,paint,finish,record}
}
function main(args){
  const n=Number(args[1]||1024)
  if(!args.length||args.length>2||![1024,2048].includes(n)||fs.existsSync(args[0]))
    throw Error('node mineral6.cjs NEW_OUTPUT_DIR [wall width 1024|2048]')
  const out=path.resolve(args[0]),{finish,record}=build(n)
  fs.mkdirSync(out)
  fs.writeFileSync(path.join(out,'Gulou-Hankou-Mineral.glb'),finish,{flag:'wx'})
  fs.writeFileSync(path.join(out,'mineral.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'})
  console.log(record.sha256,record.bytes,'bytes')
}
if(require.main===module)main(process.argv.slice(2))
module.exports={pinned,validate,build}
