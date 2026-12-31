// Self-contained glTF 2.0 with local metres. Texture transforms are
// evaluated into TEXCOORD_0. The material previews add lighting separately.
'use strict'
const {align,writer,unutf,crc32,png}=require('./gatebytes6.cjs')
const {styles,specs,atlas}=require('./hallpatina6.cjs')
const {audit}=require('./hallmesh6.cjs')
const {assemble}=require('./hallfront6.cjs')
const {readStoredPNG}=require('./gateshade6.cjs')
const {min,max,abs}=Math
const channels=['a','o','normal'],names=['Albedo','ORM','NormalGL']
const root='G06_North_Portal'
function ensure(q,label){if(!q)throw Error('Portal / '+label)}
const caps={brick:1.22,ivy:1.51,russet:1.51,step:1.071,stone:1.086}
const cmax=key=>caps[key]||1
const tint=key=>styles[key].base.map(v=>min(1,v*1.402*cmax(key)))
const packedTint=(v,m)=>v/cmax(m)
function encode(parts,maps,width=512){
  const extras={id:root,width,units:'metres',origin:[0,-11.7,0],basis:'gltf Y up, X east, Z south',
    scope:'North tower entrance material study. Partial wings and hall, not a complete building.',
    sources:['study/walls.py','campus/north.py','campus4/north.py','campus4/north_hall.py',
      'court/north_lobby.py','campus6/north6.py','campus6/lamina6.py'],
    assumptions:'Rebuilt positions from source parameters. Tint, bronze response, aging, foliage and lighting are estimates.',
    note:'Directional sky, contact rays and the photographic lighting trees are not part of this exchange.'}
  const m={asset:{version:'2.0',generator:'NJU-3D / Gulou VI / Fanlight',extras},scene:0,scenes:[{nodes:[0]}],
    nodes:[{name:root,translation:[0,0,11.7],children:[]}],meshes:[],materials:[],accessors:[],
    buffers:[{}],bufferViews:[],samplers:[{magFilter:9729,minFilter:9987,wrapS:10497,wrapT:10497}],
    images:[],textures:[],extensionsUsed:['KHR_materials_clearcoat']}
  const file=writer({m,data:new Uint8Array()})
  const textures={},materials={},zones={}
  for(const [family,map] of Object.entries(maps)){
    const {n}=map
    ensure(n===width*specs[family][2],'tile size '+family)
    textures[family]=channels.map((k,i)=>{
      const image=png(n,n,map[k])
      const id=m.images.push({name:family+'_'+names[i],mimeType:'image/png',bufferView:file.add(image)})-1
      return m.textures.push({sampler:0,source:id})-1
    })
  }
  function material(key){
    if(Object.hasOwn(materials,key))return materials[key]
    const s=styles[key],t=textures[s.map],glass=key==='glass',lamp=key==='opal'
    const desc={name:root+'_'+key,
      pbrMetallicRoughness:{baseColorFactor:[...tint(key),glass?.246:1],
        baseColorTexture:{index:t[0]},metallicRoughnessTexture:{index:t[1]},
        metallicFactor:s.metal,roughnessFactor:s.rough},
      normalTexture:{index:t[2]},occlusionTexture:{index:t[1]},doubleSided:glass||s.map==='leaf',
      extras:{key,pitch:s.pitch,colourGain:cmax(key)}}
    if(s.coat>0)desc.extensions={KHR_materials_clearcoat:{clearcoatFactor:s.coat,clearcoatRoughnessFactor:.224}}
    if(glass)desc.alphaMode='BLEND'
    if(lamp)desc.emissiveFactor=[1,.716,.467]
    materials[key]=m.materials.push(desc)-1
    return materials[key]
  }
  function attr(a,n,position=false){
    const isIndex=n===1
    const u=file.add(new Uint8Array(a.buffer,a.byteOffset,a.byteLength),isIndex?34963:34962)
    const row={bufferView:u,count:a.length/n,type:isIndex?'SCALAR':'VEC'+n,componentType:isIndex?5125:5126}
    if(position){
      const low=[Infinity,Infinity,Infinity],high=low.map(x=>-x)
      for(let i=0;i<a.length;i++){
        low[i%3]=min(low[i%3],a[i]);high[i%3]=max(high[i%3],a[i])
      }
      row.min=low;row.max=high
    }
    return m.accessors.push(row)-1
  }
  for(const part of parts){
    const {p,n,t,uv,c,i,zone,mat}=part,P=styles[mat].pitch
    if(!Object.hasOwn(zones,zone)){
      zones[zone]=m.meshes.push({name:root+'_'+zone,primitives:[]})-1
      const node=m.nodes.push({name:zone,mesh:zones[zone]})-1
      m.nodes[0].children.push(node)
    }
    const gain=cmax(mat)
    const colors=c.map(v=>v/gain)
    ensure(colors.every(x=>x>=0&&x<=1),'colour range '+mat+' / '+zone)
    const attributes={POSITION:attr(p,3,true),NORMAL:attr(n,3),TANGENT:attr(t,4),
      TEXCOORD_0:attr(uv.map(v=>v/P),2),COLOR_0:attr(colors,3)}
    m.meshes[zones[zone]].primitives.push({attributes,indices:attr(i,1),material:material(mat)})
  }
  return file.pack()
}
function decode(bytes){
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),u=i=>d.getUint32(i,true)
  const n=u(12)
  ensure(u(0)===0x46546c67&&u(4)===2&&u(8)===bytes.length&&n%4===0&&n<500000&&
    u(16)===0x4e4f534a&&u(20+n)===bytes.length-28-n&&u(24+n)===0x004e4942,'container')
  const doc=JSON.parse(unutf(bytes.subarray(20,20+n))),bin=bytes.subarray(28+n)
  ensure(doc.asset.version==='2.0'&&doc.asset.extras.id===root&&doc.nodes[0].name===root&&
    doc.nodes[0].translation.join()==='0,0,11.7'&&doc.buffers.length===1&&doc.buffers[0].byteLength===bin.length,'root')
  let offset=0
  const buffers=doc.bufferViews.map(v=>{
    ensure(!v.buffer&&v.byteOffset===offset&&v.byteLength>0&&offset+v.byteLength<=bin.length,'offset')
    const b=bin.subarray(offset,offset+v.byteLength)
    offset+=align(v.byteLength)
    return b
  })
  ensure(offset===bin.length,'padding')
  function read(k,n){
    const a=doc.accessors[k],b=buffers[a.bufferView]
    ensure(!a.byteOffset&&a.count*n*4===b.length&&a.type===(n===1?'SCALAR':'VEC'+n)&&
      a.componentType===(n===1?5125:5126),'accessor')
    const T=n===1?Uint32Array:Float32Array
    return new T(b.buffer,b.byteOffset,a.count*n)
  }
  const maps={},width=doc.asset.extras.width
  const texture=(i,map,k)=>{
    const slot=doc.textures[i],im=doc.images[slot.source],q=buffers[im.bufferView]
    ensure(im.name===map+'_'+names[k]&&!slot.sampler&&im.mimeType==='image/png','material texture')
    const d=new DataView(q.buffer,q.byteOffset,q.length)
    let p=8
    for(const name of ['IHDR','IDAT','IEND']){
      const length=d.getUint32(p),end=p+8+length
      ensure(end+4<=q.length&&unutf(q.subarray(p+4,p+8))===name&&d.getUint32(end)===crc32(q.subarray(p+4,end)),'PNG '+name)
      p=end+4
    }
    ensure(p===q.length,'PNG end')
    const image=readStoredPNG(q)
    ensure(image.width===specs[map][2]*width,'PNG size')
    return image.data
  }
  const keys=doc.materials.map(m=>{
    const {key,pitch,colourGain}=m.extras,s=styles[key],family=s.map
    const q=m.pbrMetallicRoughness
    ensure(pitch===s.pitch&&colourGain===cmax(key)&&q.metallicFactor===s.metal&&q.roughnessFactor===s.rough&&
      q.baseColorFactor.slice(0,3).every((x,i)=>abs(x-tint(key)[i])<1e-8)&&
      q.metallicRoughnessTexture.index===m.occlusionTexture.index,'material')
    ensure((key==='glass')===(m.alphaMode==='BLEND')&&
      (m.extensions?.KHR_materials_clearcoat?.clearcoatFactor||0)===s.coat,'coating')
    const indices=[q.baseColorTexture.index,m.occlusionTexture.index,m.normalTexture.index]
    if(!maps[family]){
      const tile=maps[family]={indices,n:width*specs[family][2],pitch}
      for(let i=0;i<channels.length;i++)tile[channels[i]]=texture(indices[i],family,i)
    }
    ensure(maps[family].indices.join()===indices.join(),'shared tile')
    return key
  })
  ensure(doc.images.length===3*Object.keys(maps).length,'texture inventory')
  const parts=[]
  for(const id of doc.nodes[0].children){
    const node=doc.nodes[id],mesh=doc.meshes[node.mesh],zone=node.name
    ensure(mesh.name===root+'_'+zone&&!node.matrix&&!node.translation,'region')
    for(const row of mesh.primitives){
      const a=row.attributes,mat=keys[row.material]
      const p=read(a.POSITION,3),n=read(a.NORMAL,3),t=read(a.TANGENT,4),i=read(row.indices,1)
      const uv=read(a.TEXCOORD_0,2).map(v=>v*styles[mat].pitch),c=read(a.COLOR_0,3).map(v=>v*cmax(mat))
      ensure(i.every(v=>v<p.length/3),'index')
      parts.push({zone,mat,p,n,t,i,uv,c})
    }
  }
  return {scene:{parts,stats:audit(parts)},maps,doc}
}
function verify(input,tiles,checked){
  const {scene,maps}=checked
  ensure(input.parts.length===scene.parts.length,'draw count')
  let n=0,error=0
  for(let i=0;i<input.parts.length;i++){
    const src=input.parts[i],t=scene.parts.find(p=>p.mat===src.mat&&p.zone===src.zone)
    ensure(t,'part '+src.zone)
    for(const k of ['p','n','t','i','c','uv']){
      const u=src[k],v=t[k]
      ensure(u.length===v.length,'buffer')
      for(let j=0;j<u.length;j++){
        if(k==='c'||k==='uv')error=max(error,abs(u[j]-v[j]))
        else ensure(u[j]===v[j],k)
      }
    }
  }
  for(const [key,q] of Object.entries(tiles)){
    for(const k of channels){
      ensure(q[k].every((v,i)=>maps[key][k][i]===v),'tile '+key+'/'+k)
      n+=q[k].length
    }
  }
  ensure(error<.000008,'texture drift')
  return {checkedBytes:n,maxAttributeDrift:error,meshes:checked.doc.meshes.length,
    materials:checked.doc.materials.length,images:checked.doc.images.length}
}
function build(width=512,notify=()=>{}){
  ensure([512,1024,2048].includes(width),'supported width')
  notify(2)
  const scene=assemble()
  notify(15)
  let i=0
  const maps=atlas(width,()=>notify(16+6*++i))
  const bytes=encode(scene.parts,maps,width)
  notify(78)
  const file=decode(bytes)
  const result=verify(scene,maps,file)
  notify(100)
  return {bytes,result,scene:file.scene,maps:file.maps,doc:file.doc}
}
module.exports={encode,decode,verify,build}
