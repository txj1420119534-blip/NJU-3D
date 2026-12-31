// The walk cylinder keeps flagging these triangles. Prove which full
// triangles are actually behind every vertex and retain all other hits.
const {strict:assert}=require('node:assert');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {clearBehind}=require('./separation');
const hit=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'walk.js'),'utf8')+'\nbodyHit');
let count=0;
for(const a of [0,Math.PI/2,Math.PI,2.1266389,5.2682314]){
  for(const scale of [.84,1.,1.17]){
    const x=-76.766129,y=39.702633,z=.031;
    const test={x,y,a,scale,rear:-.13,seat:.5};
    const cv=([u,v,w])=>[x+scale*(u*Math.cos(a)-v*Math.sin(a)),
      y+scale*(u*Math.sin(a)+v*Math.cos(a)),z+w*scale];
    const make=(u,v=u)=>[[u,-.225,.528],[u,.225,.88],[v,-.225,.88]].map(cv);
    const T=make(-.1345);
    const alert=tri=>assert(hit(tri,x,y,z+.68*scale,z+1.39*scale,.138*scale));
    alert(T);
    assert(Math.abs(clearBehind(test,T)-.0045*scale)<1e-10);
    for(const tri of [make(-.13),make(-.129),make(-.1345,-.099),make(.02),make(-.131)]){
      alert(tri);
      assert.equal(clearBehind(test,tri),null);
    }
    assert.equal(clearBehind({...test,rear:-.14},T),null);
    assert.equal(clearBehind({...test,seat:0},T),null);
    assert.equal(clearBehind(test,[[NaN,0,0],...T.slice(1)]),null);
    count++;
  }
}
console.log(count,'orientations and scales, 6 cylinder hits each');
