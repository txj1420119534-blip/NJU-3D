// Independent browser-side proposal filter. A tour with good triangle
// distances can still meet a stair or an inaccessible landing.
(function choose(){
  const fs=require('node:fs'),assert=require('node:assert/strict');
  const [file,out]=process.argv.slice(1);
  const data=JSON.parse(fs.readFileSync(file));
  assert.equal(meta.model,data.model);
  const all=[];
  for(const job of data.jobs){
    const surface=new Surface(groups),fail={},pass=[];
    let tried=0;
    function decline(k){fail[k]=(fail[k]||0)+1;}
    function test(trial){
      const line=[];
      for(const p of trial.vertices){
        const hit=surface.snap(p);
        if(!hit||Math.abs(p[2]-hit[2])>.204)return decline('landing');
        line.push(hit);
      }
      for(const path of [line,line.slice().reverse()]){
        const trip=new GroundTrip(surface,path,path[0]);
        let prev=trip.eye;
        while(!trip.done){
          if(!trip.next())return decline(trip.error||'early');
          if(Math.abs(trip.eye[2]-prev[2])>.229)return decline('rise');
          prev=trip.eye;
        }
        if(V.norm(V.sub(trip.eye,path.at(-1)))>.001)return decline('end');
      }
      pass.push({id:trial.curve,gap:trial.gap,line});
    }
    for(const t of job.trials){
      if(pass.length===5)break;
      tried++;
      test(t);
    }
    all.push({a:job.a,b:job.b,step:job.step,tried,fail,pass});
    console.log(job.a,job.b,job.step,tried,pass.length,pass[0]?.gap||'-',fail);
  }
  fs.writeFileSync(out,JSON.stringify(all),{flag:'wx'});
})();
