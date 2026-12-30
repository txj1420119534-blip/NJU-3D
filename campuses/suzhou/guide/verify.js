// Replay with a cold, unmodified browser Surface in each direction. We
// never snap between vertices, intermediate buildings or changes of level.
const io=require('node:fs'),crypto=require('node:crypto');
function replayRoad(paths,a,b,line,contacts,profiles){
  const surface=new Surface(groups);
  const initial=surface.snap(paths.stops[a]);
  if(!initial||V.norm(V.sub(initial,line[0]))>.001)throw Error('Origin '+a);
  const trip=new GroundTrip(surface,line,initial);
  // Sample ground height at evenly spaced stations (no more than 1 m apart).
  const length=CampusPaths.length(line),intervals=Math.ceil(length);
  const section=[Math.round((initial[2]-EYE)*1000)];
  let up=0,down=0,climb=0,descent=0,count=0,dzMax=0,nearStep=0;
  const floors={},peaks=[];
  let p=initial;
  while(!trip.done){
    const stride=trip.stride;
    if(!trip.next())break;
    count++;
    const v=trip.eye,dz=v[2]-p[2];
    const peak=Math.abs(dz);
    if(dz>0){up=Math.max(up,dz);climb+=dz;}
    else{down=Math.max(down,-dz);descent-=dz;}
    const h=surface.floor(v[0],v[1],v[2]-EYE);
    if(!h){trip.error='void';trip.attempt={p,q:v};break;}
    const discrepancy=Math.abs(v[2]-EYE-h.z);
    if(discrepancy>dzMax)dzMax=discrepancy;
    if(discrepancy>.02)nearStep++;
    floors[h.key]=(floors[h.key]||0)+stride;
    if(peak>.235)peaks.push([v,h.key,dz]);
    if(contacts)contacts.push([a,b,count,...v].join(' '));
    while(section.length<=intervals&&trip.travelled+.000001>=length*section.length/intervals){
      const alpha=Math.min(1,Math.max(0,1-(trip.travelled-length*section.length/intervals)/stride));
      section.push(Math.round((p[2]-EYE+alpha*dz)*1000));
    }
    p=v;
  }
  const error=V.norm(V.sub(paths.stops[b],trip.eye));
  if(trip.done&&section.length!==intervals+1)throw Error('Incomplete section');
  profiles[a+'_'+b]=section;
  if(error>.001&&!trip.error)trip.error='destination';
  return {a,b,ok:!trip.error&&trip.done,error,failed:trip.error,where:trip.attempt,
    segment:trip.segment,count,metres:trip.travelled,climb,descent,up,down,dzMax,nearStep,peaks,floors};
}
function checkAll(){
  const [source,target,...long]=process.argv.slice(1);
  const bytes=io.readFileSync(source);
  const graph=JSON.parse(bytes),paths=new CampusPaths(graph);
  if(graph.model!==meta.model||graph.version!==1||paths.near.size!==59)throw Error('Model mismatch');
  const output={model:meta.model,scene:graph.scene,graph:crypto.createHash('sha256').update(bytes).digest('hex'),
    results:[],profiles:{},routes:0,longest:0};
  const samples=process.env.NJU_SUZHOU_SAMPLES?[]:null;
  for(const a of paths.near.keys()){
    const camera=meta.cameras['At'+String(a).padStart(2,'0')];
    if(a!==14&&V.norm(V.sub(paths.stops[a],camera.eye))>.001)throw Error('Point changed '+a);
    for(const b of paths.near.keys()){
      if(a===b)continue;
      const plan=paths.route(a,b);
      if(!plan||plan.ids[0]!==a||plan.ids.at(-1)!==b||
          Math.abs(CampusPaths.length(plan.line)-plan.metres)>1e-6)throw Error('No route '+[a,b]);
      output.longest=Math.max(output.longest,plan.metres);
      output.routes++;
    }
  }
  const check=(a,b,line,ids)=>{
    const row=replayRoad(paths,a,b,line,samples,output.profiles);
    row.ids=ids;
    output.results.push(row);
    console.log(a,b,row.ok?'OK':'X',row.count,row.metres.toFixed(2),row.ok?
        [row.up,row.down,row.dzMax].map(x=>x.toFixed(4)).join(' '):
        [row.failed,row.segment,row.where?.p?.map(x=>x.toFixed(3))]);
  };
  if(long.length){
    for(const entry of long){
      const [a,b]=entry.split('_').map(Number);
      const {line,ids}=paths.route(a,b);
      check(a,b,line,ids);
    }
  }else for(const {a,b} of graph.edges){
    check(a,b,paths.near.get(a).get(b).line);
    check(b,a,paths.near.get(b).get(a).line);
  }
  if(samples){
    const source=samples.join('\n')+'\n';
    output.samples=crypto.createHash('sha256').update(source).digest('hex');
    io.writeFileSync(process.env.NJU_SUZHOU_SAMPLES,source,{flag:'wx'});
  }
  io.writeFileSync(target,JSON.stringify(output),{flag:'wx'});
  const fail=output.results.filter(r=>!r.ok);
  console.log(fail.length,'failed of',output.results.length,output.routes,'reachable');
  if(fail.length)process.exitCode=1;
}
checkAll();
