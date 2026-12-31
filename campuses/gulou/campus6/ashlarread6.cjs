// Reopen the existing Gulou-1919-S exchange plate without executing HTML.
// Accept only the recorded dimensions, RGB8 PNG and the documented grid.
'use strict'
const {crc32,concat,utf,unutf}=require('./gatebytes6.cjs')
const {inflate,checksum}=require('./gateoffline6.cjs')
const die=require('./die6.js')
const anchor='34605a11da1347cca30c153c3befef332c951a56988418b13c4c932c5abdea5b'
function binary(text){
  if(typeof Uint8Array.fromBase64==='function')return Uint8Array.fromBase64(text)
  const s=atob(text),b=new Uint8Array(s.length)
  for(let j=0;j<s.length;j++)b[j]=s.charCodeAt(j)
  return b
}
function pixels(b,w=768,h=228){
  const d=new DataView(b.buffer,b.byteOffset,b.length),u=i=>d.getUint32(i)
  if(u(0)!==0x89504e47||u(4)!==0x0d0a1a0a||u(8)!==13||u(12)!==0x49484452||
     u(16)!==w||u(20)!==h||b[24]!==8||b[25]!==2||b[26]||b[27]||b[28])throw Error('PNG profile')
  const runs=[]
  let end=0
  for(let i=8;i<b.length;){
    const len=u(i),name=u(i+4),j=i+len+8
    if(j+4>b.length||crc32(b.subarray(i+4,j))!==u(j))throw Error('PNG CRC')
    if(name===0x49444154)runs.push(b.subarray(i+8,j))
    if(name===0x49454e44){end=j+4;break}
    i=j+4
  }
  if(!runs.length||end!==b.length)throw Error('PNG layout')
  const stride=3*w,bytes=inflate(concat(runs),h*(1+stride)),data=new Uint8Array(stride*h)
  for(let y=0;y<h;y++){
    const type=bytes[y*(stride+1)]
    if(type>4)throw Error('PNG row filters')
    for(let x=0,j=stride*y;x<stride;x++,j++){
      const a=x>=3?data[j-3]:0,b=y?data[j-stride]:0,c=x>=3&&y?data[j-stride-3]:0
      let value=0
      if(type===1)value=a
      if(type===2)value=b
      if(type===3)value=(a+b)>>1
      if(type===4){
        const p=a+b-c,da=Math.abs(p-a),db=Math.abs(p-b),dc=Math.abs(p-c)
        value=da<=db&&da<=dc?a:db<=dc?b:c
      }
      data[j]=bytes[j+y+1]+value
    }
  }
  return {w,h,data}
}
function extract(html){
  const tag='<script id="plate" type="application/json">'
  const i=html.indexOf(tag),j=html.indexOf('</script>',i)
  if(i<0||j<=i||j-i>2500000)throw Error('Missing plate')
  const {info,maps,relief,triangles}=JSON.parse(html.slice(i+tag.length,j))
  if(info.grid.join()!=='1031,293'||info.texture.join()!=='768,228'||maps.length!==3||
     triangles!==609452||info.scale_m.join()!=='1.206,0.358')throw Error('Plate dimensions')
  return {info,maps,relief}
}
function decode({info,maps,relief},check=true){
  const [nx,ny]=info.grid
  const count=2*nx*ny+Math.ceil((nx-1)*(ny-1)/8)
  const parts=die.mesh(info,inflate(binary(relief),count))
  const original=maps.map(binary)
  if(check){
    const source=die.glb(info,parts,original)
    if(source.length!==22991964||checksum(source)!==anchor)throw Error('Check original GLB')
  }
  return {info,parts,original,images:original.map(b=>pixels(b))}
}
module.exports={anchor,pixels,extract,decode,binary}
