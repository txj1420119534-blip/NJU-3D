// Offline candidates only. The browser and the full static mesh test them
// again. Keep the cache smaller than for the ordinary long-range search.
(function findLevelLinks(){
  'use strict';
  const assert=require('node:assert/strict');
  const {createHash}=require('node:crypto');
  const path=require('node:path');
  const [base,input,folder]=process.argv.slice(1);
  const raw=io.readFileSync(base),graph=JSON.parse(raw);
  const sha=createHash('sha256').update(raw).digest('hex');
  assert.equal(graph.model,meta.model);
  const list=JSON.parse(io.readFileSync(input));
  const pad=Array.from({length:12},(_,i)=>[Math.cos(i*Math.PI/6),Math.sin(i*Math.PI/6)]);
  query.tiles=new class extends Map{
    set(k,v){
      if(this.size>=22)this.delete(this.keys().next().value);
      return super.set(k,v);
    }
  }();
  for(const req of list){
    const {a,b,key,radius=.232,skip=[]}=req;
    assert(/^[A-Za-z0-9_]+$/.test(key)&&a!==b&&graph.stops[a]&&graph.stops[b]);
    const file=path.join(folder,key+'.json');
    if(io.existsSync(file)){
      const found=JSON.parse(io.readFileSync(file));
      assert.equal(found.graph,sha);
      assert.deepEqual(found.request,req);
      continue;
    }
    riseLimit=.026001;
    query.stepFree=true;
    // Clearance.hit already accounts for 0.20 m around a nominal figure.
    // Sample an outer ring as well. Neither this nor the point grid is a
    // certificate for a complete journey.
    avoid=p=>extras.hit(p)||pad.some(([x,y])=>extras.hit([p[0]+x*radius,p[1]+y*radius,p[2]]))||
      skip.some(([x,y,r])=>(p[0]-x)**2+(p[1]-y)**2<r*r);
    const start=Date.now();
    function searchPair(){
      const p=query.snap(graph.stops[a]),q=query.snap(graph.stops[b]);
      if(!level(graph.stops[a],p)||!level(graph.stops[b],q))return {reached:false,error:'start'};
      if(avoid(p)||avoid(q))return {reached:false,error:'exclusion'};
      const result=find(p,q,req);
      delete result.grid;
      return result;
    }
    const result=searchPair();
    const stamp={graph:sha,request:req,...result};
    const temp=file+'.part';
    io.writeFileSync(temp,JSON.stringify(stamp)+'\n',{flag:'wx'});
    io.linkSync(temp,file);
    console.log(key,result.reached?['candidate',result.length.toFixed(2)]:['blocked',result.remaining?.toFixed(2),result.error],
                result.count||0,Math.round((Date.now()-start)/1000));
  }
})();
