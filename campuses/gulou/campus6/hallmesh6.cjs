// North tower. World east, up, south in metres, local south origin on
// the outer face. Measure from campus (0, -11.7, 0) in Blender coordinates.
'use strict'
const {sub,add,scale,unit,cross,dot}=require('./gatecast6.cjs')
const {sin,cos,abs,min,max,PI,sqrt}=Math
const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],axes=[X,Y,Z],sgn=[-1,1]
const tau=2*PI
const toSouth=n=>-11.7-n
const yz=(x,n,y)=>[x,y,toSouth(n)]
const blend=(p,q,a)=>add(p,scale(sub(q,p),a))
const coord=(P,U,u,V,v)=>add(P,add(scale(U,u),scale(V,v)))
const flat=(a,b,c)=>unit(cross(sub(b,a),sub(c,a)))
function seeded(key=1902){
  let seed=key>>>0
  const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  rnd.range=(a,b)=>a+(b-a)*rnd()
  rnd.pick=items=>items[Math.floor(rnd()*items.length)]
  return rnd
}
function plan(){
  const parts=new Map()
  let zone='stonework',tint=[1,1,1],shift=[0,0],count=0
  const zoneName=s=>{zone=s}
  const wash=(v=1,u=0,y=0)=>{tint=typeof v==='number'?[v,v,v]:v;shift=[u,y]}
  let active,id
  function part(mat){
    const k=zone+'/'+mat
    if(k===id)return active
    if(!parts.has(k))parts.set(k,{zone,mat,p:[],n:[],t:[],uv:[],c:[],i:[]})
    id=k;active=parts.get(k)
    return active
  }
  function face(mat,v,N=null,tangent=null,local=null,colors=null,shading=null){
    const normal=N||flat(v[0],v[1],v[2])
    let U=tangent
    if(!U)U=abs(normal[0])<.79?X:Z
    let T=unit(sub(U,scale(normal,dot(U,normal))))
    const B=cross(normal,T)
    if(!Number.isFinite(T[0]+B[2]))throw Error('Bad face on '+mat+' / '+zone)
    const dst=part(mat),o=dst.p.length/3
    const winding=dot(cross(sub(v[1],v[0]),sub(v[2],v[0])),normal)>0
    for(let j=0;j<v.length;j++){
      const p=v[j],n=shading?shading[j]:normal,t=shading?unit(sub(T,scale(n,dot(T,n)))):T
      dst.p.push(...p);dst.n.push(...n);dst.t.push(...t,1)
      if(local)dst.uv.push(local[j][0],local[j][1])
      else dst.uv.push(dot(p,T)+shift[0],-dot(p,B)+shift[1])
      dst.c.push(...(colors?colors[j]:tint))
      if(j>1){
        if(winding)dst.i.push(o,o+j-1,o+j)
        else dst.i.push(o,o+j,o+j-1)
        count++
      }
    }
  }
  function grid(mat,points,normals,tangent,coords,colors,triangles){
    const dst=part(mat),start=dst.p.length/3
    for(let j=0;j<points.length;j++){
      const N=normals[j],T=unit(sub(tangent,scale(N,dot(tangent,N))))
      dst.p.push(...points[j]);dst.n.push(...N);dst.t.push(...T,1)
      dst.uv.push(...coords[j]);dst.c.push(...colors[j])
    }
    for(let j=0;j<triangles.length;j+=3){
      dst.i.push(start+triangles[j],start+triangles[j+1],start+triangles[j+2]);count++
    }
  }
  function solid(mat,P,H,F=axes,bevel=0,grain=false){
    if(H.some(v=>v<=0))throw Error('Nonpositive dimensions')
    const r=min(bevel,min(...H)*.65)
    const value=(i,s)=>scale(F[i],s)
    for(let j=0;j<3;j++){
      const u=(j+1)%3,v=(j+2)%3
      let T=F[u]
      if(!grain&&abs(F[v][0])>abs(F[u][0])+.25)T=F[v]
      if(grain&&H[v]<H[u])T=F[v]
      const span=H[u]-r,height=H[v]-r
      for(const sign of sgn){
        const O=add(P,value(j,sign*H[j])),N=value(j,sign)
        const q=(a,b)=>coord(O,F[u],span*a,F[v],height*b)
        face(mat,[q(-1,-1),q(1,-1),q(1,1),q(-1,1)],N,T)
      }
      if(r>0)for(const a of sgn)for(const b of sgn){
        const U=value(u,a),V=value(v,b)
        const A=coord(P,U,H[u],V,H[v]-r),B=coord(P,U,H[u]-r,V,H[v])
        const ends=value(j,H[j]-r)
        face(mat,[sub(A,ends),sub(B,ends),add(B,ends),add(A,ends)],unit(add(U,V)),F[j])
      }
    }
    if(r>0)for(const i of sgn)for(const j of sgn)for(const k of sgn){
      const U=value(0,i),V=value(1,j),W=value(2,k)
      const O=add(coord(P,U,H[0]-r,V,H[1]-r),scale(W,H[2]-r))
      face(mat,[add(O,scale(U,r)),add(O,scale(V,r)),add(O,scale(W,r))],unit(add(add(U,V),W)))
    }
  }
  const box=(mat,x,h,z,w,H,d,r=0)=>solid(mat,[x,h,z],[w*.5,H*.5,d*.5],axes,r,
    ['rose','panel','wood','oak','ink','cedar','rail'].includes(mat))
  function beam(mat,a,b,width,depth,bevel=0,dir=Z){
    const e=sub(b,a),V=unit(e),U=unit(cross(V,dir)),W=unit(cross(U,V))
    solid(mat,blend(a,b,.5),[width*.5,sqrt(dot(e,e))*.5,depth*.5],[U,V,W],bevel,true)
  }
  function rod(mat,a,b,r,r1=r,sides=8,caps=true){
    const axis=sub(b,a),N=unit(axis)
    const U=unit(cross(N,abs(N[1])<.86?Y:Z)),V=cross(N,U)
    const at=i=>add(scale(U,cos(tau*i/sides)),scale(V,sin(tau*i/sides)))
    const low=[],high=[],normals=[]
    const slope=(r-r1)/sqrt(dot(axis,axis))
    for(let i=0;i<sides;i++){
      const n=at(i)
      low.push(add(a,scale(n,r)));high.push(add(b,scale(n,r1)))
      normals.push(unit(add(n,scale(N,slope))))
    }
    for(let i=0;i<sides;i++){
      const k=(i+1)%sides
      face(mat,[low[i],low[k],high[k],high[i]],unit(add(normals[i],normals[k])),
        unit(sub(low[k],low[i])),null,null,[normals[i],normals[k],normals[k],normals[i]])
    }
    if(caps){face(mat,low,scale(N,-1),U);face(mat,high,N,U)}
  }
  function finish(){
    return Array.from(parts.values(),q=>{
      const {mat,zone}=q
      for(const key of ['p','n','t','uv','c','i']){
        q[key]=key==='i'?new Uint32Array(q[key]):new Float32Array(q[key])
      }
      return q
    })
  }
  return {face,grid,solid,beam,rod,box,finish,wash,zone:zoneName,count:()=>count}
}
function audit(parts){
  const low=[Infinity,Infinity,Infinity],high=low.map(v=>-v),groups={}
  let vertices=0,triangles=0,minArea=1,normError=0,minDot=1
  for(const {zone,mat,p,n,t,uv,c,i} of parts){
    if(!p.length||p.length%3||n.length!==p.length||c.length!==p.length||uv.length!==p.length/3*2||
      t.length!==uv.length*2||i.length%3)throw Error('Mesh layout '+zone+'/'+mat)
    const a=groups[zone]||(groups[zone]={})
    a[mat]=(a[mat]||0)+i.length/3
    for(let j=0;j<p.length;j++){
      if(!Number.isFinite(p[j]+c[j]+n[j])||c[j]<0)throw Error('Vertex data')
      low[j%3]=min(low[j%3],p[j]);high[j%3]=max(high[j%3],p[j])
    }
    const get=(i,b=p)=>[b[3*i],b[3*i+1],b[3*i+2]]
    for(let j=0;j<uv.length/2;j++){
      const N=get(j,n),T=[t[j*4],t[j*4+1],t[j*4+2]]
      normError=max(normError,abs(dot(N,N)-1),abs(dot(T,T)-1),abs(dot(T,N)))
      if(!Number.isFinite(normError+uv[2*j]+uv[2*j+1])||t[j*4+3]!==1)throw Error('Shading data')
    }
    for(let j=0;j<i.length;j+=3){
      const a=get(i[j]),b=get(i[j+1]),d=get(i[j+2]),N=cross(sub(b,a),sub(d,a))
      const area=.5*sqrt(dot(N,N))
      if(!(area>1e-12))throw Error('Triangle '+mat+' '+zone+' '+j+'/'+i.length)
      minArea=min(minArea,area)
      minDot=min(minDot,dot(N,get(i[j],n))/(2*area))
    }
    triangles+=i.length/3;vertices+=p.length/3
  }
  if(normError>2e-5||minDot<0)throw Error('Tangents '+normError+' alignment '+minDot)
  return {low,high,vertices,triangles,minArea,normError,minDot,groups}
}
module.exports={plan,seeded,audit,sgn,axes,tau,X,Y,Z,toSouth,yz,blend,coord,flat}
