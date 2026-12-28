// Offline camera routing over the XL01 height field. Distances here are in
// raster cells. An empty cell has zero cost and is never a valid shortcut.
'use strict';
function planner(width, height, ground, fee) {
  const n=width*height;
  if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1|| ground.length!==n || fee.length!==n) throw Error('Grid size');
  const index=(x,y)=>x<0||y<0||x>=width||y>=height?-1:y*width+x;
  const dx=[1,0,-1,0,1,-1,-1,1], dy=[0,1,0,-1,1,1,-1,-1];
  const step=dx.map((x,i)=>dy[i]*width+x);
  // The previous direction is negative for closed cells. Only the queried
  // part of the score array is touched. No per-cell objects or full graph.
  const back=new Int8Array(n), score=new Uint32Array(n);
  let keys=new Float64Array(4096), ids=new Uint32Array(4096), used=0;
  function push(item,f) {
    if(used===keys.length){
      let k=new Float64Array(used*2), i=new Uint32Array(used*2);
      k.set(keys);i.set(ids);keys=k;ids=i
    }
    let i=used++;
    while(i>0) {
      const p=(i-1)>>1;
      if(f>=keys[p])break;
      keys[i]=keys[p];ids[i]=ids[p];i=p
    }
    keys[i]=f;ids[i]=item
  }
  function pop() {
    const item=ids[0], f=keys[--used], last=ids[used];
    let i=0;
    for(;;) {
      let k=i*2+1;
      if(k>=used)break;
      if(k+1<used && keys[k+1]<keys[k]) k++;
      if(keys[k]>=f)break;
      keys[i]=keys[k];ids[i]=ids[k];i=k
    }
    keys[i]=f;ids[i]=last;
    return item
  }
  // Traverse every cell cut by the segment. Crossing two grid lines within
  // one integration step additionally requires both axial cells to be free.
  function lineCost(a,b){
    const x=a%width, y=(a/width)|0;
    const vx=b%width-x, vy=((b/width)|0)-y, size=Math.sqrt(vx*vx+vy*vy);
    const sx=Math.sign(vx), sy=Math.sign(vy)*width;
    const dtX=vx===0?Infinity:1/Math.abs(vx),dtY=vy===0?Infinity:1/Math.abs(vy);
    let tx=.5*dtX, ty=.5*dtY, t=0, p=a, sum=0;
    while(p!==b){
      const k=Math.min(tx,ty);
      if(k>1 || !fee[p])return Infinity;
      if(Math.abs(tx-ty)*size<.224 && (!fee[p+sx]||!fee[p+sy]))return Infinity;
      sum+=(k-t)*size*20*fee[p];t=k;
      let q=p;
      if(tx<=k+1e-10){q+=sx;tx+=dtX}
      if(ty<=k+1e-10){q+=sy;ty+=dtY}
      if(!fee[q] || Math.abs(ground[q]-ground[p])>32)return Infinity;
      sum+=4*Math.abs(ground[p]-ground[q]);
      p=q
    }
    return sum+(1-t)*size*20*fee[p]
  }
  function pull(path) {
    const bends=[path[0]];
    let k=0;
    while(k<path.length-1){
      let end=Math.min(k+124,path.length-1);
      const good=i=>lineCost(path[k],path[i])<=1.092*(score[path[i]]-score[path[k]])+.01;
      while(end>k+1&&!good(end))end=k+1+Math.floor((end-k-1)*.63);
      while(end+1<path.length&&end-k<124&&good(end+1))end++;
      if(!Number.isFinite(lineCost(path[k],path[end])))throw Error('Invalid route edge');
      bends.push(path[end]);k=end
    }
    return bends
  }
  // A second, coarser distance field keeps a remote hill or watercourse
  // from forcing a visit to every street. Each 3.2 m block uses its most
  // walkable cell. These scores guide search only. They never open a gap,
  // simplify a bend or change the height field.
  const edge=8, cols=Math.ceil(width/edge), rows=Math.ceil(height/edge);
  const zone=new Uint8Array(cols*rows), rough=new Uint32Array(cols*rows);
  const done=new Uint8Array(cols*rows);
  const at=(x,y)=>(y>>3)*cols+(x>>3);
  let ready=false;
  function prepare(x,y){
    if(!ready){
      for(let j=0;j<height;j++)for(let i=0;i<width;i++){
        const v=fee[j*width+i],k=at(i,j);
        if(v&&(!zone[k]||v<zone[k]))zone[k]=v
      }
      ready=true
    }
    const stop=at(x,y);
    done.fill(0);rough.fill(0);used=0;push(stop,0);
    while(used){
      const k=pop();
      if(done[k])continue;
      done[k]=1;
      const a=k%cols,b=k/cols|0;
      for(let i=0;i<8;i++){
        const u=a+dx[i],v=b+dy[i],s=v*cols+u;
        if(u<0||v<0||u>=cols||v>=rows||!zone[s]||done[s])continue;
        const r=rough[k]+edge*(i<4?10:14)*(zone[s]+zone[k]);
        if(rough[s]&&rough[s]<=r)continue;
        rough[s]=r;push(s,r)
      }
    }
  }
  function coarse(x,y){
    const k=at(x,y),s=x/edge-(x>>3)-.4375,t=y/edge-(y>>3)-.4375;
    const i=s<0?-1:1,j=t<0?-cols:cols;
    const a=Math.abs(s),b=Math.abs(t),c=rough[k];
    const u=k%cols+i;
    function near(id,valid){return valid&&zone[id]&&Math.abs(rough[id]-c)<7900?rough[id]:c}
    return (1-b)*((1-a)*c+a*near(k+i,u>=0&&u<cols))
       +b*((1-a)*near(k+j,true)+a*near(k+i+j,u>=0&&u<cols))
  }
  return function plan(start,goal) {
    const a=index(...start),b=index(...goal);
    if(!fee[a]||!fee[b])throw Error('Select a connected outdoor stop');
    const broad=Math.hypot(start[0]-goal[0],start[1]-goal[1])>1150;
    if(broad)prepare(...goal);
    used=0;back.fill(0);score[a]=0;back[a]=9;push(a,0);
    let scanned=0;
    while(used>0){
      const p=pop();
      if(back[p]<0)continue;
      back[p]=-back[p];scanned++;
      if(p===b)break;
      const x=p%width, y=(p/width)|0;
      for(let i=0;i<8;i++){
        const xx=x+dx[i], yy=y+dy[i], q=index(xx,yy);
        if(!fee[q] || back[q]<0)continue;
        const rise=Math.abs(ground[p]-ground[q]);
        if(rise>32)continue;
        if(i>=4&&(!fee[p+dx[i]]||!fee[p+dy[i]*width]))continue;
        const cost=score[p]+(i>=4?14:10)*(fee[p]+fee[q])+4*rise;
        if(back[q] && score[q]<=cost)continue;
        score[q]=cost;back[q]=i+1;
        const u=Math.abs(goal[0]-xx),v=Math.abs(goal[1]-yy);
        // Slightly weighted A*: favour continuing down a path. The result
        // is a virtual tour, without any shortest-path guarantee.
        const guess=14*(20*Math.max(u,v)+8*Math.min(u,v));
        const h=broad?Math.max(guess,coarse(xx,yy)*1.17):guess;
        push(q,cost+h)
      }
    }
    if(back[b]>=0)throw Error('Stops are not connected');
    let path=[];
    for(let i=b;;i-=step[-back[i]-1]){
      path.push(i);
      if(i===a)break;
      if(path.length>n||back[i]>=0)throw Error('Broken predecessor chain')
    }
    const reduced=pull(path.reverse());
    return {scanned,cells:path.length,path:reduced.map(i=>[i%width,(i/width)|0])}
  }
}

if(typeof module!=='undefined' && module.exports)module.exports=planner;
else {
  let plan;
  self.onmessage=({data})=>{
    try {
      if(data.fee){plan=planner(data.w,data.h,data.ground,data.fee);return}
      self.postMessage({id:data.id,...plan(data.start,data.goal)})
    }catch(e){self.postMessage({id:data.id,error:String(e.message)})}
  }
}
