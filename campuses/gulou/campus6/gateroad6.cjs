// Close-range prop variant. Only the post bodies, sleeves and wheel groups
// change. The dimensions are visual estimates in the existing gate frame.
'use strict'
const {readGate,writer}=require('./gatebytes6.cjs')
const {add,sub,scale,dot,cross,unit}=require('./gatecast6.cjs')
const PI=Math.PI,UP=[0,1,0],FRONT=[0,0,1],X=[1,0,0]
const settings={postRadius:.071,postTop:.745,bandRadius:.074,wheelRadius:.055,
  cabinetEdge:2.529,clearance:.008,outerWheel:3.90,supportZ:-1.79,rollers:12}
function pavement(g){
  const p=g.m.meshes[0].primitives.find(p=>p.material===17)
  const pos=g.attr(p.attributes.POSITION),tri=g.attr(p.indices)
  return function(x,z){
    for(let i=0;i<tri.length;i+=3){
      const a=tri[i]*3,b=tri[i+1]*3,c=tri[i+2]*3
      const dx=pos[b]-pos[a],dz=pos[b+2]-pos[a+2],ex=pos[c]-pos[a],ez=pos[c+2]-pos[a+2]
      const det=dx*ez-dz*ex
      if(Math.abs(det)<1e-10)continue
      const u=((x-pos[a])*ez-(z-pos[a+2])*ex)/det
      const v=(dx*(z-pos[a+2])-dz*(x-pos[a]))/det
      if(u>=-1e-7&&v>=-1e-7&&u+v<=1.0000001)
        return pos[a+1]*(1-u-v)+pos[b+1]*u+pos[c+1]*v
    }
    throw Error('Off pavement at '+x+','+z)
  }
}
function partWriter(m,out){
  const channels=new Map()
  function get(id){
    let dst=channels.get(id)
    if(!dst){
      dst={id,pos:[],normal:[],tangent:[],uv:[],color:[],indices:[],tile:m.materials[id].extras.metresPerTile}
      if(!dst.tile)throw Error('No texture '+id)
      channels.set(id,dst)
    }
    return dst
  }
  function vertex(dst,p,n,t,w,u,v,colour){
    dst.pos.push(...p);dst.normal.push(...n);dst.tangent.push(...t,w)
    dst.uv.push(u/dst.tile,v/dst.tile)
    dst.color.push(...colour,255)
    return dst.pos.length/3-1
  }
  // Profile entries give radius, axial displacement and linear colour.
  // Reverse V to preserve the exported UV orientation.
  function turn(id,centre,axis,profile,count=48,phase=0){
    const dst=get(id),B=cross(axis,X),rgb=[255,255,255]
    const maxR=Math.max(...profile.map(p=>p[0])),around=Math.PI*2*maxR
    const wraps=Math.max(1,Math.round(around/dst.tile))
    const width=around<dst.tile*.75?around:wraps*dst.tile
    let arc=0
    for(let row=0;row+1<profile.length;row++){
      const a=profile[row],b=profile[row+1],dr=b[0]-a[0],dh=b[1]-a[1]
      const len=Math.sqrt(dr*dr+dh*dh)
      if(len<1e-10||(!a[0]&&!b[0]))throw Error('Empty lathe row')
      let prevA,prevB
      for(let i=0;i<=count;i++){
        const phi=2*PI*(i%count)/count,c=Math.cos(phi),s=Math.sin(phi)
        const R=add(scale(X,c),scale(B,s)),T=add(scale(X,-s),scale(B,c))
        const N=unit(sub(scale(R,dh),scale(axis,dr)))
        const point=q=>add(centre,add(scale(R,q[0]),scale(axis,q[1])))
        const u=width*i/count+phase
        const ia=vertex(dst,point(a),N,T,-1,u,phase*.73-arc,a[2]||rgb)
        const ib=vertex(dst,point(b),N,T,-1,u,phase*.73-arc-len,b[2]||rgb)
        if(i){
          if(a[0])dst.indices.push(prevA,ia,prevB)
          if(b[0])dst.indices.push(ia,ib,prevB)
        }
        prevA=ia;prevB=ib
      }
      arc+=len
    }
  }
  function box(id,P,size,colour=[234,234,234]){
    const dst=get(id),axes=[X,UP,FRONT]
    for(let i=0;i<3;i++)for(let side of [-1,1]){
      const u=(i+1)%3,v=(i+2)%3,T=axes[u],N=scale(axes[i],side)
      const base=add(P,scale(N,size[i]*.5)),j=dst.pos.length/3
      for(const y of [-.5,.5])for(const x of [-.5,.5]){
        const p=add(base,add(scale(T,x*size[u]),scale(axes[v],y*side*size[v])))
        vertex(dst,p,N,T,-1,x*size[u]+P[0],-y*size[v]-P[1],colour)
      }
      dst.indices.push(j,j+1,j+2,j+1,j+3,j+2)
    }
  }
  function append(mesh){
    for(const dst of channels.values()){
      const used=new Int32Array(dst.pos.length/3);used.fill(-1)
      const ids=[]
      const indices=dst.indices.map(i=>{
        if(used[i]===-1){used[i]=ids.length;ids.push(i)}
        return used[i]
      })
      const addAttr=(values,dim,type,componentType,packed=false)=>{
        const desc={type,componentType,count:ids.length}
        const data=packed?new Uint8Array(ids.length*dim):new Float32Array(ids.length*dim)
        for(let i=0;i<ids.length;i++)for(let c=0;c<dim;c++)data[dim*i+c]=values[ids[i]*dim+c]
        if(packed)desc.normalized=true
        if(values===dst.pos){
          desc.min=[Infinity,Infinity,Infinity];desc.max=[-Infinity,-Infinity,-Infinity]
          for(let i=0;i<data.length;i++){
            const k=i%3
            desc.min[k]=Math.min(desc.min[k],data[i]);desc.max[k]=Math.max(desc.max[k],data[i])
          }
        }
        desc.bufferView=out.add(new Uint8Array(data.buffer),34962)
        return m.accessors.push(desc)-1
      }
      const attributes={POSITION:addAttr(dst.pos,3,'VEC3',5126),
        NORMAL:addAttr(dst.normal,3,'VEC3',5126),TANGENT:addAttr(dst.tangent,4,'VEC4',5126),
        TEXCOORD_0:addAttr(dst.uv,2,'VEC2',5126),COLOR_0:addAttr(dst.color,4,'VEC4',5121,true)}
      const packed=ids.length<65535?new Uint16Array(indices):new Uint32Array(indices)
      const ix=m.accessors.push({bufferView:out.add(new Uint8Array(packed.buffer),34963),
        type:'SCALAR',componentType:ids.length<65535?5123:5125,count:indices.length})-1
      mesh.primitives.push({attributes,indices:ix,material:dst.id,extras:{gulouDetail:'hankou_road_hardware_06'}})
    }
  }
  return {turn,box,append}
}
function restoreBindings(m){
  const accessors=[],views=[],amap=new Map(),vmap=new Map()
  function link(old,list,map,fresh){
    if(!map.has(old)){map.set(old,fresh.length);fresh.push(list[old])}
    return map.get(old)
  }
  const accessor=i=>link(i,m.accessors,amap,accessors)
  const view=i=>link(i,m.bufferViews,vmap,views)
  for(let mesh of m.meshes)for(let p of mesh.primitives){
    for(let k of Object.keys(p.attributes))p.attributes[k]=accessor(p.attributes[k])
    p.indices=accessor(p.indices)
  }
  for(let a of accessors)a.bufferView=view(a.bufferView)
  for(let im of m.images)im.bufferView=view(im.bufferView)
  m.accessors=accessors;m.bufferViews=views
}
function roadside(mineral,config=settings){
  const g=readGate(mineral),m=g.m,out=writer(g),floor=pavement(g)
  const {postRadius:R,postTop:top,bandRadius:Q,wheelRadius:r,cabinetEdge,clearance,
    outerWheel,supportZ,rollers}=config
  if(m.materials[24]?.extras.gulouSurface!=='rubber'||m.materials[25]?.extras.gulouSurface!=='sleeve'
    ||m.asset.extras.roadside)throw Error('Need the Mineral edition')
  const mesh=m.meshes[0],parts=partWriter(m,out),{turn,box}=parts
  const old=mesh.primitives.filter(p=>[5,24,25].includes(p.material))
  const removed=old.reduce((n,p)=>n+m.accessors[p.indices].count/3,0)
  if(removed!==1944)throw Error('Unexpected old count')
  const records={posts:[],rollers:[],removed}
  const charcoal=[175,172,163],dust=[199,192,173],edge=[240,239,234],tread=[146,147,148]
  const steel=[182,179,173],shadow=[93,90,87],silver=[235,230,222]
  function post(x,z,index){
    const h=floor(x,z),P=[x,h,z],H=top-h,phase=.103*(index+1)
    turn(5,P,UP,[[0,-.011,charcoal],[.096,-.011,charcoal],[.096,.008,dust],
      [.094,.011,edge],[.078,.011],[.076,.013],[.075,.022],[R,.025],
      [R,H-.005],[R-.0011,H-.0023],[R-.0033,H-.0006],[R-.0054,H],[0,H]],64,phase)
    for(const y of [.530,.640]){
      const A=y-h,B=A+.046
      turn(25,P,UP,[[R-.00015,A,dust],[Q-.0008,A],[Q,A+.0008],[Q,B-.0008],
        [Q-.0008,B],[R-.00015,B,dust],[R-.00015,A,dust]],64,phase+.33*y)
    }
    for(let j=0;j<4;j++){
      const a=.25*PI+.5*PI*j,c=[x+.0858*Math.cos(a),h,z+.0858*Math.sin(a)]
      turn(9,c,UP,[[0,.0108,shadow],[.0073,.0108,shadow],[.0073,.0122,steel],[0,.0122,steel]],20)
      turn(9,c,UP,[[0,.01215,steel],[.0057,.01215,steel],[.0057,.0168,steel],[.0052,.0174,silver],[0,.0174,silver]],6)
    }
    records.posts.push({x,z,paving:h,top,warningRings:[.53,.64]})
  }
  const first=cabinetEdge+clearance+r,pitch=(outerWheel-first)/(rollers-1)
  if(pitch<=2*r||r*2>.14||Q<=R)throw Error('hardware clearance')
  for(let side of [-1,1]){
    for(let i=0;i<5;i++)post(4.35*side,3+1.62*i,i+(side===1?5:0))
    const xmin=first-r,xmax=outerWheel+r
    box(9,[(xmin+xmax)*side/2,.167,supportZ],[xmax-xmin,.036,.084],steel)
    for(let i=0;i<rollers;i++){
      const x=side*(first+pitch*i),z=supportZ,phase=i*.109
      const ground=floor(x,z),y=ground+r,C=[x,y,z]
      turn(24,C,FRONT,[[.033,-.022,dust],[r-.006,-.022],[r-.002,-.021],
        [r,-.017],[r,-.008,tread],[r-.0017,-.007,shadow],[r-.0017,-.0055,shadow],
        [r,-.0045,tread],[r,.0045,tread],[r-.0017,.0055,shadow],[r-.0017,.007,shadow],
        [r,.008,tread],[r,.017],[r-.002,.021],[r-.006,.022],
        [.033,.022,dust],[.033,-.022,dust]],40,phase)
      turn(9,C,FRONT,[[0,-.0222],[.03,-.0222],[.033,-.0219,dust],
        [.033,.0219,dust],[.031,.0226,edge],[.026,.0226],[.025,.0205,steel],
        [.015,.0205,steel],[.013,.023],[0,.023]],40,phase)
      for(let j of [-1,1])box(9,[x,(y-.012+.149)/2,z+j*.027],[.032,.149-y+.012,.006],steel)
      turn(9,C,FRONT,[[0,-.032],[.009,-.032],[.009,.032],[0,.032]],20,phase)
      turn(23,C,FRONT,[[0,.0318],[.008,.0318],[.008,.037],[.007,.038],[0,.038]],6,phase)
      const contacts=[-.017,-.008,0,.008,.017].map(h=>ground-floor(x,z+h))
      records.rollers.push({x,y,z,r,ground,gaps:contacts})
    }
  }
  mesh.primitives=mesh.primitives.filter(p=>![5,24,25].includes(p.material))
  parts.append(mesh)
  const detail=mesh.primitives.filter(p=>p.extras?.gulouDetail)
  records.replacement=detail.reduce((n,p)=>n+m.accessors[p.indices].count/3,0)
  records.triangles=44200-removed+records.replacement
  records.clearance={cabinet:first-r-cabinetEdge,adjacent:pitch-2*r,
    treadMaxGap:Math.max(...records.rollers.flatMap(q=>q.gaps.map(Math.abs)))}
  restoreBindings(m)
  m.asset.extras.roadside={assumption:'Close-range estimate from the inherited post centres, pavement and gate uprights.',
    units:'metres',config,triangles:records.triangles,clearance:records.clearance}
  return {glb:out.pack(),records}
}
module.exports={settings,pavement,roadside}
