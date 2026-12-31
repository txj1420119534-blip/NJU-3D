// Check manual calls, passengers and indicator states with a stalled
// animation clock. Run the very same controllers on the packed WebGL data.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const [html,out]=process.argv.slice(2),bytes=fs.readFileSync(html);
const sha=b=>createHash('sha256').update(b).digest('hex');
function block(name){
  const i=bytes.indexOf('<script id="'+name+'" ');
  assert(i>0);
  return bytes.toString('utf8',bytes.indexOf('>',i)+1,bytes.indexOf('</script>',i));
}
const meta=JSON.parse(block('data'));
const data=gunzipSync(Buffer.from(block('buffer'),'base64'));
assert.equal(data.length,meta.bytes);
const raw=data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength);
const names=['reflection.js','sectors.js','cover.js','recall.js','draw.js','walk.js','lifts.js','path.js','levelwalk.js'];
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const scripts=names.map(name=>{
  const code=read(name);assert(bytes.includes(code),'different script '+name);
  return code;
}).join('\n');
assert(bytes.includes(read('app.js')));
const {V,bindPart,Surface,LiftBank,EYE}=
  new Function(scripts+'\nreturn {V,bindPart,Surface,LiftBank,EYE};')();
const gl=new Proxy({},{get:()=>()=>{}});
const groups=meta.parts.map(p=>bindPart(gl,p,raw));
const surface=new Surface(groups);
surface.stepFree=true;
const bank=new LiftBank(meta.lifts,surface);
const strides={
  fluent:[1000/60],
  uneven:[41,81,16,175,82,290,84,49],
  short:[210,480,92,519,293],
  pauses:[0,1800,16,35,3200,981,75,450,9600,235],
  background:[135000]
};
const result={model:meta.model,sha256:sha(bytes),payload:sha(data),scripts:sha(scripts),
  strides,sets:[],board:[],checks:0,peak_error_m:0,peak_step_ms:0};
const close=(a,b,tolerance=1e-7)=>assert(Math.abs(a-b)<tolerance,a+' versus '+b);
function point(car,floor,inside){
  const offset=inside?0:2.64,{xy,levels}=car.spec;
  return [xy[0]+car.c*offset,xy[1]+car.s*offset,levels[floor]+EYE];
}
function call(car,dest){
  if(dest===car.at)return;
  const eye=point(car,dest,false);
  assert(bank.request(eye,dest,0));
  bank.advance(eye,1e6);
  assert.equal(car.at,dest);
}
function run(car,from,to,kind,inside){
  call(car,from);
  const {levels,labels}=car.spec;
  const seq=strides[kind];
  const eye=point(car,inside?from:to,inside);
  if(inside){
    // The nominal landing elevation can be below the terrazzo finish.
    // Establish one contact before the doors close, then never re-snap.
    const start=surface.floor(eye[0],eye[1],eye[2]-EYE,.035,.028);
    assert(start&&start.key===car.spec.car,car.spec.key+' start at '+from);
    eye[2]=start.z+EYE;
  }
  const initial=eye.slice();
  const where=bank.nearby(eye);
  assert(where&&where.car===car&&(inside?where.inside:where.outside));
  const start=36728.875;
  assert(bank.request(eye,to,start));
  const job=bank.job;
  const sign=Math.sign(to-from);
  let now=start,direction=0,ticks=0,prior=0,reach=false,z0=eye[2],sampled=false;
  const shown=new Set();
  while(bank.job){
    const step=seq[ticks%seq.length];ticks++;
    now+=step;
    bank.advance(eye,now,true);
    assert(ticks<2000);
    const elapsed=job.presented;
    const change=elapsed-prior;
    assert(change>=-1e-7&&change<=540.000001);
    if(Math.max(...seq)<=540)close(elapsed,Math.min(job.duration,now-start));
    prior=elapsed;
    shown.add(job.phase);
    result.peak_step_ms=Math.max(result.peak_step_ms,change);
    if(car.display.direction){
      direction++;
      assert.equal(car.display.direction,sign);
      if(car.display.floor!==from)reach=true;
    }
    if(!inside)assert.deepEqual(eye,initial);
    else{
      assert((eye[2]-z0)*sign>=-1e-8);
      assert(Math.abs(eye[2]-initial[2])<=Math.abs(levels[to]-levels[from])+.00001);
      z0=eye[2];
      if(kind==='background'&&!sampled&&car.display.direction&&reach){
        const hit=surface.floor(eye[0],eye[1],eye[2]-EYE,.035,.028);
        assert(hit&&hit.key===car.spec.car,car.spec.key+' floor');
        const error=Math.abs(hit.z+EYE-eye[2]);
        assert(error<.001,car.spec.key+' '+from+' > '+to+' error '+error);
        result.checks++;
        result.peak_error_m=Math.max(result.peak_error_m,error);sampled=true;
      }
    }
  }
  assert(direction&&reach);
  assert.deepEqual([...shown],['关门',sign>0?'上行':'下行','开门']);
  assert.equal(car.at,to);
  assert.equal(car.display.direction,0);assert.equal(car.display.label,labels[to]);
  assert.equal(bank.nearby(eye).floor,to);
  close(eye[2],initial[2]+(inside?levels[to]-levels[from]:0));
  return {ticks,direction};
}
for(const car of bank.cars){
  const n=car.spec.levels.length;
  for(const kind of Object.keys(strides)){
    const entry={key:car.spec.key,kind,rides:0,calls:0,ticks:0,moving_min:Infinity};
    for(let from=0;from<n;from++)for(let to=0;to<n;to++){
      if(from===to)continue;
      for(const inside of [true,false]){
        const r=run(car,from,to,kind,inside);
        entry[inside?'rides':'calls']++;
        entry.ticks+=r.ticks;
        entry.moving_min=Math.min(entry.moving_min,r.direction);
      }
    }
    result.sets.push(entry);
  }
  console.log(car.spec.key,n,n*(n-1),'routes',result.checks,'car contacts');
}
// Replay the translation part of the keyboard controller, with the same
// step-free option and real contact mesh. The live pointer test is separate.
for(const key of ['ReportStation','MealCab','LiftLobby','LibraryLift']){
  const c=meta.cameras[key];
  for(const stride of [.12,.067,.016]){
    const eye=surface.snap(c.eye),near=bank.nearby(eye);
    assert(near&&near.outside);
    call(near.car,near.floor);
    const dir=V.unit([...V.sub(c.target,eye).slice(0,2),0]);
    const entry={key,stride,positions:[eye.slice()]};
    for(const sign of [1,-1]){
      const goal=sign===1?'inside':'outside';
      let ticks=0;
      while(!bank.nearby(eye)?.[goal]){
        const step=2.65*stride*sign;
        const next=surface.move(eye,dir[0]*step,dir[1]*step);
        const movement=V.norm(V.sub(next,eye));
        assert(movement>.8*Math.abs(step)&&++ticks<150);
        eye.splice(0,3,...next);
        entry.positions.push(eye.slice());
      }
      entry[goal]=ticks;
    }
    result.board.push(entry);
  }
}
const sum=k=>result.sets.reduce((n,v)=>n+v[k],0);
result.calls=sum('calls');result.rides=sum('rides');result.ticks=sum('ticks');
assert.equal(result.checks*Object.keys(strides).length,result.rides);
assert.equal(result.calls,result.rides);assert.equal(result.board.length,12);
result.ok=true;
fs.writeFileSync(out,JSON.stringify(result,null,1)+'\n',{flag:'wx'});
console.log('passed',result.calls,result.rides,result.ticks,result.peak_error_m);
