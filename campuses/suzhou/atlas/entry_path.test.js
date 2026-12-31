// Check the atlas interpolator at every imported foot station. Route coordinates
// are JSON data. Only the local source of the floor reader runs in the VM.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const crypto=require('node:crypto');
const [edition,out]=process.argv.slice(2);
const script=fs.readFileSync(path.join(__dirname,'floors.js'),'utf8');
const impl=vm.runInNewContext(script+'\nFloorReader.prototype');
const index=fs.readFileSync(path.join(edition,'index.html'),'utf8');
assert(index.includes(script),'viewer and shipped code differ');
const D=JSON.parse(index.split('<script id="index" type="application/json">')[1].split('</script>')[0]);
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
const report={model:D.model,scene:D.scene,reader:hash(script),walks:{}};
const floors=Object.create(impl);
floors.items=D.indoor;
floors.paths=D.paths;
let poses=0,samples=0;
for(const [i,tour] of D.indoor.entries()){
  if(i<8)continue;
  floors.index=i;
  const route=D.paths[tour.key];
  const trace=route.trace;
  const summary={stations:trace.length,climbing:tour.stairs,levels:tour.levels,
    length:trace.at(-1)[0],maxXY:0,maxZ:0,sliderXY:0,sliderZ:0,legs:[]};
  assert.equal(route.sections.length,tour.levels.length);
  floors.legs=route.sections.map(({first,last})=>trace.slice(first,last+1).map(p=>p.slice(1,3)));
  let lastEnd=0;
  for(const [j,segment] of route.sections.entries()){
    const {first,last,label}=segment;
    assert.equal(label,String(tour.levels[j])+'F');
    assert.equal(first,lastEnd);
    lastEnd=last;
    assert(floors.choose(tour.key,j+1));
    assert.equal(floors.address,'inside/'+tour.key+'/'+(j+1));
    const row=floors.legs[j];
    const [a,b]=floors.span(j);
    floors.at=[0];
    for(let k=1;k<row.length;k++){
      const [x,y]=row[k-1];
      floors.at.push(floors.at.at(-1)+Math.hypot(row[k][0]-x,row[k][1]-y));
    }
    const length=floors.at.at(-1);
    assert(Math.abs(length-b+a)<.00001);
    for(let k=first;k<=last;k++){
      const [s,x,y,z]=trace[k];
      const [p,q]=floors.point(s-a);
      const station=length*Math.round((s-a)*10000/length)/10000;
      const [u,v]=floors.point(station);
      summary.maxXY=Math.max(summary.maxXY,Math.hypot(x-p,y-q));
      summary.maxZ=Math.max(summary.maxZ,Math.abs(z-floors.height(s)));
      summary.sliderXY=Math.max(summary.sliderXY,Math.hypot(x-u,y-v));
      summary.sliderZ=Math.max(summary.sliderZ,Math.abs(z-floors.height(a+station)));
      samples++;
    }
    summary.legs.push({label,from:a,to:b,z0:trace[first][3],z1:trace[last][3]});
  }
  assert.equal(lastEnd,trace.length-1);
  assert(summary.maxXY<.00001&&summary.maxZ<.00001);
  assert(summary.sliderXY<.006&&summary.sliderZ<.012,JSON.stringify(summary));
  assert(floors.choose(tour.key,tour.levels.length+1));
  assert.equal(floors.stage,0);
  report.walks[tour.key]=summary;
  poses+=trace.length;
  console.log(tour.key,summary.stations,summary.maxXY,summary.sliderXY,summary.sliderZ);
}
assert.equal(poses,5343);
assert.equal(samples,5351);
assert.equal(Object.keys(report.walks).length,7);
fs.writeFileSync(out,JSON.stringify({...report,poses,samples},null,1)+'\n',{flag:'wx'});
