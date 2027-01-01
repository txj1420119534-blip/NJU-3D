'use strict';
// Verify the actual local sandbox payload against its matching navigation code.
// Do not execute script blocks from an HTML file.
const fs=require('node:fs');
const crypto=require('node:crypto');
const path=require('node:path');
const {gunzipSync}=require('node:zlib');
const {grounds,unpackMesh,walkEntry,settleEye}=require('./view.js');

const [file,out]=process.argv.slice(2);
if(!file||!out)throw new Error("node navigate.cjs Guide.html report.json");
const html=fs.readFileSync(file,'utf8');
for(const script of ['coverage.js','view.js']){
 const source=fs.readFileSync(path.join(__dirname,script),'utf8');
 if(!html.includes('<script>'+source+'</script>'))throw new Error("Repack after editing "+script);
}
const start='<script id="data" type="application/octet-stream">';
const k=html.indexOf(start)+start.length;
const metadata=Buffer.from(html.slice(k,html.indexOf('</script>',k)),'base64');
const raw=gunzipSync(metadata,{maxOutputLength:512*1024*1024});
const size=raw.readUInt32LE(0);
const scene=JSON.parse(raw.toString('utf8',4,4+size));
const offset=(size+7)&~3;
unpackMesh(scene,raw.buffer,raw.byteOffset+offset);
const bodyHash=crypto.createHash('sha256').update(raw.subarray(offset)).digest('hex');
if(scene.meshCodec&&scene.bodySha256!==bodyHash)throw new Error('Mesh byte recovery failed');
const base=grounds(scene,raw.buffer,raw.byteOffset+offset);
const gap=.05;
const tolerance=.205; // Same envelope as the independent mesh support test.
const report={sha256:crypto.createHash('sha256').update(html).digest('hex'),
  body_sha256:bodyHash,tolerance_m:tolerance,interval_m:gap,samples:0,paths:[],issues:[]};

function check(key,rows,previous){
 let max=0,invalid=0,n=0,near,first,levels=0,step=0;
 function sample(x,y,z){
  const h=base.height(x,y,previous);
  if(![x,y,h,z].every(Number.isFinite))throw new Error('Non-finite height at '+key);
  const dz=Math.abs(h+1.66-z);
  if(dz>max){near=[x,y,z,h+1.66];max=dz;}
  if(!base.valid(x,y,previous)){invalid++;if(!first)first=[x,y,z];}
  if(previous!==undefined){
   step=Math.max(step,Math.abs(h-previous));
   if(Math.abs(h-previous)>.09)levels++;
  }
  previous=h;n++;
 }
 sample(...rows[0]);
 for(let i=1;i<rows.length;i++){
  const [u,v,w]=rows[i-1],[x,y,z]=rows[i];
  const m=Math.max(1,Math.ceil(Math.hypot(x-u,y-v)/gap));
  for(let j=1;j<=m;j++)sample(u+(x-u)*j/m,v+(y-v)*j/m,w+(z-w)*j/m);
 }
 const result={key,samples:n,invalid,max_eye_offset_m:max,max_ground_change_m:step,
   ground_changes_over_90mm:levels,worst:near,first_blocked:first};
 report.samples+=n;report.paths.push(result);
 const westFlight=key==='PalmWay'||key==='LixingWest'||/^Lixing\/(West|East)\//.test(key);
 if(invalid||max>tolerance||step>(westFlight ? .09 : .215)){
  report.issues.push(key);
  console.error(JSON.stringify(result));
 }
}
// Transfer with no earlier state at every actual route frame, including
// the high walkways and stacked interior floors. Test legacy levelling
// on the same sightlines to quantify discontinuities in the old viewer.
const follow=report.walk_entries={checked:0,old_limit_hits:0,old_max_jump_deg:0,old_lens_changes:0,
                                 max_height_delta_m:0,max_carry_m:0};
for(const {key,first,count} of scene.walking.shots){
 // These tours start upstairs. Keep the floor a person
 // actually starts on, as when resuming manual walking with G.
 check(key,scene.walking.frames.slice(first,first+count),
       (key==="SevenFanDown"||key==="SevenLanterns")?scene.walking.frames[first][2]-1.66:undefined);
 for(let i=first;i<first+count;i++){
  const row=scene.walking.frames[i],eye=row.slice(0,3),target=row.slice(3,6);
  const [a,b,c]=target.map((x,k)=>x-eye[k]);
  const yaw=Math.atan2(a,b),pitch=Math.atan2(c,Math.hypot(a,b));
  const entry=walkEntry(base,eye,target,yaw,pitch,row[6],true,[NaN,NaN]);
  const miss=Math.abs(entry.eye[2]-eye[2]);
  if(entry.eye[0]!==eye[0]||entry.eye[1]!==eye[1]||!(miss<1e-8)||
     entry.lens!==row[6]||entry.yaw!==yaw||entry.pitch!==pitch)
   throw new Error('Walk transfer '+key+' '+i+' '+JSON.stringify({row,entry,miss}));
  let remainder=entry.carry;
  if(!(Math.abs(remainder)<=tolerance)||remainder!==settleEye(remainder,0))
   throw new Error('Step height '+key+' '+i);
  for(let n=0;n<25&&remainder;n++){
   const next=settleEye(remainder,.05);
   if(Math.abs(next)>Math.abs(remainder)||next*remainder<0||Math.abs(next-remainder)>.00856)
    throw new Error('Step interpolation '+key+' '+i);
   remainder=next;
  }
  if(remainder!==0)throw new Error('Unsettled step '+key+' '+i);
  follow.checked++;
  follow.max_carry_m=Math.max(follow.max_carry_m,Math.abs(entry.carry));
  follow.max_height_delta_m=Math.max(follow.max_height_delta_m,miss);
  const change=Math.abs(pitch-Math.max(-.13,Math.min(.21,pitch)));
  if(change>1e-6)follow.old_limit_hits++;
  if(Math.abs(row[6]-23)>1e-6)follow.old_lens_changes++;
  follow.old_max_jump_deg=Math.max(follow.old_max_jump_deg,change*180/Math.PI);
 }
}
if(!follow.checked||follow.checked!==scene.walking.frames.length)
 throw new Error('Route frame count '+JSON.stringify(follow));
if(scene.metadata.avenue_paths){
 // Sample inside every triangle of the west path alongside Ming Lake,
 // including the portion where the old garden overrode the pavement.
 const test=report.avenue_bank={samples:0,peak_m:0};
 for(const face of scene.metadata.avenue_paths){
  for(const weights of [[.33,.33,.34],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8]]){
   const [x,y,z]=[0,1,2].map(i=>weights.reduce((s,w,j)=>s+w*face[i+3*j],0));
   if(y< -382.5||y>=-317)continue;
   const error=Math.abs(base.height(x,y)-z);
   if(!(error<.0001)||!base.valid(x,y))throw new Error('West footway '+[x,y,z,error]);
   test.peak_m=Math.max(test.peak_m,error);
   test.samples++;
  }
 }
 if(!test.samples)throw new Error('Missing west path');
}
if(scene.metadata.yu_turn){
 const [tx,ty,tz,az]=scene.metadata.yu,[l,r,b,t,h0,h1]=scene.metadata.yu_turn;
 const c=Math.cos(az),s=Math.sin(az);
 const test=report.turn={profiles:0,peak_m:0};
 for(const offset of [-1.6,-.8,0,.8,1.6]){
  const u=(l+r)*.5+offset;
  const run=Array.from({length:89},(_,i)=>{
   const w=(.5+i)/89,v=b+w*(t-b);
   return [tx+c*u-s*v,ty+s*u+c*v,h0+(h1-h0)*w+1.66];
  });
  for(const way of ["up","down"]){
   const k="YuPark/"+offset+"/"+way;
   check(k,way==="up"?run:[...run].reverse());
   const error=report.paths.at(-1).max_eye_offset_m;
   if(error>.001)throw new Error("Yu ramp "+k+" "+error);
   test.peak_m=Math.max(test.peak_m,error);test.profiles++;
  }
 }
}
if(scene.metadata.humanities){
 const {origin:[tx,ty,az],door:[dx,dy],levels:[yard,sill],edge:[first,east],
        ramp:[high,low,y],heads:[,,,front,recess],access:[ds,de],court:[,r,b]}=scene.metadata.humanities;
 const c=Math.cos(az),s=Math.sin(az);
 const put=(a,b)=>[tx+a*c-b*s,ty+a*s+b*c],point=(a,b,h)=>[...put(a,b),h+1.66];
 const stats=report.humanities={peak:0,approaches:0,closed:0};
 // Test against individual stone tops. The live eye interpolates over
 // the riser, so choose centres of the treads, not the break line.
 for(const offset of [-.52,0,.52]){
  for(const [name,place] of [
   ['South',u=>put(dx+offset,first+u-.019)],
   ['East',u=>put(east-u+.019,dy+offset)]]){
   const rows=[-.71,-.35,-.191,.1905,.5715,.9525,1.42,1.751].map((u,j)=>
    [...place(u),yard+1.66+.145*Math.max(0,Math.min(j-2,3))]);
   for(const pt of rows){
    const delta=Math.abs(base.height(...pt.slice(0,2))+1.66-pt[2]);
    if(delta>.002)throw new Error("Quad riser "+name+" "+pt+" "+delta);
    stats.peak=Math.max(stats.peak,delta);
   }
   check("Quad/"+name+"/"+offset,rows);check("Quad/"+name+"Back/"+offset,rows.reverse());
   stats.approaches+=2;
  }
  const incline=[point(low+.5,y+offset,yard),point(low,y+offset,yard),point(high,y+offset,sill),
                 point(dx,y+offset,sill)];
  const long=[point(dx+offset,first+1.631,sill),point(dx+offset,dy,sill),
              point(east-1.495,dy+offset,sill)];
  for(const [name,rows] of [["Ramp",incline],["Passage",long]]){
   for(const reverse of [false,true]){
    check("Quad/"+name+"/"+offset+"/"+reverse,reverse?rows.reverse():rows);
    const result=report.paths.at(-1);
    if(result.max_eye_offset_m>.002)throw new Error("Quad level "+JSON.stringify(result));
    stats.peak=Math.max(stats.peak,result.max_eye_offset_m);
    stats.approaches++;
   }
  }
 }
 for(const i of [-1,1]){
  for(const q of [[dx+i*(ds/2+.313),front],[dx+i*1.969,b],[recess,dy+i*(de/2+.34)],
                   [r,dy+i*1.97],[.5*(high+low),y+i*.923],[dx+i*5.948,first+.374]]){
   if(base.valid(...put(...q)))throw new Error("Quad missing barrier "+q);
   stats.closed++;
  }
 }
}
if(scene.metadata.star_crossing){
 const {axis,walk,cross,wedge}=scene.metadata.star_crossing;
 if(axis.length!==2||walk.length<5||wedge.length<4)throw new Error('Missing connection across grass');
 // Independent transfers across the brick walk and the cross-strip.
 // Read the current DEM directly, before the analytic height offsets.
 const q=scene.grid;
 const z=new Int16Array(raw.buffer,raw.byteOffset+offset+q.offset,q.width*q.height);
 const floor=(x,y)=>{
  const u=(x-q.x)/q.step,v=(y-q.y)/q.step;
  const i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,k=j*q.width+i;
  return (a>=b ? z[k]*(1-a)+z[k+1]*(a-b)+z[k+q.width+1]*b :
        z[k]*(1-b)+z[k+q.width]*(b-a)+z[k+q.width+1]*a)/(q.scale||100);
 };
 for(const [name,[x,y],[u,v],lift] of [
    ['StarBand',...axis,.094],['StarBricks',[-13.35,-35.31],[23.96,-35.31],.124],
    ['StarWedge',[-12.,-39.54],[-12.,-38.028],null]]){
  const rows=[];
  for(let j=1;j<128;j++){
   const t=j/128,e=x+(u-x)*t,n=y+(v-y)*t;
   const h=lift??(.073+.044*(n-cross[2]+1.548)/1.56);
   rows.push([e,n,1.66+floor(e,n)+h]);
  }
  check(name,rows);
  const result=report.paths.at(-1);
  if(result.max_eye_offset_m>.003)throw new Error('Deck alignment '+JSON.stringify(result));
 }
 for(const [x,y] of [[-3.948,-89.5],[9.076,-89.5],[-.298,-103.124],[19.717,-63.024],
                    [2.903,-96.542],[17.699,-58.591],[-4.614,-57.429]]){
  if(base.valid(x,y))throw new Error('Missing star garden barrier '+[x,y]);
 }
}
if(scene.metadata.vine_walk){
 const {axis,inset,border,floor,foot,width,centre,lamp}=scene.metadata.vine_walk;
 if(axis.length!==23||inset.length!==axis.length||width<2.3||border.length<32)
  throw new Error("Invalid garden survey");
 // Test the corridor between the two rows of posts in both directions.
 // Offsets are from the mitred centre line. The interpolated paths in
 // the shot list have a different curvature around each inner corner.
 for(const offset of [-.308,-.167,0,.167,.308]){
  const path=axis.map(([x,y],i)=>[x+inset[i][0]*offset,y+inset[i][1]*offset,floor+.009+1.66]);
  check('Vine/east/'+offset,path);
  check('Vine/west/'+offset,path.reverse());
 }
 const occupied=[...foot,centre,lamp];
 for(const [x,y] of occupied){
  if(base.valid(x,y))throw new Error('Missing vine stop '+x+','+y);
 }
 const [east,span,toe,run,rise,end]=scene.metadata.vine_walk.flight;
 if(span<2.3||run<.295||run>.38||rise<.12||rise>.17||end-toe<2.19)
   throw new Error('Invalid north wing steps');
 for(const delta of [-.88,-.65,0,.65,.88]){
   const x=east+delta,rows=[];
   for(let t=-.212;t<end-toe-.35;t+=.028){
     const z=scene.metadata.vine_walk.apron+1.66+rise*Math.max(0,Math.min(4,Math.ceil(t/run)));
     rows.push([x,toe+t,z]);
   }
   // Also probe both sides of each riser and its exact top edge.
   for(let i=0;i<4;i++){
     const y=toe+i*run;
     for(const d of [-.0001,0,.0001]){
       const expected=scene.metadata.vine_walk.apron+rise*(i+Number(d>=0));
       if(!base.valid(x,y+d)||Math.abs(base.height(x,y+d)-expected)>1e-6)
         throw new Error('Step edge '+[x,y,d,expected,base.height(x,y+d)]);
     }
   }
   check('Vine/up/'+delta,rows);
   check('Vine/down/'+delta,rows.reverse());
   for(const p of report.paths.slice(-2))
     if(p.ground_changes_over_90mm!==4||p.max_eye_offset_m>.001||p.max_ground_change_m>.17)
       throw new Error('Check northern landing '+p.key);
 }
 report.vine_walk={bays:axis.length-1,blocked_centres:occupied.length,risers:4,edge_samples:60};
}
if(scene.metadata.supply){
 const [x,y,z,a]=scene.metadata.dining,c=Math.cos(a),s=Math.sin(a);
 const pt=(u,v,h)=>[x+u*c-v*s,y+v*c+u*s,z+h+1.66];
 const flights=scene.metadata.supply;
 if(flights.length!==7)throw new Error('Missing service approaches');
 let risers=0,edges=0;
 for(const [i,row] of flights.slice(0,5).entries()){
  const [axis,centre,width,toe,run,n,end,foot,top]=row;
  const rise=(top-foot)/n;
  if(!Number.isInteger(n)||rise<.13||rise>.18||Math.abs(run)<.27||Math.abs(run)>.35)
   throw new Error('Invalid service stair '+i);
  risers+=n;
  const side=width*.5-.553;
  for(const delta of [-side,-.4*side,0,.4*side,side]){
   const xy=(t,h)=>axis?pt(centre+delta,toe+t*run,h):pt(toe+t*run,centre+delta,h);
   let rows=[];
   for(let j=-Math.ceil(6.5/Math.abs(run));j<10*((end-toe)/run-.482/Math.abs(run));j++){
    rows.push(xy(j/10,foot+rise*Math.max(0,Math.min(n,Math.ceil(j/10+1e-8)))));
   }
   for(let j=0;j<n;j++)for(let offset of [-.014,0,.014]){
    const t=j+offset/Math.abs(run);
    const [u,v,h]=xy(t,foot+rise*(t+.5));
    if(!base.valid(u,v)||Math.abs(base.height(u,v)+1.66-h)>.00002)
     throw new Error('Service eye at nosing '+[i,j,delta,offset]);
    edges++;
   }
   check('Supply/'+i+'/up/'+delta,rows);
   check('Supply/'+i+'/down/'+delta,rows.reverse());
  }
 }
 const [,centre,,toe,,,end,foot,top]=flights[5];
 for(let lane of [-.71,-.349,0,.351,.705]){
  const rows=[];
  for(let j=0;j<=300;j++){
   const t=j/300;
   rows.push(pt(centre+lane,toe+(end-toe)*t,foot+(top-foot)*t));
  }
  rows.push(pt(centre+lane,flights[6][3]+.01,top));
  check('Supply/slope/up/'+lane,rows);
  check('Supply/slope/down/'+lane,rows.reverse());
 }
 const blocked=[[39.86,-29.37],[51.64,-27.43],[45.12,29.34],[16.2,29.36],
   [51.62,.47],[54.6,3.07],[54.18,14.83],[54.24,-11.33],[55.25,-4.01],
   [51.18,38.88],[46.31,38.3],[39.58,30.11],[2.71,33.459],[51.42,29.97]];
 for(const [u,v] of blocked){
  const [a,b]=pt(u,v,0);
  if(base.valid(a,b))throw new Error('Missed dining obstacle '+[u,v]);
 }
 report.supply={flights:5,risers,edges,blocked:blocked.length};
}
if(scene.metadata.hill_paths){
 const {origin:[x,y,z,a],slabs,stops}=scene.metadata.hill_paths;
 const xy=(u,v)=>[x+Math.cos(a)*u-Math.sin(a)*v,y+Math.sin(a)*u+Math.cos(a)*v];
 const profile={};
 for(const [name,rows] of Object.entries(slabs)){
  // Count the 324 mm transitions, independently checking the underlying
  // analytic profiles before comparing each lane with the free walker.
  let risers=0,peak=0,worst=0;
  for(let j=1;j<rows.length;j++){
   const [u,v,t]=rows[j],[b,c,h]=rows[j-1];
   if(Math.abs(Math.hypot(u-b,v-c)-.324)<.00001&&t-h>.12){
    risers++;
    peak=Math.max(peak,t-h);
   }
  }
  if(risers!==({South:19,North:27}[name]||0)||peak>.2)
   throw new Error('Unexpected hill profile '+name+' '+risers+' '+peak);
  // Only the inside 0.6 m are sampled at the pair of stone stops.
  // A separate transverse test below checks the exact usable gap.
  const lanes=name==='Fork'?[0]:name==='Bend'?[-.3,0,.3]:[-.387,0,.387];
  for(const lane of lanes){
   const line=rows.map(([u,v,t,dx,dy])=>{
    const k=lane/Math.hypot(dx,dy);
    const point=xy(u+dx*k,v+dy*k);
    worst=Math.max(worst,Math.abs(z+t-base.height(...point)));
    return [...point,z+t+1.66];
   });
   check('Trail/'+name+'/up/'+lane,line);
   check('Trail/'+name+'/down/'+lane,line.reverse());
  }
  if(worst>.0004)throw new Error('Hill section mismatch '+name+' '+worst);
  profile[name]={sections:rows.length,risers,max_rise_m:peak,max_level_error_m:worst};
 }
 if(stops.length!==2||stops.some(p=>base.valid(...xy(...p))))
  throw new Error('Walkable stone stop');
 const [u,v]=stops[0], [b,c]=stops[1];
 const span=Math.hypot(u-b,v-c);
 if(span<1.6||span>1.7||!base.valid(...xy(.5*(u+b),.5*(v+c))))
  throw new Error('Closed pebble walk');
 let clear=0,first;
 for(let j=0;j<=Math.floor(span*100);j++){
  const f=j*.01/span;
  if(!base.valid(...xy(u+(b-u)*f,v+(c-v)*f)))continue;
  if(!clear)first=j;
  if(first+clear!==j)throw new Error('Split gap at the stone stops');
  clear++;
 }
 if(clear<77||clear>89||first<38||first>43)throw new Error('Stone stop widths '+clear+' '+first);
 report.hill_paths={profile,stone_centres_m:span,crossing_free_cm:clear};
}
if(scene.metadata.rear_lane){
 const {origin:[x,y,z,a],rows,flight:[top,depth,go,width,cap],closed}=scene.metadata.rear_lane;
 const xy=(u,v)=>[x+Math.cos(a)*u-Math.sin(a)*v,y+Math.sin(a)*u+Math.cos(a)*v];
 if(rows.length!==6||go<.26||width<2.2)throw new Error('Stair geometry');
 const stops=[];
 rows.forEach(([cx,cy,n,rise,foot],i)=>{
  if(Math.abs(foot+n*rise-top)>.000001||rise>=.18||n!==[9,9,8,8,6,5][i])
   throw new Error('Invalid rear flight '+i);
  const r=16+i;
  for(const dy of [-.94,-.47,0,.47,.94]){
   const line=Array.from({length:n+1},(_,k)=>[
    ...xy(cx+depth+(.5-k)*go,cy+dy),z+foot+1.66+rise*k]);
   line.push([...xy(cx+.411,cy+dy),z+top+1.66]);
   check('Rear'+r+'/up/'+dy,line);
   check('Rear'+r+'/down/'+dy,line.reverse());
  }
  for(const side of [-1,1]){
   for(let k=0;k<=n;k++){
    const pt=xy(cx+depth-(k+.071)*go,cy+.5*side*(width+cap));
    if(base.valid(...pt))throw new Error('Missing cheek at '+r+' '+pt);
    stops.push(pt);
   }
  }
  for(const dy of [-.64,0,.64]){
   const pt=xy(cx-.014,cy+dy);
   if(base.valid(...pt))throw new Error('Closed steel door '+r);
   stops.push(pt);
  }
 });
 const [west,w,b,t]=closed;
 for(const k of [.04,.5,.96])for(const f of [.02,.5,.98]){
  const pt=xy(west+k*w,b+(t-b)*f);
  if(base.valid(...pt))throw new Error('Open basement stair');
  stops.push(pt);
 }
 // The time taken for a key hold depends on frame rate. Also check
 // the actual free/blocked boundary at 1 cm intervals on the approach.
 const limits=[];
 for(const fraction of [.24,.5,.76]){
  let first;
  for(let cm=82;cm>=-16;cm--){
   const point=xy(west+fraction*w,b-cm/100);
   if(!base.valid(...point)){
    if(first===undefined)first=cm;
   }else if(first!==undefined)throw new Error('Break in recess barrier');
  }
  // Plan overhang .0575 m plus .21 m body clearance.
  if(first!==26)throw new Error('Recess barrier starts at '+first+' cm');
  limits.push(first);
 }
 report.rear_lane={flights:rows.length,blocked:stops.length,recess_stop_cm:limits};
}
if(scene.metadata.wood_steps){
 const {points}=scene.lanes.find(lane=>lane.name==='竹山东阶');
 const last=points.length-2,foot=4.665,rise=.1667;
 if(last!==34)throw new Error("Wood flight count "+last);
 const tests=report.wood_steps={count:last,lines:[]};
 // Separate from the camera spline. Walk both ways across the centre
 // and through four sections on either side of the walking strip.
 for(const d of [-.50,-.25,0,.25,.50]){
  const line=[];
  let peak=0;
  for(let i=0;i<last;i++){
   const [x,y]=points[i],[u,v]=points[i+1];
   const length=Math.hypot(u-x,v-y),z=foot+rise*(last-i);
   for(let j=0;j<32;j++){
    const a=(j+.5)/32;
    const q=[x+(u-x)*a-d*(v-y)/length,y+(v-y)*a+d*(u-x)/length];
    peak=Math.max(peak,Math.abs(base.height(...q)-z));
    line.push([...q,z+1.66]);
   }
  }
  const [x,y]=points[last],p=points[last-1],t=Math.atan2(y-p[1],x-p[0]);
  line.push([x+.037*Math.cos(t)-d*Math.sin(t),y+.037*Math.sin(t)+d*Math.cos(t),foot+1.66]);
  if(peak>.001)throw new Error("Stair support "+d+" "+peak);
  check('Wood/Down/'+d,line);
  check('Wood/Up/'+d,[...line].reverse());
  tests.lines.push({d,peak});
 }
 if(base.valid(-524.72,121.34))throw new Error('Missing path lamp');
}
if(scene.metadata.end_path){
 const {origin:[x,y,c,d],flight:[half,toe,go,count,foot,rise,stop]}=scene.metadata.end_path;
 const tests=report.end_path={flight:[],closed:[]};
 const point=(u,t,z)=>[x+d*u+c*t,y-c*u+d*t,z+1.66];
 for(const u of [-.747,0,.747]){
  const path=[];
  let error=0;
  for(let j=0;j<=186;j++){
   const t=toe-.64+(stop-toe+.64)*j/186;
   const z=foot+rise*Math.max(0,Math.min(count,1+Math.floor((t-toe)/go)));
   const pos=point(u,t,z);
   path.push(pos);
   error=Math.max(error,Math.abs(base.height(...pos)-z));
  }
  const name='Jinling25/door/'+u;
  if(error>.006)throw new Error('Incorrect doorstep height '+name+' '+error);
  check(name+'/in',path);
  check(name+'/out',[...path].reverse());
  tests.flight.push({u,samples:path.length,max:error});
 }
 for(const [u,t] of [[0,-.188],[half-.114,-1.692],[-half+.114,toe+.359]]){
  const [px,py]=point(u,t,foot);
  if(base.valid(px,py))throw new Error('Missing west barrier '+u);
  tests.closed.push([u,t]);
 }
}
if(scene.metadata.yun){
 const {step:[half,toe,head,foot,rise,top],open:[home]}=scene.metadata.yun;
 const tests=report.yun={portals:[],closed:[]};
 for(const [n,x,y,c,d] of scene.metadata.yun.frame){
  const point=(a,b,h)=>[x+d*a+c*b,y-c*a+d*b,h+1.66];
  const stop=n===home?2.968:-.638;
  for(const lateral of [-.608,0,.608]){
   const path=[];
   let error=0;
   for(let i=0;i<=129;i++){
    const b=-3.275+(stop+3.275)*i/129;
    const z=b<toe?foot:b<head?foot+rise:top;
    const sample=point(lateral,b,z);
    path.push(sample);
    error=Math.max(error,Math.abs(base.height(sample[0],sample[1])-z));
   }
   const name='Yun/door/'+n+'/'+lateral;
   if(error>.006)throw new Error('Incorrect doorstep height '+name+' '+error);
   check(name+'/in',path);
   check(name+'/out',[...path].reverse());
   tests.portals.push({n,lateral,samples:path.length,max: error});
  }
  for(const [u,v] of [[0,n===home?4.19:.41],[half-.119,-1.316],[2.386,.124]]){
   const [px,py]=point(u,v,top);
   if(base.valid(px,py))throw new Error('Missing lobby barrier '+n+' '+u);
   tests.closed.push([n,u,v]);
  }
 }
 const route=Object.fromEntries(scene.walking.shots.map(({key,first,count})=>
   [key,scene.walking.frames.slice(first,first+count)]));
 for(const steps of [['JinlingOffice','JinlingFoyer','JinlingExit'],['JinlingTrees','JinlingField']]){
  if(!steps.every(k=>route[k]))continue;
  for(let i=1;i<steps.length;i++){
   const [x,y,z]=route[steps[i-1]].at(-1);
   const [u,v,h]=route[steps[i]][0];
   if(Math.hypot(x-u,y-v,z-h)>.013)throw new Error('Yun tour seam '+steps[i]);
  }
  const all=steps.flatMap(k=>route[k]);
  check('Yun/link/'+steps[0],all);
  check('Yun/return/'+steps[0],[...all].reverse());
 }
 for(const name of ['JinDoor26','JinDoor27','JinDoor28','JinDoor29','JinStep',
                    'JinFoyer','JinSeat','JinWindow','YunShade','YunBike','JinCourt']){
  const pose=scene.cameras[name];
  if(pose)check('Yun/place/'+name,[pose.eye]);
 }
}
if(scene.metadata.seven){
 const {frame:[x,y,c,s],arc:[cx,cy,inner,outer],levels:[foot,step,upper],flight}=scene.metadata.seven;
 function pt(u,v,z){return [x-c*u-s*v,y-s*u+c*v,z+1.66];}
 // Follow both itineraries across the joins without resetting the floor.
 const route=Object.fromEntries(scene.walking.shots.map(({key,first,count})=>
   [key,scene.walking.frames.slice(first,first+count)]));
 for(const [name,...parts] of [
    ["D7/terrace","SevenBend","SevenEast"],
    ["D7/lunch","SevenDining","SevenMeals","SevenExit"],
    ["D7/skylights","SevenFan","SevenLanterns","SevenFanDown"]]){
  if(!parts.every(key=>route[key]))continue;
  const rows=parts.flatMap(key=>route[key]);
  check(name,rows);
  check(name+"/reverse",[...rows].reverse());
 }
 // Bookmarks at pedestrian height should allow the visitor to start walking
 // from this room, even with another floor at exactly the same plan location.
 for(const key of ["Glazing","Entry","Displays","Foot","Turn","Shade","Atrium","Window",
                   "Tables","Aisle","Lightwell","Ring","Queue","WestGate","Low","Supply","Behind",
                   "Corner","Notch","NOut","NNotch","WestRise","NGrass","Canvas","Van",
                   "BackDoor","BackLight","BackSide","NEnd","Bend","Pavers","Rail","Doorstep","NJoin","TPlane"]){
  const view=scene.cameras["D7"+key];
  if(view)check("D7/spawn/"+key,[view.eye],view.eye[2]-1.66);
 }
 for(const key of ['SevenDelivery','SevenAlley','SevenCars','SevenWest','SevenBend','SevenEast']){
  if(route[key])check('D7/return/'+key,[...route[key]].reverse());
 }
 if(route.SevenBend&&route.SevenEast&&route.SevenAlley){
  const rows=[...route.SevenBend,...route.SevenEast,...[...route.SevenAlley].reverse()];
  check("D7/bendToAlley",rows);
  check("D7/alleyToBend",[...rows].reverse());
 }
 if(scene.metadata.seven.terrace){
  const {points,index}=scene.metadata.seven.terrace;
  report.sevenTerrace=index.map(([a,b,c])=>{
   const [x,y]=[0,1].map(i=>(points[a][i]+points[b][i]+points[c][i])/3);
   return [x,y,base.height(x,y)];
  });
 }
 if(scene.metadata.seven.courts?.bump){
  // Compare the manual ground (before camera smoothing) to the mesh.
  const {lane,bump:[centre,half,,wide]}=scene.metadata.seven.courts;
  const probes=[];
  for(let i=0;i<=48;i++){
   const v=centre+half*(i-24)/20;
   const j=lane.findIndex(p=>p[1]>=v);
   const [a,m]=lane[j-1],[b,n]=lane[j];
   const u=a+(b-a)*(v-m)/(n-m);
   for(let k=-4;k<=4;k++){
    const [px,py]=pt(u+k*wide*.236,v,0.);
    probes.push([px,py,base.height(px,py)]);
   }
  }
  report.sevenBump=probes;
 }
 for(const radius of [inner+.596,(inner+outer)/2,outer-.596]){
  const where=(t,h)=>{
   const a=t*Math.PI/180;
   return pt(cx+radius*Math.sin(a),cy-radius*Math.cos(a),h);
  };
  const climb=[where(flight[0][1]-.721,step),...flight.map(([,t,h])=>where(t+.412,h)),
    where(flight[flight.length-1][1]+2.77,upper)];
  check('D7/fanUp/'+radius.toFixed(2),climb);
  check('D7/fanDown/'+radius.toFixed(2),[...climb].reverse(),upper);
 }
}
if(scene.metadata.seven_rise){
 const {frame:[x,y,c,s],flight,origin,link:[pad],upper}=scene.metadata.seven_rise;
 for(const offset of [-1.24,-.62,0,.62,1.24]){
  const node=(a,z)=>[x+c*a-s*offset,y+s*a+c*offset,z+1.66];
  const rows=[node(-.62,origin),...flight.map(([,t,z])=>node(t+.173,z)),node(pad-.07,upper)];
  check('SevenRise/out/'+offset,rows);
  check('SevenRise/back/'+offset,[...rows].reverse());
 }
}
if(scene.metadata.bath){
 const {stairs}=scene.metadata.bath;
 for(const [key,flight] of Object.entries(stairs)){
  const [,toe,lo,hi]=flight[0];
  for(const f of [.245,.5,.755]){
   const y=lo+(hi-lo)*f;
   const start=toe+.465;
   const path=[[start,y,base.height(start,y)+1.66],
     ...flight.map(([a,b,,,z],i)=>[i===flight.length-1?Math.max(a+.309,(a+b)*.5):(a+b)*.5,y,z+1.66])];
   check('Bath/'+key+'/up/'+f,path);
   check('Bath/'+key+'/down/'+f,[...path].reverse());
  }
 }
}
if(scene.metadata.clinic){
 const {step:[toe,run,n,sill,stoop],paving:[,,,apron],slope:[left,right,top,end],
        hall:[entry,,door,gap]}=scene.metadata.clinic;
 for(const offset of [-.4,0,.4]){
  const y=door+gap*offset;
  const x=(left+right)/2+offset*.53;
  const z=(i)=>1.66+apron+(sill-apron)*i/n;
  const stair=[[toe-.5,y,z(0)],...Array.from({length:n},(_,i)=>[toe+run*(i+.5),y,z(i+1)]),
               [stoop+.62,y,z(n)],[entry+.7,y,z(n)]];
  const ramp=[[x,end+.42,z(0)],[x,end,z(0)],[x,top,z(n)]];
  for(const [tag,trace] of [["Steps",stair],["Ramp",ramp]]){
   check('Clinic/'+tag+'/up/'+offset,trace);
   check('Clinic/'+tag+'/down/'+offset,[...trace].reverse());
  }
 }
}
if(scene.metadata.crosswalk){
 const {north,south,crossings,walk,apron}=scene.metadata.crosswalk;
 const baseZ=apron[4]-.084;
 const row=walk[0]+2.148;
 const z=(y,d=.077)=>baseZ+1.66+d+.676*Math.max(0,Math.min(24,-440-y))/(-440-south);
 for(const x of crossings)for(const dx of [-1.386,0,1.386]){
  const trace=[row,-464,south,north,north+2.51].map(y=>[x+dx,y,z(y)]);
  check('Gate/CrossIn/'+x+'/'+dx,trace);
  check('Gate/CrossOut/'+x+'/'+dx,[...trace].reverse());
 }
 for(const d of [-1.43,0,1.43]){
  const y=row+d;
  check('Gate/Footway/'+d,[[-47.07,y,z(y,.084)],[47.07,y,z(y,.084)]]);
 }
 const stops=[[0,south-1.5],[0,north-9.1],[0,walk[0]-.32],
              ...crossings.flatMap(u=>[-2.95,2.95].map(v=>[u+v,south+5.3]))];
 for(const q of stops)if(base.valid(...q))throw new Error('Crosswalk edge missing at '+q);
 report.crosswalk_stops=stops.length;
}
if(scene.metadata.octagon){
 const {origin:[x,y,z,t],bridge:[,,mouth,,,,,deck],stairs}=scene.metadata.octagon;
 const c=Math.cos(t),s=Math.sin(t);
 const xy=(u,v)=>[x+c*u-s*v,y+s*u+c*v];
 const eye=(u,v,w)=>[...xy(u,v),z+w+1.66];
 function at(u,v,w){
  const q=xy(u,v);
  if(!base.valid(...q,z+w)||Math.abs(base.height(...q,z+w)-(z+w))>.002)
   throw new Error('Incorrect octagon landing '+[u,v,w]);
 }
 at(-mouth,-1.817,0);
 for(const h of [0,deck]){
  at(6.412,1.816,h);
  at(-7.437,-1.822,h);
  at(1.388,-8.923,h);
 }
 at(0,0,0);
 for(const [u,v,h] of [[0,0,deck],[3.59,0,deck],[15.433,1.142,deck],[16.883,1.793,2.861],
                        [15.384,2.615,stairs[1][8]],[-mouth,-.505,0],[-mouth,-3.171,0],
                        [5.277,3.478,0],[-5.277,-3.478,0]]){
  if(base.valid(...xy(u,v),z+h))
   throw new Error('Octagon barrier missing '+[u,v,h]);
 }
 for(const [i,n] of [5,9,13,6].entries()){
  const [,,,,,a,b,l,r]=stairs[i],v=[-1.29,.934,.924,2.64][i];
  const points=Array.from({length:n+1},(_,j)=>eye(a+(b-a)*j/n,v,l+(r-l)*j/n));
  check('Octagon/Stair/'+i,points,i===3?z+deck:undefined);
  check('Octagon/Reverse/'+i,points.reverse());
 }
}
if(scene.metadata.auditorium109){
 const {origin:[x,y,z,a],flight:[toe,t,r,n],limit:[side],gallery}=scene.metadata.auditorium109;
 const c=Math.cos(a),s=Math.sin(a);
 const xy=(u,v)=>[x+c*u-s*v,y+s*u+c*v];
 const open=scene.metadata.lecture==='review';
 if(base.valid(...xy(side,-5.823),z)!==open||base.valid(...xy(-side,-5.823),z))
   throw new Error('Room 109 door state disagrees with the model');
 if(n!==26||r>=.18||t<=.26)throw new Error('Lecture stairs');
 for(const dir of [-1,1]){
  const steps=Array.from({length:n+1},(_,j)=>[
      ...xy(dir*8.123,toe+(j-.5)*t),z+r*j+1.66]);
  check('109/Stair/'+dir,steps);
 }
 if(base.valid(...xy(0,gallery),z+n*r)||base.valid(...xy(0,-1.55),z))
    throw new Error('Gallery rail or front desk collision missing');
 const q=xy(.01,9.06);
 if(Math.abs(base.height(...q,z+n*r)-z-n*r)>.002||Math.abs(base.height(...q,z)-z)>.002)
    throw new Error('Stalls and gallery must remain on separate levels');
 if(scene.walking.shots.some(s=>s.key==='LectureLoop')&&!open)
    throw new Error('Lecture walk through a closed door');
}
if(scene.metadata.north_opening){
 const [x,y]=scene.metadata.north_opening;
 let through=0,stops=0;
 for(let a=-78;a<=58;a++){
  for(let b=-59;b<=59;b++){
   if(!base.valid(x+a/20,y+b/20))throw new Error('North gate opening blocked');
   through++;
  }
 }
 for(let b=72;b<=88;b++)for(const sign of [-1,1]){
  if(base.valid(x,y+sign*b/20))throw new Error('Missing north gate wall');
  stops++;
 }
 if(base.valid(x+3.54,y)||base.valid(x+1.23,y+5.4))throw new Error('Walk into street');
 report.north_gate={through,stops};
}
if(scene.metadata.banks){
 const {yard,court,mat,pad:[a,b,w,d,t]}=scene.metadata.banks;
 let count=0,blocked=0;
 function deck(x,y,z){
  if(Math.abs(base.height(x,y)-z)>.00001)throw new Error('Sports deck '+[x,y,z]);
  count++;
 }
 for(const [l,r,s,n] of yard){
  for(let x=l+.1;x<r;x+=.524)for(let y=s+.14;y<n;y+=.516)deck(x,y,court);
 }
 const c=Math.cos(t),k=Math.sin(t);
 for(let u=-.5*w+.1;u<.5*w;u+=.331)for(let v=-.5*d+.13;v<.5*d;v+=.317)
  deck(a+c*u-k*v,b+k*u+c*v,mat);
 for(const [id,x,y] of scene.barriers){
  if(id!=='sportAnnex')continue;
  if(base.valid(x,y))throw new Error("Missing exercise barrier "+[x,y]);
  blocked++;
 }
 if(blocked<70)throw new Error('Exercise obstacles missing');
 if(scene.metadata.banks.promenade){
  const [u,v,lo,hi,width,a,b,z0,z1,p,q,r,s,shift,,taper]=scene.metadata.banks.promenade;
  for(const fraction of [.002,.21,.5,.79,.998]){
   const line=[];
   for(let i=0;i<=800;i++){
    const y=lo+(hi-lo)*i/800;
    const jog=shift?shift*Math.max(0,Math.min((y-p)/(q-p),(s-y)/(s-r),1)):0;
    const narrow=taper?taper[2]*Math.max(0,Math.min(1,(y-taper[0])/(taper[1]-taper[0]))):0;
    const x=u+(v-u)*i/800+width*fraction+narrow*(1-fraction)-jog;
    const z=z0+(z1-z0)*Math.max(0,Math.min(1,(y-a)/(b-a)));
    deck(x,y,z);
    line.push([x,y,z+1.66]);
   }
   check('Bank/Verge/'+fraction,line);
  }
 }
 if(scene.metadata.banks.red){
  const {frame:[x,y,t],front:[,lo,,toe,run,rise,pad]}=scene.metadata.banks.red;
  const c=Math.cos(t),s=Math.sin(t);
  for(const u of [-2.53,-1.112,0,.926,2.537]){
   const path=[];
   for(let v=lo-.06;v<.559;v+=.032){
    const height=pad+rise*Math.min(3,Math.max(0,1+Math.floor((v-toe)/run)));
    path.push([x+u*c-v*s,y+u*s+v*c,height+1.66]);
   }
   check('Bank/Centre/Up/'+u,path);
   check('Bank/Centre/Down/'+u,[...path].reverse());
  }
  if(base.valid(x-1.152*s,y+1.152*c))throw new Error('Missing centre doors');
 }
 if(scene.metadata.banks.turn){
  const [a,b]=scene.metadata.banks.turn;
  for(const t of [.005,.2,.5,.8,.995]){
   const [y,u,h,v,z]=a.map((x,i)=>x+t*(b[i]-x));
   const line=[];
   for(let i=1;i<200;i++){
    const x=u+(v-u)*i/200,w=h+(z-h)*i/200;
    deck(x,y,w);
    line.push([x,y,w+1.66]);
   }
   check('Bank/Turn/'+t,line);
  }
 }
 if(scene.metadata.banks.press){
  const {toe:[x0,t],stairs:[landing,lip,depth,rows,gaps],aisles,porches,returns}=scene.metadata.banks.press;
  const [y0,y1,face,pitch]=porches;
  const [s,p,q,n,low,count,going]=returns;
  const [,,,,,u,v,a,b]=scene.metadata.banks.promenade;
  const top=y=>a+(b-a)*Math.max(0,Math.min(1,(y-u)/(v-u)));
  const point=(d,y,z)=>[x0-y*t-d,y,z+1.66];
  if(rows!==4||rows*gaps!==12||aisles.length!==6||count!==11)throw new Error('Stair count');
  // Sample both shoulders and the centre of every flight. Use analytic
  // centre levels independently of the polygon lookup in grounds().
  for(const shift of [-.42,0,.42]){
   for(const y of [...aisles,y0,y1]){
    const porch=y===y0||y===y1;
    const d0=porch?face:lip,run=porch?pitch:depth/gaps;
    const dz=(top(y+shift)-landing)/(rows*gaps);
    const line=Array.from({length:rows*gaps+1},(_,i)=>
      point(d0+run*(i-.5),y+shift,landing+dz*i));
    check('Bank/Transverse/'+y+'/'+shift,line);
   }
   for(const y of [s,p,q,n]){
    const sign=y===s||y===p?1:-1;
    const line=Array.from({length:count+5},(_,i)=>
      point(.773+shift,y+sign*(i-.5)*going,low+(landing-low)*Math.min(i,count)/count));
    check('Bank/Return/'+y+'/'+shift,line);
   }
  }
  for(const y of aisles){
   for(const sign of [-1,1]){
    const [x,v]=point(lip+depth*1.5,y+sign*1.63,landing);
    if(base.valid(x,v))throw new Error('Steep seating row '+y);
   }
  }
 }
 const [xc,wc,front,tread,rise,rungs,head]=scene.metadata.banks.steps;
 if(rungs!==4||Math.abs(head-rungs*rise-court)>.001)throw new Error('Stair at court');
 for(const shift of [-.52,-.26,0,.26,.52]){
  const path=[];
  for(let i=0;i<=rungs;i++){
   const y=front+(i+.5)*tread,h=head-i*rise;
   if(Math.abs(base.height(xc+shift,y)-h)>.001)throw new Error('Tread '+i);
   path.push([xc+shift,y,h+1.66]);
  }
  check('Bank/Down/'+shift,path);
  check('Bank/Up/'+shift,[...path].reverse());
 }
 if(base.valid(xc+wc*.5+.08,front+.43)||base.valid(xc-wc*.5-.08,front+.43))
  throw new Error('Missing cheek walls');
 const pits=scene.barriers.filter(([id,x,y,w,h])=>
  id==='ball'&&y>199&&y<204&&Math.abs(w-1.22)<.001&&Math.abs(h-1.22)<.001);
 if(pits.length!==5)throw new Error('Tree surrounds');
 for(const [,x,y] of pits)if(base.valid(x,y))throw new Error('Walk through tree bed');
 report.sports={count,blocked,pits:pits.length};
}
for(const [k,[i,j,x,y,w,l,n,d,b,h]] of (scene.metadata.service_exits||[]).entries()){
 if(base.valid(x+i*.32,y+j*.32))throw new Error('Closed service door missing at '+k);
 for(const a of [-.31,0,.31]){
  // Sample a walking line across the true heights of all treads. Its
  // linear interpolation also checks the smoothing at the two landings.
  const t=l+n*d;
  const eye=(r,z)=>[x+i*r-j*w*a,y+j*r+i*w*a,z+1.66];
  const points=[eye(t+1,b),eye(t+d*.5,b)];
  for(let p=1;p<=n;p++)points.push(eye(t-(p-.5)*d,b+p*(h-b)/n));
  points.push(eye(.92,h));
  check('Exit'+k+'/'+a,points);
 }
}
if(scene.metadata.hall_walk){
 const {gallery,axis,opening,sides,steps,inner,stairs}=scene.metadata.hall_walk;
 const [south,north,going,count,lift]=steps;
 const [width,run,n,level,...doors]=stairs;
 if(doors.length!==2||scene.metadata.service_exits.length!==2)
  throw new Error('Check the raised service doors');
 const probe=(key,rows)=>{
  check(key,rows);
  check(key+'/reverse',rows.slice().reverse());
 };
 for(const [d,wall] of sides){
  for(const toe of [south,north]){
   const dir=toe===south?1:-1;
   for(const offset of [-.14,0,.14]){
    const eye=(j,h)=>[wall+d*axis+offset,toe+dir*j*going,h+1.66];
    const pts=[eye(-2,0),eye(-.5,0)];
    for(let j=1;j<=count;j++)pts.push(eye(j-.5,j*lift));
    pts.push(eye(count+2,count*lift));
    probe('Gallery/'+[d,toe,offset].join('/'),pts);
   }
   for(const sign of [-1,1]){
    if(base.valid(wall+d*(axis+sign*opening*.5),toe+dir*going*3))
     throw new Error('Missing side of gallery stair');
   }
  }
  for(const y of doors){
   if(base.valid(wall+d*.106,y))throw new Error('Missing closed door');
   for(const f of [-.3,0,.3]){
    const eye=(v,h)=>[wall+d*v,y+width*f,h+1.66];
    const pts=[eye(inner+.64,level),eye(inner+run*.5,level)];
    for(let j=1;j<=n;j++)pts.push(eye(inner-run*(j-.5),level*(1-j/n)));
    pts.push(eye(axis,0));
    probe('GalleryDoor/'+[d,y,f].join('/'),pts);
   }
  }
  if(base.valid(wall+d*gallery,39.41))throw new Error('Missing side rail');
 }
 probe('Gallery/Terrace',[[-18.,-2.23,1.66],[.2,-1.77,1.66],[34.892,-2.26,1.66]]);
}
if(scene.metadata.hall_grove){
 const {gate:[x,y,width],pole:[u,v],wall}=scene.metadata.hall_grove;
 const strip=report.hall_grove={wall:0,gate:0,foot:0,reverse:0};
 for(let j=1;j<wall.length;j++){
  const [x0,y0]=wall[j-1],[x1,y1]=wall[j];
  const n=Math.ceil(Math.hypot(x1-x0,y1-y0)/.115);
  for(let i=0;i<=n;i++){
   const a=x0+(x1-x0)*i/n,b=y0+(y1-y0)*i/n;
   if(base.valid(a,b))throw new Error("Gap in northeast wall at "+[a,b]);
   strip.wall++;
  }
 }
 if(base.valid(u,v))throw new Error("Walk through the mast");
 const [l,r]=wall.slice(2,4);
 const angle=Math.atan2(r[1]-l[1],r[0]-l[0]);
 const c=Math.cos(angle),s=Math.sin(angle);
 // From the apron, back over the seam with the lower side walk.
 for(let t=1.;t<5.2;t+=.037){
  const a=x+s*t,b=y-c*t;
  if(!base.valid(a,b)||Math.abs(base.height(a,b)+2.69-scene.metadata.hall_grove.cross)>.008)
   throw new Error("Wrong surface returning from gate "+[a,b,base.height(a,b)]);
  strip.reverse++;
 }
 for(let t=-.5*width;t<=.5*width;t+=.048){
  if(base.valid(x+c*t,y+s*t))throw new Error("Walk through the gate");
  strip.gate++;
  if(Math.abs(t)<1.36){
   const a=x+c*t+.84*s,b=y+s*t-.84*c;
   if(!base.valid(a,b))throw new Error("Blocked gate apron");
   if(scene.metadata.hall_grove.apron&&Math.abs(base.height(a,b)+2.69-scene.metadata.hall_grove.cross)>.008)
    throw new Error("Lost footing at gate "+[a,b]);
   strip.foot++;
  }
 }
}
if(scene.metadata.lixing){
 const d=scene.metadata.lixing;
 const [ox,oy,angle]=d.origin,c=Math.cos(angle),s=Math.sin(angle);
 const [b,l,r,foot,run,rise,end,toe,going,up,first,tread,lift,upper,
        x0,y0,dx,dy,dz,y1,last,limit]=d.stairs;
 const side=d.stops[0],center=(3*d.bays[0]+d.bays[1])/2;
 const eye=(u,v,h)=>[ox+c*u-s*v,oy+s*u+c*v,h+1.66];
 for(const [x,y] of [[center,d.stops[4]],[l-.55,foot+1],[side-.82,toe+.73],[end+.684,toe+.73]]){
  if(base.valid(...eye(x,y,0).slice(0,2)))throw new Error('Missing porch or bed barrier');
 }
 for(const off of [-.75,0,.75]){
  for(const j of [0,1]){
   const x=off+(j?22.19:7.164),u=off+(j?22.19:center);
   const path=[eye(x,d.lawn[2]+.29,b-10*dz)];
   for(let k=10;k>=0;k--)path.push(eye(x,y0+(.5-k)*dy,b-k*dz));
   const start=j?toe:foot,t=j?going:run,h=j?up:rise;
   path.push(eye(u,start-.81,b),eye(u,start-.5*t,b));
   for(let k=1;k<=9;k++)path.push(eye(u,start+(k-.5)*t,b+k*h));
   path.push(eye(u,first-.155,upper));
   if(!j)for(let k=1;k<=3;k++)path.push(eye(u,first+(k-.5)*tread,upper+k*lift));
   path.push(eye(u,2.41,upper+(j?0:3*lift)));
   check('Lixing/Stairs/'+j+'/'+off,path);
   check('Lixing/Back/'+j+'/'+off,[...path].reverse());
  }
  const y=-18.593+off;
  const west=[eye(7.221,y,b-10*dz)];
  for(let k=10;k>=-3;k--)west.push(eye(x0+(k-.5)*dx,y,b-(k<0?last:dz)*k));
  west.push(eye(-5.178,y,b+3*last));
  check('Lixing/West/'+off,west);
  check('Lixing/East/'+off,[...west].reverse());
 }
 for(const v of [-1.164,-1.546,-1.936]){
  const path=[eye(22.391,v,upper+(b+9*up-upper)*v/(toe+8*going)),
              eye(4.214,v,upper+(b+9*rise-upper)*(v-first)/(foot+8*run-first))];
  check('Lixing/Across/'+v,path);
  check('Lixing/Return/'+v,[...path].reverse());
 }
}
if(scene.metadata.eighth){
 const d=scene.metadata.eighth;
 const [x,y]=d.origin,[count,going,rise,toe]=d.entry;
 const [n,run,lift,foot,width,end,back]=d.flight;
 const [finish,last,jump]=d.turn;
 const eye=(u,v,h)=>[x-v,y+u,h+1.66];
 const flat=d.porch,top=flat+n*lift;
 // A continuous walk must travel the upper return in both directions,
 // then walk underneath it on the way into the courtyard.
 for(const side of [-1,1]){
  const m=side*2.656;
  const approach=[eye(0,toe-.533,d.grade),eye(0,toe-.5*going,d.grade)];
  for(let i=1;i<=count;i++)approach.push(eye(0,toe+(i-.5)*going,d.grade+i*rise));
  approach.push(eye(0,foot-run*.5,flat));
  for(let i=1;i<=n;i++)approach.push(eye(0,foot+(i-.5)*run,flat+i*lift));
  const landing=back-.922;
  approach.push(eye(0,landing,top),eye(m,landing,top));
  const t=(end-finish)/last;
  approach.push(eye(m,end+t*.5,top));
  for(let i=1;i<=last;i++)approach.push(eye(m,end-(i-.5)*t,top+i*jump));
  approach.push(eye(m,8.64,top+last*jump));
  const retreat=approach.slice(0,-1).reverse();
  check('Eighth/UpAndBack/'+side,[...approach,...retreat]);
  for(const extra of [-.27,0,.27]){
   const u=m+extra;
   check('Eighth/Below/'+side+'/'+extra,[eye(u,0.,flat),eye(u,17.95,flat),eye(u,0.,flat)]);
  }
  const lane=side*width*.5;
  if(base.valid(x-foot-1,y+lane,flat))throw new Error('Stair rail missing');
 }
}
if(scene.metadata.student_walk){
 const {ports,angle,step,foot}=scene.metadata.student_walk;
 const c=Math.cos(angle),s=Math.sin(angle);
 for(const [i,j,k,x,y,h,n,r] of ports){
  const name='Gable/'+i+'/'+j+'/'+k;
  const eye=(u,v,z)=>[x+u*c-v*s,y+u*s+v*c,z+1.66];
  if(base.valid(...eye(0,5.833-foot,h).slice(0,2)))throw new Error('Missing closed door at '+name);
  const toe=v=>base.height(...eye(0,v,0).slice(0,2));
  if(!(Math.abs(toe(-.0002)-toe(.0002))<.001))throw new Error('Riser snap at '+name);
  for(const a of [-.51,0,.51]){
   const path=[eye(a,.761,h-n*r),eye(a,.153,h-n*r)];
   for(let b=1;b<=n;b++)path.push(eye(a,-(b-.5)*step,h-(n-b)*r));
   path.push(eye(a,6.527-foot,h));
   check(name+'/'+a,path);
  }
 }
}
if(scene.metadata.residence){
 const [tx,ty,tz,az,head,go,theta,back,apron,half,,,splay,entries]=scene.metadata.residence;
 const c=Math.cos(az),s=Math.sin(az);
 if(scene.metadata.residence[14]){
  const [west,east]=scene.metadata.residence[14];
  for(const y of [-134,0,128]){
   const cross=[west+.36,east-.36].map(x=>[tx+c*x-s*y,ty+s*x+c*y,tz+1.66]);
   check('Jinling/Cross/'+y,cross);
   check('Jinling/Back/'+y,[...cross].reverse());
  }
 }
 for(const [id,cx,cy,sign,n,rise,grade,edge,toe,top] of entries){
  function eye(a,b,z){
   const x=cx+sign*a,y=cy+sign*b;
   return [tx+c*x-s*y,ty+s*x+c*y,tz+z+1.66];
  }
  for(const angle of [-.8*theta,-.4*theta,0,.4*theta,.8*theta]){
   function at(rho,z){return eye(rho*Math.cos(angle),rho*Math.sin(angle),z);}
   const rows=[at(toe+.39,grade),at(toe+go*.5,grade)];
   for(let step=1;step<=n;step++)rows.push(at(toe-go*(step-.5),grade+rise*step));
   rows.push(at(6.483,top));
   check('Arc'+id+'/'+angle.toFixed(3),rows);
  }
  for(const b of [-.317,0,.317]){
   const rows=[eye(edge+.71,b,0),eye(edge,b,0),eye(apron,b,grade),eye(toe+go*.5,b,grade)];
   for(let k=1;k<=n;k++)rows.push(eye(toe-(k-.5)*go,b,grade+k*rise));
   rows.push(eye(-2.082,b,top));
   check('Door'+id+'/'+b,rows);
  }
  for(const [x,y] of [[back,0],[5.471,9.49],[splay*.76,splay*.745],[0,6.646]])
   if(base.valid(...eye(x,y,top)))throw new Error('Missing residence barrier '+[id,x,y]);
 }
}
if(scene.metadata.xinghu){
 const q=scene.metadata.xinghu;
 const [tx,ty,tz,a]=q.frame,c=Math.cos(a),s=Math.sin(a);
 function eye(u,v,z){return [tx+c*u-s*v,ty+s*u+c*v,tz+z+1.66];}
 const [west,east,back,low,t,h,flat]=q.deck;
 for(const u of [west+1.134,40.227,east-2.476]){
  const k=(u-west)/(east-west);
  const toe=(1-k)*q.toe[0][1]+k*q.toe[1][1]-.923*k*(1-k);
  const r=[eye(u,toe+.39,low),eye(u,toe+flat-.5*t,low)];
  for(let j=1;j<=3;j++)r.push(eye(u,toe+flat+t*(j-.5),low+h*j));
  r.push(eye(u,back-.29,low+3*h));
  check('XinghuDeck/'+u.toFixed(2),r);
 }
 const [x,y,r]=q.curve;
 for(const delta of [1.163,2.18,3.652]){
  const rows=[];
  for(let i=0;i<=31;i++){
   const w=.425-i*.027;
   rows.push(eye(x+(r+delta)*Math.cos(w),y+(r+delta)*Math.sin(w),q.disk[2]));
  }
  check('XinghuWall/'+delta,rows);
 }
 for(const [u,v] of [...q.seats,[q.ring[0],q.ring[1]],[66,-215],[x+r+.144,y]]){
  if(base.valid(...eye(u,v,q.bed)))throw new Error('Open seat, wall or basin '+[u,v]);
 }
}
if(scene.metadata.minghu){
 const q=scene.metadata.minghu;
 for(const y of [-335.25,-335.90,-336.65]){
  check('MinghuCross/'+y,[[-144,y,q.z+1.66],[-125,y,q.z+1.66]]);
 }
 for(const [x,y] of [[-139.29,-341.12],[-142,-350],[-89,-351],[-131.88,-345.55],
                     [-64.37,-339.39],[-128.35,-341.131]]){
  if(base.valid(x,y))throw new Error('Missing railing, palm or water '+[x,y]);
 }
}
if(scene.metadata.xiping){
 const [tx,ty,tz,az,low,end,[east,toe,w,t,h,n]]=scene.metadata.xiping;
 const c=Math.cos(az),s=Math.sin(az);
 function eye(a,b,z=0){return [tx+c*a-s*b,ty+s*a+c*b,tz+z+1.66];}
 for(const a of [east-.406,east-w*.5,east-w+.421]){
  const rows=[eye(a,toe+.94,low),eye(a,toe+t*.5,low)];
  for(let j=1;j<=n;j++)rows.push(eye(a,toe-t*(j-.5),low+h*j));
  rows.push(eye(a,end+.44,low+n*h));
  check('XipingStep/'+a.toFixed(2),rows);
 }
 for(const u of [-46.576,-46.154,-45.821]){
  check('SouthTwoGate/'+u,[eye(u,-288.081,-1.517),eye(u,-243.357,-1.517)]);
 }
 for(const v of [-82.83,-81.921,-80.936]){
  check('XipingGate/'+v,[eye(-54.961,v),eye(-94.22,v)]);
 }
 for(const [u,v] of [[east,toe-2*t],[east-w/2,end],[-44.8445,-253.46],
                    [-27.588,-253.46],[-37.857,-261.967],[-23.03,-260.913]]){
  if(base.valid(...eye(u,v)))throw new Error('Missing west obstruction '+[u,v]);
 }
}
// Transverse samples are independent of the stored walk centre lines.
// Use half-tread intervals on the level landings either side of the steps.
if(scene.metadata.orchard){
 const a=scene.metadata.orchard;
 for(const [id,[y,z]] of Object.entries(a.connecting_halls)){
  const [go,r]=a.flights[id],x=a.portal_x,n=a.risers;
  for(const lane of [-1.08,-.485,.485,1.08]){
   const at=(d,h)=>[x+d,y+lane,z+1.66-h*r];
   const rows=[at((n+.5)*go,n)];
   for(let k=n-1;k>=0;k--)rows.push(at((k+.5)*go,k));
   rows.push(at(-.45,0),at(-6.642,0));
   check('Lobby'+id+'/'+lane,rows);
  }
  for(const [u,v] of [[-.07,0],[-4.12,2.19],[-4.12,-2.19],[-9.37,.87]]){
   if(base.valid(x+u,y+v))throw new Error('Door stop or annex barrier missing at '+[id,u,v]);
  }
 }
}
if(scene.metadata.hill){
 const a=scene.metadata.hill;
 for(const [k,[x,y,z,az,r,ds,w]] of [...a.steps,...a.ridge.steps].entries()){
  const c=Math.cos(az),s=Math.sin(az);
  for(const lane of [-.47,0,.47]){
   const at=(t,h)=>[x+s*t+c*w*lane,y+c*t-s*w*lane,z+h*r+1.66];
   let d=0;
   const rows=[at(-.108,0)];
   for(const [j,depth] of ds.entries()){
    rows.push(at(d+depth*.5,j+1));d+=depth;
   }
   rows.push(at(d+.039,ds.length));
   check('HillFlight'+k+'/'+lane,rows);
  }
 }
 const [x,y,angle]=a.center,c=Math.cos(angle),s=Math.sin(angle);
 for(const [u,v] of a.rails){
  if(base.valid(x+u*c-v*s,y+u*s+v*c))throw new Error('Missing pavilion post '+[u,v]);
 }
}
if(scene.metadata.westmarket){
 const a=scene.metadata.westmarket,c=Math.cos(a.angle),s=Math.sin(a.angle);
 for(const v of [-.307,0,.307]){
  const at=(u,k)=>[a.x+c*u-s*v,a.y+s*u+c*v,a.floor+1.66-a.rise*k];
  const rows=[at(-.298,0),at(-.091,0)];
  for(let j=1;j<=a.risers;j++)rows.push(at(a.step*(j-.5),j));
  check('WestShop/'+v,rows);
 }
}
if(scene.metadata.bend_steps){
 const [x,y,z,c,s,w,t,d,n,end]=scene.metadata.bend_steps;
 for(const side of [-.34,0,.34]){
  const at=(a,k)=>[x+a*c-s*w*side,y+a*s+c*w*side,z+d*k+1.66];
  const rows=[at(-.102,0)];
  for(let j=1;j<=n;j++)rows.push(at(t*(j-.5),j));
  rows.push(at(end-.66,n));
  check('BendUp/'+side,rows);
  check('BendDown/'+side,rows.reverse());
  if(base.valid(...at(end+.119,n).slice(0,2)))throw new Error('Bend terrace open into hillside');
 }
}
if(scene.metadata.twin){
 const a=scene.metadata.twin,[x,y]=a.origin,c=Math.cos(a.angle),s=Math.sin(a.angle);
 function point(u,v,z){return [x+c*u-s*v,y+s*u+c*v,z+1.66];}
 function treads(tag,p,at){
  const [,,z,n,,d,r]=p;
  const rows=[at(-.098,z)];
  for(let j=1;j<=n;j++)rows.push(at(d*(j-.5),z+j*r));
  check(tag,rows);
 }
 for(const lane of [-.48,0,.48]){
  for(const [k,f] of [a.low,a.main,a.inner].entries())
   treads('TwinFlight'+k+'/'+lane,f,(d,z)=>point(f[0]+lane*f[4]*.5,f[1]+d,z));
  for(const [k,f] of a.east.entries())
   treads('ShopFlight'+k+'/'+lane,f,(d,z)=>[f[0]+lane*f[4]*.5,f[1]-d,z+1.66]);
  for(const sign of [-1,1]){
   const [n,d,r]=a.turns;
   treads('TwinCross'+sign+'/'+lane,[0,0,a.mid,n,0,d,r],
     (u,z)=>point((u+a.turn_x)*sign,a.turn_y+a.return_width*(1+lane)*.5,z));
   const [u,v]=a.corner,b=a.width*(1+lane)*.5;
   treads('TwinDiagonal'+sign+'/'+lane,a.main,
     (d,z)=>point((u+(b-d)*Math.SQRT1_2)*sign,v+(b+d)*Math.SQRT1_2,z));
  }
 }
 for(const side of [-1,1]){
  if(a.garden){
   const q=a.garden;
   // At the same plan position the lower corridor has a ceiling
   // and a different floor from the return above it.
   const top=a.turn_y+a.return_width*.5;
   for(const offset of [-.242,0,.242]){
    const u=(q.lane+offset)*side;
    const xy=point(u,top,0).slice(0,2);
    const z1=base.height(...xy,a.deck),z2=base.height(...xy,a.mid);
    if(Math.abs(z1-a.deck)>.002||z2-z1<2.62||!base.valid(...xy,z1)||!base.valid(...xy,z2))
     throw new Error('Check stacked floor levels '+[u,top,z1,z2]);
    const line=[10.013,12.88,15.132,17.583,top,20.912,22.125].map(v=>point(u,v,a.deck));
    check('GardenIn/'+u,line);
    check('GardenOut/'+u,line.slice().reverse());
   }
   for(let step=0;step<180;step++){
    const phi=Math.PI*step/180;
    for(const [r,open] of [[q.inner+.125,false],[q.inner+.359,true]]){
     const [e,n]=point(q.x+side*r*Math.cos(phi),q.y+r*Math.sin(phi),0);
     if(base.valid(e,n,a.deck)!==open)throw new Error('Check planting bed '+[e,n,r]);
    }
   }
  }
  for(const [u,v] of [[a.main[4]*.5+.52,a.main[1]+.96],[a.turn_x+.236,a.turn_y+.022]]){
   const [e,n]=point(u*side,v,0);
   if(base.valid(e,n))throw new Error('Missing stairbed or corridor barrier '+[side,u,v]);
  }
 }
}
if(scene.metadata.atelier){
 const a=scene.metadata.atelier;
 const eye=(x,y,z)=>[x,y,a.z+z+1.66];
 if(a.salon){
  const [toe,y,step,rise,top]=a.salon;
  for(const offset of [-.46,0,.46]){
   const t=(x,k)=>[toe+x,y+offset,top+(k-3)*rise+1.66];
   check('ArtThreshold/'+offset,[t(-.49,0),t(-.16,0),t(step*.5,1),t(step*1.5,2),
                                  t(step*2.5,3),t(1.11,3),t(1.34,3)]);
  }
 }
 for(const offset of [-.411,0,.411]){
  const rows=[eye(a.x0+offset,a.foot-.47,0)];
  for(let k=0;k<5;k++)rows.push(eye(a.x0+offset,a.foot+(k+.46)*a.step,a.deck*(k+1)/5));
  rows.push(eye(a.x0+offset,a.moon,a.deck),eye(a.x0+offset,a.moon+2.91,a.deck));
  check('ArtStair/'+offset,rows);
  check('ArtSlope/'+offset,[eye(a.end+1,a.ramp+offset,a.sill),eye(a.end,a.ramp+offset,a.sill),
          eye(a.start,a.ramp+offset,a.deck),eye(a.x0,a.ramp+offset,a.deck)]);
 }
 for(const offset of [-.951,0,.951]){
  const span=(q,u,z)=>eye(a.x+q*(a.toe-u),a.y+offset,z);
  const steps=q=>[span(q,-.42,.02),...[0,1,2].map(k=>span(q,(k+.5)*a.tread,(k+1)*.125))];
  check('ArtGallery/'+offset,[...steps(1),...steps(-1).reverse()]);
 }
 for(const [x,y] of [[a.x0+1.07,a.moon-.33],[a.x0-1.21,a.moon-.33],
      [a.start+3,a.ramp-a.half],[a.end-2,a.ramp+a.half],[a.x0+2.343,-373],
      [a.x+3.441,a.y+1.637],[a.x-3.441,a.y-1.637]]){
  if(base.valid(x,y))throw new Error('Missing art barrier '+[x,y]);
 }
}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(report.paths.length,'paths',report.samples,'positions',report.issues.length,'issues');
if(report.issues.length)process.exitCode=1;
