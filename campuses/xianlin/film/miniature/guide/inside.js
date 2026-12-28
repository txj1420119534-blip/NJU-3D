// Bridge two independent surfaces. The centre of one paved outdoor cell
// lies inside a verified patch of 10 cm library cells. No Z-only transfer
// is permitted, even where a return flight overlaps a lower landing.
function libraryWalk(info){
  const {gate,levels,offset,yaw}=info;
  const angle=yaw*Math.PI/180, c=Math.cos(angle),s=Math.sin(angle);
  let model=null,here=null,paper=null,shown=-1;
  const grid=()=>model||(model=aisleGrid(info));
  const axes=(x,y)=>[c*(x-offset[0])+s*(y-offset[1]),-s*(x-offset[0])+c*(y-offset[1])];
  const enu=(x,y)=>[offset[0]+c*x-s*y,offset[1]+s*x+c*y];
  const level=z=>levels.reduce((a,b,i)=>Math.abs(z-b)<Math.abs(z-levels[a])?i:a,0);
  const ground=p=>grid().metres(p)[2];
  const location=p=>enu(...grid().metres(p));
  const list=info.stops.map((stop,i)=>({
    id:'dx-'+i,name:stop.label,stop
  }));
  function place(q){
    const room=grid().point(q.stop.at);
    const [x,y]=location(room),h=ground(room);
    return {x,y,z:h+1.64,room,azimuth:q.stop.bearing-yaw,tilt:q.stop.label==='南阶'?-9:1.4}
  }
  function addSites(select){
    const group=document.createElement('optgroup');
    group.label='杜厦图书馆 · 南阶与五层';
    for(const q of list){
      const k=level(ground(grid().point(q.stop.at)))+1;
      const prefix=q===list[0]?'':k+'F · ';
      group.append(new Option('杜厦 '+prefix+q.name.replace('五层 · ',''),q.id))
    }
    select.append(group)
  }
  // An indoor leg carries its initial, unambiguous support cell. The
  // outdoor solver ends or starts at gate.outdoor in exactly the same XY.
  async function indoor(a,b,cancel){
    const path=await grid().plan(a,b.at,cancel);
    if(!path||cancel())return null;
    const last=path.at(-1);
    if(Math.hypot(last.x-b.x,last.y-b.y)>1e-6){
      if(grid().trace(last,b.x,b.y)?.at!==b.at)throw Error('门厅衔接不连续');
      path.push(b)
    }
    return path
  }
  async function join(a,b,outdoor,cancel){
    const from=a.room,to=b.room;
    const line=await indoor(from||gate,to||gate,cancel);
    if(!line)return null;
    const xy=line.map(location),aisles=line.slice(0,-1),road=Array(Math.max(0,outdoor.length-1)).fill(null);
    if(from&&to)return {coords:xy,legs:aisles};
    // Keep exact endpoint coordinates for free viewpoints on the outdoor
    // leg. The shared point itself is expressed at outdoor precision.
    const end=from?xy.length-1:0;
    if(Math.hypot(xy[end][0]-gate.world[0],xy[end][1]-gate.world[1])>1e-6)throw Error('请更新入口坐标');
    xy[end]=gate.world;
    return from?{coords:xy.concat(outdoor.slice(1)),legs:aisles.concat(road)}:
                {coords:outdoor.slice(0,-1).concat(xy),legs:road.concat(aisles)}
  }
  function trace(p,x,y){
    const [u,v]=axes(x,y);
    return grid().trace(p,(u-info.x0)/info.step,(v-info.y0)/info.step)
  }
  function height(p,x,y){
    const q=trace(p,x,y);
    return q?ground(q):null
  }
  function locate(x,y,z){
    if(x< -12||x>8||y< -37||y> -29)return null;
    const [u,v]=axes(x,y);
    if(u< -10.75||u>1.25||v< -39.45||v> -37.36)return null;
    const a=(u-info.x0)/info.step,b=(v-info.y0)/info.step;
    const at=Math.round(a)+Math.round(b)*info.width;
    const p={x:a,y:b,at};
    return grid().valid(at)&&Math.abs(ground(p)-z)<.06?p:null
  }
  // A manual step uses a small hysteresis band on the common pavement.
  // Guided motion uses the exact joined leg. A false result blocks motion.
  function next(x,y,z,guided){
    if(guided===null)return null;
    if(guided){
      const v=trace(here||guided,x,y);
      return v&&Math.abs(ground(v)-z)<.23?v:false
    }
    if(here){
      const p=trace(here,x,y);
      if(!p)return false;
      const [,v]=grid().metres(p);
      if(v< -38.88){
        const h=footing(x,y);
        if(h!==null&&Math.abs(h-ground(p))<.06)return null
      }
      return p
    }
    const p=locate(x,y,z);
    return p&&grid().metres(p)[1]>-38.45?p:null
  }
  // Integrate neighbouring support along the actual incline. This
  // smooths the optical centre across a riser without changing walk height,
  // accepting an obstacle, crossing a void or switching stair flights.
  function steady(){
    const z=ground(here);
    let slope=0;
    for(const [u,v] of [[1,0],[0,1]]){
      let shift=0;
      for(let j=-2;j<=2;j++){
        const t=(u?here.x:here.y),a=Math.round(t)+j-t;
        const weight=clamp(2.1-Math.abs(a),0,1);
        if(!weight||j===0)continue;
        const p=grid().trace(here,here.x+a*u,here.y+a*v);
        if(p)shift+=weight*(ground(p)-z)
      }
      if(Math.abs(shift)>Math.abs(slope))slope=shift
    }
    return z+clamp(slope/3.2,-.104,.104)
  }
  // Choose a support cell on the indicated storey. In a void it is
  // particularly important not to fall back to a path on the ground below.
  function pin(x,y,k){
    const [u,v]=axes(x,y),a=(u-info.x0)/info.step,b=(v-info.y0)/info.step;
    if(a<0||a>=info.width||b<0||b>=info.height)return null;
    let best=8.5*8.5,target=false;
    for(let j=Math.max(0,Math.round(b)-8);j<=Math.min(info.height-1,Math.round(b)+8);j++){
      for(let i=Math.max(0,Math.round(a)-8);i<=Math.min(info.width-1,Math.round(a)+8);i++){
        const d=(i-a)**2+(j-b)**2;
        if(d>=best)continue;
        for(let at=i+info.width*j;at<info.slots*grid().span;at+=grid().span){
          if(!grid().valid(at))continue;
          const p=grid().point(at),z=ground(p);
          if(level(z)!==k)continue;
          const [x,y]=location(p);
          best=d;target={x,y,z:z+1.64,room:p}
        }
      }
    }
    return target
  }
  function describe(z){return z<4.69&&z>.05&&here&&grid().metres(here)[1]<-17?'南阶':(level(z)+1)+'F'}
  function draw(ctx,point,scale,k){
    if(k!==shown){paper=grid().diagram(levels[k]);shown=k}
    const pos=enu(info.x0-info.step*.5,info.y0+info.step*(info.height-.5));
    ctx.save();
    ctx.translate(...point(pos));ctx.rotate(-angle);
    ctx.drawImage(paper,0,0,info.width*info.step*scale,info.height*info.step*scale);
    ctx.restore()
  }
  const centre=enu(info.x0+info.width*.5*info.step,info.y0+info.height*.5*info.step);
  return {list,gate,place,addSites,join,height,next,ground,describe,level,draw,centre,levels,pin,steady,get current(){return here},
          set(p){here=p||null}}
}
if(typeof module==='object'&&module.exports)module.exports={libraryWalk};
