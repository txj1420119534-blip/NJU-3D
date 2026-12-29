const checks=[];
for(const spec of tests){
  const p=spec.poses;
  let eye=surface.snap(p[0]),i=0,maxZ=0;
  if(eye){
    for(i=1;i<p.length;i++){
      const a=p[i],prev=eye;
      eye=surface.move(eye,a[0]-prev[0],a[1]-prev[1]);
      if(Math.hypot(a[0]-eye[0],a[1]-eye[1])>.065)break;
      maxZ=Math.max(maxZ,Math.abs(eye[2]-a[2]));
    }
  }
  const ok=!!eye&&(spec.stop?i<p.length:i===p.length&&maxZ<.39);
  checks.push({key:spec.key,ok,steps:i,total:p.length,maxZ:+maxZ.toFixed(4),
               ...(i<p.length?{at:p[i].map(x=>+x.toFixed(4)),actual:eye}: {})});
}
const starts=Object.keys(meta.cameras).filter(k=>surface.snap(meta.cameras[k].eye));
process.stdout.write(JSON.stringify({checks,starts}));
