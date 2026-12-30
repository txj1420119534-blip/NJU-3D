// Experimental routes. This accelerator is for searching only. A route must
// also pass forward and backward with the unmodified browser Surface class.
const io=require('node:fs');
class WorkSurface extends Surface {
  constructor(groups){
    super(groups);this.tiles=new Map();this.count=0;this.tag=NaN;
  }
  refresh(x,y,z){
    const i=Math.round(x/5.6),j=Math.round(y/5.6),k=Math.round(z/3);
    const tag=i*1048576+j*256+k;
    if(this.tag===tag)return;
    this.tag=tag;
    let tile=this.tiles.get(tag);
    if(!tile){
      this.cache=null;
      super.refresh(i*5.6,j*5.6,k*3);
      tile={floors:this.floors,walls:this.walls,trunks:this.trunks};
      if(this.tiles.size>=100)this.tiles.delete(this.tiles.keys().next().value);
      this.count++;
    }else{
      this.tiles.delete(tag);
      this.floors=tile.floors;
      this.walls=tile.walls;
      this.trunks=tile.trunks;
    }
    this.tiles.set(tag,tile);
  }
}
const query=new WorkSurface(groups);
const distance=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1]);
function heapPush(q,s){
  let i=q.length;
  q.push(s);
  while(i>0){
    const j=(i-1)>>1;
    if(q[j].f<=s.f)break;
    q[i]=q[j];i=j;
  }
  q[i]=s;
}
function heapPop(q){
  const a=q[0],z=q.pop();
  if(q.length){
    let i=0;
    while(i*2+1<q.length){
      let j=i*2+1;
      if(j+1<q.length&&q[j+1].f<q[j].f)j++;
      if(q[j].f>=z.f)break;
      q[i]=q[j];
      i=j;
    }
    q[i]=z;
  }
  return a;
}
let riseLimit,avoid;
function walk(a,x,y){
  const steps=riseLimit?Math.ceil(distance(a,[x,y])/.104):1;
  let b=a;
  for(let i=1;i<=steps;i++){
    const u=a[0]+(x-a[0])*i/steps,v=a[1]+(y-a[1])*i/steps;
    const c=query.move(b,u-b[0],v-b[1]);
    if(Math.abs(c[0]-u)>.0001||Math.abs(c[1]-v)>.0001)return;
    if(avoid&&avoid(c))return;
    if(riseLimit&&Math.abs(c[2]-b[2])>riseLimit)return;
    b=c;
  }
  return [x,y,b[2]];
}
function edge(a,x,y){
  const b=walk(a,x,y);
  if(!b)return;
  const c=walk(b,a[0],a[1]);
  if(!c||Math.abs(c[2]-a[2])>.012)return;
  return b;
}
function level(a,b){return b&&Math.abs(b[2]-a[2])<.017;}
function land(p){
  const o=query.floor(p[0],p[1],p[2]-EYE);
  return o?o.key:null;
}
const ground=/^(ground|.+(_grass|_lawn|_earth|_meadow|_shrubs|_bed))$/;
function cost(p){
  const k=land(p);
  if(!k)return Infinity;
  if(ground.test(k))return 1.98;
  if(/planter|hedge|planting|_bush|parapet|_guard|_fence|_bench|_rail$/.test(k))return 3;
  return 1;
}
function heuristic(p,goal,bias){
  const xy=distance(p,goal),z=Math.abs(goal[2]-p[2]);
  return bias*Math.hypot(xy,z*1.44)+z*.71;
}
const dirs=[[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1]];
function simplify(points){
  // Only skip intermediate nodes when both directions remain clear and
  // the replacement neither adds a steep height change nor crosses a lawn.
  const list=[points[0]];
  let i=0;
  while(i+1<points.length){
    const from=points[i];
    let end=Math.min(points.length-1,i+42);
    const maxGround=points.slice(i,end+1).some(q=>cost(q)>1);
    for(;end>i+1;end--){
      const to=points[end];
      if(!level(to,edge(from,to[0],to[1])))continue;
      if(maxGround)break;
      let good=true;
      const n=Math.ceil(distance(from,to)/1.1);
      for(let j=1;j<n;j++){
        const p=V.add(from,V.mul(V.sub(to,from),j/n));
        if(cost(p)>1){good=false;break;}
      }
      if(good)break;
    }
    i=end;
    list.push(points[i]);
  }
  return list;
}
function find(start,goal,options){
  const {pitch=.88,limit=13000,bias=1.48,margin=80}=options;
  const heap=[],visited=new Map(),best=new Map();
  const tag=(x,y,z)=>x*16777216+y*512+Math.round(z*3);
  const x0=Math.min(start[0],goal[0])-margin,x1=Math.max(start[0],goal[0])+margin;
  const y0=Math.min(start[1],goal[1])-margin,y1=Math.max(start[1],goal[1])+margin;
  const init={p:start,x:0,y:0,g:0,f:heuristic(start,goal,bias),dir:-1,parent:null};
  let count=0,closest=init,besth=init.f;
  heapPush(heap,init);
  const before=query.count;
  while(heap.length&&count<limit){
    const row=heapPop(heap);
    const {p,x,y,g}=row;
    const key=tag(x,y,p[2]);
    if(visited.has(key))continue;
    visited.set(key,row);
    count++;
    const h=heuristic(p,goal,bias);
    if(h<besth){closest=row;besth=h;}
    if(distance(p,goal)<pitch*2.6&&level(goal,edge(p,goal[0],goal[1]))){
      const full=[goal];
      for(let it=row;it;it=it.parent)full.push(it.p);
      const points=simplify(full.reverse());
      return {reached:true,count,length:points.reduce((sum,p,i)=>sum+(i?distance(points[i-1],p):0),0),
        tiles:query.count-before,points,grid:full};
    }
    for(let j=0;j<8;j++){
      if(row.dir!==-1&&Math.abs(row.dir-j)===4)continue;
      const [dx,dy]=dirs[j];
      const i=x+dx,k=y+dy;
      const X=start[0]+i*pitch,Y=start[1]+k*pitch;
      if(X<x0||X>x1||Y<y0||Y>y1)continue;
      const straight=pitch*(dx&&dy?Math.SQRT2:1);
      const key0=tag(i,k,p[2]);
      const price=g+straight+(row.dir===-1||row.dir===j?0:.11*pitch);
      if(visited.has(key0)||best.get(key0)<=price)continue;
      const v=edge(p,X,Y);
      if(!v)continue;
      const id=tag(i,k,v[2]);
      if(visited.has(id))continue;
      const slope=Math.abs(v[2]-p[2]);
      if(slope>straight*.83+.145)continue;
      const amount=price+straight*(cost(v)-1)+slope*.79;
      if(!isFinite(amount)||best.get(id)<=amount)continue;
      best.set(id,amount);
      heapPush(heap,{x:i,y:k,p:v,g:amount,f:amount+heuristic(v,goal,bias),dir:j,parent:row});
    }
  }
  return {reached:false,count,nearest:closest.p,remaining:distance(closest.p,goal),floor:land(closest.p),
    tiles:query.count-before};
}
function snap(item){
  if(typeof item==='number')item='At'+String(item).padStart(2,'0');
  const p=Array.isArray(item)?[item[0],item[1],item[2]+EYE]:meta.cameras[item].eye;
  const eye=query.snap(p);
  if(eye&&Math.abs(eye[2]-p[2])<.45)return eye;
}
function search(request){
  const {a,b}=request;
  riseLimit=request.maxStep;
  avoid=request.props?p=>extras.hit(p):null;
  if(avoid&&!riseLimit)riseLimit=.227;
  query.stepFree=!!request.stepFree;
  const visits=[a,...(request.via||[]),b];
  const points=visits.map(snap);
  for(let i=0;i<points.length;i++)if(!points[i])return {reached:false,missing:visits[i],leg:i};
  const trip={reached:true,count:0,length:0,tiles:0,points:[],grid:[]};
  for(let i=1;i<points.length;i++){
    const leg=find(points[i-1],points[i],request);
    if(!leg.reached)return {...leg,leg:i};
    for(const key of ['count','length','tiles'])trip[key]+=leg[key];
    for(const key of ['points','grid'])trip[key].push(...leg[key].slice(i===1?0:1));
  }
  return trip;
}
function mainSolve(){
  const [source,target]=process.argv.slice(1);
  const requests=JSON.parse(io.readFileSync(source,'utf8'));
  io.mkdirSync(target);
  let found=0;
  for(const req of requests){
    const start=Date.now();
    const result=search(req),name=req.name||[req.a,req.b].join('_');
    if(!/^[\w-]+$/.test(name))throw Error(name);
    result.request=req;result.model=meta.model;
    const sec=(Date.now()-start)/1000;
    if(result.reached)found++;
    io.writeFileSync(target+'/'+name+'.json',JSON.stringify(result),{flag:'wx'});
    console.log(name,result.reached?'OK':'X',result.count,result.tiles,sec.toFixed(2),
      result.reached?[result.length.toFixed(2),result.points.length]:
        [result.leg,result.remaining?.toFixed(2),result.floor,result.nearest||result.missing]);
  }
  console.log(found,'of',requests.length);
}
