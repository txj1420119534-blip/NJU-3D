// Feed the previously double-checked contact stream into the unmodified
// FloorJourney clock. View easing is the actual indoor controller in each run.
// Camera orientation never chooses the next physical foot position.
(function gazeCheck(){
  'use strict';
  const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
  const [base]=process.argv.slice(1);
  const routes=JSON.parse(fs.readFileSync(path.join(base,'routes.json')));
  const samples=fs.readFileSync(path.join(base,'samples.txt'),'utf8').trim().split('\n')
    .map(v=>v.split(' ').map(Number));
  const EYE=1.63;
  let camera={},yaw=0,pitch=0;
  function sync(){assert(camera.eye.every(Number.isFinite)&&[yaw,pitch].every(Number.isFinite));}
  /* INSERT_VIEW */
  function stepper(spec,points){
    let j=0;
    const surface={
      stepFree:!spec.stairs,
      snap(eye){
        assert(Math.abs(eye[2]-EYE-spec.start)<.0001);
        return eye;
      },
      move(p,dx,dy){
        const [,at,count,x,y,z]=points[j++];
        assert.equal(j,count);
        assert.equal(at,trip.at);
        assert(Math.hypot(p[0]+dx-x,p[1]+dy-y)<.002);
        return [x,y,z];
      }
    };
    const trip=new FloorJourney(spec,surface,{job:null});
    return trip;
  }
  function simulate(spec,points,rate,fps,changed){
    const t=stepper(spec,points);
    const control=Object.create(IndoorGuide.prototype);
    control.owner={multiple:rate};control.run=t;
    if(changed)previewLandings(control);
    yaw=pitch=0;
    const dt=fps>0?Math.min(1/fps,.14):.6/Math.sqrt(Math.max(1,rate));
    const rows=[];
    const append=()=>rows.push([t.count,t.at,t.travelled,...t.eye,yaw,pitch]);
    control.orient(0,true);append();
    let ticks=0;
    while(!t.done){
      assert(++ticks<60000);
      const old=t.count;
      // Rate zero isolates the intended bearing from temporal easing.
      // Spend only the residual budget for one recorded step in that run.
      t.advance(rate?dt:(t.stride-t.budget+1.e-9)/1.55,rate||1);
      assert(!t.error);
      control.orient(rate?dt:0,!rate);
      if(t.count!==old||t.done)append();
    }
    assert.equal(t.count,points.length);
    assert(Math.abs(t.travelled-spec.metres)<.00001);
    return rows;
  }
  const rows=[];
  for(const [i,spec] of routes.entries()){
    const points=samples.filter(p=>p[0]===i+1);
    assert(spec.building&&spec.events.length===0&&points.length>0);
    const cases=[[0,0],[1,30],[8,30],[1,12],[8,12],[1,0],[2,0],[4,0],[8,0]];
    for(const [rate,fps] of cases){
      const a=simulate(spec,points,rate,fps,false);
      const b=simulate(spec,points,rate,fps,true);
      assert.equal(a.length,b.length);
      for(let k=0;k<a.length;k++){
        assert.deepEqual(a[k].slice(0,6),b[k].slice(0,6));
        assert.equal(a[k][7],b[k][7]);
        rows.push([i+1,rate,fps,...a[k],b[k][6]]);
      }
    }
  }
  console.log(JSON.stringify(rows));
})();
