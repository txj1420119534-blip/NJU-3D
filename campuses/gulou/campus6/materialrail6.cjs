// Physical, continuous camera rails. No re-use of image-space transforms.
'use strict'
const {photography}=require('./gatephoto6.cjs')
const {photograph}=require('./ashlarlight6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const {checksum}=require('./gateoffline6.cjs')
const tracks=[
  {
    "id": "Brass",
    "resource": "Mineral",
    "count": 48,
    "from": {
      "id": "Type",
      "eye": [
        -1.044,
        6.464,
        2.566
      ],
      "target": [
        -0.543,
        6.571,
        1.633
      ],
      "lens": 61,
      "focus": 1.076,
      "yaw": 61,
      "pitch": 9,
      "ev": -1.52
    },
    "to": {
      "id": "Type",
      "eye": [
        -1.56,
        6.198,
        2.509
      ],
      "target": [
        -0.59,
        6.556,
        1.633
      ],
      "lens": 61,
      "focus": 1.35,
      "yaw": 61,
      "pitch": 9,
      "ev": -1.52
    },
    "arc": [
      0.005,
      -0.009,
      0.022
    ],
    "stop": 6.3
  },
  {
    "id": "Stone",
    "resource": "Grain",
    "count": 60,
    "from": {
      "id": "Grove3",
      "eye": [
        -0.145,
        0.025,
        0.984
      ],
      "at": [
        -0.278,
        -0.005,
        -0.007
      ],
      "lens": 58.9,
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
    },
    "to": {
      "id": "Grove3",
      "eye": [
        -0.527,
        0.053,
        0.926
      ],
      "at": [
        -0.298,
        -0.011,
        -0.004
      ],
      "lens": 58.9,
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
    },
    "arc": [
      0.003,
      0.001,
      0.017
    ],
    "stop": 10
  },
  {
    "id": "Vermilion",
    "resource": "Mineral",
    "count": 48,
    "from": {
      "id": "Copper",
      "eye": [
        5.96,
        3.598,
        1.925
      ],
      "target": [
        5.32,
        3.764,
        1.008
      ],
      "lens": 62,
      "focus": 1.124,
      "yaw": -58,
      "pitch": 19,
      "ev": -1.05
    },
    "to": {
      "id": "Copper",
      "eye": [
        6.192,
        3.352,
        1.924
      ],
      "target": [
        5.341,
        3.692,
        1.01
      ],
      "lens": 62,
      "focus": 1.294,
      "yaw": -58,
      "pitch": 19,
      "ev": -1.05
    },
    "arc": [
      0.014,
      -0.016,
      0.01
    ],
    "stop": 7.1
  },
  {
    "id": "Hankou",
    "resource": "Mineral",
    "count": 72,
    "from": {
      "id": "Hankou-Aurum",
      "eye": [
        -4.193,
        6.253,
        4.754
      ],
      "target": [
        -1.004,
        6.594,
        1.643
      ],
      "lens": 49.45,
      "focus": 4.641,
      "yaw": 56.5,
      "pitch": 5.2,
      "ev": -1.6
    },
    "to": {
      "id": "Hankou-Aurum",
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
      "lens": 49.45,
      "focus": 4.1,
      "yaw": 56.5,
      "pitch": 5.2,
      "ev": -1.6
    },
    "arc": [
      0.015,
      0.009,
      -0.019
    ],
    "stop": 6.3
  }
]
const settings={fps:24,width:896,height:378,samples:4,quality:94,shutter:180}
const count=tracks.reduce((n,r)=>n+r.count,0)
function camera(r,i){
  if(!Number.isFinite(i)||i<-.5||i>r.count-.5)throw Error('Shot index')
  const u=i/(r.count-1),t=.38*u+.62*u*u*(3-2*u)
  const s=r.from,f=r.to,pose={...s,id:r.id}
  const blend=(a,b)=>a+(b-a)*t
  pose.eye=s.eye.map((v,j)=>blend(v,f.eye[j])+r.arc[j]*(4*t*(1-t)))
  const key=r.resource==='Grain'?'at':'target'
  pose[key]=s[key].map((v,j)=>blend(v,f[key][j]))
  pose.lens=blend(s.lens,f.lens)
  if(s.focus)pose.focus=blend(s.focus,f.focus)
  return pose
}
function render(scene,r,i,opt=settings,cache={}){
  const {width,height,samples,quality}=opt
  const pose=camera(r,i)
  const p={width,height,samples,aperture:r.stop}
  if(opt.shutter&&samples>1){
    const times=samples===4?[0,2,3,1]:samples===8?[0,6,1,3,7,5,2,4]:null
    if(!times||opt.shutter<0||opt.shutter>360)throw Error('Exposure parameters')
    p.motion=times.map(t=>camera(r,i+((t+.5)/samples-.5)*opt.shutter/360))
  }
  const study=r.resource==='Grain'?
    photograph([scene],pose,{...p,shadow:3072},cache):
    photography([scene],pose,{...p,reflection:32,spacing:20,grade:true,horizon:4,
      raySun:true,radius:.19,spread:.0053})
  const pixels=study.pixels[0],hits=study.hits
  if(hits.reduce((s,t)=>s+t,0)!==width*height*samples)throw Error('Partial frame')
  const jpeg=jpeg444(width,height,pixels,quality)
  let mean=0,peak=0,low=255,clipped=0
  for(let j=0;j<pixels.length;j+=3){
    const Y=(54*pixels[j]+183*pixels[j+1]+19*pixels[j+2])/256
    peak=Math.max(peak,Y);low=Math.min(low,Y);mean+=Y;clipped+=Y>=254
  }
  mean/=width*height
  return {jpeg,pixels,record:{i,pose,hits,mean,peak,low,clipped,bytes:jpeg.length,sha256:checksum(jpeg)}}
}
module.exports={settings,tracks,count,camera,render}
