// During a manual call from a landing, the empty cab is often many
// storeys outside the camera. Keep the displayed canvas when all potential
// submissions are identical. The simulation still advances on every RAF.
// Never freeze a visible car, gate, indicator or polished-floor reflection.
class LandingImage{
  constructor(job,groups){
    this.job=job;
    const s=job.car.spec;
    const ids=new Set([s.car,...s.leaves,...s.doors.flat()]);
    // The tests use the same sphere and frustum logic as the real draw
    // and occlusion passes. The scratch copies preserve the current LOD.
    this.movers=groups.filter(g=>ids.has(g.p.key)).map(g=>({...g}));
    this.valid=this.movers.length===ids.size&&this.movers.every(g=>g.p.instances===1);
  }
  same(renderer,cam,view,w,h,plane){
    if(!this.valid)return false;
    const current=[w,h,view.displayWidth,view.sx,view.sy,view.ox,view.oy,view.ortho,
      ...view.e,...view.f,...view.r,...view.u,view.near,view.far,
      renderer.occlusion,renderer.detailed,renderer.mirror.enabled,view.contacts,plane?.z,plane?.kind];
    // Include even a mirror that *might* be submitted. Its culling mask
    // could change if the moving cab or a door enters the reflected view.
    const mirror=plane&&reflectedBasis(view,plane.z);
    for(const g of this.movers){
      if(!selectMesh(g,cam,view,w,false,true)&&
         !(mirror&&selectMesh(g,cam,mirror,w,false,true)))continue;
      current.push(g.p.key,...g.transforms);
      if(g.p.indicator){
        const d=this.job.car.display;
        current.push(d?.floor,d?.direction);
      }
    }
    const last=this.inputs;
    this.inputs=current;
    return !!last&&last.length===current.length&&current.every((v,i)=>Object.is(v,last[i]));
  }
}
