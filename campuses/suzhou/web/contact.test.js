// Run from any directory with node. No browser or bundled model required.
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const probe=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'walk.js'),'utf8')+'\nbodyHit');

// A path through a full-height glass pane. The test cylinder is well
// inside the face and its two caps do not touch the original triangle edges.
const glass=[[3.216,23.51,.048],[20.349,23.51,4.646],[3.216,23.51,4.646]];
assert.equal(probe(glass,4,23.52,.364,1.753,.18),true);
assert.equal(probe(glass,4,23.81,.364,1.753,.18),false);
assert.equal(probe(glass,4,23.81,.082,1.753,.385),true);
assert.equal(probe(glass,4,23.52,4.71,6.34,.18),false);
assert.equal(probe([[-12,-8,-1],[8,-8,1],[0,16,2]],0,0,-3,5,.18),true);
assert.equal(probe([[0,0,2.9],[0,-4,2.9],[0,4,2.9]],0,0,0,2,.18),false);

// Independent polygon clipping followed by a ray-crossing test and
// distance to the resulting polygon. Used as an oracle for the fast path.
function clip(poly,level,side){
  const out=[];
  for(let i=0;i<poly.length;i++){
    const a=poly[i],b=poly[(i+1)%poly.length];
    const keep=(a[2]-level)*side>=0;
    if(keep)out.push(a);
    if(keep!==((b[2]-level)*side>=0)){
      const w=(level-a[2])/(b[2]-a[2]);
      out.push(a.map((v,j)=>(1-w)*v+w*b[j]));
    }
  }
  return out;
}
function reference(triangle,x,y,base,top,radius){
  const polygon=clip(clip(triangle,base,1),top,-1);
  let inside=false;
  for(let i=0;i<polygon.length;i++){
    const [ax,ay]=polygon[i],[bx,by]=polygon[(i+1)%polygon.length];
    if((ay>y)!==(by>y)&&x<ax+(bx-ax)*(y-ay)/(by-ay))inside=!inside;
    const dx=bx-ax,dy=by-ay;
    const length=Math.hypot(dx,dy);
    let d=Math.min(Math.hypot(ax-x,ay-y),Math.hypot(bx-x,by-y));
    if(length&&(x-ax)*dx+(y-ay)*dy>=0&&(x-bx)*dx+(y-by)*dy<=0)
      d=Math.abs(dx*(y-ay)-dy*(x-ax))/length;
    if(d<radius)return true;
  }
  return inside;
}
let seed=20261229,hit=0;
function sample(r){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  return r*(seed/2147483648-1);
}
for(let n=0;n<24000;n++){
  const face=Array.from({length:3},()=>[sample(7),sample(4),sample(6)]);
  if(n%4===0)for(const v of face)v[1]=0;
  if(n%5===0)face[1][2]=face[0][2];
  const base=sample(2);
  const q=[face,sample(3),sample(n%4===0?.5:2),base,base+1.531,n%2?.18:.385];
  const expected=reference(...q);
  assert.equal(probe(...q),expected,'mismatch '+JSON.stringify(q));
  assert.equal(probe([...face].reverse(),...q.slice(1)),expected);
  if(expected)hit++;
}
assert.ok(hit>2000&&hit<18000);
console.log(JSON.stringify({cases:24000,orientations:2,intersections:hit}));

// Compare the ordered candidates against a full bounds scan, including
// points exactly on grid boundaries and walls overlapping adjacent cells.
const Grid=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'walk.js'),'utf8')+'\nContactGrid');
let tests=0,pairs=0;
for(const [pad,tolerance] of [[.00003,.00002],[.386,.18],[.386,.385]]){
  const x=-680.1,y=305.1;
  const index=new Grid(x,y,pad);
  const items=Array.from({length:1200},(_,i)=>{
    const a=x+(i%5?sample(6):i%9-4), b=y+(i%7?sample(6):i%8-4);
    return {i,minX:a,minY:b,maxX:a+Math.abs(sample(i%10?1:24)),maxY:b+Math.abs(sample(i%9?.8:18))};
  });
  items.forEach(q=>index.push(q));
  for(let j=0;j<648;j++){
    const u=x+(j%5?sample(4.2):j%9-4),v=y+(j%6?sample(4.2):j%8-4);
    const near=q=>u>=q.minX-tolerance&&u<=q.maxX+tolerance&&v>=q.minY-tolerance&&v<=q.maxY+tolerance;
    const found=Array.from(index.at(u,v)).filter(near);
    assert.deepEqual(found,items.filter(near));
    tests++;pairs+=found.length;
  }
}
console.log(JSON.stringify({grid:tests,ordered_hits:pairs}));
