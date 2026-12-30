// Keep the original indices and full-resolution probe stream intact. An
// extra, spatially ordered index range is used only during motion on slow
// software rasterizers. A long road can otherwise fill the frustum even
// when every visible lane lies hundreds of metres behind the camera.
function streetSectors(p,ids,xyz,h){
  const [offset,sizes]=p.slices[0],count=sizes[0];
  if(offset!==0||count<12000||p.instances!==1||p.key.startsWith('lift_')||p.indicator)return;
  const [lo,hi]=p.bounds;
  const length=Math.max(hi[0]-lo[0],hi[1]-lo[1]);
  if(length<28||!Number.isFinite(length))return;
  // Keep whole faces together. The exact AABB of their vertices, not the
  // centroid used to choose the bucket, bounds a crossing face.
  const pitch=Math.max(18,Math.min(65,length*.18),length/19);
  const bins=new Map(),keys=new Uint16Array(count/3);
  for(let i=0;i<count;i+=3){
    const a=4*ids[i],b=4*ids[i+1],c=4*ids[i+2];
    const x=(xyz[a]+xyz[b]+xyz[c])/3,y=(xyz[a+1]+xyz[b+1]+xyz[c+1])/3;
    const id=Math.max(0,Math.floor((x-lo[0])/pitch))+32*Math.max(0,Math.floor((y-lo[1])/pitch));
    let d=bins.get(id);
    if(!d){
      d={sizes:new Int32Array(sizes.length),at:0,
         x:Infinity,X:-Infinity,y:Infinity,Y:-Infinity,z:Infinity,Z:-Infinity};
      bins.set(id,d);
    }
    keys[i/3]=id;
    d.x=Math.min(d.x,xyz[a],xyz[b],xyz[c]);d.X=Math.max(d.X,xyz[a],xyz[b],xyz[c]);
    d.y=Math.min(d.y,xyz[a+1],xyz[b+1],xyz[c+1]);d.Y=Math.max(d.Y,xyz[a+1],xyz[b+1],xyz[c+1]);
    d.z=Math.min(d.z,xyz[a+2],xyz[b+2],xyz[c+2]);d.Z=Math.max(d.Z,xyz[a+2],xyz[b+2],xyz[c+2]);
    for(let j=0;j<sizes.length&&i<sizes[j];j++)d.sizes[j]+=3;
  }
  if(bins.size<2)return;
  const cells=[...bins.values()],ordered=new ids.constructor(count);
  const [x,y,z,u,v]=h,scale=Math.hypot(u,v);
  let n=0;
  for(const d of cells){
    d.at=n;
    d.offset=ids.byteLength+n*p.idx;
    n+=d.sizes[0];
    const a=.5*(d.x+d.X),b=.5*(d.y+d.Y),c=.5*(d.z+d.Z);
    const dx=d.X-a,dy=d.Y-b;
    d.dx=Math.abs(u)*dx+Math.abs(v)*dy+.01;d.dy=Math.abs(v)*dx+Math.abs(u)*dy+.01;
    d.dz=(d.Z-c)*scale+.01;
    d.x=x+a*u-b*v;d.y=y+a*v+b*u;d.z=z+c*scale;
  }
  for(let i=0;i<count;i+=3){
    const d=bins.get(keys[i/3]);
    ordered[d.at++]=ids[i];ordered[d.at++]=ids[i+1];ordered[d.at++]=ids[i+2];
  }
  const len=cells.length;
  return {ordered,cells,counts:new Int32Array(len),offsets:new Int32Array(len),
          singles:new Int32Array(len).fill(1),n:0,total:0};
}

function streetFrustum(mat){
  const planes=[];
  for(const j of [0,1,2])for(const sign of [-1,1]){
    const a=mat[3]+sign*mat[j],b=mat[7]+sign*mat[4+j];
    const c=mat[11]+sign*mat[8+j],d=mat[15]+sign*mat[12+j];
    planes.push([a,b,c,d,Math.abs(a),Math.abs(b),Math.abs(c)]);
  }
  return planes;
}

function streetRanges(g,planes,view,pixels,cover=null){
  const s=g.sectors,{e,f}=view;
  const k=2*view.sx*2.13/pixels;
  let total=0,unmasked=0,n=0;
  bins:for(const d of s.cells){
    if(!d.sizes[g.level])continue;
    for(const p of planes){
      if(p[0]*d.x+p[1]*d.y+p[2]*d.z+p[3]+p[4]*d.dx+p[5]*d.dy+p[6]*d.dz<-.002)
        continue bins;
    }
    const depth=f[0]*(d.x-e[0])+f[1]*(d.y-e[1])+f[2]*(d.z-e[2])
      -Math.abs(f[0])*d.dx-Math.abs(f[1])*d.dy-Math.abs(f[2])*d.dz;
    // Apply the existing distance bands to the nearest corner of each
    // visible sector. Retain the complete original band at close range.
    const level=depth<36||g.prop||g.detail?g.level:Math.max(g.level,drawLevel(k*depth));
    const count=d.sizes[level];
    if(!count)continue;
    // Keep the original choice of sector or full-resolution order for
    // partially visible meshes. Culling an entire row must not change the
    // distance band or draw order on the next, unobscured row.
    unmasked+=count;
    if(cover&&cover.hidden(d.x,d.y,d.z,d.dx,d.dy,d.dz))continue;
    s.counts[n]=count;s.offsets[n]=d.offset;
    n++;total+=count;
  }
  s.n=n;s.total=total;
  return unmasked<g.p.slices[0][1][g.level]*.92;
}
