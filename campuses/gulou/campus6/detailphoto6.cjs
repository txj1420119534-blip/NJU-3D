// Print matched reference pairs. Keep complete and independent camera
// passes for the two geometry editions, including shadows and visibility.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {setup}=require('./gateshade6.cjs')
const {photography}=require('./gatephoto6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const {board}=require('./printgate6.cjs')
const {station,options}=require('./aurum6.cjs')
const {make}=require('./roadside6.cjs')
const {build}=require('./mineral6.cjs')
const angles=[
  {
    "id": "Axle",
    "eye": [
      -2.26,
      0.245,
      -0.57
    ],
    "target": [
      -3.31,
      0.149,
      -1.406
    ],
    "lens": 65,
    "focus": 1.238,
    "nearLimit": 1.5,
    "yaw": 24,
    "pitch": 11,
    "ev": 0.36
  },
  {
    "id": "Band",
    "eye": [
      -3.164,
      0.704,
      7.082
    ],
    "target": [
      -3.641,
      0.6,
      6.691
    ],
    "lens": 63,
    "focus": 0.57,
    "nearLimit": 1.15,
    "yaw": 11,
    "pitch": 23,
    "ev": -0.5
  }
]
const close={"width":704,"height":396,"samples":4,"raySun":true,"spread":0.0063,"aperture":13,"grade":true,"horizon":5,"radius":0.11,"reflection":32,"spacing":24}
const wide={...options,width:960,height:405,samples:4,reflection:32,spacing:24}
function pair(scenes,cam,opt,shared=false){
  const frames=shared?[photography(scenes,cam,opt)]:scenes.map(scene=>photography([scene],cam,opt))
  for(const r of frames){
    if(r.hits.reduce((a,b)=>a+b,0)!==opt.width*opt.height*opt.samples)throw Error('Incomplete pair')
  }
  return {pixels:frames.flatMap(f=>f.pixels),hits:frames.map(f=>f.hits)}
}
function main(args){
  if(args.length!==2||fs.existsSync(args[0])||!['sun','detail'].includes(args[1]))
    throw Error('node detailphoto6.cjs NEW_OUTPUT_DIR [sun|detail]')
  const out=path.resolve(args[0]),sun=args[1]==='sun'
  const opt=sun?wide:close,cameras=sun?[station]:angles
  const file=sun?'Sunlight':'Roadside',result=sun?build():make()
  const first=setup(sun?result.bytes:result.finish)
  const other=sun?setup(result.finish,first):setup(result.glb)
  const pairs=cameras.map(cam=>pair([first,other],cam,opt,sun))
  const {width:w,height:h}=opt
  const print=board(pairs.map(r=>r.pixels),w,h)
  const write=(name,data)=>fs.writeFileSync(path.join(out,name),data,{flag:'wx'})
  fs.mkdirSync(out)
  for(let i=0;i<cameras.length;i++)for(let j=0;j<2;j++)
    write(cameras[i].id+'-'+(j?'B':'A')+'.jpg',jpeg444(w,h,pairs[i].pixels[j],95))
  write(file+'.jpg',print)
  write(file+'-shots.json',JSON.stringify({cameras,opt,hits:pairs.map(p=>p.hits)},null,2)+'\n')
}
if(require.main===module)main(process.argv.slice(2))
module.exports={angles,close,wide,pair}
