// Replay each ordered pair as a visitor would, with a fresh Surface at
// the first stop. Compare the entire sequence to the sampled link passes,
// down to the float32 eye positions used by the Embree clearance scan.
const io=require('node:fs'),crypto=require('node:crypto'),path=require('node:path');
const {ok,equal}=require('node:assert/strict');
const sha=buf=>crypto.createHash('sha256').update(buf).digest('hex');
const [source,target,...ids]=process.argv.slice(1);
const loadFile=name=>io.readFileSync(path.join(source,name));
const input=loadFile('pathways.json'),graph=JSON.parse(input);
const ref=JSON.parse(loadFile('verify.json'));
const rawEyes=loadFile('verify.txt');
const paths=new CampusPaths(graph),sequence=new Map();
equal(meta.model,graph.model);
equal(sha(input),ref.graph);
equal(sha(rawEyes),ref.samples);
equal(ref.routes,3422);
equal(ref.results.length,graph.edges.length*2);
for(const r of ref.results){
  ok(r.ok&&r.count>0);
  const key=r.a*100+r.b;
  ok(!sequence.has(key));
  sequence.set(key,{coords:new Float32Array(3*r.count),steps:0});
}
for(const s of rawEyes.toString('ascii').trimEnd().split('\n')){
  const [a,b,i,x,y,z]=s.split(' ').map(Number),row=sequence.get(100*a+b);
  equal(i,++row.steps);
  row.coords.set([x,y,z],3*i-3);
}
for(const step of sequence.values())equal(step.steps*3,step.coords.length);
function play(a,b){
  const plan=paths.route(a,b);
  const {line,ends,ids}=plan;
  const floor=new Surface(groups),eye=floor.snap(line[0]);
  const trip=new GroundTrip(floor,line,eye);
  let count=0,error=0;
  for(let j=1;j<ids.length;j++){
    const edge=sequence.get(ids[j-1]*100+ids[j]);
    for(let i=0;i<edge.steps;i++){
      if(!trip.next())throw Error(JSON.stringify({a,b,j,i,error:trip.error,attempt:trip.attempt}));
      count++;
      for(let c=0;c<3;c++){
        if(Math.fround(trip.eye[c])!==edge.coords[3*i+c])
          throw Error(JSON.stringify({a,b,j,i,c,stop:ids[j],value:trip.eye[c],expected:edge.coords[3*i+c]}));
      }
    }
    equal(trip.segment,ends[j]);
    error=Math.max(error,V.norm(V.sub(trip.eye,paths.stops[ids[j]])));
  }
  ok(trip.done&&error<.001&&Math.abs(trip.travelled-plan.metres)<1e-6);
  return {b,ids,count,metres:+trip.travelled.toFixed(6),error};
}
if(!io.existsSync(target))io.mkdirSync(target);
const run=ids.length?ids.map(Number):[...paths.near.keys()];
const origin=process.cpuUsage();
for(const a of run){
  ok(paths.near.has(a));
  const file=path.join(target,String(a).padStart(2,'0')+'.json');
  const start=Date.now(),results=[];
  for(const b of paths.near.keys())if(a!==b)results.push(play(a,b));
  equal(results.length,58);
  const report={model:meta.model,graph:ref.graph,samples:ref.samples,a,results};
  io.writeFileSync(file,JSON.stringify(report)+'\n',{flag:'wx'});
  const usage=process.cpuUsage(origin);
  console.log('depart',a,'journeys',results.length,'contacts',results.reduce((s,v)=>s+v.count,0),
      'seconds',(Date.now()-start)*.001,'total CPU s',((usage.user+usage.system)/1e6).toFixed(2));
}
