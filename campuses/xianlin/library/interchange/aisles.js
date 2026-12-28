// Signed millimetres of support, with x and y in cell units measured from
// the first cell centre. Every move (manual or guided) crosses the same
// checked faces. No implicit link exists between stacked cells.
function aisleGrid(info){
 const {width:w,height:h,step,slots,rise,reach,x0,y0}=info;
 const span=w*h,total=slots*span,nil=-32768;
 const map=new Int16Array(total).fill(nil);
 const binary=atob(info.rows),bytes=new Uint8Array(binary.length);
 for(let i=0;i<bytes.length;i++)bytes[i]=binary.charCodeAt(i);
 const stream=new DataView(bytes.buffer);
 let count=0,last=0;
 for(let i=0;i<stream.byteLength;i+=8){
   const a=stream.getUint32(i,true),z=stream.getInt16(i+4,true),n=stream.getUint16(i+6,true);
   if(!n||a<last||a+n>total||a%w+n>w||z===nil)throw Error('本地楼层数据有误');
   map.fill(z,a,a+n);last=a+n;count+=n;
 }
 if(count!==reach||info.stops.some(s=>map[s.at]===nil))throw Error('请重新核对可行走区域');
 const point=at=>({at,x:at%w,y:Math.floor(at%span/w)});
 const metres=p=>[x0+p.x*step,y0+p.y*step,map[p.at]*.001];
 const valid=i=>i>=0&&i<total&&map[i]!==nil;
 function link(at,d){
   // The plate perimeter is empty. Failed comparisons include out-of-range
   // typed-array reads above the roof and below the ground.
   const j=at+d,z=map[at];
   if(Math.abs(map[j]-z)<=rise)return j;
   if(Math.abs(map[j+span]-z)<=rise)return j+span;
   if(Math.abs(map[j-span]-z)<=rise)return j-span;
   return -1;
 }
 function crossCell(at,dx,dy){
   if(!dx||!dy)return link(at,dx+w*dy);
   const i=link(at,dx),j=link(at,w*dy);
   if(i<0||j<0)return -1;
   const b=link(i,w*dy);
   return link(j,dx)===b?b:-1;
 }
 // Traverse the grid in order, including checks on both sides at a corner.
 function trace(p,x,y){
   const dx=x-p.x,dy=y-p.y,ax=Math.sign(dx),ay=Math.sign(dy);
   let a=Math.round(p.x),b=Math.round(p.y),at=p.at;
   const i=Math.round(x),j=Math.round(y);
   while(a!==i||b!==j){
     const tx=a===i?Infinity:(a+ax*.5-p.x)/dx;
     const ty=b===j?Infinity:(b+ay*.5-p.y)/dy;
     const u=tx<=ty+1e-9?ax:0,v=ty<=tx+1e-9?ay:0;
     at=crossCell(at,u,v);
     if(at<0)return null;
     a+=u;b+=v;
   }
   return {at,x,y};
 }
 function slide(p,dx,dy){
   const q=trace(p,p.x+dx,p.y+dy);
   if(q)return q;
   const axes=Math.abs(dx)>Math.abs(dy)?[[dx,0],[0,dy]]:[[0,dy],[dx,0]];
   for(const [u,v] of axes){
     if(!u&&!v)continue;
     const alt=trace(p,p.x+u,p.y+v);
     if(alt)return alt;
   }
   return p;
 }
 // Draw just the reachable cells at this level, including individual
 // treads. A floor section alone obscures the stairs above its cutting plane.
 function diagram(level){
   const paper=document.createElement('canvas');paper.width=w;paper.height=h;
   const ctx=paper.getContext('2d');
   // A single CPU image avoids tens of thousands of GPU draw calls when
   // ascending a flight on machines with software WebGL.
   const image=ctx.createImageData(w,h);
   const area=new Uint32Array(image.data.buffer);
   const colour=(r,g,b)=>new Uint32Array(new Uint8Array([r,g,b,255]).buffer)[0];
   const ink=[colour(216,235,217),colour(151,188,179),colour(184,216,202)];
   for(let i=0;i<stream.byteLength;i+=8){
     const z=stream.getInt16(i+4,true)*.001;
     if(Math.abs(z-level)>2.55)continue;
     const a=stream.getUint32(i,true)%span,n=stream.getUint16(i+6,true);
     const c=z>level+.11||z<level-.11;
     const start=a%w+(h-1-Math.floor(a/w))*w;
     area.fill(ink[c?(Math.abs(Math.round(z*6))%2)+1:0],start,start+n);
   }
   ctx.putImageData(image,0,0);
   return paper;
 }
 function straighten(points){
   if(points.length<3)return points;
   const result=[points[0]];
   for(let i=0;i<points.length-1;){
     let best=i+1;
     // Keep an explicit point every few metres so tick and preview costs
     // are bounded. Never straighten across shelving, rails or a light well.
     for(let j=Math.min(points.length-1,i+86);j>best;j--){
       const p=points[j];
       if(trace(points[i],p.x,p.y)?.at===p.at){best=j;break}
     }
     result.push(points[best]);i=best;
   }
   return result;
 }
 async function plan(p,to,cancel=()=>false){
   if(!valid(p.at)||!valid(to))throw Error('请选择楼板上可落脚的地点');
   // A queue is needed only during planning. One predecessor byte encodes
   // both the planar direction and the offset to the previous height slot.
   const prev=new Uint8Array(total),queue=new Uint32Array(reach);
   const moves=[1,-1,w,-w];
   let take=0,put=1,next=performance.now()+15;
   queue[0]=p.at;prev[p.at]=255;
   while(take<put&&!prev[to]){
     if((take&16383)===0&&performance.now()>next){
       await new Promise(resolve=>setTimeout(resolve,0));
       if(cancel())return null;
       next=performance.now()+15;
     }
     const a=queue[take++];
     for(let k=0;k<4;k++){
       const d=moves[k],b=link(a,d);
       if(b<0||prev[b])continue;
       prev[b]=1+k+4*(1+(b-a-d)/span);
       queue[put++]=b;
     }
   }
   if(!prev[to])throw Error('没有找到连续地面，请更换终点');
   const path=[];
   for(let i=to;i!==p.at;){
     path.push(point(i));
     const n=prev[i]-1;
     i-=moves[n%4]+span*((n>>2)-1);
   }
   path.push(p);
   return straighten(path.reverse());
 }
 return {point,metres,link,valid,trace,slide,diagram,plan,step,span};
}
if(typeof module==='object'&&module.exports)module.exports={aisleGrid};
