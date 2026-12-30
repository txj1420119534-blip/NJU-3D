// Verify a re-indexed draw against the exact packed positions and triangle
// stream. No GPU is needed for this inventory. Browser tests render the page.
const {readFileSync,writeFileSync}=require('node:fs');
const {join}=require('node:path');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const {ok,equal}=require('node:assert/strict');
const file=readFileSync(process.argv[2]);
function block(name){
  const start=file.indexOf('<script id="'+name+'" ');
  ok(start>=0);
  return file.toString('utf8',file.indexOf('>',start)+1,file.indexOf('</script>',start));
}
const meta=JSON.parse(block('data'));
const payload=gunzipSync(Buffer.from(block('buffer'),'base64'));
equal(payload.length,meta.bytes);
const raw=payload.buffer.slice(payload.byteOffset,payload.byteOffset+payload.length);
const scripts=['reflection.js','sectors.js','draw.js'].map(k=>readFileSync(join(__dirname,k),'utf8')).join('\n');
const {bindPart,selectMesh,frameBasis,streetRanges,streetSectors,streetFrustum}=
  new Function(scripts+'\nreturn {bindPart,selectMesh,frameBasis,streetRanges,streetSectors,streetFrustum};')();
const gl=new Proxy({},{get:()=>()=>{}});
const groups=meta.parts.map(p=>bindPart(gl,p,raw));
const sha=x=>createHash('sha256').update(x).digest('hex');
const log={model:meta.model,js:sha(scripts),stream:sha(payload),groups:0,bins:0,triangles:0,bytes:0,
  levels:[0,0,0,0,0,0],views:[]};
for(const g of groups){
  const {p,ids,vertices:v,transforms:h}=g;
  const s=streetSectors(p,ids,v,h);
  if(!s)continue;
  equal(p.instances,1);
  const {ordered,cells}=s,levels=p.slices[0][1];
  equal(ordered.length,levels[0]);
  log.groups++;log.bins+=cells.length;log.bytes+=ordered.byteLength;
  // Find the source of every ordered triangle by matching all three
  // vertex IDs. Remove each match exactly once, also for duplicate faces.
  const head=new Int32Array(p.n).fill(-1),next=new Int32Array(levels[0]/3);
  for(let i=levels[0]-3;i>=0;i-=3){
    next[i/3]=head[ids[i]];head[ids[i]]=i;
  }
  const [x,y,z,u,w]=h,scale=Math.hypot(u,w);
  const counts=levels.map(()=>0);
  let base=0;
  for(const c of cells){
    equal(c.offset,ids.byteLength+base*p.idx);
    const size=c.sizes[0];
    let last=-1;
    for(let q=0;q<size;q+=3){
      const i=base+q,a=ordered[i];
      let prev=-1,j=head[a];
      while(j>=0&&(ordered[i+1]!==ids[j+1]||ordered[i+2]!==ids[j+2])){
        prev=j;j=next[j/3];
      }
      if(j<=last)throw Error('Index or order mismatch '+p.key);
      last=j;
      if(prev<0)head[a]=next[j/3];else next[prev/3]=next[j/3];
      for(let k=0;k<levels.length;k++){
        if((j<levels[k])!==(q<c.sizes[k]))throw Error('Band mismatch '+p.key);
        if(q<c.sizes[k])counts[k]+=3;
      }
      for(let k=0;k<3;k++){
        const m=4*ordered[i+k],a=v[m],b=v[m+1];
        if(!(Math.abs(x+u*a-w*b-c.x)<=c.dx&&Math.abs(y+w*a+u*b-c.y)<=c.dy&&
             Math.abs(z+scale*v[m+2]-c.z)<=c.dz))throw Error('Bad bounds '+p.key);
      }
    }
    base+=size;
  }
  for(let k=0;k<levels.length;k++){equal(counts[k],levels[k]);log.levels[k]+=counts[k]/3;}
  equal(base,levels[0]);ok(head.every(x=>x===-1));
  log.triangles+=base/3;
  s.ordered=null;g.sectors=s;
}
for(const [W,H] of [[1152,720],[390,813]]){
  const displayWidth=Math.round(W*Math.min(1,Math.sqrt(578000/(W*H))));
  const pixels=Math.round(displayWidth*.57);
  const rows=[];
  for(let id=1;id<=59;id++){
    const name='At'+String(id).padStart(2,'0'),camera=meta.cameras[name];
    const view=frameBasis(camera,W/H);
    view.displayWidth=displayWidth;
    const planes=streetFrustum(view.mat);
    let before=0,after=0,split=0;
    for(const g of groups){
      if(!selectMesh(g,camera,view,pixels,false,true))continue;
      const [a,b]=g.p.slices;
      const draw=(a[1][g.level]+b[1][g.level])*g.number/3;
      before+=draw;after+=draw;
      if(g.sectors&&streetRanges(g,planes,view,pixels)){
        after-=(a[1][g.level]-g.sectors.total)/3;
        split++;
      }
    }
    ok(after>0&&after<=before);
    rows.push({name,before,after,split});
  }
  const sum=k=>rows.reduce((s,r)=>s+r[k],0);
  const summary={W,H,displayWidth,pixels,before:sum('before'),after:sum('after')};
  summary.saving=+(1-summary.after/summary.before).toFixed(5);
  ok(summary.saving>.15);
  console.log(summary);
  log.views.push({...summary,rows});
}
console.log('verified',log.groups,log.bins,log.triangles,log.bytes,log.levels);
writeFileSync(process.argv[3],JSON.stringify(log)+'\n',{flag:'wx'});
