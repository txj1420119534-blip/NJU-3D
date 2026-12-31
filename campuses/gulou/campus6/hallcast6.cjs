// Occlusion and secondary rays on the unbaked surface, in local metres.
'use strict'
const {add,sub,dot,scale,unit,cross,makeBvh}=require('./gatecast6.cjs')
const {styles}=require('./hallpatina6.cjs')
function prepare(parts){
  const refs=[],starts=[],ids=[]
  for(const [j,p] of parts.entries()){
    const points=[]
    for(let k=0;k<p.p.length;k+=3)points.push({p:[p.p[k],p.p[k+1],p.p[k+2]]})
    starts[j]=refs.length
    for(let k=0;k<p.i.length;k+=3){
      const a=points[p.i[k]],b=points[p.i[k+1]],c=points[p.i[k+2]]
      const centre=scale(add(add(a.p,b.p),c.p),1/3)
      refs.push({a,b,c,e:sub(b.p,a.p),f:sub(c.p,a.p),centre})
      ids.push(j)
    }
  }
  if(!refs.length)throw Error('Empty visibility tree')
  const tree=makeBvh(refs)
  const groups=new Uint16Array(ids)
  const roots=new Uint32Array(starts)
  refs.length=0
  const ray=(P,D,h=null,far=100)=>tree.cast(P[0],P[1],P[2],D[0],D[1],D[2],far,h)
  function info(k,P,D,res){
    const j=groups[k],obj=parts[j],q=3*(k-roots[j])
    const a=obj.i[q],b=obj.i[q+1],c=obj.i[q+2],d=res[0],B=res[1],C=res[2],A=1-B-C
    const v=(z,n,r)=>z[a*n+r]*A+z[b*n+r]*B+z[c*n+r]*C
    const xyz=(z,n)=>[v(z,n,0),v(z,n,1),v(z,n,2)]
    const N=unit(xyz(obj.n,3)),T=unit(xyz(obj.t,4)),t=unit(sub(T,scale(N,dot(T,N))))
    const normal=dot(N,D)>0?scale(N,-1):N
    const ref=styles[obj.mat]
    if(!ref)throw Error('Missing finish '+obj.mat)
    return {P:add(P,scale(D,d)),N:normal,T:t,B:cross(normal,t),d,ref,
      uv:[v(obj.uv,2,0),v(obj.uv,2,1)],c:xyz(obj.c,3),zone:obj.zone}
  }
  return {ray,info,groups,parts,nodes:tree.nodes}
}
function world(parts){
  // Single-plane panes are excluded from the sunlight tracer.
  const opaque=prepare(parts.filter(p=>p.mat!=='glass')),glass=prepare(parts.filter(p=>p.mat==='glass'))
  const t0=new Float64Array(3),t1=new Float64Array(3)
  function first(P,D,far=80,clear=true){
    const a=opaque.ray(P,D,t0,far)
    if(clear){
      const b=glass.ray(P,D,t1,a>=0?t0[0]:far)
      if(b>=0)return glass.info(b,P,D,t1)
    }
    return a>=0?opaque.info(a,P,D,t0):null
  }
  const blocked=(P,D,far)=>opaque.ray(P,D,null,far)>=0
  function ao(P,D,r){
    if(opaque.ray(P,D,t1,r)<0)return 1
    const q=1-t1[0]/r
    return 1-.89*q*q
  }
  return {first,blocked,ao,nodes:opaque.nodes+glass.nodes}
}
const X=[1,0,0],Y=[0,1,0]
function camera(st,w,h){
 const {at,eye,lens}=st
 const fwd=unit(sub(at,eye)),right=unit(cross(fwd,Y)),up=cross(right,fwd)
 const f=lens*w/36,center=add(fwd,add(scale(right,st.shiftX||0),scale(up,st.shiftY||0)))
 const stepX=scale(right,1/f),stepY=scale(up,-1/f)
 const focus=st.focus||dot(fwd,sub(at,eye))
 return (x,y,du=0,dv=0)=>{
   const delta=add(scale(right,du),scale(up,dv))
   const axis=add(center,add(scale(stepX,x-w*.5),scale(stepY,y-h*.5)))
   return [du||dv?add(eye,delta):eye,unit(sub(axis,scale(delta,1/focus)))]
 }
}
module.exports={prepare,world,camera}
