// Exact movement code from the tour. Include the initial contact, clear the
// surface cache only when a new trip begins, never at intermediate stops.
(function replay(){
  'use strict';
  const fs=require('node:fs'),assert=require('node:assert/strict');
  const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
  const [input,output,dump,mode]=process.argv.slice(1);
  assert(['links','matrix'].includes(mode));
  const raw=fs.readFileSync(input),graph=JSON.parse(raw),paths=new CampusPaths(graph);
  assert.equal(graph.model,meta.model);
  assert.equal(Object.keys(graph.stops).length,59);
  const patch=[[.285,0],[-.285,0],[0,.285],[0,-.285]];
  const rows=[],fd=fs.openSync(dump,'wx');
  const write=b=>{
    const buf=Buffer.from(b);
    assert.equal(fs.writeSync(fd,buf),buf.length);
  };
  const trial=(a,b,plan)=>{
    const {line,metres,ids,ends}=plan;
    const s=new Surface(groups);
    s.stepFree=true;
    const start=s.snap(paths.stops[a]);
    assert.deepEqual(line[0],paths.stops[a]);
    assert.deepEqual(line.at(-1),paths.stops[b]);
    const end=paths.stops[b];
    const delta=(p,q)=>V.norm(V.sub(p,q));
    const row={a,b,ids,metres,count:0,maxUp:0,maxDown:0,high:0,low:0,error:null};
    const fail=(message,detail)=>Object.assign(row,{error:message,detail});
    if(!start||delta(start,line[0])>.001)return fail('start',start);
    if(patch.some(([u,v])=>!s.floor(start[0]+u,start[1]+v,start[2]-EYE,.047,.047)))
      return fail('support',start);
    const trip=new GroundTrip(s,line,start);
    const serial=a*100+b;
    const lines=[serial+' 0 '+start.join(' ')+'\n'];
    const arrivals=[0];
    let prev=start;
    const floors=new Map();
    while(!trip.done){
      if(!trip.next())return fail(trip.error||'early',trip.attempt);
      const eye=trip.eye;
      const step=eye[2]-prev[2];
      row.count++;
      if(step>.026001||step<-.028001||Math.hypot(prev[0]-eye[0],prev[1]-eye[1])>.104002)
        return fail('step',{step,prev,eye});
      row.maxUp=Math.max(row.maxUp,step);row.maxDown=Math.max(row.maxDown,-step);
      row.high=Math.max(row.high,eye[2]-start[2]);row.low=Math.min(row.low,eye[2]-start[2]);
      // Check support again on a separate surface below. Extra queries here
      // would change cache refresh timing along the route.
      if(arrivals.length<ends.length&&trip.segment===ends[arrivals.length]){
        if(delta(eye,paths.stops[ids[arrivals.length]])>.001)return fail('station',eye);
        arrivals.push(row.count);
      }
      lines.push(serial+' '+row.count+' '+eye.join(' ')+'\n');
      prev=eye;
    }
    if(!s.stepFree||delta(prev,end)>.001||arrivals.length!==ids.length||
       Math.abs(trip.travelled-metres)>.00001)return fail('end',prev);
    const floor=new Surface(groups);
    floor.stepFree=true;
    for(const line of lines){
      const [,,x,y,z]=line.split(' ').map(Number);
      const h=floor.floor(x,y,z-EYE,.028,.026);
      if(!h||Math.abs(h.z+EYE-z)>.00001)return fail('floor',[x,y,z,h]);
      floors.set(h.key,(floors.get(h.key)||0)+1);
    }
    const data=lines.join('');
    write(data);
    return Object.assign(row,{arrivals,floors:Object.fromEntries(floors),
      sha256:hash(data),origin:start,end:prev});
  };
  for(let a=1;a<=59;a++)for(let b=1;b<=59;b++){
    if(a===b)continue;
    let plan;
    if(mode==='links'){
      const edge=paths.near.get(a).get(b);
      if(edge)plan={...edge,ids:[a,b],ends:[0,edge.line.length-1]};
    }else plan=paths.route(a,b);
    if(!plan)continue;
    const row=trial(a,b,plan);rows.push(row);
    console.log(a,b,Math.round(plan.metres),row.count,row.error||'pass');
  }
  fs.closeSync(fd);
  if(mode==='links')assert.equal(rows.length,2*graph.edges.length);
  const stats={mode,model:meta.model,scene:graph.scene,graph:hash(raw),rows,
               samples:hash(fs.readFileSync(dump))};
  fs.writeFileSync(output,JSON.stringify(stats,null,1)+'\n',{flag:'wx'});
})();
