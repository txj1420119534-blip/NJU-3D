// Tightly frame the same tree with both palettes. The upper branches and
// below-grade cut are intentionally outside the photograph.
'use strict'
const cylinder=require('./planetree6.cjs')
const {photograph}=require('./ashlarlight6.cjs')
const {legacy}=require('./planebark6.cjs')
const {dot}=require('./gatecast6.cjs')
function bounds(part){
 const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v),p=part.p
 for(let j=0;j<p.length;j++){
   const n=j%3;lo[n]=Math.min(lo[n],p[j]);hi[n]=Math.max(hi[n],p[j])
 }
 return {center:lo.map((v,i)=>(v+hi[i])*.5),size:lo.map((v,i)=>hi[i]-v),range:6}
}
function dress(seed,newMap,subdiv=1,old=true){
  const data=cylinder.plan(seed),part=cylinder.mesh(data,subdiv)
  cylinder.audit(data,part)
  const faces=old?[legacy(data,768,1152),newMap]:[newMap]
  return faces.map(s=>({coat:[s],parts:[part]}))
}
function take(models,st,options){
 const box=bounds(models[0].parts[0])
 box.shadeOrigin=st.shadeOrigin||st.at
 return photograph(models,{...st,bounds:box},options)
}
const views=[
 {id:'Chalk',eye:[-.071,1.28,1.122],at:[-.075,1.22,.307],lens:65,yaw:51,pitch:31,ev:.21},
 {id:'Lichen',eye:[-.266,1.687,.896],at:[-.149,1.668,.307],lens:78,yaw:55,pitch:25,ev:.43},
 {id:'Grain',eye:[.193,2.119,1.088],at:[-.042,2.097,.268],lens:71,yaw:-26,pitch:25,ev:.27},
 {id:'Seam',eye:[1.127,1.632,.06],at:[.17,1.646,.051],lens:91,yaw:47,pitch:31,ev:.3},
 {id:'Root',eye:[-.282,.367,.989],at:[-.134,.311,.33],lens:69,yaw:-42,pitch:24,ev:.63}
]
const finalViews=[{"id":"Chalk","eye":[-0.071,1.28,1.122],"at":[-0.075,1.22,0.307],"lens":65,"yaw":54,"pitch":24,"ev":0.42,"leaves":{"x":0.09,"y":0.016,"angle":0.67,"level":0.762,"seed":73122,"clumps":[[133,337,61,170,11],[222,232,89,63,9],[516,220,82,58,7],[538,539,74,34,14],[268,535,138,42,5]]},"gel":[1.08,0.993,0.802],"skylight":[0.849,0.972,1.098],"cosine":true},
  {"id":"Flake","eye":[0.193,2.119,1.088],"at":[-0.042,2.097,0.268],"lens":71,"yaw":-29,"pitch":24,"ev":0.43,"leaves":{"x":0.058,"y":-0.016,"angle":0.67,"level":0.961,"seed":73122,"clumps":[[133,337,61,170,11],[222,232,89,63,9],[516,220,82,58,7],[538,539,74,34,14],[268,535,138,42,5]]},"gel":[1.08,0.993,0.802],"skylight":[0.849,0.972,1.098],"cosine":true},
  {"id":"Seam","eye":[1.127,1.632,0.06],"at":[0.17,1.646,0.051],"lens":91,"yaw":47,"pitch":31,"ev":0.3},
  {"id":"Foot","eye":[-0.282,0.367,0.989],"at":[-0.134,0.311,0.33],"lens":69,"yaw":-42,"pitch":24,"ev":0.63}]
function proof(opened,mode='board',notify=()=>{}){
 const {model,extras}=opened
 const single=mode==='hero',data=cylinder.plan(extras.tree)
 if(extras.tree||extras.subdiv!==7)throw Error('Use the seed 0 level 7 sleeve for photography')
 if(!single&&mode!=='board')throw Error('Expected board or hero')
 const models=single?[model]:[{parts:model.parts,coat:[legacy(data,768,1152)]},model]
 const shots=single?[finalViews[0]]:finalViews
 const options=single?{width:1728,height:972,samples:8,shadow:3840,aperture:8}:
    {width:704,height:352,samples:4,shadow:2240}
 const frames=[],hits=[]
 for(const v of shots){
   const q=take(models,v,options)
   if(q.hits[2]!==0)throw Error('Off the tree at '+v.id)
   frames.push(q.pixels);hits.push(q.hits)
   notify(v.id,q.hits)
 }
 const bytes=single?require('./gatejpeg6.cjs').jpeg444(options.width,options.height,frames[0][0],96):
   require('./printgate6.cjs').board(frames,options.width,options.height)
 return {bytes,shots,options,hits}
}
module.exports={bounds,dress,take,views,finalViews,proof}