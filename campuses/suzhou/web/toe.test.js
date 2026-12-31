// Traverse both halves of the west entrance bevel. Exercise the ordinary
// step-free walker at several strides, in both directions. A single bad
// substep is a failure even when a later step could reach the destination.
const fs=require('node:fs');
const [theta,target,mode]=process.argv.slice(1);
const c=Math.cos(+theta),s=Math.sin(+theta);
const world=(x,y)=>[c*x-s*y,s*x+c*y];
const crossings=[],failures=[];
let samples=0,peak=0,worst=0;
surface.stepFree=true;
for(const side of [-1,1]){
  for(const off of [2.81,3.1,3.38,3.73]){
    const y=57+off*side;
    for(const stride of [.013,.035,.071,.104,.135,.161,.195,.203]){
      for(const direction of [-1,1]){
        const a=direction===1?-68.04:-64.44;
        const b=direction===1?-64.44:-68.04;
        const count=Math.ceil(Math.abs(a-b)/stride);
        let pos=surface.snap([...world(a,y),EYE+(direction===1?-.043:.006)]);
        if(!pos)throw Error('no approach ground');
        let step=0,maxDz=0,error=0,failedAt=null;
        for(let i=1;i<=count;i++){
          const x=a+(b-a)*i/count,p=world(x,y);
          const next=surface.move(pos,p[0]-pos[0],p[1]-pos[1]);
          const dz=Math.abs(pos[2]-next[2]);
          error=Math.max(error,Math.hypot(p[0]-next[0],p[1]-next[1]));
          maxDz=Math.max(maxDz,dz);
          if(error>.0001||dz>.02601){
            failedAt=x;break;
          }
          pos=next;step++;
        }
        const row={side,y,direction,stride,step,count,maxDz,error,failedAt};
        if(step<count)failures.push(row);
        crossings.push(row);
        samples+=step;peak=Math.max(peak,maxDz);worst=Math.max(worst,error);
      }
    }
  }
}
const summary={model:meta.model,count:crossings.length,samples,peak,worst,failed:failures.length};
console.log(JSON.stringify(summary));
fs.writeFileSync(target,JSON.stringify({...summary,crossings})+'\n',{flag:'wx'});
if(crossings.length!==128||(mode==='previous'?!failures.length:failures.length))process.exitCode=1;
