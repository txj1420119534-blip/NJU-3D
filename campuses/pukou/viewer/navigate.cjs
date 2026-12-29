'use strict';
// Verify the actual local sandbox payload against its matching navigation code.
// Do not execute script blocks from an HTML file.
const fs=require('node:fs');
const crypto=require('node:crypto');
const path=require('node:path');
const {gunzipSync}=require('node:zlib');
const {grounds}=require('./view.js');

const [file,out]=process.argv.slice(2);
if(!file||!out)throw new Error("node navigate.cjs Guide.html report.json");
const html=fs.readFileSync(file,'utf8');
const source=fs.readFileSync(path.join(__dirname,'view.js'),'utf8');
if(!html.includes('<script>'+source+'</script>'))throw new Error("Repack after editing the viewer");
const start='<script id="data" type="application/octet-stream">';
const k=html.indexOf(start)+start.length;
const metadata=Buffer.from(html.slice(k,html.indexOf('</script>',k)),'base64');
const raw=gunzipSync(metadata,{maxOutputLength:512*1024*1024});
const size=raw.readUInt32LE(0);
const scene=JSON.parse(raw.toString('utf8',4,4+size));
const base=grounds(scene,raw.buffer,raw.byteOffset+((size+7)&~3));
const gap=.05;
const tolerance=.205; // Same envelope as the independent mesh support test.
const report={sha256:crypto.createHash('sha256').update(html).digest('hex'),
  tolerance_m:tolerance,interval_m:gap,samples:0,paths:[],issues:[]};

function check(key,rows){
 let max=0,invalid=0,n=0,near,first,levels=0,previous,step=0;
 function sample(x,y,z){
  const h=base.height(x,y);
  if(![x,y,h,z].every(Number.isFinite))throw new Error('Non-finite height at '+key);
  const dz=Math.abs(h+1.66-z);
  if(dz>max){near=[x,y,z,h+1.66];max=dz;}
  if(!base.valid(x,y)){invalid++;if(!first)first=[x,y,z];}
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
 if(invalid||max>tolerance||step>.215){
  report.issues.push(key);
  console.error(JSON.stringify(result));
 }
}
for(const {key,first,count} of scene.walking.shots){
 check(key,scene.walking.frames.slice(first,first+count));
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
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(report.paths.length,'paths',report.samples,'positions',report.issues.length,'issues');
if(report.issues.length)process.exitCode=1;
