// Run the shipped motion, collision and interlock logic, without a DOM or GL.
const bank = new LiftBank(meta.lifts, surface);
const circuit = meta.circuit;
const referenceCar = bank.cars.find(q=>q.spec.key===circuit.car);
if (!referenceCar) throw Error('Missing lift '+circuit.car);
surface.stepFree = true;
let eye = surface.snap([...tests[0], EYE+.015]);
const info = {walk_m:0, ascent_m:0, descent_m:0, max_step_m:0, steps:0, rides:0, calls:0,
              locked_doors:0, move_samples:0, display_changes:0, segments:0, events:[]};
let section=0;
const round = a=>Math.round(a*10000)/10000;
const localPosition = p=>{
  const {c,s} = referenceCar;
  const x=p[0]-circuit.origin[0], y=p[1]-circuit.origin[1];
  return [x*c+y*s,-x*s+y*c,p[2]-EYE].map(round);
};
function check(valid, label) {
  if(!valid)throw Error(JSON.stringify({section, label, steps:info.steps,
                                         eye:eye&&localPosition(eye), next:tests[section]}));
}
// Compare the packed colours with a digit table independent of the mesh
// builder. During travel use the car's actual transform, not the target.
const digitBars=['','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg'];
const lastDisplay=new Map();
function panel(car,dir){
  const spec=car.spec,g=groups.find(q=>q.p.key===spec.car);
  const p=g.p.indicator;
  check(p&&car.display,'missing indicator vertices');
  const h=g.transforms[2]+spec.levels[0];
  const nearest=Math.min(...spec.levels.map(z=>Math.abs(z-h)));
  const i=car.display.floor;
  const label=spec.labels[i];
  check(Math.abs(spec.levels[i]-h)<nearest+.0001&&label===car.display.label,'display height');
  check(car.display.direction===dir,'display direction');
  const id=label+'/'+dir;
  if(lastDisplay.get(car)===id)return;
  lastDisplay.set(car,id);
  info.display_changes++;
  const lit=(label.startsWith('B')?'B':'')+digitBars[+label.slice(-1)]+i+(dir===1?'U':dir===-1?'D':'');
  const bytes=new Uint8Array(g.vertices.buffer,g.vertices.byteOffset,g.vertices.byteLength);
  for(const key of lit)check(p.spans.some(r=>r[0]===key),'missing segment '+key);
  for(const [key,a,b] of p.spans){
    const colour=lit.includes(key)?p.on:p.off;
    for(let j=a;j<b;j++)check(colour.every((c,k)=>bytes[16*j+12+k]===c),['segment',label,key]);
  }
}
for(const car of bank.cars)panel(car,0);
function travel(q) {
  const n=Math.max(1,Math.ceil(Math.hypot(q[0]-eye[0],q[1]-eye[1])/.135));
  const a=[...eye];
  for(let j=1;j<=n;j++){
    const x=a[0]+(q[0]-a[0])*j/n,y=a[1]+(q[1]-a[1])*j/n;
    const next=surface.move(eye,x-eye[0],y-eye[1]);
    check(Math.hypot(x-next[0],y-next[1])<.002,
          ['blocked',localPosition([x,y,eye[2]]),localPosition(next)]);
    const dz=Math.abs(next[2]-eye[2]);
    info.max_step_m=Math.max(info.max_step_m,dz);
    info.walk_m+=Math.hypot(next[0]-eye[0],next[1]-eye[1]);
    eye=next;info.steps++;
  }
  info.segments++;
}
function motion(car,to,riding,caller=eye) {
  const z=eye[2],t0=3000, spec=car.spec;
  const distance=spec.levels[to]-spec.levels[car.at];
  check(bank.request(caller,to,t0),'request rejected');
  const job=bank.job;
  check(job.passenger===riding&&!bank.request(eye,to,t0+53),'interlock');
  const n=Math.ceil(job.duration/65);
  let last=eye[2];
  for(let i=0;i<=n;i++){
    bank.advance(eye,t0+job.duration*i/n+Number(i===n));
    const t=job.duration*i/n;
    panel(car,t>=job.door&&t<job.door+job.ride?Math.sign(distance):0);
    check(Math.abs(eye[2]-last)<.27,'height discontinuity');
    check(riding||eye[2]===z,'visitor moved on call');
    if(riding&&(i===0||i===n||i%Math.ceil(n/4)===0)){
      const contact=surface.floor(eye[0],eye[1],eye[2]-EYE,.035,.028);
      check(contact&&contact.key===spec.car&&Math.abs(contact.z+EYE-eye[2])<.001,'lost cab floor');
    }
    last=eye[2];info.move_samples++;
  }
  check(!bank.job&&car.at===to,'did not stop at landing');
  check(Math.abs(eye[2]-z-(riding?distance:0))<.001,'landing height');
  if(riding){
    info.rides++;
    info[distance>0?'ascent_m':'descent_m']+=Math.abs(distance);
  }else if(caller===eye)info.calls++;
  else info.otherCalls=(info.otherCalls||0)+1;
  info.events.push({lift:spec.key,to:spec.labels[to],riding,xyh:localPosition(eye)});
}
function takeLift(command) {
  const [name,level]=command.split('/');
  const door=bank.nearby(eye);
  check(door&&door.outside&&door.car.spec.key===name,'not at lobby');
  const {car,floor}=door, {spec}=car, start=eye.slice(0,2);
  if(circuit.remote){
    // Another visitor calls the only car away before each boarding. The
    // test passenger must wait, recall it and clear the threshold on foot.
    check(spec.levels.length===2&&car.at===floor,'unexpected service level');
    const away=1-floor;
    const other=surface.snap([...start,spec.levels[away]+EYE]);
    check(other&&bank.nearby(other)?.floor===away,'missing opposite lobby');
    motion(car,away,false,other);
  }
  if(car.at!==floor){
    // A closed gate must physically block entry at this landing.
    const before=surface.move(eye,spec.xy[0]-eye[0],spec.xy[1]-eye[1]);
    const distance=Math.hypot(before[0]-spec.xy[0],before[1]-spec.xy[1]);
    check(distance>1.38&&distance<2.0,['closed gate',distance]);
    info.locked_doors++;
    motion(car,floor,false);
  }
  const dest=spec.labels.indexOf(level);
  travel([spec.xy[0]+car.c*1.12,spec.xy[1]+car.s*1.12]);
  check(!bank.request(eye,dest,1000),'doors closed on threshold');
  travel(spec.xy);
  motion(car,dest,true);
  travel(start);
}
check(eye,'entry');
const origin=eye.slice();
for(section=1;section<tests.length;section++){
  const q=tests[section];
  if(q===circuit.label){
    check(info.rides===circuit.rides&&(circuit.remote?
      info.calls===1&&info.otherCalls===1:info.calls>=3),'incomplete circuit');
    check(Math.abs(eye[2]-EYE-circuit.height)<.003,q+' arrival');
    info[q]=localPosition(eye);
    info.outbound_m=round(info.walk_m);
  }else if(typeof q==='string')takeLift(q);
  else travel(q);
}
check(info.rides===2*circuit.rides&&info.calls===info.locked_doors,'incomplete round trip');
if(circuit.remote)check(info.otherCalls===2&&info.calls===2,'missing remote calls');
check(Math.abs(info.ascent_m-info.descent_m)<.001,'elevator round trip');
check(Math.hypot(...V.sub(eye,origin))<.003,'entrance arrival');
info.destination=localPosition(eye);
for(const k of ['walk_m','ascent_m','descent_m','max_step_m'])info[k]=round(info[k]);
process.stdout.write(JSON.stringify(info));
