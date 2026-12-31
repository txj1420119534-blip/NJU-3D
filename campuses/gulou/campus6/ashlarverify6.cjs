// Inspect the bytes of the finished exchange model. Expose exactly the
// reloaded vertex and image arrays to the camera.
'use strict'
const {unutf}=require('./gatebytes6.cjs')
const {pixels,anchor}=require('./ashlarread6.cjs')
const {rects,atlas,fineRects,fineAtlas}=require('./ashlarcoat6.cjs')
const close=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i])
function unpack(file){
  const d=new DataView(file.buffer,file.byteOffset,file.length)
  const u=i=>d.getUint32(i,true),len=u(12)
  if(u(0)!==0x46546c67||u(4)!==2||u(8)!==file.length||u(16)!==0x4e4f534a||
     u(20+len)+len+28!==file.length||u(24+len)!==0x004e4942)throw Error('GLB layout')
  const m=JSON.parse(unutf(file.subarray(20,20+len))),data=file.subarray(28+len)
  if(m.nodes.length!==1||m.nodes[0].name!=='gulou_bld_north_1919'||m.materials.length!==2||
     m.meshes.length!==1||m.buffers.length!==1||m.buffers[0].byteLength!==data.length)throw Error('Stone only')
  const view=id=>{
    const a=m.bufferViews[id],start=a.byteOffset||0
    if(a.buffer||start%4||start+a.byteLength>data.length||a.byteStride)throw Error('View')
    return data.subarray(start,start+a.byteLength)
  }
  const attr=(id,k)=>{
    const a=m.accessors[id],bytes=view(a.bufferView),type=['','SCALAR','VEC2','VEC3','VEC4'][k]
    if(a.type!==type||a.byteOffset||a.componentType!==(k===1?5125:5126)||
       bytes.length!==a.count*k*4||a.sparse)throw Error('Accessor')
    const C=k===1?Uint32Array:Float32Array
    return new C(bytes.buffer,bytes.byteOffset,bytes.length/4)
  }
  const parts=m.meshes[0].primitives.map((p,i)=>{
    const a=p.attributes
    if(p.material!==i||(p.mode??4)!==4)throw Error('Primitive sequence')
    return {p:attr(a.POSITION,3),n:attr(a.NORMAL,3),i:attr(p.indices,1),
      t:a.TANGENT==null?null:attr(a.TANGENT,4),uv:a.TEXCOORD_0==null?null:attr(a.TEXCOORD_0,2)}
  })
  const revised=!!m.asset.extras?.control
  if(revised&&m.asset.extras.control!==anchor)throw Error('Anchor')
  if(parts.length!==2||m.images.length!==(revised?6:3))throw Error('Inventory')
  const detail=m.asset.extras?.edition==='Grain'
  if(revised){
    const {front,sides,planes,padding}=m.asset.extras
    const res=front[0]/768
    if(![1,2,3,4].includes(res)||front[1]!==228*res||padding!==8||
       !close(sides,detail?fineAtlas:atlas)||
       JSON.stringify(planes)!==JSON.stringify(detail?fineRects:rects))throw Error('Incorrect stone layout')
  }
  const images=m.images.map((im,i)=>{
    const x=view(im.bufferView)
    if(im.mimeType!=='image/png')throw Error('Missing PNG')
    const dims=revised?(i<3?m.asset.extras.front:m.asset.extras.sides):[768,228]
    return pixels(x,...dims)
  })
  const coat=m.materials.map((r,j)=>{
    const p=r.pbrMetallicRoughness
    if(!p.baseColorTexture){
      if(j!==1||revised)throw Error('Unpainted plane')
      return {base:p.baseColorFactor,rough:p.roughnessFactor}
    }
    if(p.metallicFactor!==0||p.roughnessFactor!==1)throw Error('Stone parameters')
    const pick=(s,k)=>{
      if(m.textures[s.index].source!==3*j+k||(s.texCoord||0)!==0)throw Error('Channel order')
      return images[3*j+k]
    }
    const a=pick(p.baseColorTexture,0),o=pick(p.metallicRoughnessTexture,1),n=pick(r.normalTexture,2)
    if(pick(r.occlusionTexture,1)!==o)throw Error('AO')
    return {w:a.w,h:a.h,a:a.data,o:o.data,n:n.data}
  })
  return {parts,coat,m,revised,detail}
}
function audit(a,b){
  if(a.revised||!b.revised||JSON.stringify(a.m.nodes)!==JSON.stringify(b.m.nodes)||
     JSON.stringify(a.m.scenes)!==JSON.stringify(b.m.scenes))throw Error('Placement')
  let faces=0,vertices=0,error=0,minArea=Infinity
  const planes=b.detail?fineRects:rects
  const groups=[0,0,0,0,0]
  for(let q=0;q<2;q++){
    const v=b.parts[q],p=a.parts[q]
    for(let k of (q===0?['p','n','i','t','uv']:['p','n','i']))if(!close(v[k],p[k]))throw Error('Original '+k)
    const count=v.p.length/3,{t,n,uv,i:ids}=v
    if(n.length!==3*count||uv.length!==count*2||t.length!==count*4)throw Error('Input count')
    const {w,h}=b.coat[q]
    vertices+=count;faces+=ids.length/3
    const plane=new Int8Array(count)
    for(let j=0;j<count;j++){
      const k=j*3,l=j*4
      const norm=Math.hypot(n[k],n[k+1],n[k+2]),u=Math.hypot(t[l],t[l+1],t[l+2])
      const dot=n[k]*t[l]+n[k+1]*t[l+1]+n[k+2]*t[l+2]
      error=Math.max(error,Math.abs(1-norm),Math.abs(1-u),Math.abs(dot))
      const x=uv[j*2]*w,y=uv[j*2+1]*h
      if(t[l+3]!==1||!(x>=0&&x<=w&&y>=0&&y<=h))throw Error('UV range')
      if(q===1){
        const face=planes.findIndex(r=>r.N.every((d,i)=>d===n[k+i])&&r.T.every((d,i)=>d===t[l+i]))
        if(face<0)throw Error('Orientation')
        const [a,b,c,d]=planes[face].rect
        if(x<a-.001||x>a+c+.001||y<b-.001||y>b+d+.001)throw Error('Atlas bounds')
        plane[j]=face
      }
    }
    for(let j=0;j<ids.length;j+=3){
      const i=ids[j],u=ids[j+1],v=ids[j+2]
      if(Math.max(i,u,v)>=count)throw Error('Index')
      if(q){
        if(plane[i]!==plane[u]||plane[i]!==plane[v])throw Error('Mixed planes')
        groups[plane[i]]++
      }
      const ax=uv[2*u]-uv[2*i],ay=uv[2*u+1]-uv[2*i+1]
      const bx=uv[2*v]-uv[2*i],by=uv[2*v+1]-uv[2*i+1]
      const area=(ay*bx-ax*by)*w*h*.5
      if(!(area>0))throw Error('UV winding '+q+' '+j+' '+area)
      minArea=Math.min(minArea,area)
    }
    const {o,n:normal}=b.coat[q]
    for(let i=0;i<o.length;i+=3)if(o[i+2]||!o[i+1]||normal[i+2]<128)throw Error('Stone parameters')
  }
  if(faces!==609452||vertices!==315304||!(error<1e-6)||groups.some(x=>!x))throw Error('Inventory')
  return {faces,vertices,maxTangentError:error,minAreaTexels:minArea,atlasFaces:groups,
    panels:rects.map(r=>r.name),before:a.coat.map(r=>r.w?[r.w,r.h]:null),after:b.coat.map(r=>[r.w,r.h])}
}
module.exports={unpack,audit}
