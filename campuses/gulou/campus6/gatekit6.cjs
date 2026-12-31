// Reopen the actual ZIP and each PNG. Check all colour conversions against
// the GLB before writing to an unused output directory. Node 18+.
'use strict'
const path=require('node:path')
const fs=require('node:fs')
const {inflateSync}=require('node:zlib')
const {createHash}=require('node:crypto')
const {unutf,crc32,readGate}=require('./gatebytes6.cjs')
const {build,pinned}=require('./mineral6.cjs')
const {kit,unpack,filenames,slots}=require('./gatepack6.cjs')
const digest=b=>createHash('sha256').update(b).digest('hex')
const view=b=>new DataView(b.buffer,b.byteOffset,b.length)
function openZip(bytes){
  const d=view(bytes),e=bytes.length-22
  const u=k=>d.getUint32(k,true),s=k=>d.getUint16(k,true)
  if(u(e)!==0x06054b50||u(e+4)!==0||s(e+8)!==42||s(e+10)!==42||s(e+20)!==0||
    u(e+16)+u(e+12)!==e)throw Error('ZIP end')
  let z=0,c=u(e+16)
  const files=new Map()
  for(let i=0;i<42;i++){
    if(u(c)!==0x02014b50||u(z)!==0x04034b50||u(c+42)!==z||s(c+8)!==2048||
       s(c+10)!==0||s(z+6)!==2048||s(z+8)!==0||s(c+30)||s(c+32)||s(z+28))throw Error('Directory')
    const n=s(c+28),length=u(c+20),hash=u(c+16),start=z+30+n
    const name=unutf(bytes.subarray(c+46,c+46+n))
    if(!n||s(z+26)!==n||u(z+14)!==hash||u(c+24)!==length||u(z+18)!==length||u(z+22)!==length||
       files.has(name)||name!==unutf(bytes.subarray(z+30,start)))throw Error('ZIP header')
    const body=bytes.subarray(start,start+length)
    if(body.length!==length||crc32(body)!==hash)throw Error('Entry '+name)
    files.set(name,body)
    c+=46+n;z=start+length
  }
  if(z!==u(e+16)||c!==e)throw Error('Data extent')
  return files
}
function readPixels(bytes,pixels,n){
  const d=view(bytes),u=k=>d.getUint32(k)
  const idat=u(33)
  if(u(0)!==0x89504e47||u(4)!==0x0d0a1a0a||u(8)!==13||u(12)!==0x49484452||u(16)!==pixels||
    u(20)!==pixels||bytes[24]!==8||bytes[25]!==(n===4?6:2)||bytes[26]||bytes[27]||bytes[28]||
    u(37)!==0x49444154||u(49+idat)!==0x49454e44||idat+57!==bytes.length)throw Error('Unexpected PNG')
  for(const offset of [8,33,45+idat]){
    const end=offset+8+u(offset)
    if(crc32(bytes.subarray(offset+4,end))!==u(end))throw Error('PNG CRC')
  }
  const len=pixels*n,expected=(len+1)*pixels
  const raw=inflateSync(bytes.subarray(41,41+idat),{maxOutputLength:expected})
  if(raw.length!==expected)throw Error('PNG stream')
  const rgb=new Uint8Array(len*pixels)
  for(let i=0,k=0;i<pixels;i++,k+=len+1){
    if(raw[k]!==0)throw Error('Filter')
    rgb.set(raw.subarray(k+1,k+len+1),len*i)
  }
  return rgb
}
function verifyKit(source,bytes,progress=()=>{}){
  const g=readGate(source),files=openZip(bytes)
  const rows=JSON.parse(unutf(files.get('manifest.json'))).layers
  if(!unutf(files.get('README.txt')).includes('NormalDX')||rows.length!==8)throw Error('Documentation')
  const layers=[]
  const linear=Float64Array.from({length:256},(_,i)=>{
    const v=i/255
    return v>.04045?Math.pow((v+.055)/1.055,2.4):v/12.92
  })
  let texels=0
  for(let i=0;i<rows.length;i++){
    const row=rows[i],s=row.pixels,count=s*s
    if(row.slot!==slots[i]||s!==(i===4||i===5?512:1024))throw Error('Inventory')
    const [color,gl,dx,orm,mask]=filenames.map((name,j)=>readPixels(files.get(row.paths[name]),s,j===4?4:3))
    const {a,n,r,p,mat}=unpack(g,i)
    let maxColourError=0,maxNormalError=0,maxFactorError=0,rough=0,minimum=255,maximum=0
    for(let j=0,q=0,h=0;j<count;j++,q+=3,h+=4){
      for(let c=0;c<3;c++)maxColourError=Math.max(maxColourError,
        Math.abs(linear[color[q+c]]-linear[a.data[q+c]]*p.baseColorFactor[c]))
      if(gl[q]!==dx[q]||gl[q+2]!==dx[q+2]||gl[q+1]+dx[q+1]!==255||
         orm[q+2]!==mask[h]||orm[q]!==mask[h+1]||mask[h+2]!==255||mask[h+3]+orm[q+1]!==255)
        throw Error('Data channel at '+j)
      const ox=(n.data[q]/127.5-1)*mat.normalTexture.scale
      const oy=(n.data[q+1]/127.5-1)*mat.normalTexture.scale,oz=n.data[q+2]/127.5-1
      const len=Math.hypot(ox,oy,oz)
      maxNormalError=Math.max(maxNormalError,Math.abs(gl[q]/127.5-1-ox/len),
        Math.abs(gl[q+1]/127.5-1-oy/len),Math.abs(gl[q+2]/127.5-1-oz/len))
      maxFactorError=Math.max(maxFactorError,
        Math.abs((orm[q]-255)-(r.data[q]-255)*mat.occlusionTexture.strength),
        Math.abs(orm[q+1]-r.data[q+1]*p.roughnessFactor),
        Math.abs(orm[q+2]-r.data[q+2]*p.metallicFactor))
      const v=orm[q+1];rough+=v;minimum=Math.min(minimum,v);maximum=Math.max(maximum,v)
    }
    if(!(maxColourError<.00446&&maxNormalError<.00393&&maxFactorError<=.500001))
      throw Error('Outside rounding tolerance for '+row.surface)
    const f=x=>Math.round(x*1000000)/1000000
    layers.push({slot:row.slot,surface:row.surface,pixels:s,roughness:[f(minimum/255),f(rough/count/255),f(maximum/255)],
      worstLinearColour:f(maxColourError),worstNormal:f(maxNormalError),worstDataByte:f(maxFactorError)})
    texels+=count;progress(i+1,rows.length)
  }
  return {source:digest(source),sha256:digest(bytes),bytes:bytes.length,files:files.size,images:40,texels,layers}
}
function main(args){
  if(args.length!==1||fs.existsSync(args[0]))throw Error('node gatekit6.cjs NEW_OUTPUT_DIR')
  const out=path.resolve(args[0]),{finish}=build(),{bytes}=kit(finish)
  const report=verifyKit(finish,bytes)
  if(report.source!==pinned)throw Error('Input model')
  fs.mkdirSync(out)
  fs.writeFileSync(path.join(out,'Gulou-Hankou-PBR.zip'),bytes,{flag:'wx'})
  fs.writeFileSync(path.join(out,'gatekit.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'})
  console.log(report.sha256,report.bytes,'bytes')
}
if(require.main===module)main(process.argv.slice(2))
module.exports={openZip,readPixels,verifyKit}
