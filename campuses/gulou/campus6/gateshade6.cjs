// CPU reference shading for gate materials. Sample the PNGs embedded in the
// new GLB and the unmodified JPEGs of the 512 px exchange copy. No WebGL.
'use strict'
const {readGate, rgb8, png}=require('./gatebytes6.cjs')
const {rgb444}=require('./gate4446.cjs')
const {sub,add,scale,dot,unit,cross,gateMesh,makeBvh}=require('./gatecast6.cjs')
const PI=Math.PI, min=Math.min,max=Math.max,sqrt=Math.sqrt
const saturate=x=>max(0,min(x,1)),mix=(a,b,t)=>a+(b-a)*t
const sq=x=>x*x
const srgb=new Float64Array(256)
for(let i=0;i<256;i++)srgb[i]=i/255<=.04045?i/(255*12.92):((i/255+.055)/1.055)**2.4
const colorLinear=x=>{const c=x|0;return c>=255?1:mix(srgb[c],srgb[c+1],x-c)}
function readStoredPNG(bytes){
  // Only unfiltered RGB8, one IDAT stream with stored blocks, as authored by png().
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.length)
  const w=d.getUint32(16),h=d.getUint32(20),n=3*w
  if(d.getUint32(0)!==0x89504e47||w!==h||![256,512,1024,2048].includes(w)||d.getUint16(24)!==0x0802||d.getUint32(37)!==0x49444154)throw Error('PNG profile')
  let p=43,last=0,index=0
  const raw=new Uint8Array((n+1)*h)
  while(!last){
    last=bytes[p++]
    const count=d.getUint16(p,true)
    if(last>1||count+d.getUint16(p+2,true)!==65535||!count)throw Error('stored block')
    raw.set(bytes.subarray(p+4,p+4+count),index)
    index+=count;p+=4+count
  }
  if(p+20!==bytes.length||index!==raw.length)throw Error('stored size')
  const data=new Uint8Array(n*h)
  for(let y=0;y<h;y++){
    const q=y*(n+1)
    if(raw[q])throw Error('filter')
    data.set(raw.subarray(q+1,q+n+1),y*n)
  }
  return {width:w,height:h,data}
}
function pyramid(im) {
  const levels=[im]
  let w=im.width, data=im.data
  while(w>1) {
    const n=w>>1, pixels=new Uint8Array(n*n*3)
    for(let y=0;y<n;y++)for(let x=0;x<n;x++){
      let p=(2*y*w+2*x)*3,q=(y*n+x)*3
      for(let c=0;c<3;c++,p++,q++)pixels[q]=(data[p]+data[p+3]+data[p+3*w]+data[p+3*w+3]+2)>>2
    }
    data=pixels;w=n
    levels.push({width:n,height:n,data})
  }
  return levels
}
function bilerp(map,s,t,target,offset,factor){
  const n=map.width, x=s*n-.5, y=t*n-.5
  const a=Math.floor(x),b=Math.floor(y),u=x-a,v=y-b,d=map.data
  const left=3*(a&(n-1)),right=3*((a+1)&(n-1)),top=3*n*(b&(n-1)),bottom=3*n*((b+1)&(n-1))
  for(let c=0;c<3;c++){
    const v0=mix(d[top+left+c],d[top+right+c],u)
    const v1=mix(d[bottom+left+c],d[bottom+right+c],u)
    target[offset+c]+=mix(v0,v1,v)*factor
  }
}
function sample(mips,s,t,level,result,offset) {
  const l=min(mips.length-1,max(0,level)),j=l|0,k=l-j
  result[offset]=result[offset+1]=result[offset+2]=0
  bilerp(mips[j],s,t,result,offset,1-k)
  if(k>1e-5)bilerp(mips[j+1],s,t,result,offset,k)
}
function materialBank(g,existing) {
  const m=g.m,images=m.images.map((im,i)=>existing&&i<12&&im.name===existing.names[i]?existing.images[i]:null)
  const resolve=i=>{
    const id=m.textures[i].source,b=m.images[id]
    if(!images[id]){
      const bytes=g.view(b.bufferView)
      images[id]=pyramid(b.mimeType==='image/png'?readStoredPNG(bytes):rgb444(bytes))
    }
    return images[id]
  }
  const mats=m.materials.map(mat=>{
    const p=mat.pbrMetallicRoughness,ext=mat.extensions||{}
    return {base:p.baseColorFactor, m:p.metallicFactor,r:p.roughnessFactor,
      coat:ext.KHR_materials_clearcoat?.clearcoatFactor||0,
      cr:ext.KHR_materials_clearcoat?.clearcoatRoughnessFactor||0,
      aniso:ext.KHR_materials_anisotropy?.anisotropyStrength||0,
      maps:p.baseColorTexture?[p.baseColorTexture.index,mat.normalTexture.index,p.metallicRoughnessTexture.index]:null,
      tile:mat.extras.metresPerTile,strength:mat.occlusionTexture?.strength||0,
      normal:mat.normalTexture?.scale||0,emit:mat.emissiveFactor||[0,0,0]}
  })
  const buffer=new Float64Array(9)
  function surface(tr,u,v,D,pixel){
    const a=tr.a,b=tr.b,c=tr.c,w=1-u-v,mat=mats[tr.id]
    let N=a.n||tr.N,T=a.u,B=a.b
    if(tr.curved){
      const blend=(a,b,c)=>[w*a[0]+u*b[0]+v*c[0],w*a[1]+u*b[1]+v*c[1],w*a[2]+u*b[2]+v*c[2]]
      N=unit(blend(a.n,b.n,c.n))
      if(T){
        const i=blend(a.u,b.u,c.u)
        T=unit(sub(i,scale(N,dot(i,N))))
        B=scale(cross(N,T),tr.sign)
      }
    }
    let rx=N[0],ry=N[1],rz=N[2]
    const side=dot(N,D)>0?-1:1
    const color=[mat.base[0],mat.base[1],mat.base[2]]
    let rough=mat.r,metal=mat.m,ao=1
    if(mat.maps){
      if(!mat.pyr)mat.pyr=mat.maps.map(resolve)
      const s=a.s*w+b.s*u+c.s*v,t=a.t*w+b.t*u+c.t*v
      const fp=pixel*mat.pyr[0][0].width/mat.tile
      const lv=Math.log2(max(.25,fp/sqrt(max(.06,Math.abs(dot(N,D))))))
      for(let i=0;i<3;i++)sample(mat.pyr[i],s,t,lv,buffer,i*3)
      for(let i=0;i<3;i++)color[i]*=colorLinear(buffer[i])*(w*a.tint[i]+u*b.tint[i]+v*c.tint[i])
      rough*=buffer[7]/255;metal*=buffer[8]/255
      ao=mix(1,buffer[6]/255,mat.strength)
      const x=(buffer[3]/127.5-1)*mat.normal,y=(buffer[4]/127.5-1)*mat.normal,z=buffer[5]/127.5-1
      rx=rx*z+T[0]*x+B[0]*y;ry=ry*z+T[1]*x+B[1]*y;rz=rz*z+T[2]*x+B[2]*y
    }
    const k=side/sqrt(rx*rx+ry*ry+rz*rz)
    return {N:[rx*k,ry*k,rz*k],Ng:scale(N,side),T,B,rough,metal,ao,
      color,mat}
  }
  return {images,mats,surface,names:m.images.map(q=>q.name)}
}
function camera(station,root) {
  const {lens,matrix:M}=station
  if (M) {
    const col=i=>[M[0][i],M[2][i],-M[1][i]]
    const fwd=unit(scale(col(2),-1)),right=unit(cross(fwd,col(1)))
    return {eye:sub(col(3),root),right,up:cross(right,fwd),fwd,lens}
  }
  const {eye,target}=station, fwd=unit(sub(target,eye)),right=unit(cross(fwd,[0,1,0]))
  return {eye,right,up:unit(cross(right,fwd)),fwd,lens}
}

// Direct GGX / Smith and a broad studio sky. Axis U on the front of the
// lettering is horizontal. Its KHR_materials_anisotropy rotation is pi/2.
const schlick=x=>{const y=1-saturate(x),z=y*y;return z*z*y}
function lobe(nv,nl,nh,r,t,b,aniso) {
  const a=max(.012,r*r),ay=mix(a,1,aniso*aniso)
  const q=aniso?sq(t/a)+sq(b/ay)+nh*nh:1+(a*a-1)*nh*nh
  const D=aniso?1/(PI*a*ay*q*q):(a*a)/(PI*q*q)
  const alpha2=a*ay
  const vis=.5/max(1e-6,nl*sqrt(nv*nv*(1-alpha2)+alpha2)+nv*sqrt(nl*nl*(1-alpha2)+alpha2))
  return D*vis
}
function studio(yaw=34,pitch=23,ev=-.52) {
  const a=yaw*PI/180,b=pitch*PI/180
  const S=[Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b)]
  const warm=saturate(1-b/.86)
  return {S,solar:[6.8,6.31-1.45*warm,5.98-2.38*warm],sky:[.38,.506,.72],
    base:[.324,.278,.222],intensity:2**ev}
}
function environment(D,r,L,c) {
  const y=D[1],h=saturate(.5+.5*y/(.022+.61*r*r)),toSun=saturate(dot(D,L.S))
  const ground=L.base[c]*(.78+.28*(1+y))
  const haze=L.sky[c]*(1+.65*(1-max(0,y))+.58*toSun**3)
  return mix(ground,haze,h)
}
function shade(s,D,L,sun,contact,reflected,indirect) {
  const {N,Ng,T,B,color:C,metal:M,rough:r,ao,mat}=s,V=scale(D,-1),S=L.S,H=unit(sub(S,D))
  const nv=max(.002,dot(N,V)),nl=saturate(dot(N,S)),nh=max(0,dot(N,H))
  const a=mat.aniso,gloss=nl?lobe(nv,nl,nh,r,a?dot(H,T):0,a?dot(H,B):0,a):0
  const fh=schlick(dot(V,H)),fv=schlick(nv),R=add(D,scale(N,2*nv))
  const coat=mat.coat,clear=coat?unit(add(scale(N,.55),scale(Ng,.45))):Ng
  const cnv=max(.002,dot(clear,V)),cnl=saturate(dot(clear,S))
  const specCoat=coat&&cnl?lobe(cnv,cnl,max(0,dot(clear,H)),mat.cr,0,0,0)*(.04+.96*fh)*coat:0
  const coatF=coat*(.04+.96*schlick(cnv))
  const up=.5+.5*N[1]
  const skyAO=contact*ao,ssao=mix(1,skyAO,.34+.6*r)
  const rgb=[0,0,0]
  for(let i=0;i<3;i++){
    const f0=mix(.04,C[i],M),F=mix(f0,1,fh)
    const sky=mix(L.base[i],L.sky[i],up)
    const diffuse=C[i]*(1-M)*(sky*skyAO*(1-f0)+indirect[i])
    const spec=mix(f0,max(1-r,f0),fv)*(1-.32*r*r)
    const skyRay=reflected?reflected[i]:environment(R,r,L,i)
    const bounce=spec*skyRay*ssao
    const dir=nl*sun*L.solar[i]*((1-F)*(1-M)*C[i]/PI+gloss*F)
    const top=coatF*skyRay*ssao+specCoat*cnl*sun*L.solar[i]
    rgb[i]=((diffuse+bounce+dir)*(1-coatF)+top+mat.emit[i])*L.intensity
  }
  return rgb
}
function display(x) {
  // A fixed shoulder and toe for both versions. No automatic exposure.
  x=max(0,x)*.72
  const y=saturate((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14))
  return rgb8(255*(y<=.0031308?y*12.92:1.055*y**(1/2.4)-.055))
}
const dark=[0,0,0]
function shoot(cast,O,D,t=90,h=null){return cast(O[0],O[1],O[2],D[0],D[1],D[2],t,h)}
function trace(scene,O,D,pixel,h,L,options={}) {
  const {tr,cast,bank}=scene
  const j=shoot(cast,O,D,120,h)
  if(j<0)return L.sky.map((x,i)=>environment(D,.05,L,i)*L.intensity)
  const tri=tr[j],dist=h[0],s=bank.surface(tri,h[1],h[2],D,pixel*dist)
  const point=add(O,scale(D,dist)),origin=add(point,scale(s.Ng,.000065))
  const sun=dot(s.Ng,L.S)>0&&shoot(cast,origin,L.S)<0?1:0
  let contact=1,reflection=null,indirect=dark
  if (options.ao) {
    const count=options.ao
    let total=0
    const U=unit(cross(s.Ng,Math.abs(s.Ng[1])<.7?[0,1,0]:[1,0,0])),B=cross(s.Ng,U)
    for(let i=0;i<count;i++){
      const m=(i+.5)/count,theta=i*2.39996323+(options.phase||0)
      const A=add(scale(s.Ng,sqrt(1-m)),add(scale(U,sqrt(m)*Math.cos(theta)),scale(B,sqrt(m)*Math.sin(theta))))
      if(shoot(cast,origin,A,.43,h)>=0)total+=1-sqrt(h[0]/.43)
    }
    contact=1-.83*total/count
  }
  if(options.mirrorDiagnostic && (s.metal>.1||s.rough<.55||s.mat.coat)){
    const R=sub(D,scale(s.N,2*dot(D,s.N)))
    const q=shoot(cast,origin,R,16,h)
    if(q>=0){
      const f=bank.mats[tr[q].id]
      const r2=s.rough*s.rough
      reflection=f.base.slice(0,3).map((c,i)=>mix(.25*c+f.emit[i],environment(R,s.rough,L,i),min(1,1.6*r2)))
    }
  }
  return shade(s,D,L,sun,contact,reflection,indirect)
}
function setup(bytes,previous=null) {
  const g=readGate(bytes)
  const tr=gateMesh(g),bvh=previous||makeBvh(tr)
  if(previous&&tr.length!==previous.tr.length)throw Error('Separate camera passes required for differing geometry')
  return {g,tr,cast:bvh.cast,bank:materialBank(g,previous?.bank)}
}
function render(scene,station,options={}){
  const {width:w=320,height:h=180,samples=1,yaw=34,pitch=23,ev=-.52}=options
  const cam=camera(station,scene.g.m.nodes[0].translation),L=studio(yaw,pitch,ev)
  const f=w*cam.lens/36,pixels=new Uint8Array(3*w*h),hit=new Float64Array(3)
  const row0=options.row0||0,row1=options.row1||h
  for(let y=row0;y<row1;y++)for(let x=0;x<w;x++){
    const sum=[0,0,0]
    for(let sample=0;sample<samples;sample++){
      const sx=(sample+.5)/samples,sy=samples===1? .5:(.5+sample*.61803398875)%1
      const D=unit(add(cam.fwd,add(scale(cam.right,(x+sx-w/2)/f),scale(cam.up,(h/2-y-sy)/f))))
      const col=trace(scene,cam.eye,D,1/f,hit,L,options)
      for(let c=0;c<3;c++)sum[c]+=col[c]
    }
    for(let c=0;c<3;c++)pixels[(y*w+x)*3+c]=display(sum[c]/samples)
  }
  return pixels
}
module.exports={readStoredPNG,camera,studio,environment,display,shade,shoot,setup,trace,render}
