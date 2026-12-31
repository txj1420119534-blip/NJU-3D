// Run the shipped automatic driver. Return to a circuit with the cars on
// the floors where the preceding visitor left them. No mocked elevators.
const io=require('node:fs'),{ok,equal}=require('node:assert/strict');
const [programs,out,trace,dynamic]=process.argv.slice(1);
const items=JSON.parse(io.readFileSync(programs,'utf8'));
const bank=new LiftBank(meta.lifts,surface);
surface.stepFree=true;
const results=[],pathSamples=[],poses=[];
const moving=new Set(meta.lifts.flatMap(c=>[c.car,...c.leaves,...c.doors.flat()]));
const parts=surface.groups.filter(g=>moving.has(g.p.key));
equal(parts.length,moving.size);
function update(initial=false){
  if(!dynamic)return;
  for(const g of parts)if(initial||g.moved){
    poses.push(['D',g.p.key,...g.transforms].join(' '));
    g.moved=false;
  }
}
update(true);
let failed=0;
for(const rate of [1,8]){
  for(const [index,spec] of items.entries()){
    if(spec.building){
      surface.stepFree=!!spec.stairs;
      let rejected=false;
      try{new FloorJourney(spec,surface,bank);}catch(error){rejected=true;}
      ok(rejected,'unexpected mode accepted');
    }
    surface.stepFree=!spec.stairs;
    const run=new FloorJourney(spec,surface,bank);
    let frames=0,displays=0,largest=0;
    const id=(rate===8?1000:0)+index+1;
    let waiting=0,aboard=0;
    const seen=new Set();
    const contact=t=>{
      if(dynamic)poses.push(['P',id,t.at,t.count,...t.eye].join(' '));
      if(rate!==1)return;
      if(trace)pathSamples.push([index+1,t.at,t.count,...t.eye].join(' '));
    };
    if(dynamic)poses.push(['P',id,0,0,...run.eye].join(' '));
    while(!run.done&&!run.error){
      ok(frames++<35000);
      const {type,car:active}=run.part,at=run.at;
      run.advance(rate===1?.057:.144,rate,contact);
      if(active){
        update();
        const riding=type==='ride';
        if(riding)aboard++;else waiting++;
        if(dynamic)poses.push(['P',id+(riding?100:200),at,frames,...run.eye].join(' '));
      }
      if(bank.job){
        const {car,passenger}=bank.job;
        ok(car.display&&car.display.label);
        seen.add(car.spec.key);
        if(passenger){
          const a=surface.floor(...run.eye.slice(0,2),run.eye[2]-EYE,.035,.028);
          if(!a||a.key!==car.spec.car)throw Error('Car floor lost at '+run.eye);
          largest=Math.max(largest,Math.abs(a.z+EYE-run.eye[2]));
        }
        displays++;
      }
    }
    const last=spec.route.at(-1);
    const drift=Math.hypot(run.eye[0]-last[0],run.eye[1]-last[1],run.eye[2]-EYE-spec.end);
    const record={name:spec.key,rate,walk:run.travelled,contacts:run.count,
      rides:run.rides,calls:run.calls,carriers:[...seen],peak:run.maxStep,drift,
      ride_floor:largest,display_samples:displays,waiting,aboard,frames};
    console.log(spec.key,rate,run.done&&!run.error?'OK':'X',run.count,run.travelled.toFixed(3),run.rides,run.calls,
      run.maxStep.toFixed(5),drift.toFixed(6));
    if(run.error||!run.done){
      failed++;
      const detail=[run.error,run.at,run.eye,run.part?.type,run.part?.to];
      record.issue=detail;
      console.error('blocked',JSON.stringify(detail));bank.leaveScene();
    }else{
      equal(run.rides,spec.events.length);
      ok(!bank.job&&drift<.004&&largest<.001&&run.maxStep<=(spec.stairs ? .181 : .02601));
    }
    results.push(record);
  }
}
if(trace)io.writeFileSync(trace,pathSamples.join('\n')+'\n',{flag:'wx'});
if(dynamic)io.writeFileSync(dynamic,poses.join('\n')+'\n',{flag:'wx'});
io.writeFileSync(out,JSON.stringify({model:meta.model,results,failed},null,2)+'\n',{flag:'wx'});
if(failed)process.exitCode=1;
