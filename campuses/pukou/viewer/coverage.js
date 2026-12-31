'use strict';

// Exact bounds of consecutive blocks in each quantized index list.
// Ranges refer to the original element buffer. No vertex, triangle,
// material, detail level or transparent sorting order is changed.
function spans(m,buffer,offset,original){
 if(m.n!==1||m.ni<3*2048||m.plant||m.far||original[0]||original[1]||original[2]||
    original[3]!==1||original[4]!==1||original[5]!==0)return null;
 const count=m.ni+(m.nlo||0)+(m.nwide||0),chunks={};
 const idx=m.word===2?new Uint16Array(buffer,offset+m.i,count):new Uint32Array(buffer,offset+m.i,count);
 const points=new Uint16Array(buffer,offset+m.v,4*m.nv);
 const [ox,oy,oz]=m.origin,[u,v,w]=m.span.map(d=>d*(.5/65535));
 let base=0;
 for(const n of [m.ni,m.nlo||0,m.nwide||0]){
  if(n>=3*2048){
   const parts=chunks[base]=[];
   for(let i=base;i<base+n;){
    const end=Math.min(i+3*192,base+n);
    let left=65535,bottom=65535,low=65535,right=0,top=0,high=0;
    for(let j=i;j<end;j++){
     const h=idx[j]*4,x=points[h],y=points[h+1],z=points[h+2];
     left=Math.min(left,x);bottom=Math.min(bottom,y);low=Math.min(low,z);
     right=Math.max(right,x);top=Math.max(top,y);high=Math.max(high,z);
    }
    parts.push({start:i,end,
     x:ox+(left+right)*u,y:oy+(bottom+top)*v,z:oz+(low+high)*w,
     a:(right-left)*u,b:(top-bottom)*v,c:(high-low)*w});
    i=end;
   }
  }
  base+=n;
 }
 return chunks;
}

// Test the actual samples already won by earlier opaque geometry in this
// frame. If any ray through the projected box is not yet covered in front
// of its nearest corner, leave the draw intact. Never assume two adjacent
// triangles are solid across a seam, or use the previous camera position.
function screened(cone,cells,w,h,sx,sy){
 const {s,v,f,near}=cone;
 return function hidden(X,Y,Z,u,t,k,c,sn){
  const depth=f[0]*X+f[1]*Y+f[2]*Z;
  const far=Math.abs(f[0]*c+f[1]*sn)*u+Math.abs(f[1]*c-f[0]*sn)*t+Math.abs(f[2])*k+.012;
  const n=depth-far;
  if(n<=near)return false;
  const d=depth+far;
  const dx=s[0]*X+s[1]*Y+s[2]*Z;
  const rx=Math.abs(s[0]*c+s[1]*sn)*u+Math.abs(s[1]*c-s[0]*sn)*t+Math.abs(s[2])*k+.012;
  const dy=v[0]*X+v[1]*Y+v[2]*Z;
  const ry=Math.abs(v[0]*c+v[1]*sn)*u+Math.abs(v[1]*c-v[0]*sn)*t+Math.abs(v[2])*k+.012;
  // Bound the entire projected box. Clip only the part off screen.
  const l=Math.max(0,Math.floor(w*.5+sx*(dx-rx)/(dx<rx?n:d)));
  const r=Math.min(w-1,Math.floor(w*.5+sx*(dx+rx)/(dx> -rx?n:d)));
  const lo=Math.max(0,Math.floor(h*.5+sy*(dy-ry)/(dy<ry?n:d)));
  const hi=Math.min(h-1,Math.floor(h*.5+sy*(dy+ry)/(dy> -ry?n:d)));
  if(l>r||lo>hi||(r-l)*(hi-lo)>156000)return false;
  const limit=1/n;
  if(cells[lo*w+l]<=limit||cells[hi*w+r]<=limit||
     cells[((lo+hi)>>1)*w+((l+r)>>1)]<=limit)return false;
  for(let j=lo;j<=hi;j++)for(let i=j*w+l,last=j*w+r;i<=last;i++)if(cells[i]<=limit)return false;
  return true;
 };
}

// Deferred opaque coverage for software WebGL and perspective cameras.
// Direct WebGL remains active for hardware and orthographic elevations.
// Read the very same quantized vertices and indices
// selected by batch(). Pixel centres and screen vectors use GL's upward Y.
function coverage(buffer,offset){
 let w=0,h=0,ox,oy,sx,sy,near,eye;
 let f,right,up,data;
 let mirrorX,mirrorY,mirrorZ,mirrorW,mirrorN;
 let depth,stamp=new Int32Array(0),xyz,code;
 let generation=0,covered=0;
 const edge=new Float64Array(12),buffers=[{},{}];
 function start(cone,camera,width,height){
  eye=camera.eye;right=cone.s;up=cone.v;f=cone.f;
  near=camera.plane ? .005 : cone.near;
  w=width;h=height;
  // The primary coverage stays live while the mirror is rendered.
  const cache=buffers[camera.plane?1:0];
  if(!cache.depth||cache.depth.length<w*h){
   cache.data=new Float32Array(w*h*4);cache.depth=new Float64Array(w*h);
  }else cache.data.fill(0,0,4*w*h);
  depth=cache.depth;data=cache.data;
  depth.fill(1/11700,0,w*h);covered=0;
  ox=.5*w-.5;oy=.5*h-.5;
  sx=w/(2*cone.a);sy=h/(2*cone.b)*(camera.plane?-1:1);
  if(!camera.plane)cone.setTest(screened(cone,depth,w,h,sx,sy));
  mirrorN=0;
  if(camera.plane){
   mirrorX=right[2]/sx;mirrorY=up[2]/sy;
   mirrorZ=f[2]-mirrorX*ox-mirrorY*oy;
   mirrorW=eye[2]-camera.plane[0];mirrorN=camera.plane[1];
  }
 }
 // 1/z and its two derivatives define both the visible point and the
 // plane normal. Use float64 to decide between closely stacked surfaces.
 function scan(y0,y1,x0,x1,a,b,j,base,dx,dy,material){
  const du=sx*dx,dv=sy*dy;
  for(let y=y0;y<=y1;y++){
   const p=x0+a*(y-j),q=x1+b*(y-j);
   let left=Math.max(0,Math.ceil(Math.min(p,q))),right=Math.min(w-1,Math.floor(Math.max(p,q)));
   const row=y*w;
   let z=base+dx*left+dy*y;
   for(let x=left;x<=right;x++,z+=dx){
    const ix=row+x;
    if(z<=depth[ix])continue;
    if(mirrorN){
     const m=mirrorZ+mirrorY*y+mirrorX*x+z*mirrorW;
     if(m<0||m>mirrorN)continue;
    }
    depth[ix]=z;const k=4*ix;
    data[k]=du;data[k+1]=dv;data[k+2]=z;data[k+3]=material;
    covered++;
   }
  }
 }
 function triangle(x0,y0,z0,x1,y1,z1,x2,y2,z2,id){
  const begin=Math.max(0,Math.ceil(Math.min(y0,y1,y2))),end=Math.min(h-1,Math.floor(Math.max(y0,y1,y2)));
  if(end<begin||Math.ceil(Math.min(x0,x1,x2))>Math.floor(Math.max(x0,x1,x2)))return;
  const u=x1-x0,v=y1-y0,t=x2-x0,s=y2-y0;
  const det=u*s-v*t;
  if(Math.abs(det)<1.e-12)return;
  const dx=((z1-z0)*s-(z2-z0)*v)/det,dy=(u*(z2-z0)-t*(z1-z0))/det;
  const base=z0-dx*x0-dy*y0;
  let temp;
  if(y1<y0){temp=x0;x0=x1;x1=temp;temp=y0;y0=y1;y1=temp;}
  if(y2<y1){temp=x1;x1=x2;x2=temp;temp=y1;y1=y2;y2=temp;}
  if(y1<y0){temp=x0;x0=x1;x1=temp;temp=y0;y0=y1;y1=temp;}
  const a=(x2-x0)/(y2-y0);
  const split=Math.ceil(y1);
  if(begin<split&&y1>y0)
   scan(begin,Math.min(end,split-1),x0,x0,a,(x1-x0)/(y1-y0),y0,base,dx,dy,id);
  if(end>=split&&y2>y1)
   scan(Math.max(begin,split),end,x0+a*(y1-y0),x1,a,(x2-x1)/(y2-y1),y1,base,dx,dy,id);
  else if(end===y2&&y2===y1)
   scan(end,end,x2,x1,0,0,y2,base,dx,dy,id);
 }
 function clipped(i,j,k,id){
  let count=0,a=k;
  for(let l=0;l<3;l++){
   const b=l===0?i:l===1?j:k;
   const za=xyz[a+2],zb=xyz[b+2];
   if((za>=near)!==(zb>=near)){
    const t=(near-za)/(zb-za);
    edge[count++]=ox+(xyz[a]+(xyz[b]-xyz[a])*t)/near;
    edge[count++]=oy+(xyz[a+1]+(xyz[b+1]-xyz[a+1])*t)/near;
    edge[count++]=1/near;
   }
   if(zb>=near){
    edge[count++]=xyz[b+3];edge[count++]=xyz[b+4];edge[count++]=xyz[b+5];
   }
   a=b;
  }
  for(let p=6;p<count;p+=3)triangle(edge[0],edge[1],edge[2],edge[p-3],edge[p-2],edge[p-1],edge[p],edge[p+1],edge[p+2],id);
 }
 function submit(mesh,start,n,count){
  if(!mesh.indices){
   const bytes=offset+mesh.i,total=mesh.ni+(mesh.nlo||0)+(mesh.nwide||0);
   mesh.indices=mesh.word===2?new Uint16Array(buffer,bytes,total):new Uint32Array(buffer,bytes,total);
   mesh.points=new Uint16Array(buffer,offset+mesh.v,4*mesh.nv);
  }
  if(stamp.length<mesh.nv){
   stamp=new Int32Array(mesh.nv);code=new Uint8Array(mesh.nv);xyz=new Float64Array(mesh.nv*6);
   generation=0;
  }
  const attr=mesh.points,idx=mesh.indices;
  const inst=mesh.copies?mesh.tmp:mesh.original;
  const [a,b,c]=mesh.origin;
  const ax=mesh.span[0]/65535,by=mesh.span[1]/65535,cz=mesh.span[2]/65535;
  for(let q=0;q<6*count;q+=6){
   const size=inst[q+3],cs=inst[q+4]*size,sn=inst[q+5]*size;
   const X=inst[q]-eye[0]+a*cs-b*sn,Y=inst[q+1]-eye[1]+a*sn+b*cs,Z=inst[q+2]-eye[2]+c*size;
   const u0=(X*right[0]+Y*right[1]+Z*right[2])*sx;
   const u1=(right[0]*cs+right[1]*sn)*ax*sx,u2=(right[1]*cs-right[0]*sn)*by*sx,u3=right[2]*size*cz*sx;
   const v0=(X*up[0]+Y*up[1]+Z*up[2])*sy;
   const v1=(up[0]*cs+up[1]*sn)*ax*sy,v2=(up[1]*cs-up[0]*sn)*by*sy,v3=up[2]*size*cz*sy;
   const z0=X*f[0]+Y*f[1]+Z*f[2],z1=(f[0]*cs+f[1]*sn)*ax,z2=(f[1]*cs-f[0]*sn)*by,z3=f[2]*size*cz;
   if(++generation>=2147483647){generation=1;stamp.fill(0);}
   for(let pos=start;pos<start+n;pos+=3){
    for(let k=pos;k<pos+3;k++){
     const i=idx[k];
     if(stamp[i]===generation)continue;
     stamp[i]=generation;
     const x=attr[i*4],y=attr[i*4+1],z=attr[i*4+2];
     const p=6*i,u=u0+x*u1+y*u2+z*u3,v=v0+x*v1+y*v2+z*v3,d=z0+x*z1+y*z2+z*z3;
     xyz[p]=u;xyz[p+1]=v;xyz[p+2]=d;
     if(d>=near){
      const inv=1/d,r=ox+u*inv,t=oy+v*inv;
      xyz[p+3]=r;xyz[p+4]=t;xyz[p+5]=inv;
      code[i]=(r<0?1:r>=w?2:0)|(t<0?4:t>=h?8:0);
     }else code[i]=16;
    }
    const i=idx[pos],j=idx[pos+1],k=idx[pos+2];
    if(code[i]&code[j]&code[k])continue;
    const a=i*6,b=j*6,c=k*6,kind=attr[i*4+3];
    if((code[i]|code[j]|code[k])&16)clipped(a,b,c,kind);
    else triangle(xyz[a+3],xyz[a+4],xyz[a+5],xyz[b+3],xyz[b+4],xyz[b+5],
                  xyz[c+3],xyz[c+4],xyz[c+5],kind);
   }
  }
 }
 function result(){
  return {data,w,h,sx,sy,near,eye,f,right,up,covered};
 }
 return {start,submit,result};
}

if(typeof document==='undefined'&&typeof module!=='undefined')
 module.exports={spans,screened,coverage};
