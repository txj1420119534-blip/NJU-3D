// Independent point/ray checks for the offline viewer. No WebGL or downloads.
'use strict';
const assert=require('node:assert/strict');
const {sight,view,projection,product,lensFor}=require('./view.js');
const {coverage,screened,spans}=require('./coverage.js');
const dot=(u,v)=>u.reduce((q,x,i)=>q+x*v[i],0);
const plus=(a,b)=>a.map((x,i)=>x+b[i]);
const minus=(a,b)=>a.map((x,i)=>x-b[i]);
const times=(a,k)=>a.map(x=>x*k);
const unit=a=>times(a,1/Math.hypot(...a));
const cross=([a,b,c],[p,q,r])=>[b*r-c*q,c*p-a*r,a*q-b*p];

let seed=2789;
function random(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/(2**32);}
const summary={boxes:0,inView:0,removed:0,ranges:0,vertices:0,rays:0,hits:0,mirrored:0,nearCuts:0};
for(const ratio of [16/9,1,9/16])for(const lens of [15,26,115]){
 for(const dir of [[0,0,-1],[0,0,1],[.002,.0006,-1],[.2,.45,.091],[-1,.7,-.248]]){
  const direction=unit(dir),camera={direction,lens,eye:[-328.3,-244.7,direction[2]<-.5?285:12]};
  const cone=sight(camera,ratio,false);
  const clip=product(projection(ratio,lensFor(camera,ratio),cone.near,11700),view([0,0,0],direction));
  assert(Math.abs(dot(cone.s,cone.f))<1.e-9);
  assert(Math.abs(dot(cone.v,cone.v)-1)<1.e-9);
  for(let j=0;j<800;j++){
   const depth=(j%3?1:13000)*random()+(j%3?random()*300-50:-200);
   const offset=plus(times(cone.f,depth),plus(times(cone.s,(2*random()-1.05)*cone.a*depth*1.33),
                     times(cone.v,(2*random()-1.05)*cone.b*depth*1.33)));
   const yaw=6.283*random(),c=Math.cos(yaw),s=Math.sin(yaw);
   const a=3*random(),b=9*random(),h=.02+14*random();
   const removed=cone.outside(...offset,a,b,h,c,s);
   let visible=false;
   for(const x of [-a,a])for(const y of [-b,b])for(const z of [-h,h]){
    const p=plus(offset,[x*c-y*s,x*s+y*c,z]);
    const q=[0,1,2,3].map(i=>p[0]*clip[i]+p[1]*clip[i+4]+p[2]*clip[i+8]+clip[i+12]);
    if(Math.max(Math.abs(q[0]),Math.abs(q[1]),Math.abs(q[2]))<=q[3]&&
       dot(p,direction)<11700-.002)visible=true;
   }
   assert(!(visible&&removed),'Visible box discarded');
   summary.inView+=+visible;summary.removed+=Number(!!removed);summary.boxes++;
  }
 }
}
assert(summary.inView>1000&&summary.removed>1000);

// Explicit one-sample gap in front of a small projected box.
{
 const camera={direction:[0,1,0],lens:24,eye:[-9,6,5]},cone=sight(camera,2,false);
 const z=new Float64Array(72*36).fill(1/4);
 const hides=screened(cone,z,72,36,36/cone.a,18/cone.b);
 assert(hides(0,12,0,.8,1,1,1,0));
 assert(!hides(0,4.75,0,.8,1,1,1,0));
 assert(!hides(0,.57,0,.8,1,1,1,0));
 for(const i of [0,1,-1,72,-72]){
  const p=18*72+36+i;
  z[p]=1/180;
  assert(!hides(0,12,0,.8,1,1,1,0));
  z[p]=1/4;
 }
}

// Sixteen- and thirty-two-bit index streams, unaligned local coordinates,
// nonzero archive offset, and the last (partial) block in every LOD.
for(const word of [2,4]){
 const m={n:1,nv:504,word,origin:[-801,-92,-8],span:[75.2,23.35,48],ni:9219,nlo:7002,nwide:6150,v:4};
 const offset=16;
 m.i=m.v+8*m.nv;
 const n=m.ni+m.nlo+m.nwide;
 const buffer=new ArrayBuffer(offset+m.i+n*word);
 const v=new Uint16Array(buffer,offset+m.v,4*m.nv),idx=new (word===2?Uint16Array:Uint32Array)(buffer,offset+m.i,n);
 for(let i=0;i<v.length;i++)v[i]=Math.floor(random()*65536);
 for(let i=0;i<n;i++)idx[i]=(i%3)*167+Math.floor(random()*146);
 const ranges=spans(m,buffer,offset,[0,0,0,1,1,0]);
 assert.equal(spans(m,buffer,offset,[1,0,0,1,1,0]),null);
 let next=0;
 for(const count of [m.ni,m.nlo,m.nwide]){
  const end=next+count;
  for(const r of ranges[next]){
   assert.equal(r.start,next);assert.equal((r.end-next)%3,0);summary.ranges++;
   for(let j=r.start;j<r.end;j++){
    for(let k=0;k<3;k++){
     const value=m.origin[k]+v[4*idx[j]+k]*m.span[k]/65535;
     assert(Math.abs(value-[r.x,r.y,r.z][k])<=[r.a,r.b,r.c][k]+1e-9);
    }
    summary.vertices++;
   }
   next=r.end;
  }
  assert.equal(next,end);
 }
 assert.equal(n,next);
}

// Intersect each sample ray directly with a transformed source triangle.
// The test and the guide share only the input mesh and camera vectors.
// Include the real mirror clip at level + 8 mm.
function intersect(eye,ray,[a,b,c]){
 const u=minus(b,a),v=minus(c,a),p=cross(ray,v),d=dot(u,p);
 if(Math.abs(d)<1.e-10)return null;
 const s=minus(eye,a),q=cross(s,u);
 const x=dot(s,p)/d,y=dot(ray,q)/d;
 if(x<0||y<0||x+y>1)return null;
 return dot(v,q)/d;
}
function exercise(word,pitch,yaw,back,plane){
 const width=73,height=47;
 const camera={eye:[0,0,plane?-1:0],direction:unit([.03,1,pitch]),lens:23};
 if(plane)camera.plane=[.008,1.23];
 const cone=sight(camera,width/height,plane);
 const shift=new Float32Array([.27,-.12,.04,.93,Math.cos(yaw),Math.sin(yaw)]);
 const vertices=[[0,0,0],[65535,5444,3437],[24978,65535,65535]];
 const mesh={origin:[-2.86,back,-1.41],span:[5.2,4.16,4.2],n:1,order:0,word,
    v:0,nv:3,i:24,ni:3,copies:true,original:shift,tmp:shift};
 const buffer=new ArrayBuffer(36);
 new Uint16Array(buffer,0,12).set(vertices.flatMap(p=>p.concat(262)));
 new (word===2?Uint16Array:Uint32Array)(buffer,24,3).set([0,1,2]);
 const points=vertices.map(t=>{
  const [x,y,z]=mesh.origin.map((o,i)=>(o+mesh.span[i]*t[i]/65535)*shift[3]);
  return [x*shift[4]-y*shift[5]+shift[0],x*shift[5]+y*shift[4]+shift[1],z+shift[2]];
 });
 const expected=unit(cross(minus(points[1],points[0]),minus(points[2],points[0])));
 const raster=coverage(buffer,0);
 raster.start(cone,camera,width,height);raster.submit(mesh,0,3,1);
 const g=raster.result();
 assert.equal(g.w,width);assert.equal(g.h,height);
 if(points.some(p=>dot(minus(p,camera.eye),cone.f)<g.near))summary.nearCuts++;
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  summary.rays++;
  const u=(x+.5-width*.5)/g.sx,v=(y+.5-height*.5)/g.sy;
  const ray=plus(cone.f,plus(times(cone.s,u),times(cone.v,v)));
  const t=intersect(camera.eye,ray,points);
  let visible=t!==null&&t>=g.near&&t<=11700;
  if(visible&&plane){
   const value=ray[2]+(camera.eye[2]-camera.plane[0])/t;
   visible=value>=0&&value<=camera.plane[1];
  }
  const k=4*(y*width+x),inv=g.data[k+2];
  assert.equal(inv>0,visible);
  if(!visible)continue;
  summary.hits++;if(plane)summary.mirrored++;
  const [a,b]=g.data.subarray(k,k+2);
  const gradient=unit(plus(times(cone.f,inv-u*a-v*b),plus(times(cone.s,a),times(cone.v,b))));
  assert(Math.abs(1-Math.abs(dot(gradient,expected)))<1e-7);
  assert(Math.abs(t*inv-1)<1.e-6);assert.equal(g.data[k+3],262);
 }
 // Reusing a larger allocation must not populate a fresh sky or a mirror.
 raster.start(cone,camera,17,13);
 assert(raster.result().data.subarray(0,17*13*4).every(x=>x===0));
}
for(const word of [2,4])for(const plane of [true,false])for(const pitch of [-.2,.21])
 for(const yaw of [-.35,0,.32])for(const d of [-.54,2.1,8])exercise(word,pitch,yaw,d,plane);
assert(summary.nearCuts&&summary.mirrored>500&&summary.hits>10000);
console.log(JSON.stringify(summary));
