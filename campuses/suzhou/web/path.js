// Ground routes in metres. The solver never runs in the browser. Every
// advance, including around changes of floor, uses the normal Surface.move.
class CampusPaths{
  constructor(rows){
    this.stops=rows.stops;
    this.near=new Map(Object.keys(rows.stops).map(k=>[+k,new Map()]));
    for(const {a,b,via} of rows.edges){
      const line=[rows.stops[a],...via,rows.stops[b]];
      if(!this.near.has(a)||!this.near.has(b)||a===b||this.near.get(a).has(b))
        throw Error('Bad endpoints '+a+' '+b);
      const metres=CampusPaths.length(line);
      if(!(metres>0&&metres<5000))throw Error('Bad length');
      this.near.get(a).set(b,{line,metres});
      this.near.get(b).set(a,{line:line.slice().reverse(),metres});
    }
  }
  static length(line){
    let total=0;
    for(let i=1;i<line.length;i++)
      total+=Math.hypot(line[i][0]-line[i-1][0],line[i][1]-line[i-1][1]);
    return total;
  }
  route(from,to){
    if(!this.near.has(from)||!this.near.has(to)||from===to)return;
    const unvisited=new Set(this.near.keys()),cost=new Map([[from,0]]),prev=new Map();
    while(unvisited.size){
      let u,least=Infinity;
      for(const v of unvisited)if(cost.get(v)<least){u=v;least=cost.get(v);}
      if(u===undefined)return;
      if(u===to)break;
      unvisited.delete(u);
      for(const [v,road] of this.near.get(u)){
        if(!unvisited.has(v))continue;
        const d=least+road.metres;
        if(!cost.has(v)||cost.get(v)>d){
          prev.set(v,u);cost.set(v,d);
        }
      }
    }
    const ids=[to];
    while(ids[0]!==from)ids.unshift(prev.get(ids[0]));
    const line=[this.stops[from]],ends=[0];
    for(let i=1;i<ids.length;i++){
      line.push(...this.near.get(ids[i-1]).get(ids[i]).line.slice(1));
      ends.push(line.length-1);
    }
    return {ids,line,ends,metres:cost.get(to)};
  }
}
class GroundTrip{
  constructor(surface,line,eye){
    this.surface=surface;
    this.line=line;
    this.eye=eye.slice();
    this.segment=0;this.step=0;this.travelled=0;
    if(V.norm(V.sub(eye,line[0]))>.001)throw Error('Origin mismatch');
    this.begin();
  }
  begin(){
    this.done=this.segment+1===this.line.length;
    if(this.done)return;
    this.start=this.line[this.segment];
    this.end=this.line[this.segment+1];
    const x=this.end[0]-this.start[0],y=this.end[1]-this.start[1];
    this.length=Math.hypot(x,y);
    if(!(this.length>0))throw Error('Coincident route turns');
    this.steps=Math.ceil(this.length/.104);
    this.stride=this.length/this.steps;
    this.step=0;
  }
  next(){
    if(this.done||this.error)return false;
    const k=(this.step+1)/this.steps;
    const x=this.start[0]+k*(this.end[0]-this.start[0]);
    const y=this.start[1]+k*(this.end[1]-this.start[1]);
    const p=this.eye,q=this.surface.move(p,x-p[0],y-p[1]);
    const last=this.step+1===this.steps;
    if(Math.hypot(x-q[0],y-q[1])>.0001)this.error='blocked';
    else if(Math.abs(q[2]-p[2])>.29601)this.error='drop';
    else if(last&&Math.abs(q[2]-this.end[2])>.018)this.error='level';
    if(this.error){
      this.attempt={p,q,xy:[x,y],end:this.end};
      return false;
    }
    this.eye=q;
    this.travelled+=this.stride;
    this.step++;
    if(last){this.segment++;this.begin();}
    return true;
  }
}
