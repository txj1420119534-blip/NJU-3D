// Transfer to the manual controller while closing the doors, travelling
// between landings, and opening. Test both boarding and empty-car calls.
const io=require('node:fs'),assert=require('node:assert/strict');
const [html,out]=process.argv.slice(1);
const bytes=io.readFileSync(html),token='<script id="data" type="application/json">';
const start=bytes.indexOf(token)+token.length;
assert(start>=token.length);
const delivery=JSON.parse(bytes.toString('utf8',start,bytes.indexOf('</script>',start)));
assert.equal(meta.model,delivery.model);
const spec=delivery.indoor.find(t=>t.key==='lift');
const bank=new LiftBank(meta.lifts,surface);
const cab=bank.cars.find(c=>c.spec.key==='west');
const watch=new Set([cab.spec.car,...cab.spec.leaves,...cab.spec.doors.flat()]);
const lift=groups.filter(g=>watch.has(g.p.key));
assert.equal(lift.length,watch.size);
const transforms=()=>lift.flatMap(g=>Array.from(g.transforms));
const results=[];
surface.stepFree=true;
for(const pace of [1,2,4,8])for(const phase of ['关门','运行','开门']){
  for(const riding of [true,false]){
    const run=new FloorJourney(spec,surface,bank);
    let tick=0;
    const want=phase==='运行'?(riding?'上行':'下行'):phase;
    const match=()=>bank.job&&bank.job.passenger===riding&&bank.job.phase===want;
    while(!match()){
      run.advance(.043,pace);
      assert(!run.done&&!run.error&&++tick<450);
    }
    const press=82017+pace*30000;
    const eye=run.eye.slice(),origin=eye.slice();
    const before=transforms();
    run.transfer(press);
    // Once released the page updates camera.eye and the same car by the
    // animation frame's absolute clock instead of virtual walking time.
    bank.advance(eye,press,true);
    assert.deepEqual(transforms(),before);
    assert(Math.abs(eye[2]-origin[2])<1e-8);
    let steps=0,high=0;
    while(bank.job){
      assert(++steps<220);
      const old=eye[2];
      bank.advance(eye,press+steps*51,true);
      if(riding){
        const h=surface.floor(eye[0],eye[1],eye[2]-EYE,.035,.028);
        assert(h&&h.key===cab.spec.car);
        assert(eye[2]>=old);
        high=Math.max(high,Math.abs(h.z+EYE-eye[2]));
      }else assert.deepEqual(eye,origin);
    }
    assert(high<.001);
    const loc=bank.nearby(eye);
    assert.equal(loc.car,cab);assert.equal(cab.at,riding?3:0);
    assert(riding?loc.inside:loc.outside);
    results.push({pace,phase:want,riding,frames:steps,from:origin,to:eye,
                  at:cab.spec.labels[cab.at],error_m:high});
  }
}
const sha256=require('node:crypto').createHash('sha256').update(bytes).digest('hex');
io.writeFileSync(out,JSON.stringify({model:meta.model,sha256,results},null,2)+'\n',{flag:'wx'});
console.log('manual transfer',results.length,'peak contact error',Math.max(...results.map(r=>r.error_m)));
