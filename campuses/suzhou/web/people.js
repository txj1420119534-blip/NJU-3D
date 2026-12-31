// Same scene stream, face filtering, cache, heights and wall intersections
// as walk.js. Exclude every diner from its own probes, including the tray.
surface.groups=groups.filter(g=>!g.p.key.startsWith('canteen_17_guest_'));
function support(x,y,h,lower,upper){
  surface.refresh(x,y,h);
  let best=-Infinity,water=-Infinity,key;
  for(const a of surface.floors.at(x,y)){
    if(a.maxZ<h-lower||a.minZ>h+upper)continue;
    const dx=x-a.A[0],dy=y-a.A[1];
    const r=(dx*a.f[1]-dy*a.f[0])*a.det;
    const s=(dy*a.e[0]-dx*a.e[1])*a.det;
    if(r<-.00002||s<-.00002||r+s>1.00002)continue;
    const z=a.A[2]+r*a.e[2]+s*a.f[2];
    if(z>h+upper||z<h-lower)continue;
    if(a.water){water=Math.max(water,z);continue;}
    if(z>best){best=z;key=a.key;}
  }
  return isFinite(best)&&best>water?{height:best-h,key}:null;
}

function figure(test){
  const {key,index,x,y,z,a,scale,seat,soles}=test;
  const c=scale*Math.cos(a),d=scale*Math.sin(a);
  const spot=([u,v])=>support(x+c*u-d*v,y+d*u+c*v,z,1.51,.26);
  const checks=soles.map(foot=>foot.map(spot));
  const ground=checks.map(t=>t[0]);
  const nominal=seat?support(x,y,z+seat*scale,.22,.14):null;
  const contact=seat?(nominal?.height??99):0;
  const size=q=>q?Math.abs(q.height):99;
  const centre=Math.max(...ground.map(size));
  const edge=Math.max(...checks.flatMap(t=>t.slice(1).map(size)));
  const base=z+(seat ? .68 : .26)*scale,top=z+(seat ? 1.39 : 1.63)*scale;
  const walls=new Set(),behind=[];
  surface.refresh(x,y,z);
  for(const t of surface.walls.at(x,y)){
    if(t.maxZ<base||t.minZ>top)continue;
    if(bodyHit(t.T,x,y,base,top,.138*scale)){
      const gap=clearBehind(test,t.T);
      if(gap===null)walls.add(t.key);
      else behind.push({key:t.key,gap,T:t.T});
    }
  }
  const tree=surface.trunks.some(([u,v,r])=>Math.hypot(x-u,y-v)<r+.015);
  const ok=centre<.012&&edge<.025&&Math.abs(contact)<.017&&!tree&&!walls.size;
  return {key,index,ground,nominal,centre,edge,contact,walls:[...walls],behind,tree,ok};
}
process.stdout.write(JSON.stringify(tests.map(figure)));
