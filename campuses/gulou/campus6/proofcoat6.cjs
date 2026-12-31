// Rebuild the material-only close-ups and compare corresponding screen samples.
'use strict'
const path=require('node:path')
const fs=require('node:fs')
const {setup}=require('./gateshade6.cjs')
const {photography}=require('./gatephoto6.cjs')
const {build}=require('./mineral6.cjs')
const {rig,board}=require('./printgate6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const {png}=require('./gatebytes6.cjs')
const details=[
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
    "ev": -0.87
  },
  {
    "id": "Wheel",
    "eye": [
      -2.89,
      0.29,
      -0.638
    ],
    "target": [
      -3.458,
      0.174,
      -1.422
    ],
    "lens": 59,
    "focus": 0.984,
    "nearLimit": 1.5,
    "yaw": 21,
    "pitch": 18,
    "ev": -0.1
  },
  {
    "id": "Pore",
    "eye": [
      -1.27,
      6.28,
      2.389
    ],
    "target": [
      -0.534,
      6.581,
      1.535
    ],
    "lens": 82,
    "focus": 1.15,
    "nearLimit": 0,
    "yaw": 72,
    "pitch": 13,
    "ev": -1.13
  }
]
const mainStation={
  "id": "Hankou",
  "eye": [
    -3.81,
    6.48,
    4.33
  ],
  "target": [
    -0.9,
    6.585,
    1.664
  ],
  "lens": 52,
  "focus": 4.1,
  "yaw": 46,
  "pitch": 13.5,
  "ev": -1.32
}
const close={width:704,height:396,shadows:2304,reflection:40,spacing:27,samples:4,aperture:11,spread:.006,horizon:4}
const hero={width:1920,height:810,shadows:3072,reflection:48,spacing:32,samples:8,aperture:3.5,spread:.007,horizon:5,radius:.21}
function writeShot(scenes,station,options,labels,write){
  const {width:w,height:h}=options
  const {pixels,hits}=photography(scenes,station,options)
  labels.forEach((label,i)=>{
    const name=station.id+'-'+label
    write(name+'.png',png(w,h,pixels[i]))
    write(name+'.jpg',jpeg444(w,h,pixels[i],95))
  })
  write(station.id+'.json',JSON.stringify({station,options,hits},null,2)+'\n')
  return pixels
}
function main(args){
  if(args.length<1||args.length>2||!['close','hero'].includes(args[1]||'close')||fs.existsSync(args[0]))
    throw Error('node proofcoat6.cjs NEW_OUTPUT_DIR [close|hero]')
  const folder=path.resolve(args[0])
  const {bytes,paint,finish}=build()
  fs.mkdirSync(folder)
  const put=(file,data)=>fs.writeFileSync(path.join(folder,file),data,{flag:'wx'})
  if(args[1]==='hero'){
    writeShot([setup(finish)],mainStation,hero,['Mineral'],put)
    return
  }
  const a=setup(bytes),b=setup(paint,a),c=setup(finish,a)
  const plates=[details[0],details[2],rig[1]].map(
    st=>writeShot([a,b,c],st,close,['Source','Enamel','Mineral'],put))
  put('Mineral.jpg',board(plates.map(p=>[p[1],p[2]]),close.width,close.height))
}
if(require.main===module)main(process.argv.slice(2))
module.exports={details,mainStation,close,hero,writeShot}
