// Denoise only the diffuse visibility factor. Preserve original colour,
// metallic highlights, leaf veins and silhouette wherever possible.
'use strict'
const {abs,min,max,exp,sqrt}=Math
function cache(w,h,pair){
 const n=w*h
 return {d:new Float32Array(n),normal:new Float32Array(n*3),ao:new Float32Array(n),
  a:new Float32Array(n*3),b:pair?new Float32Array(n*3):null}
}
function collect(buf,k,hit,sample,cosine,rnd,trace,num){
 if(!hit||hit.ref.key==='glass'||hit.ref.key==='opal')return
 const {N,P}=hit
 if(!sample){
   buf.normal.set(N,k*3);buf.d[k]=hit.d
 }
 if(!num)return
 const near=hit.ref.map==='leaf'?.128:.457
 const O=[P[0]+N[0]*.000075,P[1]+N[1]*.000075,P[2]+N[2]*.000075]
 let v=0
 for(let i=0;i<num;i++)v+=trace.ao(O,cosine(N,rnd),near)
 buf.ao[k]+=v/num
}
function filter(buf,w,h,st,spp){
 const result=new Float32Array(w*h)
 const {d,ao,normal:N}=buf,inv=1/spp,focal=st.lens*w/36
 const kernel=[]
 for(let y=-4;y<=4;y++)for(let x=-4;x<=4;x++){
   const t=x*x+y*y
   if(t>17)continue
   kernel.push([x,y,y*w+x,exp(-t/7.6),sqrt(t)])
 }
 for(let y=0,k=0;y<h;y++)for(let x=0;x<w;x++,k++){
   if(d[k]===0)continue
   let sum=0,n=0
   const i=k*3,r=max(.0004,d[k]/focal)
   for(let j=0;j<kernel.length;j++){
     const t=kernel[j],u=k+t[2],o=u*3
     if(x+t[0]<0||x+t[0]>=w||y+t[1]<0||y+t[1]>=h||!d[u])continue
     const a=abs(d[u]-d[k])/(r*(1+t[4]))
     if(a>5)continue
     const angle=N[i]*N[o]+N[i+1]*N[o+1]+N[i+2]*N[o+2]
     if(angle<.71)continue
     const weight=t[3]*angle**5/(1+1.046*a*a)
     sum+=weight*ao[u]
     n+=weight
   }
   // A single isolated silhouette sample has less supporting evidence.
   const v=(sum*inv+.63)/(n+.63)
   result[k]=max(.026,min(.87,1-v))-.026
 }
 return result
}
module.exports={cache,collect,filter}
