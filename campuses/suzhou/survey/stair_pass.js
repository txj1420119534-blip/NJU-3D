// Appended to the same JS scene decoder and collision engine as inspect.py.
const proof=tests.map(t=>{
  surface.stepFree=!!t.level;
  const [begin,...other]=t.points;
  let eye=surface.snap(begin),count=0,distance=0,maxZ=0,peak=0;
  const snapped=!!eye && Math.abs(eye[2]-begin[2])<.006;
  if(snapped){
    for(const p of other){
      const dx=p[0]-eye[0],dy=p[1]-eye[1],ds=Math.hypot(dx,dy);
      if(!(ds>0&&ds<.084))throw new Error('stride');
      const next=surface.move(eye,dx,dy);
      if(Math.hypot(next[0]-p[0],next[1]-p[1])>1.e-5)break;
      maxZ=Math.max(maxZ,Math.abs(next[2]-p[2]));
      peak=Math.max(peak,Math.abs(next[2]-eye[2]));
      count++;distance+=ds;eye=next;
    }
  }
  return {name:t.name,snapped,count,distance,peak,maxZ,eye,
          finalZ:eye?Math.abs(eye[2]-other.at(-1)[2]):null};
});
process.stdout.write(JSON.stringify(proof));
