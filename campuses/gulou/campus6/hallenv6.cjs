// Filter a directional view of the 3D canopy for the broad specular lobe.
// The narrow lobe uses the original BVH and reflected ray from each pane.
'use strict'
const {pass,project}=require('./ashlarlight6.cjs')
const {sin,cos,min,max,abs,floor}=Math
const clamp=x=>max(0,min(1,x))
function sky(x,y){
  const t=1/Math.sqrt(1+x*x+y*y),u=x*t,v=y*t
  const n=sin(u*12+sin(7*t))+cos(v*19-.67*cos(u*11))*.67
  const a=sin(43*u+2.1*sin(14*u))*.036+.014*cos(143*u)+.06*cos(u*7)+.012*cos(189*u)
  if(v<a+.054){
    const gold=.095+.035*cos(u*94)+.029*cos(v*68)+.032*n
    if(v<-.09)return [.143+.018*n,.191+.018*n,.076+.021*n]
    return [gold,gold*1.25+.069,gold*.731+.035]
  }
  const haze=max(.008,n*.096),k=clamp((v-.05)*2.46)
  return [1.13-.673*k+haze,1.23-.484*k+haze,1.35-.283*k+haze]
}
function box(a,w,h,r){
  const b=new Float32Array(a.length),q=1/(1+2*r)
  function row(x,count,d,src,dst){
    let s=src[x]*r
    for(let j=0;j<=r;j++)s+=src[x+j*d]
    for(let j=0;j<count;j++){
      dst[x+j*d]=s*q
      s+=src[x+d*min(count-1,j+r+1)]-src[x+d*max(0,j-r)]
    }
  }
  for(let y=0;y<h;y++)for(let j=0;j<3;j++)row(y*w*3+j,w,3,a,b)
  for(let j=0;j<w*3;j++)row(j,h,3*w,b,a)
}
function probe(mesh,w=1280){
  const h=w*.75,f=w/3
  const rig={eye:[0,2.811,0],fwd:[0,0,1],right:[-1,0,0],up:[0,1,0],w,h,f}
  const q=pass(project([mesh],rig),w,h,.5,.5)
  const values=new Float32Array(w*h*3)
  for(let y=0,k=0;y<h;y++)for(let x=0;x<w;x++,k++){
    const id=q.ix[k]
    if(id<0){
      const a=sky((w*.5-x-.5)/f,(h*.5-y-.5)/f)
      values.set(a,3*k)
    }else{
      const v=mesh.value[id/6]
      if(v<0)values.set([.051,.043,.034],k*3)
      else values.set([.112*v+.024,.156*v+.029,.045*v+.017],k*3)
    }
  }
  box(values,w,h,2);box(values,w,h,1)
  const large=values.slice()
  box(large,w,h,5);box(large,w,h,3)
  const read=(p,R,r,sharp)=>{
    if(R[2]<.18)return sharp
    // Approximate lateral parallax at a nominal 12 m canopy distance.
    const x=(p[0]+(12-p[2])*R[0]/R[2])/12
    const y=(p[1]-rig.eye[1]+(12-p[2])*R[1]/R[2])/12
    const u=w*.5-x*f-.5,v=h*.5-y*f-.5
    if(u<0||u>=w-1||v<0||v>=h-1)return sharp
    const i=floor(u),j=floor(v),a=u-i,b=v-j,k=3*(j*w+i)
    const mix=(buf,c)=>buf[k+c]*(1-a)*(1-b)+buf[k+c+3]*a*(1-b)+
      buf[k+c+w*3]*(1-a)*b+buf[k+c+w*3+3]*a*b
    const m=clamp((r-.038)*5.1)
    const t=clamp(min(i,j,w-1-i,h-1-j)*.033)
    const blur=clamp(.865+1.15*(r-.08))*t
    return sharp.map((n,c)=>n*(1-blur)+blur*(mix(values,c)*(1-m)+mix(large,c)*m))
  }
  return {read,values,w,h}
}
module.exports={sky,box,probe}
