// Run after the exact contact decoder and the garden rim supplement.
// Verify the inner and outer circle test on every sampled edge. The same
// XY at the entrance hall level must retain the original contact result.
{
  const lower=new Surface(groups);
  const before=oldBlock;
  const all=groups.flatMap(g=>g.p.gardenLimits||[]);
  if(all.length!==7)throw new Error('rim count');
  const report={edge:0,lower:0,available:0};
  for(const mode of [false,true]){
    lower.stepFree=mode;
    const r=mode?.385:.18;
    for(const ring of all){
      const points=ring.loop;
      const [,,,,h,H]=ring.bounds;
      const plane=(h+H)/2;
      // Supply a blank set of other obstacles to isolate the new predicate.
      const sample={stepFree:mode,gardenLimits:[ring],trunks:[],walls:{at:()=>[]}};
      const hit=(x,y,z)=>Surface.prototype.blocked.call(sample,x,y,z);
      for(let i=0;i<points.length;i++){
        const [x,y]=points[i],[u,v]=points[(i+1)%points.length];
        const d=Math.hypot(u-x,v-y);
        const a=(v-y)/d,b=(x-u)/d;
        const p=(x+u)/2,q=(y+v)/2;
        if(!hit(p-.012*a,q-.012*b,plane)||!hit(p+(r-.001)*a,q+(r-.001)*b,plane)||
            hit(p+(r+.001)*a,q+(r+.001)*b,plane)||hit(p,q,h-.001)||hit(p,q,H+.001))
          throw new Error('wrong rim contact');
        report.edge+=5;
        for(const t of [.12,.46,.87]){
          const X=(1-t)*x+t*u,Y=(1-t)*y+t*v;
          const g=lower.floor(X,Y,0,1.13,.77);
          if(!g)continue;
          const old=before.call(lower,X,Y,g.z);
          if(old!==lower.blocked(X,Y,g.z))throw new Error('level crossed');
          report.lower++;
          if(!old) report.available++;
        }
      }
    }
  }
  process.stderr.write(JSON.stringify(report));
}
