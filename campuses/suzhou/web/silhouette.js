// Executed by Playwright inside the generated page after network-free load.
// Select at a fixed camera/aspect. Exercise the actual instancing path twice
// without writing to a live draw buffer or moving the visitor.
module.exports=function silhouettes(){
  const trees=renderer.groups.filter(g=>g.tree);
  const people=renderer.groups.filter(g=>/^(person_|sitting_|canteen_17_guest_)\d+$/.test(g.p.key));
  const W=canvas.width,H=canvas.height,view=frameBasis(camera,W/H);
  const instances=(gg,width)=>{
    const seen=new Set(),twice=[],counts=[0,0,0];
    let triangles=0,partial=0;
    for(const src of gg){
      const g={...src,buf:new Float32Array(src.transforms.length)};
      if(!selectMesh(g,camera,{...view,displayWidth:W},width,false,renderer.soft))continue;
      const size=g.p.slices.reduce((a,q)=>a+q[1][g.level],0)/3;
      const full=g.p.slices.reduce((a,q)=>a+q[1][0],0)/3;
      if(size!==full&&!g.tree)partial+=g.number;
      if(!size)continue;
      const v=g.p.instances>1?g.buf:g.transforms;
      counts[g.p.proxy]+=g.number;
      triangles+=size*g.number;
      for(let i=0;i<g.number;i++){
        const key=g.p.key+' '+v.subarray(i*5,i*5+5).join(' ');
        if(seen.has(key))twice.push(key);
        seen.add(key);
      }
    }
    return {seen,stats:{counts,total:seen.size,duplicates:twice.length,triangles,partial}};
  };
  const compare=gg=>{
    const a=instances(gg,W),b=instances(gg,Math.round(W*(renderer.soft?.57:.70)));
    let different=0;
    for(const x of a.seen)if(!b.seen.has(x))different++;
    for(const x of b.seen)if(!a.seen.has(x))different++;
    return {steady:a.stats,moving:b.stats,different};
  };
  return {W,H,trees:compare(trees),people:compare(people)};
};
