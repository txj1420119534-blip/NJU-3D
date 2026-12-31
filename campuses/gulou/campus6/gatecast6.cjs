// Headless ray intersection for the original and newly finished Hankou gate.
// Camera coordinates are glTF metres relative to the existing gate root.
'use strict'
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]]
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]]
const scale=(a,k)=>[a[0]*k,a[1]*k,a[2]*k]
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
const unit=a=>scale(a,1/Math.sqrt(dot(a,a)))
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
const at3=(v,i)=>[v[i*3],v[i*3+1],v[i*3+2]]
const axes=[[1,0,0],[0,1,0],[0,0,1]]
function gateMesh(g) {
  const {m,attr}=g
  const va=[],tr=[]
  for(const node of m.nodes.slice(1)) {
    if(node.rotation||node.scale||node.children)throw Error('unexpected TRS')
    const M=node.matrix,t=M?M.slice(12,15):node.translation
    const X=M?M.slice(0,3):axes[0],Y=M?M.slice(4,7):axes[1],Z=M?M.slice(8,11):axes[2]
    const nX=cross(Y,Z),nY=cross(Z,X),nZ=cross(X,Y)
    if(dot(nX,X)<=0)throw Error('negative determinant')
    const mul=(a,b,c,v,k)=>add(scale(a,v[k]),add(scale(b,v[k+1]),scale(c,v[k+2])))
    for(const prim of m.meshes[node.mesh].primitives) {
      const base=va.length,a=prim.attributes,pos=attr(a.POSITION),ids=attr(prim.indices)
      const uv=a.TEXCOORD_0==null?null:attr(a.TEXCOORD_0)
      const norm=a.NORMAL==null?null:attr(a.NORMAL)
      const tan=a.TANGENT==null?null:attr(a.TANGENT)
      const col=a.COLOR_0==null?null:attr(a.COLOR_0)
      for(let i=0;i<pos.length/3;i++){
        const p=add(t,mul(X,Y,Z,pos,i*3))
        const n=norm?unit(mul(nX,nY,nZ,norm,i*3)):null
        const u=tan?unit(mul(X,Y,Z,tan,i*4)):null
        const b=tan?scale(cross(n,u),tan[i*4+3]):null
        const tint=col?[col[i*4]/255,col[i*4+1]/255,col[i*4+2]/255]:[1,1,1]
        va.push({p,n,u,b,tint,s:uv?uv[2*i]:0,t:uv?uv[2*i+1]:0})
      }
      for(let k=0;k<ids.length;k+=3){
        const a=va[base+ids[k]],b=va[base+ids[k+1]],c=va[base+ids[k+2]]
        const e=sub(b.p,a.p),f=sub(c.p,a.p),N=unit(cross(e,f)),centre=scale(add(add(a.p,b.p),c.p),1/3)
        const curved=!!a.n&&(dot(a.n,b.n)<.9999999||dot(a.n,c.n)<.9999999)
        const sign=curved&&a.u&&dot(cross(a.n,a.u),a.b)<0?-1:1
        tr.push({a,b,c,e,f,N,centre,id:prim.material,curved,sign})
      }
    }
  }
  if(tr.length!==(m.asset.extras.roadside?.triangles||44200))throw Error('gate triangles')
  return tr
}
function makeBvh(tr) {
  const count=tr.length,lim=new Float64Array(count*12),kids=new Int32Array(count*6)
  const ids=Uint32Array.from({length:count},(_,i)=>i),acc=new Float64Array(count*9)
  for(let i=0;i<count;i++){
    const t=tr[i],k=9*i
    acc.set(t.a.p,k);acc.set(t.e,k+3);acc.set(t.f,k+6)
  }
  let nodes=0
  const build=(start,end)=>{
    const idx=nodes++,o=6*idx,k=3*idx
    if(idx>=2*count)throw Error('tree size')
    lim[o]=lim[o+1]=lim[o+2]=Infinity;lim[o+3]=lim[o+4]=lim[o+5]=-Infinity
    const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity]
    for(let i=start;i<end;i++){
      const t=tr[ids[i]]
      for(let d=0;d<3;d++){
        const a=t.a.p[d],b=t.b.p[d],c=t.c.p[d],w=t.centre[d]
        lim[o+d]=Math.min(lim[o+d],a,b,c);lim[o+3+d]=Math.max(lim[o+3+d],a,b,c)
        lo[d]=Math.min(lo[d],w);hi[d]=Math.max(hi[d],w)
      }
    }
    let axis=0
    if(hi[1]-lo[1]>hi[axis]-lo[axis])axis=1
    if(hi[2]-lo[2]>hi[axis]-lo[axis])axis=2
    if(end-start<=6 || hi[axis]===lo[axis]){
      kids[k]=start;kids[k+1]=end;kids[k+2]=-1
    }else{
      const mid=.5*(hi[axis]+lo[axis])
      let i=start,j=end
      while(i<j){
        if(tr[ids[i]].centre[axis]<mid)i++
        else {const x=ids[i];ids[i]=ids[--j];ids[j]=x}
      }
      if(i<=start || i>=end)i=(start+end)>>1
      kids[k]=build(start,i);kids[k+1]=build(i,end);kids[k+2]=axis
    }
    return idx
  }
  build(0,count)
  const stack=new Int32Array(128)
  function cast(ox,oy,oz,dx,dy,dz,far,hit) {
    const ix=1/(dx||1e-30),iy=1/(dy||1e-30),iz=1/(dz||1e-30)
    const sx=dx<0?3:0,sy=dy<0?3:0,sz=dz<0?3:0
    let top=1,found=-1
    stack[0]=0
    while(top){
      const n=stack[--top],o=n*6
      const near=Math.max(1e-6,(lim[o+sx]-ox)*ix,(lim[o+1+sy]-oy)*iy,(lim[o+2+sz]-oz)*iz)
      if(near>far || near>(lim[o+3-sx]-ox)*ix || near>(lim[o+4-sy]-oy)*iy || near>(lim[o+5-sz]-oz)*iz)continue
      const k=n*3,axis=kids[k+2]
      if(axis>=0){
        const neg=(axis===0?sx:axis===1?sy:sz)?1:0
        stack[top++]=kids[k+1-neg];stack[top++]=kids[k+neg]
        continue
      }
      for(let j=kids[k];j<kids[k+1];j++){
        const id=ids[j],q=id*9
        const fx=acc[q+6],fy=acc[q+7],fz=acc[q+8]
        const px=dy*fz-dz*fy,py=dz*fx-dx*fz,pz=dx*fy-dy*fx
        const ex=acc[q+3],ey=acc[q+4],ez=acc[q+5],det=px*ex+py*ey+pz*ez
        if(det>-1e-16&&det<1e-16)continue
        const ax=ox-acc[q],ay=oy-acc[q+1],az=oz-acc[q+2],u=(ax*px+ay*py+az*pz)/det
        if(u<0||u>1)continue
        const vx=ay*ez-az*ey,vy=az*ex-ax*ez,vz=ax*ey-ay*ex,v=(dx*vx+dy*vy+dz*vz)/det
        if(v<0||u+v>1)continue
        const t=(vx*fx+vy*fy+vz*fz)/det
        if(t<=.000001||t>=far)continue
        if(!hit)return id
        found=id;far=t
        hit[0]=t;hit[1]=u;hit[2]=v
      }
    }
    return found
  }
  return {cast,nodes}
}
module.exports={sub,add,scale,dot,unit,cross,gateMesh,makeBvh}
