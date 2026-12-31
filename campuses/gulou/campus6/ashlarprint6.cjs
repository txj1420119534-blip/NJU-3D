// Two independently reproducible tests with the reloaded Grain model.
// The pairs keep the camera, lighting and original mesh unchanged.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {make,loadPlate,selected}=require('./ashlar6.cjs')
const {photograph}=require('./ashlarlight6.cjs')
const {board}=require('./printgate6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const {checksum}=require('./gateoffline6.cjs')
const pairs=[
  {
    "id": "Date",
    "eye": [
      -0.421,
      0.018,
      0.954
    ],
    "at": [
      -0.288,
      -0.011,
      -0.012
    ],
    "lens": 57,
    "yaw": 39,
    "pitch": 35,
    "ev": 0.14
  },
  {
    "id": "Tip",
    "eye": [
      -0.01,
      -0.045,
      0.281
    ],
    "at": [
      -0.127,
      -0.064,
      -0.008
    ],
    "lens": 60,
    "yaw": -38,
    "pitch": 33,
    "ev": 0.1
  },
  {
    "id": "Edge",
    "eye": [
      0.795,
      0.051,
      0.183
    ],
    "at": [
      0.57,
      0.002,
      -0.024
    ],
    "lens": 61,
    "yaw": 54,
    "pitch": 27,
    "ev": 0.05
  },
  {
    "id": "Rear",
    "eye": [
      -0.589,
      0.029,
      -0.362
    ],
    "at": [
      -0.49,
      0.02,
      -0.154
    ],
    "lens": 46,
    "yaw": 138,
    "pitch": 42,
    "ev": 0.03
  }
]
const memorial={
  "id": "Memorial",
  "eye": [
    -0.505,
    0.047,
    0.931
  ],
  "at": [
    -0.3,
    -0.013,
    -0.003
  ],
  "lens": 57.1,
  "yaw": 53,
  "pitch": 15,
  "ev": 0.6699999999999999,
  "leaves": {
    "x": 0.006,
    "y": -0.012,
    "angle": 0.67,
    "level": 0.98,
    "seed": 73122,
    "clumps": [
      [
        133,
        337,
        61,
        170,
        11
      ],
      [
        222,
        232,
        89,
        63,
        9
      ],
      [
        516,
        220,
        82,
        58,
        7
      ],
      [
        538,
        539,
        74,
        34,
        14
      ],
      [
        268,
        535,
        138,
        42,
        5
      ]
    ]
  },
  "gel": [
    1.11,
    1,
    0.8
  ],
  "skylight": [
    0.85,
    0.98,
    1.18
  ],
  "cosine": true
}
const contact={"width":768,"height":384,"samples":4,"shadow":3584,"aperture":16}
const print={"width":1920,"height":810,"samples":8,"shadow":4608,"aperture":14}
function expose(models,seats,options,progress=()=>{}){
  const {width:w,height:h}=options,all=[],list=[],cache={}
  for(const station of seats){
    const r=photograph(models,station,options,cache)
    if(r.hits.reduce((a,b)=>a+b,0)!==w*h*options.samples)throw Error('Missing samples')
    all.push(r.pixels)
    list.push({station,hits:r.hits})
    progress(station.id,r.hits)
  }
  const quality=95
  const raw=models.length===2?board(all,w,h):jpeg444(w,h,all[0][0],quality)
  const record={source:selected,options,list,quality,bytes:raw.length,sha256:checksum(raw)}
  return {raw,record}
}
function main(args){
  if(!args[0]||args.length>2||(args.length===2&&args[1]!=='wide')||fs.existsSync(args[0]))
    throw Error('node ashlarprint6.cjs NEW_OUTPUT_DIR [wide]')
  const wide=args[1]==='wide',dest=path.resolve(args[0])
  const {a,b}=make(loadPlate(),3,1,()=>{},true)
  const stem=wide?'Grain-Wide':'Grain'
  const result=expose(wide?[b]:[a,b],wide?[memorial]:pairs,wide?print:contact,console.log)
  fs.mkdirSync(dest)
  fs.writeFileSync(path.join(dest,stem+'.jpg'),result.raw,{flag:'wx'})
  fs.writeFileSync(path.join(dest,stem+'-shots.json'),JSON.stringify(result.record,null,2)+'\n',{flag:'wx'})
}
if(require.main===module)main(process.argv.slice(2))
module.exports={expose,pairs,memorial,contact,print}