// Four paired studies based on the "enamel" edition. Existing paths are never replaced.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {recover,audit}=require('./enamel6.cjs')
const {retouch}=require('./gatelacquer6.cjs')
const {setup}=require('./gateshade6.cjs')
const {photography}=require('./gatephoto6.cjs')
const {png}=require('./gatebytes6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const rig=[
  {
    "id": "Jing",
    "eye": [
      -2.06,
      6.3,
      2.79
    ],
    "target": [
      -0.59,
      6.568,
      1.632
    ],
    "lens": 55,
    "yaw": 45,
    "pitch": 19,
    "ev": -1.42,
    "focus": 1.86,
    "nearLimit": 0
  },
  {
    "id": "Jin",
    "eye": [
      6.39,
      3.55,
      1.81
    ],
    "target": [
      5.32,
      3.716,
      1.01
    ],
    "lens": 46,
    "yaw": -59,
    "pitch": 23,
    "ev": -1.1,
    "focus": 1.32,
    "nearLimit": 2.05
  },
  {
    "id": "Draw",
    "eye": [
      -1.302,
      6.3,
      2.35
    ],
    "target": [
      -0.591,
      6.55,
      1.632
    ],
    "lens": 73,
    "yaw": 73,
    "pitch": 6.1,
    "ev": -1.42,
    "focus": 1.045,
    "nearLimit": 0
  },
  {
    "id": "Glaze",
    "eye": [
      5.95,
      3.5,
      1.612
    ],
    "target": [
      5.35,
      3.74,
      1.006
    ],
    "lens": 67,
    "yaw": -54,
    "pitch": 26,
    "ev": -1,
    "focus": 0.858,
    "nearLimit": 0
  },
  {
    "id": "Inlay",
    "eye": [
      -4.088,
      0.223,
      7.78
    ],
    "target": [
      -3.9,
      0,
      6.57
    ],
    "lens": 45,
    "yaw": -38,
    "pitch": 14,
    "ev": -1.1,
    "focus": 1.07,
    "nearLimit": 2.5
  }
]
const proof={width:512,height:288,shadows:2048,reflection:32,spacing:25,samples:4,aperture:8,spread:.006}
const full={width:1536,height:864,shadows:3072,reflection:56,spacing:36,samples:4,aperture:11,spread:.007,horizon:5}
function board(pairs,w,h) {
  const W=w*2+9,H=h*pairs.length+3*(pairs.length+1),buf=new Uint8Array(3*W*H)
  buf.fill(24)
  for(let i=0;i<pairs.length;i++)for(let j=0;j<2;j++)for(let y=0;y<h;y++)
    buf.set(pairs[i][j].subarray(3*y*w,3*(y+1)*w),3*((3+i*(h+3)+y)*W+3+j*(w+3)))
  return jpeg444(W,H,buf,95)
}
function picture(scenes,station,options,write){
  const {width:w,height:h}=options
  const {pixels,hits}=photography(scenes,station,options)
  for(const [i,name] of ['source','finish'].entries()){
    const b=pixels[i]
    write(station.id+'-'+name+'.png',png(w,h,b))
    write(station.id+'-'+name+'.jpg',jpeg444(w,h,b,95))
  }
  write(station.id+'.json',JSON.stringify({station,options,hits},null,2)+'\n')
  return pixels
}
function main(args) {
  if(args.length!==1&&args.length!==2)throw Error('node printgate6.cjs NEW_DIR [Draw|Jing|Jin|Glaze|Inlay]')
  const out=path.resolve(args[0]),which=args[1]
  const stations=which?[rig.find(x=>x.id===which)]:[rig[0],rig[2],rig[3],rig[4]]
  if(!stations[0]||fs.existsSync(out))throw Error('Unknown station or existing folder')
  const {bytes}=recover(),glb=retouch(bytes)
  audit(bytes,glb,1024)
  const a=setup(bytes),b=setup(glb,a),options=which?full:proof
  const write=(name,data)=>fs.writeFileSync(path.join(out,name),data,{flag:'wx'})
  fs.mkdirSync(out)
  const pairs=stations.map(s=>picture([a,b],s,options,write))
  if(!which)write('Enamel.jpg',board(pairs,options.width,options.height))
}
if(require.main===module)main(process.argv.slice(2))
module.exports={rig,proof,full,board,picture}
