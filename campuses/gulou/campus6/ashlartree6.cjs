// Shadows only. Branches and pleated leaves live between the wall and the
// sun. The original 1919 camera looks at a small part of the larger canopy.
// Project the two clusters orthographically into the solar plane and integrate
// their coverage with a separable approximation of the penumbra.
'use strict'
const {sub,add,scale,dot,unit,cross}=require('./gatecast6.cjs')
const {sin,cos,PI,min,max,abs,floor}=Math
function random(seed){
  return ()=>{
    seed=(Math.imul(1664525,seed)+1013904223)>>>0
    return seed/4294967296
  }
}
function blur(a,w,h,r){
  const b=new Float32Array(w*h),k=1/(2*r+1)
  const run=(x,y,len,jump)=>{
    let s=0,at=x+y*w
    for(let j=0;j<=r;j++)s+=a[at+j*jump]
    for(let i=0;i<len;i++){
      b[at+i*jump]=s*k
      if(i>=r)s-=a[at+(i-r)*jump]
      if(i+r+1<len)s+=a[at+(i+r+1)*jump]
    }
  }
  for(let i=0;i<h;i++)run(0,i,w,1)
  a.set(b)
  for(let i=0;i<w;i++)run(i,0,h,w)
  a.set(b)
}
function canopy(S,loc){
  const {seed=67033,x=0,y=0,angle=1.19,level=.93}=loc
  if(S[2]<=.08)throw Error('Choose a frontal solar direction')
  const R=unit(cross([0,1,0],S)),U=cross(S,R),f=1380
  const span=v=>1.21*abs(v[0])+.36*abs(v[1])+.175*abs(v[2])+.138
  const w=Math.ceil(f*span(R)),h=Math.ceil(f*span(U)),size=w*h
  const cx=w*.5+.078*f*R[2],cy=h*.5+.078*f*U[2]
  const rng=random(seed),range=(a,b)=>a+rng()*(b-a)
  let leaves=0,triangles=0
  const t=1.206/872
  // Positions on the reference grid used by inscribe6.py. This tighter
  // crop selects the western margin and high and low branches.
  const clumps=loc.clumps||[
    [128,373,62,148,12],[238,242,100,55,12],
    [532,270,82,44,8],[539,526,73,45,11],
    [241,521,103,38,5]
  ]
  const layers=[]
  for(const D of [1.09,1.66]){
    const data=new Float32Array(size)
    const proj=p=>[cx+f*dot(p,R)-.5,cy+f*dot(p,U)-.5]
    function tri(p,q,r){
      triangles++
      const [a,b]=proj(p),[c,d]=proj(q),[e,g]=proj(r)
      const x=max(0,Math.ceil(min(a,c,e))),y=max(0,Math.ceil(min(b,d,g)))
      const m=min(w-1,floor(max(a,c,e))),n=min(h-1,floor(max(b,d,g)))
      const det=(c-a)*(g-b)-(e-a)*(d-b)
      if(abs(det)<1e-6)return
      for(let j=y;j<=n;j++)for(let i=x;i<=m;i++){
        const v=((i-a)*(g-b)-(j-b)*(e-a))/det,u=((j-b)*(c-a)-(i-a)*(d-b))/det
        if(u>=0&&v>=0&&u+v<=1)data[j*w+i]=1
      }
    }
    for(const [u,v,rx,ry,N] of clumps)for(let i=0;i<N;i++){
      const pos=[(u+range(-rx,rx)-159)*t-.603+x,(384-v+range(-ry,ry))*t+y,0]
      const root=add(pos,scale(S,D+range(-.085,.085)))
      const a=range(0,6.2832),X=add(scale(R,cos(a)),scale(U,sin(a)))
      const Y=cross(S,X)
      for(let j=0;j<3;j++){
        const bend=range(-.022,.022),rise=range(.023,.068),x0=range(-.034,.034)
        const end=add(root,add(scale(X,x0),scale(Y,rise))),offset=scale(X,.0012)
        tri(root,add(root,offset),end);tri(end,add(root,offset),add(end,offset))
        for(let m=0;m<4;m++){
          leaves++
          const phi=range(-.51,.51)+(m&1?1.02:-1.02)
          const L=range(.021,.065),B=L*range(.14,.45)
          const base=add(root,scale(sub(end,root),.26+m*.245))
          const axis=add(add(scale(Y,L*cos(phi)),scale(X,L*sin(phi))),scale(S,bend))
          const side=add(scale(X,cos(phi)*B),scale(Y,-sin(phi)*B))
          const spine=add(base,scale(axis,.41))
          let last
          for(let k=0;k<=12;k++){
            const rad=k*PI/6,u=(1-cos(rad))*.5,cut=1+.19*cos(rad*5)
            const rim=add(add(base,scale(axis,u)),add(scale(side,sin(rad)*cut),scale(S,.006*abs(sin(rad)))))
            if(k)tri(spine,last,rim)
            last=rim
          }
        }
      }
    }
    const spread=.5*f*D*Math.tan(angle*Math.PI/360)
    for(let i=0;i<3;i++)blur(data,w,h,max(1,Math.round(spread-.47)))
    layers.push(data)
  }
  const shadow=p=>{
    const x=cx+f*dot(p,R)-.5,y=cy+f*dot(p,U)-.5,a=floor(x),b=floor(y)
    if(a<0||a>=w-1||b<0||b>=h-1)return 1
    const i=b*w+a,u=x-a,v=y-b
    let s=1
    for(const data of layers){
      const cov=(data[i]*(1-u)+data[i+1]*u)*(1-v)+(data[i+w]*(1-u)+data[i+w+1]*u)*v
      s*=1-min(1,max(0,cov))*level
    }
    return s
  }
  return {shadow,leaves,triangles,w,h}
}
module.exports={canopy}
