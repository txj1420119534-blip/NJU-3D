const checks=[];
for(const spec of tests){
  const p=spec.poses;
  surface.stepFree=!!spec.stepFree;
  let eye=surface.snap(p[0]),i=0,maxZ=0,maxStep=0,travel=0;
  const floor=spec.base&&surface.floor(p[0][0],p[0][1],p[0][2]-EYE,2.3,.49);
  const rise=eye?Math.abs(eye[2]-p[0][2]):null;
  if(eye){
    for(i=1;i<p.length;i++){
      const a=p[i],prev=eye;
      eye=surface.move(eye,a[0]-prev[0],a[1]-prev[1]);
      travel+=Math.hypot(eye[0]-prev[0],eye[1]-prev[1]);
      maxStep=Math.max(maxStep,Math.abs(eye[2]-prev[2]));
      if(Math.hypot(a[0]-eye[0],a[1]-eye[1])>(spec.base ? .001 : .065))break;
      maxZ=Math.max(maxZ,Math.abs(eye[2]-a[2]));
    }
  }
  const target=spec.contact;
  const offset=eye&&target?Math.hypot(eye[0]-target[0],eye[1]-target[1]):null;
  const grounded=!spec.base||(floor?.key===spec.base&&rise<.001&&!!eye&&Math.abs(eye[2]-p[0][2])<.001);
  const ok=grounded&&!!eye&&(spec.stop?i<p.length&&(!target||offset<=target[2]):i===p.length&&maxZ<.39&&
                     (!spec.stepFree||maxStep<=.02801));
  checks.push({key:spec.key,ok,steps:i,total:p.length,maxZ:+maxZ.toFixed(4),
               ...(spec.base?{support:floor?.key,atStart_m:rise}:{}),
               ...(target?{contact_m:offset===null?null:+offset.toFixed(4),limit_m:target[2]}:{}),
               ...(spec.stepFree?{stepFree:true,maxStep:+maxStep.toFixed(5),metres:+travel.toFixed(2)}:{}),
               ...(i<p.length?{at:p[i].map(x=>+x.toFixed(4)),actual:eye}: {})});
}
surface.stepFree=false;
const starts=Object.keys(meta.cameras).filter(k=>surface.snap(meta.cameras[k].eye));
process.stdout.write(JSON.stringify({checks,starts}));
