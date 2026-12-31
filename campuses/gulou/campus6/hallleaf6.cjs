// Petiole to primary and secondary veins, in the same UV frame as the
// folded blade. Distances are measured on the uncurled local leaf.
'use strict'
const {seeded}=require('./hallmesh6.cjs')
const {abs,sqrt,floor,min,max,sin,cos}=Math
const sat=x=>max(0,min(1,x))
function veins(n){
 const out=new Float32Array(n*n),ridge=new Float32Array(n*n)
 const r=seeded(1915),u=r.range
 const pt=(x,y)=>[(.5+x/2.5)*n,(.808-y/1.85)*n]
 function segment(p,q,r0,r1,h){
   const [x,y]=pt(...p),[a,b]=pt(...q),dx=a-x,dy=b-y
   const m=n/2.14,ext=max(r0,r1)*m*2.8+1
   const x0=max(0,floor(min(x,a)-ext)),x1=min(n,max(x,a)+ext)
   const y0=max(0,floor(min(y,b)-ext)),y1=min(n,max(y,b)+ext)
   for(let j=y0;j<y1;j++)for(let i=x0;i<x1;i++){
     const s=i+.5-x,t=j+.5-y,K=j*n+i
     const f=sat((s*dx+t*dy)/max(.000001,dx*dx+dy*dy))
     const d=sqrt((s-dx*f)**2+(t-dy*f)**2),w=max(.48,(r0+(r1-r0)*f)*m)
     out[K]=max(out[K],h*sat(1.52-d/w))
     ridge[K]=max(ridge[K],h*sat(1-d/(w*2.37))**2)
   }
 }
 const arms=[[0,1.26],[.984,.467],[-.984,.467],[.739,-.125],[-.739,-.125]]
 for(const [dx,dy] of arms){
   const count=dx===0?12:dy>0?8:6,dist=sqrt(dx*dx+dy*dy)
   const evalAt=t=>[dx*t+.014*sin(6*t)*t,dy*t+.015*sin(8.4*t)*t]
   for(let j=0;j<count;j++){
     const a=j/count,b=(j+1)/count,p=evalAt(a),q=evalAt(b)
     segment(p,q,.016*(1-a)+.002,.016*(1-b)+.002,1-.26*a)
     if(!j)continue
     const sign=j%2?-1:1,z=u(.155,.282)*(1-.6*a)*dist
     const tip=[p[0]+.671*z*dx/dist+sign*z*dy/dist,p[1]+.671*z*dy/dist-sign*z*dx/dist]
     const mid=[p[0]*.52+tip[0]*.48-.021*dx,p[1]*.52+tip[1]*.48-.013*dy]
     segment(p,mid,.006,.004,.73);segment(mid,tip,.004,.001,.49)
     segment(mid,[mid[0]+z*.54*dx/dist,mid[1]+z*.54*dy/dist],.0028,.001,.37)
   }
 }
 return {out,ridge}
}
module.exports={veins}
