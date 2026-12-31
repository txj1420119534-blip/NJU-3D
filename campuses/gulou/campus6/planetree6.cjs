// Lower bole of specimen() from platanus.py. Preserve the original nine
// heights, side indexing, bend frame and seed sequence. Coordinates remain
// X east, Y north, Z up until the final conversion to glTF.
'use strict'
const {stream}=require('./planeuniform6.cjs')
const {add,sub,dot,unit,scale,cross}=require('./gatecast6.cjs')
const {sin,cos,PI,min,max,floor}=Math
const tau=2*PI
const ringT=[-.148,.081,.321,.679,1.214,1.911,2.57,3.419,3.79]
const top=3.87,span=4.08
const palette=['b4a88d','d7d2c3','bcb9ad','8a855b','ccbea6','8c8067','a4866c']
const stem=(a,r,z=0)=>[cos(a)*r,sin(a)*r,z]
const Z=[0,0,1],N=17
const interp=(p,q,t)=>add(p,scale(sub(q,p),t))
function plan(seed){
  if(!Number.isInteger(seed)||seed<0||seed>7)throw Error('Tree seed 0..7')
  const rng=stream(seed*427+12907),u=rng.uniform
  const phase=u(0,tau),rise=u(3.25,4.212),tilt=stem(phase+.673,u(.135,.635))
  const zlevels=[...ringT.slice(0,7),rise-.371,rise]
  const spine=zlevels.map(z=>add(add(scale(Z,z),scale(tilt,(z/rise)**2)),stem(phase+z*1.33,.061*sin(z))))
  const factor=u(.779,1.115),radii=[.612,.518,.433,.39,.367,.344,.331,.357,.391].map(r=>r*factor)
  const theta=u(0,tau),nodes=[],rings=[],patches=[],hues=[]
  let guide=[1,0,0]
  for(let i=0;i<9;i++){
    const tangent=unit(sub(spine[min(8,i+1)],spine[max(0,i-1)]))
    if(Math.abs(dot(tangent,guide))>.95)guide=[0,1,0]
    const axis=unit(cross(tangent,guide))
    guide=unit(cross(axis,tangent))
    const ring=[]
    for(let j=0;j<N;j++){
      const a=tau*j/N
      let s=1+.061*cos(5*a+theta+.25*i)+.044*sin(3*a+theta+i*.52)
      if(i<3)s+=.15*cos(7*a+.255)*(.85-.18*i)
      const v=add(spine[i],scale(add(scale(guide,cos(a)),scale(axis,sin(a))),s*radii[i]))
      if(i===4)v[2]+=u(-.064,.04)
      ring.push(v);nodes.push(v)
    }
    rings.push(ring)
  }
  for(let i=0;i<8;i++)for(let j=0;j<N;j++){
    const col=i<4?(rng.random()<.113?2:1):0
    hues.push(col)
    if(i<4)continue
    const n=rng.choice([4,5,6])
    for(let m=0;m<n;m++){
      const x=u(.02,.98),y=u(.12,.88),w=u(.08,.331),h=u(.03,.22)
      const rim=[]
      for(let v=0;v<10;v++){
        const a=v*tau/10,t=u(.45,1.22)
        rim.push([x+w*cos(a)*t,y+h*sin(a)*t])
      }
      patches.push({i,j,x,y,rim,col:rng.choice([3,4,4,5,6])})
    }
  }
  const roots=[]
  for(let j=0;j<7;j++){
    const a=phase+j*tau/7
    roots.push([stem(a,.228,.289),stem(a,.429,.113),stem(a+.13,.681,.034),stem(a+.23,u(.934,1.39),-.082)])
    u(0,tau)
    for(let i=0;i<21;i++)rng.choice([0,1,1])
  }
  const arms=4+rng.index(2)
  return {seed,rings,spine,nodes,radii,hues,phase,rise,tilt,factor,theta,patches,roots,arms}
}
const gltf=p=>[p[0],p[2],-p[1]]
const site=p=>[p[0],-p[2],p[1]]
const lerp=(a,b,t)=>a+(b-a)*t
function curve(a,b,c,d,t){
  return b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))
}
const smooth=(a,b,c,d,t)=>b.map((x,i)=>curve(a[i],x,c[i],d[i],t))
function point(data,u,y,polish=true){
  const rows=data.rings,j=floor(u),v=u-j,i=min(7,floor(y)),t=y-i
  const row=id=>{
    const z=rows[max(0,min(8,id))],a=(j+N*2)%N
    const p=interp(z[a],z[(a+1)%N],v)
    return !polish?p:interp(p,smooth(z[(a+N-1)%N],z[a],z[(a+1)%N],z[(a+2)%N],v),.92)
  }
  const b=row(i),c=row(i+1),base=interp(b,c,t)
  if(!polish)return base
  const a=i===0?interp(c,b,2):row(i-1),d=i===7?interp(b,c,2):row(i+2)
  return interp(base,smooth(a,b,c,d,t),.84)
}
const space=(u,y)=>{
  const k=min(7,floor(y)),z=lerp(ringT[k],ringT[k+1],y-k)
  return [u/N,(top-z)/span]
}
function mesh(data,subdiv=1,relief=null){
  if(!Number.isInteger(subdiv)||subdiv<1||subdiv>24)throw Error('Angular density')
  const cols=N*subdiv,nx=cols+1,levels=[]
  for(let j=0;j<8;j++){
    const n=subdiv===1?1:max(1,Math.ceil((ringT[j+1]-ringT[j])*subdiv*7))
    for(let i=0;i<n;i++)levels.push(j+i/n)
  }
  levels.push(8)
  const rows=levels.length,size=rows*nx,p=new Float32Array(3*size),n=new Float32Array(p.length),
    t=new Float32Array(4*size),uv=new Float32Array(2*size),i=new Uint32Array(6*cols*(rows-1))
  let m=0
  for(let y=0,k=0;y<rows;y++)for(let x=0;x<=cols;x++,k++){
    const z=levels[y],a=x/subdiv
    const st=space(a,z)
    let v=point(data,a,z,subdiv!==1)
    if(relief){
      const j=min(7,floor(z)),mid=interp(data.spine[j],data.spine[j+1],z-j)
      v=add(v,scale(unit(sub(v,mid)),relief(st[0],st[1])))
    }
    p.set(gltf(v),k*3);uv.set(st,k*2)
    if(y&&x){
      const v=k-nx-1,q=k-nx
      i[m++]=v;i[m++]=q;i[m++]=k
      i[m++]=v;i[m++]=k;i[m++]=k-1
    }
  }
  for(let y=0,k=0;y<rows;y++)for(let x=0;x<=cols;x++,k++){
    const prev=x?k-1:k+cols-1,next=x===cols?k-cols+1:k+1
    const hi=y===rows-1?k:k+nx,lo=y===0?k:k-nx
    const read=i=>[p[i*3],p[i*3+1],p[i*3+2]]
    const T=unit(sub(read(next),read(prev))),normal=unit(cross(T,sub(read(hi),read(lo))))
    n.set(normal,k*3);t.set(T,k*4);t[k*4+3]=1
  }
  return {p,n,t,uv,i,nx,rows}
}
function audit(data,part){
  const {p,n,t,i,uv,nx,rows}=part
  if(p.length!==nx*rows*3||i.length!==(nx-1)*(rows-1)*6)throw Error('Trunk grid')
  let count=0,err=0,mindot=1,radial=1,smallest=Infinity
  for(let k=0;k<rows;k++){
    const a=k*nx,b=(k+1)*nx-1
    for(const [buf,s]of [[p,3],[n,3],[t,4]])for(let u=0;u<s;u++)if(buf[a*s+u]!==buf[b*s+u])throw Error('Cylinder closure')
    if(uv[a*2]!==0||uv[b*2]!==1||!(uv[a*2+1]>=0&&uv[a*2+1]<=1))throw Error('Seam coordinates')
  }
  const read=(a,k)=>[a[k*3],a[k*3+1],a[k*3+2]]
  for(let j=0;j<i.length;j+=3){
    const a=i[j],b=i[j+1],c=i[j+2],v=read(p,a)
    const d=cross(sub(read(p,b),v),sub(read(p,c),v))
    const size=Math.sqrt(dot(d,d))
    if(!(size>1e-10))throw Error('Thin triangle')
    const normal=scale(d,1/size)
    for(const el of [a,b,c])mindot=min(mindot,dot(read(n,el),normal))
    const area=(uv[b*2+1]-uv[a*2+1])*(uv[c*2]-uv[a*2])-(uv[b*2]-uv[a*2])*(uv[c*2+1]-uv[a*2+1])
    if(area<=0)throw Error('UV winding')
    smallest=min(smallest,area/2)
    count++
  }
  for(let k=0;k<p.length/3;k++){
    const T=[t[4*k],t[4*k+1],t[4*k+2]],N=read(n,k)
    err=max(err,Math.abs(dot(T,N)),Math.abs(1-dot(N,N)),Math.abs(1-dot(T,T)))
  }
  if(!(mindot>0&&err<2e-6))throw Error('Trunk normal '+mindot)
  return {seed:data.seed,rise:data.rise,vertices:p.length/3,triangles:count,rings:rows,arcs:nx-1,err,mindot,smallest}
}
module.exports={plan,point,space,mesh,audit,gltf,site,palette,ringT,span,top,N}