function trace(row,mask,props,log){
  const [a,b]=[row.a,row.b];
  const points=[spec.graph.stops[a],...row.via,spec.graph.stops[b]];
  riseLimit=spec.options[a+'_'+b]?.maxStep||.227;
  avoid=p=>mask.hit(p)||(props&&extras.hit(p));
  if(avoid(points[0])||avoid(points.at(-1)))return {error:'station'};
  const out=[points[0]];
  for(let i=1;i<points.length;i++){
    const from=out.at(-1),to=points[i];
    if(avoid(to)&&i<points.length-1)continue;
    if(level(to,edge(from,to[0],to[1]))){out.push(to);continue;}
    let leg;
    for(const [pitch,bias,budget] of [[.81,1.48,3900],[.485,1.35,6200],[.936,1.37,8700]]){
      leg=find(from,to,{pitch,bias,limit:budget});
      log.count+=leg.count;
      if(leg.reached)break;
    }
    if(!leg.reached)return {error:'search',from,to,i,nearest:leg.nearest,remaining:leg.remaining};
    out.push(...leg.points.slice(1));
  }
  return {via:out.slice(1,-1).map(p=>p.map(x=>+x.toFixed(6)))};
}
function repairAll(){
  const graph=spec.graph;
  if(graph.model!==meta.model)throw Error('different mesh');
  const logs=[];
  for(const row of graph.edges){
    const k=row.a+'_'+row.b,option=spec.options[k];
    if(!option)continue;
    const log={a:row.a,b:row.b,count:0};
    const marks=option.hits||[];
    const prior=row.via;
    if(option.via)row.via=option.via;
    const mask=new Clearance(false);
    for(const [x,y,z,r] of marks)mask.circle(x,y,[z-1,z+1],r);
    const t0=Date.now();
    let result;
    for(const props of (option.props===false?[false]:[true,false])){
      result=trace(row,mask,props,log);
      if(result.via){log.props=props;break;}
      if(props)log.fallback=result;
    }
    if(result.via)row.via=result.via;
    else{row.via=prior;log.failed=result;}
    log.length=CampusPaths.length([graph.stops[row.a],...row.via,graph.stops[row.b]]);
    logs.push(log);
    console.log(k,log.failed?'X':log.props?'OK':'LOCAL',log.count,
      ((Date.now()-t0)*.001).toFixed(1),log.length.toFixed(1),log.failed?.error||'');
  }
  const header={...graph};
  delete header.edges;
  const compact=JSON.stringify(header).slice(0,-1)+',\n"edges":[\n'+
    graph.edges.map(e=>JSON.stringify(e)).join(',\n')+'\n]}\n';
  io.writeFileSync(destination+'/pathways.json',compact,{flag:'wx'});
  io.writeFileSync(destination+'/fixes.json',JSON.stringify(logs),{flag:'wx'});
}
const [requestFile,destination]=process.argv.slice(1),spec=JSON.parse(io.readFileSync(requestFile,'utf8'));
repairAll();
