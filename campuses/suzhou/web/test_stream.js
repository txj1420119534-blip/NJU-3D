// Non-DOM harness for headless regression tests. Read the exact browser stream.
const stream=require('node:fs').readFileSync(0),end=4+stream.readUInt32LE(0);
const {meta,tests}=JSON.parse(stream.toString('utf8',4,end));
const raw=stream.buffer.slice(stream.byteOffset+end,stream.byteOffset+stream.byteLength);
const groups=meta.parts.map(p=>{
  const ids=p.idx===2?new Uint16Array(raw,p.offset+p.n*16,p.bytes/2):
                       new Uint32Array(raw,p.offset+p.n*16,p.bytes/4);
  const tr=new Float32Array(raw,p.poses,p.instances*5);
  const h=new Float32Array(tr.length),b=new Float32Array(p.instances*4);
  const [lo,hi]=p.bounds,c=V.mul(V.add(lo,hi),.5),radius=V.norm(V.sub(hi,lo))*.5;
  for(let i=0;i<p.instances;i++){
    const [x,y,z,a,k]=tr.subarray(i*5,i*5+5),u=k*Math.cos(a),v=k*Math.sin(a);
    h.set([x,y,z,u,v],i*5);
    b.set([x+c[0]*u-c[1]*v,y+c[1]*u+c[0]*v,z+c[2]*k,k*radius],i*4);
  }
  return {p,ids,tree:p.key.startsWith('leaf_'),vertices:new Float32Array(raw,p.offset,p.n*4),
          transforms:h,spheres:b};
});
const surface=new Surface(groups);
