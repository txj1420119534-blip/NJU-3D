// Appended to the walk core and test_stream.js by landingproof.py. Replay
// the browser contact decisions. Resolve the limiting faces at blocked ends.
const proof=JSON.parse(require('node:fs').readFileSync(process.argv[1],'utf8'));
const rejects=[];
let attempts=0;
function same(a,b){
  return a.length===b.length&&a.every((v,j)=>Math.abs(v-b[j])<.000001);
}
function limits(x,y,z){
  const candidates=surface.walls.at(x,y).filter(v=>
    bodyHit(v.T,x,y,z+.034,z+EYE+.075,.385));
  const near=new Map();
  for(const face of candidates){
    // Find the largest clear radius. Use the same low base as in the
    // step-free profile so obstacles close to the ground are counted.
    let lo=0,hi=.385;
    for(let i=0;i<32;i++){
      const r=(lo+hi)*.5;
      if(bodyHit(face.T,x,y,z+.034,z+EYE+.075,r))hi=r;
      else lo=r;
    }
    if(!near.has(face.key)||near.get(face.key)>hi)near.set(face.key,hi);
  }
  return [...near.entries()].sort((a,b)=>a[1]-b[1]);
}
for(const group of proof.landings){
  surface.stepFree=group.free;
  for(const row of group.rows)for(const [i,choice] of row.choices.entries()){
    attempts++;
    const dx=.24*Math.cos(i*Math.PI/4),dy=.24*Math.sin(i*Math.PI/4);
    const dest=surface.move(row.eye,dx,dy);
    const back=surface.move(dest,-dx,-dy);
    if(!same(dest,choice.step)||!same(back,choice.back))
      throw Error('different contact movement '+row.id+' '+i);
    if(choice.pass)continue;
    const [u,v,w]=row.eye,x=u+dx,y=v+dy;
    const floor=surface.floor(x,y,w-EYE,.028,.026);
    if(!floor||!surface.stepFree||!surface.blocked(x,y,floor.z))
      throw Error('unexplained stop '+row.id);
    rejects.push({key:group.key,id:row.id,free:group.free,direction:i,
       floor:floor.key,at:[x,y,floor.z],stopped:dest,
       forward:Math.hypot(dest[0]-u,dest[1]-v),faces:limits(x,y,floor.z)});
  }
}
console.log(JSON.stringify({mesh:meta.model,attempts,rejects}));
