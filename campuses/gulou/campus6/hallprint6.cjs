// Projected areas in the final image are always evaluated in 3D,
// including matched-control pairs. No screen-space relief substitution.
'use strict'
const {assemble}=require('./hallfront6.cjs')
const {init,render}=require('./hallcoat6.cjs')
const {attach}=require('./hallgrove6.cjs')
const {jpeg444}=require('./gatejpeg6.cjs')
const {board}=require('./printgate6.cjs')
const lamps={leaves:29,shadow:2560,resolution:1280}
const options={width:576,height:296,samples:3,pair:true,aoRays:1}
const rig={
 "Porch": {
  "id": "Porch",
  "eye": [
   -0.618,
   1.734,
   7.594
  ],
  "at": [
   0,
   1.734,
   0
  ],
  "shiftY": 0.074,
  "lens": 28,
  "yaw": -39,
  "pitch": 27,
  "ev": 0.084,
  "vignette": 0.178
 },
 "Leaves": {
  "id": "Leaves",
  "eye": [
   2.132,
   1.79,
   2.941
  ],
  "at": [
   3.254,
   1.914,
   0.138
  ],
  "lens": 51,
  "yaw": 48,
  "pitch": 22,
  "ev": 0.035
 },
 "Transom": {
  "id": "Transom",
  "eye": [
   -0.151,
   2.24,
   2.319
  ],
  "at": [
   -1.757,
   2.73,
   -0.124
  ],
  "lens": 42,
  "yaw": 42,
  "pitch": 29,
  "ev": 0.05
 },
 "Latch": {
  "id": "Latch",
  "eye": [
   -0.269,
   2.217,
   -0.118
  ],
  "at": [
   -0.83,
   2.136,
   -1.092
  ],
  "lens": 70,
  "yaw": 21,
  "pitch": 15,
  "ev": 0.124
 },
 "Glass": {
  "id": "Glass",
  "eye": [
   1.53,
   2.09,
   2.023
  ],
  "at": [
   1.9,
   2.65,
   -0.14
  ],
  "lens": 46,
  "yaw": 48,
  "pitch": 31,
  "ev": 0.055
 },
 "Ivy": {
  "id": "Ivy",
  "eye": [
   2.577,
   1.823,
   2.039
  ],
  "at": [
   3.378,
   1.797,
   0.243
  ],
  "lens": 45,
  "yaw": -52,
  "pitch": 19,
  "sun": [
   5.04,
   3.92,
   2.744
  ],
  "ev": 0.034,
  "fill": 0.8,
  "focus": 1.797
 },
 "Plumb": {
  "id": "Plumb",
  "eye": [
   0,
   1.71,
   7.391
  ],
  "at": [
   0,
   1.71,
   0
  ],
  "shiftY": 0.081,
  "lens": 26.6,
  "yaw": 42,
  "pitch": 18,
  "ev": -0.175,
  "sun": [
   5.61,
   4.126,
   2.817
  ],
  "fill": 0.815,
  "room": 1.46,
  "source": 0.0021
 },
 "Stroll": {
  "id": "Stroll",
  "eye": [
   -3.52,
   1.822,
   6.701
  ],
  "at": [
   -0.412,
   2.247,
   0
  ],
  "lens": 28.5,
  "yaw": -55,
  "pitch": 25,
  "ev": 0.159,
  "fill": 0.798,
  "room": 1.63,
  "source": 0.0021
 },
 "Wick": {
  "id": "Wick",
  "eye": [
   -0.143,
   2.29,
   0.377
  ],
  "at": [
   -0.779,
   2.185,
   -1.112
  ],
  "lens": 75,
  "yaw": 54,
  "pitch": 18,
  "ev": 0.31,
  "room": 1.19,
  "fill": 1.16,
  "source": 0.001
 },
 "Axial": {
  "id": "Axial",
  "eye": [
   0,
   1.766,
   11.27
  ],
  "at": [
   0,
   1.766,
   0
  ],
  "shiftY": 0.052,
  "lens": 36.6,
  "yaw": 47,
  "pitch": 22,
  "ev": -0.1,
  "sun": [
   5.61,
   4.126,
   2.817
  ],
  "fill": 0.815,
  "room": 1.6,
  "source": 0.0021,
  "focus": 11.07,
  "vignette": 0.247
 },
 "Autumn": {
  "id": "Autumn",
  "eye": [
   -0.242,
   1.741,
   9.855
  ],
  "at": [
   0,
   1.741,
   0.061
  ],
  "shiftY": 0.063,
  "lens": 31.67,
  "yaw": -49,
  "pitch": 23,
  "ev": -0.127,
  "sun": [
   5.61,
   4.126,
   2.817
  ],
  "fill": 0.815,
  "room": 1.66,
  "source": 0.0021,
  "focus": 9.25,
  "vignette": 0.194
 },
 "Side": {
  "id": "Side",
  "eye": [
   3.162,
   1.736,
   8.394
  ],
  "at": [
   0.612,
   1.736,
   0
  ],
  "lens": 29.6,
  "yaw": 36,
  "pitch": 22,
  "ev": 0.018,
  "fill": 0.798,
  "room": 1.37,
  "source": 0.0021,
  "shiftY": 0.08,
  "focus": 8.62,
  "vignette": 0.162
 }
}
const names=['Plumb','Ivy','Transom','Wick']
function stage(size=512,assembly={},lights=lamps){
  const scene=assemble(assembly)
  return attach(init(scene,size),lights)
}
function shoot(data,name,settings=options){
  const lens=rig[name]
  if(!lens)throw Error('No camera '+name)
  const q=render(data,lens,settings)
  const height=settings.rows?settings.rows[1]-settings.rows[0]:settings.height
  const hits=Object.values(q.counts).reduce((a,b)=>a+b,0)
  if(hits!==settings.width*height*settings.samples||q.counts.sky)
    throw Error('Missed surface at '+name+' '+JSON.stringify(q.counts))
  return q
}
function sheet(data,settings=options,notify=null){
  if(!settings.pair||settings.rows)throw Error('Paired full frames required')
  const frames=[],hits={}
  for(const k of names){
    const q=shoot(data,k,settings)
    hits[k]=q.counts
    frames.push([q.control,q.pixels])
    if(notify)notify(k,hits[k])
  }
  return {bytes:board(frames,settings.width,settings.height),hits}
}
function develop(image,width,height){
  if(image.length!==width*height*3)throw Error('Missing tile')
  return jpeg444(width,height,image,96)
}
module.exports={lamps,rig,options,names,stage,shoot,sheet,develop}
