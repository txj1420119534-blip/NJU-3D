// Walk each on-foot take with the unmodified offline viewer. One initial
// snap only. Every subsequent position must be reached by physical motion.
const reports=[];
for(const spec of tests){
  const a=spec.poses;
  const run=(reverse)=>{
    surface.stepFree=false;
    const at=i=>a[reverse?a.length-1-i:i];
    const number=i=>reverse?spec.last-i:spec.first+i;
    const check={key:spec.key,reverse,frames:a.length,steps:0,xy:0,dz:0,max_step:0,metres:0,ok:false};
    let eye=surface.snap(at(0));
    for(let i=0;i<a.length;i++){
      const [x,y,z]=at(i);
      if(i&&eye){
        const old=eye;
        eye=surface.move(eye,x-old[0],y-old[1]);
        const horizontal=Math.hypot(x-eye[0],y-eye[1]);
        check.xy=Math.max(check.xy,horizontal);
        check.max_step=Math.max(check.max_step,Math.abs(eye[2]-old[2]));
        check.metres+=Math.hypot(eye[0]-old[0],eye[1]-old[1]);
      }
      if(eye)check.dz=Math.max(check.dz,Math.abs(z-eye[2]));
      if(!eye||check.xy>.001||check.dz>spec.tolerance){
        const foot=surface.floor(x,y,z-EYE,2.3,.49);
        return {...check,at:number(i),expected:[x,y,z],actual:eye,foot};
      }
      check.steps++;
    }
    return {...check,ok:true};
  };
  reports.push(run(false),run(true));
}
process.stdout.write(JSON.stringify(reports));
