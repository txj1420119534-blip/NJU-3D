// Enabled only by the Nanyong roof revision. The walking shoe can step
// up 29.6 cm on ordinary stairs. A shallow skylight is not a step.
// Clip only in the roof band, leaving the route in the lobby below open.
{
  const blocked=Surface.prototype.blocked;
  function insideRim(foot,x,y,z,r){
    const [u,v,U,V,h,H]=foot.bounds;
    if(x<u-r||x>U+r||y<v-r||y>V+r||z<h||z>H)return false;
    const loop=foot.loop,rr=r*r;
    let within=true;
    for(let j=loop.length-1,i=0;i<loop.length;j=i++){
      const [a,b]=loop[j],[c,d]=loop[i];
      if(nearSegment(x,y,a,b,c,d,rr))return true;
      if((c-a)*(y-b)<(d-b)*(x-a))within=false;
    }
    return within;
  }
  Surface.prototype.blocked=function(x,y,z){
    if(!this.gardenLimits)
      this.gardenLimits=this.groups.flatMap(g=>g.p.gardenLimits||[]);
    const r=this.stepFree ? .385 : .18;
    for(const limit of this.gardenLimits)
      if(insideRim(limit,x,y,z,r))return true;
    return blocked.call(this,x,y,z);
  };
}
