// Full-width print of the sign. Row limits affect shading only. Horizon
// occlusion and reflections still use the complete camera frustum.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {build}=require('./mineral6.cjs')
const {setup}=require('./gateshade6.cjs')
const {photography}=require('./gatephoto6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const station={"id":"Hankou-Aurum","eye":[-3.81,6.48,4.33],"target":[-0.9,6.585,1.664],"lens":52,"focus":4.1,"yaw":56.5,"pitch":5.2,"ev":-1.6}
const options={"width":3840,"height":1620,"raySun":true,"grade":true,"reflection":64,"spacing":48,"samples":8,"aperture":4.5,"spread":0.0051,"horizon":5,"radius":0.21}
function expose(scene,quality=94,opt=options,bands=6,progress=()=>{}){
  const {width:w,height:h}=opt,pixels=new Uint8Array(3*w*h)
  let hits
  for(let i=0;i<bands;i++){
    const row0=Math.floor(h*i/bands),row1=Math.floor(h*(i+1)/bands)
    const r=photography([scene],station,{...opt,row0,row1})
    pixels.set(r.pixels[0],row0*w*3)
    if(!hits)hits=r.hits
    else hits=r.hits.map((v,k)=>hits[k]+v)
    progress(row1,h)
  }
  if(hits.reduce((a,b)=>a+b,0)!==w*h*opt.samples)throw Error('Incomplete film')
  return {pixels,hits,bytes:jpeg444(w,h,pixels,quality)}
}
function main(args){
  if(args.length!==1||fs.existsSync(args[0]))throw Error('node aurum6.cjs NEW_OUTPUT_DIR')
  const out=path.resolve(args[0]),scene=setup(build().finish)
  fs.mkdirSync(out)
  const r=expose(scene,94,options,6,(y,h)=>console.log(y,'/',h))
  fs.writeFileSync(path.join(out,'Hankou-Aurum.jpg'),r.bytes,{flag:'wx'})
  const record={station,options,hits:r.hits,quality:94}
  fs.writeFileSync(path.join(out,'aurum.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'})
}
if(require.main===module)main(process.argv.slice(2))
module.exports={station,options,expose}
