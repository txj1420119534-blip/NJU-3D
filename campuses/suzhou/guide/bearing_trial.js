// Evaluate the heading changes at recorded full-precision foot positions,
// both with a fixed gate and with the viewer's portrait accommodation.
(function generate(){
  'use strict';
  const assert=require('node:assert/strict');
  const fs=require('node:fs'),path=require('node:path');
  const [base,out,source]=process.argv.slice(1);
  const specs=JSON.parse(fs.readFileSync(path.join(base,'routes.json')));
  const requests=JSON.parse(fs.readFileSync(source));
  const points=fs.readFileSync(path.join(base,'samples.txt'),'utf8').trim().split('\n')
    .map(v=>v.split(' ').map(Number));
  const data=[],identity=[];
  for(const param of requests){
    const {key,aspect,ahead,behind}=param;
    const id=1+specs.findIndex(t=>t.key===key);
    const spec=specs[id-1];
    assert(spec.building&&!spec.events.length&&spec.route.length>1);
    const curve=new LandingBearing(spec);
    assert(Math.abs(spec.metres-curve.metres)<.00001);
    let last=spec.route[0],dist=0,expected=1;
    for(const [num,at,n,x,y,z] of points){
      if(num!==id)continue;
      assert.equal(n,expected++);
      dist+=Math.hypot(x-last[0],y-last[1]);last=[x,y];
      let index=at;
      const end=spec.route[at+1];
      if(at+2<spec.route.length&&Math.hypot(x-end[0],y-end[1])<.0001)index++;
      const start=spec.route[index],to=spec.route[index+1];
      const facing=Math.atan2(to[0]-start[0],to[1]-start[1]);
      const dz=spec.profile[index+1]-spec.profile[index];
      const pitch=!spec.stairs?-.078:dz<-.01?-.31:dz>.01?.084:-.078;
      const yaw=ahead===0?facing:curve.heading(dist,ahead,behind);
      assert([x,y,z,yaw,pitch,facing,aspect].every(Number.isFinite));
      data.push([data.length+1,x,y,z,yaw,pitch,aspect].join(' '));
      identity.push([id,index,n,dist,ahead,behind,facing].join(' '));
    }
    assert(Math.abs(dist-spec.metres)<.00001&&expected>1);
  }
  fs.writeFileSync(path.join(out,'eyes.txt'),data.join('\n')+'\n',{flag:'wx'});
  fs.writeFileSync(path.join(out,'steps.txt'),identity.join('\n')+'\n',{flag:'wx'});
  console.log('positions',data.length,'groups',requests.length);
})();
