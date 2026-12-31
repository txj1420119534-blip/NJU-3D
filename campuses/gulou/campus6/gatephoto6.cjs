// Visibility for the reference photographs. Primary rays are binned into
// camera pixels with perspective-correct barycentrics. Direct illumination uses
// either directional depth maps or ray tests against the complete scene. Glassy returns still query the complete BVH.
'use strict'
const {sub,add,scale,dot,unit,cross}=require('./gatecast6.cjs')
const {camera,studio,environment,display,shade,shoot}=require('./gateshade6.cjs')
const {rgb8}=require('./gatebytes6.cjs')
const min=Math.min,max=Math.max,clamp=(x,a,b)=>min(b,max(x,a))
const vtx=(v,w,h,q)=>[w*.5+q*v[0]/v[2],h*.5-q*v[1]/v[2],1/v[2],v[3],v[4]]
function raster(tr,cam,w,h,offX=.5,offY=.5,ortho=0,reuse=null) {
  if(reuse&&(w!==reuse.w||h!==reuse.h||ortho))throw Error('Depth buffer mismatch')
  const depth=reuse?.depth||new Float64Array(w*h);depth.fill(Infinity)
  const id=reuse?.id||new Int32Array(w*h);id.fill(-1)
  const u=ortho?null:reuse?.u||new Float32Array(w*h),v=ortho?null:reuse?.v||new Float32Array(w*h)
  const {eye,right,up,fwd}=cam,f=ortho||w*cam.lens/36
  const near=.0015
  function project(p,u,v) {
    const x=p[0]-eye[0],y=p[1]-eye[1],z=p[2]-eye[2]
    return [x*right[0]+y*right[1]+z*right[2],x*up[0]+y*up[1]+z*up[2],
      x*fwd[0]+y*fwd[1]+z*fwd[2],u,v]
  }
  function fill(a,b,c,i) {
    const z0=a[2],z1=b[2],z2=c[2]
    const x0=a[0]-offX,x1=b[0]-offX,x2=c[0]-offX
    const y0=a[1]-offY,y1=b[1]-offY,y2=c[1]-offY
    const left=max(0,Math.ceil(min(x0,x1,x2))),right=min(w-1,Math.floor(max(x0,x1,x2)))
    const top=max(0,Math.ceil(min(y0,y1,y2))),bottom=min(h-1,Math.floor(max(y0,y1,y2)))
    if(right<left||bottom<top)return
    const dx1=x1-x0,dx2=x2-x0,dy1=y1-y0,dy2=y2-y0
    const det=dx1*dy2-dx2*dy1
    if(Math.abs(det)<1e-15)return
    const bu=dy2/det,bv=-dx2/det,cu=-dy1/det,cv=dx1/det
    for(let y=top;y<=bottom;y++){
      let beta=(left-x0)*bu+(y-y0)*bv,gamma=(left-x0)*cu+(y-y0)*cv
      for(let x=left,k=y*w+left;x<=right;x++,k++,beta+=bu,gamma+=cu){
        const alpha=1-beta-gamma
        if(alpha< -1e-10||beta< -1e-10||gamma< -1e-10)continue
        const az=z0*alpha,bz=z1*beta,cz=z2*gamma,inv=az+bz+cz
        const d=ortho?inv:1/inv
        if(d>=depth[k])continue
        depth[k]=d;id[k]=i
        if(!ortho){
          u[k]=(az*a[3]+bz*b[3]+cz*c[3])*d
          v[k]=(az*a[4]+bz*b[4]+cz*c[4])*d
        }
      }
    }
  }
  function lightCoord(q) {
    q[0]=w*.5+f*q[0];q[1]=h*.5-f*q[1]
    return q
  }
  function cut(a,b){
    const t=(near-a[2])/(b[2]-a[2])
    return [a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,near,
      a[3]+(b[3]-a[3])*t,a[4]+(b[4]-a[4])*t]
  }
  for(let i=0;i<tr.length;i++){
    const t=tr[i]
    const a=project(t.a.p,0,0),b=project(t.b.p,1,0),c=project(t.c.p,0,1)
    if(ortho) {fill(lightCoord(a),lightCoord(b),lightCoord(c),i);continue}
    if(a[2]<near&&b[2]<near&&c[2]<near)continue
    if(a[2]>=near&&b[2]>=near&&c[2]>=near){
      fill(vtx(a,w,h,f),vtx(b,w,h,f),vtx(c,w,h,f),i)
    }else{
      const p=[a,b,c],out=[]
      for(let j=0;j<3;j++){
        const v0=p[j],v1=p[(j+1)%3]
        if(v0[2]>=near)out.push(v0)
        if((v0[2]>=near)!==(v1[2]>=near))out.push(cut(v0,v1))
      }
      for(let j=1;j+1<out.length;j++)fill(vtx(out[0],w,h,f),vtx(out[j],w,h,f),vtx(out[j+1],w,h,f),i)
    }
  }
  return {w,h,f,depth,id,u,v,offX,offY}
}
function worldAt(g,cam,k) {
  const y=(k/g.w)|0,x=k-g.w*y
  return add(cam.eye,scale(add(cam.fwd,add(scale(cam.right,(x+g.offX-g.w/2)/g.f),
    scale(cam.up,(g.h/2-y-g.offY)/g.f))),g.depth[k]))
}
function shadowMap(tr,cam,g,L,res,spread=.006,far=Infinity,backup=null) {
  const right=unit(cross([0,1,0],L.S)),up=cross(L.S,right),fwd=scale(L.S,-1)
  let lx=Infinity,hx=-Infinity,ly=Infinity,hy=-Infinity
  const stride=max(1,Math.floor(g.w/160))
  for(let y=0;y<g.h;y+=stride)for(let x=0;x<g.w;x+=stride){
    const k=y*g.w+x
    if(g.id[k]<0||g.depth[k]>far)continue
    const W=worldAt(g,cam,k),p=dot(W,right),q=dot(W,up)
    lx=min(lx,p);hx=max(hx,p);ly=min(ly,q);hy=max(hy,q)
  }
  if(!Number.isFinite(lx)){
    if(backup)return backup
    throw Error('Camera sees no objects')
  }
  const width=max(hx-lx,hy-ly)*1.08+.18,sz=res/width
  const mx=(lx+hx)/2,my=(ly+hy)/2
  const eye=add(scale(right,mx),add(scale(up,my),scale(L.S,80)))
  const map=raster(tr,{right,up,fwd,eye},res,res,.5,.5,sz)
  function direct(p,N,index,depth=0) {
    if(backup&&depth>far)return backup.direct(p,N,index)
    const co=dot(N,L.S)
    if(co<=1e-5)return 0
    const x=(dot(p,right)-mx)*sz+res*.5-.5,y=(my-dot(p,up))*sz+res*.5-.5
    if(x<0||x>=res-1||y<0||y>=res-1)return backup?backup.direct(p,N,index):1
    const z=80-dot(p,L.S),ix=Math.round(x),iy=Math.round(y)
    const slopeX=dot(N,right)/(co*sz),slopeY=-dot(N,up)/(co*sz)
    const bias=max(.000025,.018/sz)
    function test(a,b) {
      const k=b*res+a
      if(map.id[k]===index)return 0
      return max(0,z+(a-x)*slopeX+(b-y)*slopeY-map.depth[k]-bias)
    }
    const centre=test(ix,iy)
    let separation=centre
    if(ix>=2&&iy>=2&&ix<res-2&&iy<res-2){
      const a=test(ix-1,iy-1),b=test(ix-1,iy+1),c=test(ix+1,iy-1),d=test(ix+1,iy+1)
      separation=max(centre,a,b,c,d)
      if(!separation)return 1
      if(centre&&a&&b&&c&&d&&separation*spread*sz<1)return 0
    }
    const r=clamp(separation*spread*sz,.72,10)
    let blockers=0
    for(let i=0;i<16;i++){
      const a=clamp(Math.round(x+dx[i]*r),0,res-1),b=clamp(Math.round(y+dy[i]*r),0,res-1)
      if(test(a,b)>0)blockers++
    }
    return 1-blockers/16
  }
  const dx=[],dy=[]
  for(let i=0;i<16;i++){
    const r=Math.sqrt((i+.5)/16)
    dx.push(r*Math.cos(i*2.399963));dy.push(r*Math.sin(i*2.399963))
  }
  return {direct,sz,eye,width}
}

// Rough reflections: integrate visibility to the actual geometry across a
// lobe, instead of a hard choice between the eave and the sky at each pixel.
// Use a common, camera-space lattice for neighbouring coplanar front faces.
// The lit surface value comes from the first hit, with a diffuse approximation.
function returnsFor(scene,cam,g,L,step,rays) {
  const cache=new Map(),hit=new Float64Array(3),dirs=[]
  for(let j=0;j<rays;j++){
    const u=(j+.5)/rays,r=Math.sqrt(u/(1-u)),phi=2.39996323*j
    dirs.push([Math.cos(phi)*r,Math.sin(phi)*r])
  }
  function node(t,S,N,z,key,x,y,rough) {
    const ix=x*step,iy=y*step,id=key+' '+x+' '+y
    let prev=cache.get(id)
    if(prev)return prev
    const d=unit(add(cam.fwd,add(scale(cam.right,(ix-g.w*.5)/g.f),scale(cam.up,(g.h*.5-iy)/g.f))))
    const v=dot(N,d)
    if(v>-.04)return [0,0,0,0]
    const distance=(z-dot(N,cam.eye))/v,point=add(cam.eye,scale(d,distance))
    const origin=add(point,scale(N,.00012))
    const T=t.a.u||unit(cross(N,Math.abs(N[0])<.7?[1,0,0]:[0,1,0]))
    const B=cross(N,T),ax=rough*rough,ay=ax+(1-ax)*S.mat.aniso**2
    const result=[0,0,0,0]
    let norm=0
    for(const j of dirs){
      const H=unit(add(N,add(scale(T,ax*j[0]),scale(B,ay*j[1]))))
      const l=sub(d,scale(H,2*dot(H,d))),nl=dot(N,l)
      if(nl<=0)continue
      const w=nl/(nl*(1-ax*.5)+ax*.5)
      norm+=w
      const b=shoot(scene.cast,origin,l,23,hit)
      if(b<0)continue
      const other=scene.tr[b],mat=scene.bank.mats[other.id]
      const up=Math.max(0,.5+.5*other.N[1])
      for(let k=0;k<3;k++)
        result[k]+=w*(mat.base[k]*(.58*L.base[k]+.17*up*L.sky[k])+mat.emit[k])
      result[3]+=w
    }
    for(let j=0;j<4;j++)result[j]/=max(.0001,norm)
    cache.set(id,result)
    return result
  }
  return function(t,s,p,d,x,y) {
    if(!rays || t.curved || (s.metal<.14 && !s.mat.coat && s.rough>.38))return null
    const N=s.Ng
    if(Math.abs(dot(N,d))<.05)return null
    const z=dot(N,p),tag=t.id+':'+Math.round(z*5000)+':'+N.map(v=>Math.round(v*1000)).join(',')
    const i=Math.floor(x/step),j=Math.floor(y/step)
    // Use the area mean for lobe visibility and the local roughness for GGX. 
    const estimate=t.id===20? .315:t.id===19? .395:t.id===25? .392:.48
    const rr=clamp(s.mat.maps?(s.mat.r===1?estimate:s.mat.r*.78):s.rough,.18,.7)
    const a=node(t,s,N,z,tag,i,j,rr),b=node(t,s,N,z,tag,i+1,j,rr)
    const c=node(t,s,N,z,tag,i,j+1,rr),e=node(t,s,N,z,tag,i+1,j+1,rr)
    const u=x/step-i,v=y/step-j
    const f=k=>(a[k]*(1-u)+b[k]*u)*(1-v)+(c[k]*(1-u)+e[k]*u)*v
    const R=sub(d,scale(s.N,2*dot(s.N,d))),visible=1-f(3)
    return [0,1,2].map(k=>environment(R,s.rough,L,k)*visible+f(k))
  }
}
// Short range horizon visibility using the actual metric depths. Do not sample
// beyond the frame and fade out occluders approaching the chosen radius.
function horizons(g,cam,steps=4) {
  const offsets=[]
  for(let j=0;j<8;j++) {
    const a=j*Math.PI/4
    offsets.push([Math.cos(a),Math.sin(a)])
  }
  return function(k,N,range){
    if(!steps)return 1
    const y=(k/g.w)|0,x=k-y*g.w,z=g.depth[k]
    const nx=dot(N,cam.right),ny=-dot(N,cam.up)
    const slope=(nx*(x+g.offX-g.w/2)+ny*(y+g.offY-g.h/2))/g.f+dot(N,cam.fwd)
    const extent=min(g.w*.14,range*g.f/z)
    let occluded=0
    for(let a=0;a<8;a++){
      let value=0
      for(let j=1;j<=steps;j++){
        const r=1+(extent-1)*(j/steps)**2.65
        const tx=x+Math.round(offsets[a][0]*r),ty=y+Math.round(offsets[a][1]*r)
        if(tx<0||tx>=g.w||ty<0||ty>=g.h)break
        const q=ty*g.w+tx,d=g.depth[q],dz=d-z
        if(!Number.isFinite(d)||Math.abs(dz)>=range)continue
        const dx=(tx-x)*d/g.f,dy=(ty-y)*d/g.f
        const len=Math.sqrt(dx*dx+dy*dy+dz*dz)
        if(len<=1e-7||len>=range)continue
        const cos=(dz*slope+nx*dx+ny*dy)/len
        value=max(value,(cos-.032)*(1-len/range))
      }
      occluded+=value
    }
    return clamp(1-.85*occluded/8,.2,1)
  }
}
function samplePoint(i,n) {
  if(n===1)return [.5,.5]
  if(n===4)return [[.375,.125],[.875,.375],[.125,.625],[.625,.875]][i]
  if(n===8){
    const j=[9,5,7,11,13,9,5,3,3,13,1,7,11,15,15,1]
    return [j[i*2]/16,j[i*2+1]/16]
  }
  // Base-two radical inverse with a half-bin offset for powers of two.
  let q=i,f=.5,v=0
  while(q){v+=f*(q&1);q>>=1;f*=.5}
  return [(i+.5)/n,(v+.5/n)%1]
}
// A softer print shoulder avoids flattening the engraved strokes.
function printRGB(values,spp) {
  const out=new Uint8Array(values.length),scale=.625/spp
  for(let k=0;k<values.length;k+=3){
    const a=max(0,values[k]*scale),b=max(0,values[k+1]*scale),c=max(0,values[k+2]*scale)
    const l=.2126*a+.7152*b+.0722*c
    const fade=.22*l*l/(l*l+6)
    for(let j=0;j<3;j++){
      let x=(j===0?a:j===1?b:c)*(1-fade)+l*fade
      let v=x*(x*1.16+.13)/(x*(x*1.12+.78)+.117)
      v=v>.74? .74+.248*(1-Math.exp(-(v-.74)/.248)):v
      v=.0045+v*.99
      out[k+j]=rgb8(255*(v<.0031308?12.92*v:1.055*v**(1/2.4)-.055))
    }
  }
  return out
}
function photography(scenes,station,options={}){
  const {width:w=480,height:h=270,samples=1,yaw=station.yaw??34,
    pitch=station.pitch??23,ev=station.ev??-.52,shadows=1536,spread=.008,
    horizon=4,radius=.15,reflection=24,spacing=20,aperture=0,focus=station.focus||1,
    nearLimit=station.nearLimit||0,raySun=false,grade=false,row0=0,row1=h}=options
  if(scenes.some(s=>s.tr.length!==scenes[0].tr.length))throw Error('Different geometry requires separate passes')
  if(!Number.isInteger(row0)||!Number.isInteger(row1)||row0<0||row1>h||row0>=row1)throw Error('Row range')
  const L=studio(yaw,pitch,ev),base=scenes[0],central=camera(station,base.g.m.nodes[0].translation)
  const sums=scenes.map(()=>new Float32Array(w*(row1-row0)*3)),counters=new Uint32Array(1+max(...scenes.map(s=>s.bank.mats.length)))
  let light,reflect,frame=null
  const black=[0,0,0]
  for(let a=0;a<samples;a++){
    const pose=options.motion?.[a]
    const rig=pose?camera(pose,base.g.m.nodes[0].translation):central
    const focal=pose?.focus??focus
    const jitter=samplePoint(a,samples)
    let offX=jitter[0],offY=jitter[1],cam=rig
    if(aperture&&samples>1){
      // Parallel lens shift with a common convergence plane, dimensions in metres.
      const phi=(a+1)*2.3999632297,rad=rig.lens*.0005/aperture*Math.sqrt((a+.5)/samples)
      const du=Math.cos(phi)*rad,dv=Math.sin(phi)*rad
      cam={...rig,eye:add(rig.eye,add(scale(rig.right,du),scale(rig.up,dv)))}
      offX-=du*w*rig.lens/(36*focal)
      offY+=dv*w*rig.lens/(36*focal)
    }
    const g=frame=raster(base.tr,cam,w,h,offX,offY,0,frame)
    let sunVector=L.S
    if(raySun&&samples>1){
      const x=unit(cross(L.S,[0,1,0])),y=cross(x,L.S),theta=(a+1)*3.88322208
      const spreadAt=spread*Math.sqrt((a+.5)/samples)
      sunVector=unit(add(L.S,add(scale(x,Math.cos(theta)*spreadAt),scale(y,Math.sin(theta)*spreadAt))))
    }
    if(!a){
      const far=!raySun&&nearLimit?shadowMap(base.tr,cam,g,L,Math.floor(shadows*.5),spread):null
      if(!raySun)light=shadowMap(base.tr,cam,g,L,shadows,spread,nearLimit||Infinity,far)
      reflect=scenes.map(s=>returnsFor(s,central,{w,h,f:g.f},L,spacing,reflection))
    }
    const visibility=horizons(g,cam,horizon)
    for(let k=row0*w;k<row1*w;k++){
      const id=g.id[k],y=(k/w)|0,x=k-y*w
      const dir=add(cam.fwd,add(scale(cam.right,(x+offX-w/2)/g.f),scale(cam.up,(h/2-y-offY)/g.f)))
      const inv=1/Math.sqrt(dot(dir,dir)),D=scale(dir,inv)
      if(id<0){
        counters[counters.length-1]++
        for(let c=0;c<3;c++){
          const sky=environment(D,.14,L,c)*L.intensity
          for(let j=0;j<scenes.length;j++)sums[j][(k-row0*w)*3+c]+=sky
        }
        continue
      }
      const t=base.tr[id],z=g.depth[k],p=add(cam.eye,scale(dir,z))
      counters[scenes[scenes.length-1].tr[id].id]++
      let occlusion,sun
      for(let j=0;j<scenes.length;j++){
        const scene=scenes[j],tri=scene.tr[id],s=scene.bank.surface(tri,g.u[k],g.v[k],D,z/(inv*g.f))
        if(!j){
          const normal=t.curved?(dot(t.N,D)>0?scale(t.N,-1):t.N):s.Ng
          occlusion=visibility(k,s.Ng,radius)
          sun=raySun?(dot(normal,sunVector)>0&&shoot(base.cast,add(p,scale(normal,.000022)),sunVector)<0?1:0):light.direct(p,normal,id,z)
        }
        const ret=reflect[j](tri,s,p,D,x+jitter[0],y+jitter[1])
        const col=shade(s,D,L,sun,occlusion,ret,black)
        const target=sums[j]
        for(let c=0;c<3;c++)target[(k-row0*w)*3+c]+=col[c]
      }
    }
  }
  return {pixels:sums.map(data=>grade?printRGB(data,samples):Uint8Array.from(data,x=>display(x/samples))),samples,hits:[...counters]}
}
module.exports={raster,worldAt,shadowMap,photography}
