// Try every existing directed ground edge with the actual optional movement
// mode. This is a first-pass screen, before swept body and figure tests.
(function probeStepFree(){
  'use strict';
  const fs=require('node:fs'),path=require('node:path');
  const {createHash}=require('node:crypto'),assert=require('node:assert/strict');
  const sha=b=>createHash('sha256').update(b).digest('hex');
  const [dir,out]=process.argv.slice(1);
  const file=k=>fs.readFileSync(path.join(dir,k));
  const source=file('pathways.json'),proof=file('verify.json'),contacts=file('verify.txt');
  const graph=JSON.parse(source),rows=JSON.parse(proof);
  const paths=new CampusPaths(graph);
  assert.equal(graph.model,meta.model);
  assert.equal(rows.model,graph.model);
  assert.equal(rows.scene,graph.scene);
  assert.equal(rows.graph,sha(source));
  assert.equal(rows.samples,sha(contacts));
  assert.equal(rows.results.length,graph.edges.length*2);
  assert.equal(rows.routes,3422);
  let offset=0,steps=0;
  const seen=new Set();
  const next=(a,b,i)=>{
    const end=contacts.indexOf(10,offset);assert(end>offset);
    const [u,v,j,...eye]=contacts.toString('ascii',offset,end).split(' ').map(Number);
    assert(u===a&&v===b&&i===j&&eye.length===3&&eye.every(Number.isFinite));
    offset=end+1;steps++;
    return eye;
  };
  const failures={},results=[];
  let passed=0,passedSteps=0,passedLength=0;
  const equal=(a,b)=>a.every((x,k)=>Math.fround(x)===Math.fround(b[k]));
  const started=performance.now();
  for(const entry of rows.results){
    const {a,b,count}=entry;
    const key=a*100+b;
    assert(entry.ok&&!seen.has(key));
    seen.add(key);
    const {line,metres}=paths.near.get(a).get(b);
    const s=new Surface(groups);s.stepFree=true;
    const start=s.snap(paths.stops[a]);
    let reason=null,position=line[0],tried=0,peak=0,difference=0;
    if(!start||V.norm(V.sub(start,line[0]))>.001)reason='start';
    if(!reason){
      // snap alone tests the centre and body. Verify four surrounding soles
      // before the first move, including starts on edges and bridge decks.
      for(const [u,v] of [[.285,0],[-.285,0],[0,.285],[0,-.285]]){
        if(!s.floor(start[0]+u,start[1]+v,start[2]-EYE,.047,.047))reason='support';
      }
    }
    const trip=!reason&&new GroundTrip(s,line,start);
    for(let i=1;i<=count;i++){
      const ref=next(a,b,i);
      if(reason)continue;
      if(!trip.next()){reason=trip.error||'ended';continue;}
      tried++;
      peak=Math.max(peak,Math.abs(trip.eye[2]-position[2]));
      difference=Math.max(difference,V.norm(V.sub(trip.eye,ref)));
      position=trip.eye;
      if(!equal(position,ref))reason='different';
    }
    if(!reason&&(!trip.done||V.norm(V.sub(position,line.at(-1)))>.001))reason='destination';
    if(!reason){
      assert(tried===count&&s.stepFree&&peak<=.02801);
      passed++;passedSteps+=count;passedLength+=metres;
    }else failures[reason]=(failures[reason]||0)+1;
    results.push({a,b,count,metres,tried,peak,difference,reason,position,
                  xy:trip?.attempt?.xy||null,segment:trip?.segment??0});
    if(results.length%12===0)console.log(results.length,passed,failures,
                                        Math.round((performance.now()-started)/1000));
  }
  assert.equal(offset,contacts.length);
  const info={model:meta.model,scene:graph.scene,graph:sha(source),reference:sha(proof),
              samples:sha(contacts),steps,passed,passedSteps,passedLength,failures,results};
  fs.writeFileSync(out,JSON.stringify(info,null,1)+'\n',{flag:'wx'});
  console.log('movement only',passed,results.length,passedSteps,steps,failures);
})();
