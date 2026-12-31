// Perspective inspection of the two 1919 GLBs. Work directly on packed
// indices and vertex arrays, sharing visibility only after geometry checks.
'use strict'
const {sub,add,scale,unit,cross,dot}=require('./gatecast6.cjs')
const {rgb8}=require('./gatebytes6.cjs')
const min=Math.min,max=Math.max,floor=Math.floor,PI=Math.PI
const clamp=(x,a=0,b=1)=>max(a,min(b,x))
const levels=new Float64Array(256)
for(let i=0;i<256;i++)levels[i]=i<11?i/3294.6:((i/255+.055)/1.055)**2.4
const linear=v=>{const i=clamp(v|0,0,254);return levels[i]+(levels[i+1]-levels[i])*(v-i)}
function view(st,w,h){
  const {eye,at,lens}=st,fwd=unit(sub(at,eye)),right=unit(cross(fwd,[0,1,0])),up=unit(cross(right,fwd))
  const f=w*lens/36
  return {eye,fwd,right,up,f,w,h}
}
function project(parts,rig,light=false){
  const {eye,fwd,right:R,up:U,f,w,h}=rig
  return parts.map(({p,i})=>{
    const xyz=new Float64Array(p.length)
    for(let j=0;j<p.length;j+=3){
      const x=p[j]-eye[0],y=p[j+1]-eye[1],z=p[j+2]-eye[2]
      const d=x*fwd[0]+y*fwd[1]+z*fwd[2]
      if(d<.001)throw Error('Camera crosses the carved stone')
      const q=light?f:f/d
      xyz[j]=w*.5+q*(x*R[0]+y*R[1]+z*R[2])
      xyz[j+1]=h*.5-q*(x*U[0]+y*U[1]+z*U[2])
      xyz[j+2]=light?-d:1/d
    }
    return {xyz,i}
  })
}
function pass(projected,w,h,ox,oy,light=false,pool=null){
  const d=pool?.d||new Float32Array(w*h),ix=pool?.ix||new Int32Array(w*h)
  const a=light?null:pool?.a||new Float32Array(w*h),b=light?null:pool?.b||new Float32Array(w*h)
  d.fill(-Infinity);ix.fill(-1)
  for(let g=0;g<projected.length;g++){
    const {xyz:s,i:ids}=projected[g]
    for(let j=0;j<ids.length;j+=3){
      const p=ids[j]*3,q=ids[j+1]*3,r=ids[j+2]*3
      const x=s[p]-ox,y=s[p+1]-oy,u=s[q]-ox,v=s[q+1]-oy,m=s[r]-ox,n=s[r+1]-oy
      const l=max(0,Math.ceil(min(x,u,m))),t=max(0,Math.ceil(min(y,v,n)))
      const e=min(w-1,floor(max(x,u,m))),f=min(h-1,floor(max(y,v,n)))
      if(l>e||t>f)continue
      const dx=u-x,dy=v-y,ex=m-x,ey=n-y,det=dx*ey-dy*ex
      if(det>=-1e-12)continue
      const db=ey/det,eb=-ex/det,dc=-dy/det,ec=dx/det
      const A=s[p+2],B=s[q+2],C=s[r+2]
      for(let yy=t;yy<=f;yy++){
        let beta=(l-x)*db+(yy-y)*eb,gamma=(l-x)*dc+(yy-y)*ec
        let start=l,stop=e
        // The original rear is a fan of 2,644 long triangles. Restrict
        // each scanline by its three barycentric half planes.
        if(e-l>10){
          let lo=0,hi=e-l
          if(db>0)lo=max(lo,(-1e-9-beta)/db)
          else if(db<0)hi=min(hi,(-1e-9-beta)/db)
          if(dc>0)lo=max(lo,(-1e-9-gamma)/dc)
          else if(dc<0)hi=min(hi,(-1e-9-gamma)/dc)
          const da=-db-dc
          if(da>0)lo=max(lo,(-1.000000001+beta+gamma)/da)
          else if(da<0)hi=min(hi,(-1.000000001+beta+gamma)/da)
          const offset=Math.ceil(lo)
          start=l+offset;stop=l+floor(hi)
          beta+=db*offset;gamma+=dc*offset
        }
        for(let xx=start,k=yy*w+start;xx<=stop;xx++,k++,beta+=db,gamma+=dc){
          const alpha=1-beta-gamma
          if(min(alpha,beta,gamma)<-1e-9)continue
          const z=alpha*A+beta*B+gamma*C
          if(z<=d[k])continue
          d[k]=z;ix[k]=j*2+g
          if(!light){a[k]=beta*B/z;b[k]=gamma*C/z}
        }
      }
    }
  }
  return {w,h,d,ix,a,b}
}
function sky(parts,st,res=2304){
  const azi=st.yaw*PI/180,alt=st.pitch*PI/180
  const S=[Math.sin(azi)*Math.cos(alt),Math.sin(alt),Math.cos(azi)*Math.cos(alt)]
  const right=unit(cross([0,1,0],S)),up=unit(cross(S,right))
  const box=st.bounds
  const span=v=>box?dot(box.size,v.map(Math.abs))+.022:
    1.207*Math.abs(v[0])+.36*Math.abs(v[1])+.166*Math.abs(v[2])+.016
  const f=res/span(right),h=Math.ceil(f*span(up)),eye=box?add(scale(S,box.range),box.center):add(scale(S,2),[0,0,-.0775])
  const rig={eye,right,up,w:res,h,f,fwd:scale(S,-1)}
  const depths=pass(project(parts,rig,true),res,h,.5,.5,true)
  const baseX=res*.5-.5-f*dot(eye,right),baseY=h*.5-.5+f*dot(eye,up),z0=dot(eye,S)
  const reach=1.28/f
  function test(p,N,code){
    const nl=dot(N,S)
    if(nl<=.001)return 0
    const x=baseX+f*dot(p,right),y=baseY-f*dot(p,up),z=dot(p,S)-z0
    const a=floor(x),b=floor(y)
    if(a<0||a>=res-1||b<0||b>=h-1)return 1
    const gx=-dot(N,right)/(nl*f),gy=dot(N,up)/(nl*f)
    const bias=.000055+.062*reach
    const tap=(i,j)=>{
      const k=j*res+i
      if(depths.ix[k]===code)return 1
      const delta=depths.d[k]-z-(i-x)*gx-(j-y)*gy
      return clamp(1-(delta-bias)/(.28*reach))
    }
    const dx=x-a,dy=y-b
    return (1-dy)*((1-dx)*tap(a,b)+dx*tap(a+1,b))+dy*((1-dx)*tap(a,b+1)+dx*tap(a+1,b+1))
  }
  const warm=clamp(1-alt/.96)
  return {S,test,sun:[5.65,5.37-warm*.96,5.23-warm*1.7],res,h}
}
function horizon(front){
  const nx=1031,ny=293,p=front.p
  if(p.length!==nx*ny*3)throw Error('Date grid')
  const out=new Float32Array(nx*ny)
  const dx=1.206/(nx-1),dy=.358/(ny-1),dirs=[[-1,-1],[0,-1],[1,-1],[-1,0],[1,0],[-1,1],[0,1],[1,1]]
  for(let y=0,k=0;y<ny;y++)for(let x=0;x<nx;x++,k++){
    const z=p[k*3+2]
    let occ=0
    for(const [a,b] of dirs){
      const pitch=Math.sqrt(a*a*dx*dx+b*b*dy*dy)
      let factor=0
      for(let t=1;t<=64;t*=2){
        const i=x+a*t,j=y+b*t
        if(i<0||i>=nx||j<0||j>=ny)break
        const dh=p[(j*nx+i)*3+2]-z
        if(dh<=0)continue
        const len=t*pitch
        factor=max(factor,dh/Math.sqrt(dh*dh+len*len)*max(0,1-len/.114))
      }
      occ+=factor
    }
    out[k]=max(.12,1-.88*occ/8)
  }
  return out
}
function sample(map,u,v,out){
  const {a,o,n,w,h}=map,x=map.wrap?(u*w-.5+w)%w:clamp(u*w-.5,0,w-1.000001),y=clamp(v*h-.5,0,h-1.000001)
  const i=x|0,j=y|0,k=(j*w+i)*3,m=k+w*3
  const dx=x-i,dy=y-j,r0=(1-dx)*(1-dy),r1=dx*(1-dy),r2=(1-dx)*dy,r3=dx*dy
  const step=i===w-1?3-w*3:3
  const value=(b,c)=>b[k+c]*r0+b[k+step+c]*r1+b[m+c]*r2+b[m+step+c]*r3
  out[0]=linear(value(a,0));out[1]=linear(value(a,1));out[2]=linear(value(a,2))
  out[3]=value(o,0)/255;out[4]=value(o,1)/255
  out[5]=value(n,0)/127.5-1;out[6]=value(n,1)/127.5-1;out[7]=value(n,2)/127.5-1
}
function film(linear,spp,ev){
  const data=new Uint8Array(linear.length),q=.64*2**ev/spp
  for(let i=0;i<linear.length;i++){
    const v=max(0,linear[i]*q)
    const x=v*(v*1.1+.118)/(v*(v*1.08+.774)+.141)
    const c=.004+min(.989,x>.76? .76+.23*(1-Math.exp(-4.34*(x-.76))):x)
    data[i]=rgb8(255*(1.055*c**(1/2.4)-.055))
  }
  return data
}
function photograph(models,st,opt={},cache={}){
  const {width:w=512,height:h=256,samples=1,shadow=2560,aperture=0}=opt
  const base=models[0],parts=base.parts
  if(!cache.occ)cache.occ=st.bounds?new Float32Array(parts[0].p.length/3).fill(1):horizon(parts[0])
  const key=[st.yaw,st.pitch,shadow,JSON.stringify(st.leaves),JSON.stringify(st.bounds)].join('/')
  if(key!==cache.key){
    cache.light=sky(parts,st,shadow)
    cache.tree=st.leaves?require('./ashlartree6.cjs').canopy(cache.light.S,st.leaves):null
    if(cache.tree&&st.bounds){
      const o=st.bounds.shadeOrigin||st.bounds.center,f=cache.tree.shadow
      cache.tree.shadow=p=>f(sub(p,o))
    }
    cache.key=key
  }
  const {occ,light:L}=cache
  const primary=view(st,w,h),S=L.S
  const beam=st.gel?L.sun.map((v,i)=>v*st.gel[i]):L.sun
  const sums=models.map(()=>new Float32Array(w*h*3)),hits=[0,0,0]
  const basis=opt.motion?null:project(parts,primary)
  const mat=new Float64Array(8),skyTint=[.278,.341,.455],ambient=[.286,.246,.193]
  let pool
  for(let s=0;s<samples;s++){
    const j=samples===4?[.375,.125,.875,.375,.125,.625,.625,.875]:
      samples===8?[9,5,7,11,13,9,5,3,3,13,1,7,11,15,15,1].map(n=>n/16):[.5,.5]
    if(j.length!==2*samples)throw Error('Choose 1, 4 or 8 samples')
    const pose=opt.motion?.[s]||st,rig=pose===st?primary:view(pose,w,h)
    const focus=pose.focus||Math.sqrt(dot(sub(pose.at,pose.eye),sub(pose.at,pose.eye)))
    let ox=j[2*s],oy=j[2*s+1],eye=rig.eye,verts=basis
    if(aperture&&samples!==1){
      const phi=2.399963*(s+1),r=st.lens*.0005/aperture*Math.sqrt((s+.5)/samples)
      const du=Math.cos(phi)*r,dv=Math.sin(phi)*r
      eye=add(eye,add(scale(rig.right,du),scale(rig.up,dv)))
      ox-=du*rig.f/focus;oy+=dv*rig.f/focus
      verts=project(parts,{...rig,eye})
    }
    pool=pass(verts||project(parts,rig),w,h,ox,oy,false,pool)
    for(let k=0;k<w*h;k++){
      const code=pool.ix[k],g=code&1
      if(code<0){
        hits[2]++
        const value=.041+.082*(1-k/(w*h))
        for(const data of sums){
          data[k*3]+=value*.96;data[k*3+1]+=value;data[k*3+2]+=value*1.02
        }
        continue
      }
      hits[g]++
      const ix=code>>>1,p=parts[g],a=p.i[ix],b=p.i[ix+1],c=p.i[ix+2]
      const nb=pool.a[k],nc=pool.b[k],na=1-nb-nc
      const mix=(buf,d,q)=>buf[a*d+q]*na+buf[b*d+q]*nb+buf[c*d+q]*nc
      const xyz=(buf,d)=>[mix(buf,d,0),mix(buf,d,1),mix(buf,d,2)]
      const P=xyz(p.p,3),N=unit(xyz(p.n,3)),V=unit(sub(eye,P)),H=unit(add(V,S))
      const i=a*3,m=b*3,n=c*3
      const dx=p.p[m]-p.p[i],dy=p.p[m+1]-p.p[i+1],dz=p.p[m+2]-p.p[i+2]
      const ex=p.p[n]-p.p[i],ey=p.p[n+1]-p.p[i+1],ez=p.p[n+2]-p.p[i+2]
      const normal=unit([dy*ez-dz*ey,dz*ex-dx*ez,dx*ey-dy*ex])
      const sun=L.test(P,normal,code)*(cache.tree?cache.tree.shadow(P):1),ao=g?1:occ[a]*na+occ[b]*nb+occ[c]*nc
      const stop=st.cosine?1/(1+(((k%w+.5-w*.5)/rig.f)**2+((Math.floor(k/w)+.5-h*.5)/rig.f)**2))**2:1
      const fresnel=.041+.959*(1-clamp(dot(H,V)))**5
      for(let j=0;j<models.length;j++){
        const model=models[j],part=model.parts[g],layer=model.coat[g],data=sums[j]
        let M=N
        if(layer.base){
          mat[0]=layer.base[0];mat[1]=layer.base[1];mat[2]=layer.base[2]
          mat[3]=1;mat[4]=layer.rough
        }else{
          const u=mix(part.uv,2,0),v=mix(part.uv,2,1)
          sample(layer,u,v,mat)
          const axis=xyz(part.t,4)
          const tangent=unit(sub(axis,scale(N,dot(N,axis)))),bitangent=cross(N,tangent)
          M=unit(add(scale(N,mat[7]),add(scale(tangent,mat[5]),scale(bitangent,mat[6]))))
        }
        const nv=clamp(dot(M,V),.015,1),nl=clamp(dot(M,S)),nh=clamp(dot(M,H))
        const r=clamp(mat[4],.15,1),r4=r**4,den=nh*nh*(r4-1)+1
        const D=r4/(PI*den*den),q=(1+r)**2/8
        const spec=fresnel*D/(4*(nv*(1-q)+q)*(nl*(1-q)+q))
        const up=clamp(.53+.47*M[1]),soft=ao*mat[3]
        const skySpec=(.041+.22*(1-nv)**5)*(.88-.37*r)
        for(let o=0;o<3;o++){
          const diffuse=mat[o],sky=ambient[o]*(1-up)+skyTint[o]*up
          const direct=(diffuse*(1-fresnel)/PI+spec)*nl*sun*beam[o]
          const fill=sky*(.948*diffuse*soft+skySpec*(.38+.62*soft))
          data[k*3+o]+=stop*(direct+fill*(st.skylight?st.skylight[o]:1))
        }
      }
    }
  }
  return {pixels:sums.map(data=>film(data,samples,st.ev??0)),hits}
}
const shots=[
  {id:'Date',eye:[-.169,.061,.808],at:[-.296,.008,-.009],lens:49,yaw:-57,pitch:41,ev:-.24},
  {id:'Cut',eye:[-.144,.017,.266],at:[-.224,.005,-.013],lens:57,yaw:-63,pitch:38,ev:-.16},
  {id:'Rib',eye:[.165,.112,.285],at:[.243,.007,-.011],lens:49,yaw:-52,pitch:28,ev:-.33},
  {id:'Corner',eye:[.913,.067,.274],at:[.593,.008,-.034],lens:46,yaw:58,pitch:30,ev:-.29},
  {id:'Back',eye:[.613,.38,-1.02],at:[0,0,-.075],lens:25,yaw:128,pitch:38,ev:-.14},
  {id:'End',eye:[.708,-.02,.931],at:[.078,0,-.022],lens:22,yaw:60,pitch:40,ev:-.32}
]
module.exports={view,project,pass,sky,horizon,sample,film,photograph,shots}
