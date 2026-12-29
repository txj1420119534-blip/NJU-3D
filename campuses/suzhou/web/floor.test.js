// Plane selection in a building with a cutout and two slabs above each other.
'use strict';
const vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const src=fs.readFileSync(path.join(__dirname,'reflection.js'),'utf8');
const {floorBelow,reflectedBasis}=vm.runInNewContext(src+'\n({floorBelow,reflectedBasis})');
const rectangle=(x,y,u,v)=>[[x,y,u,y,u,v],[x,y,u,v,x,v]];
const planes=[[9.52,rectangle(-3,-3,3,3)],
              [5.25,[...rectangle(0,0,10,2),...rectangle(0,2,2,10)]],
              [0,rectangle(-7,-8,11,11)]];
const below=(x,y,z)=>floorBelow({e:[x,y,z]},planes);
assert.equal(below(1,1,1.6),0);
assert.equal(below(1,1,6.88),5.25);
assert.equal(below(1,1,11.15),9.52);
assert.equal(below(2.01,2.01,6.88),null); // hole above the ground
assert.equal(below(1.99,2.01,6.88),5.25);
assert.equal(below(1.99,2.01,5.26),0);
assert.equal(below(10.01,8,6.88),null);
assert.equal(below(-8.2,-4,1.6),null);
assert.equal(below(0,0,-.1),null);

// In the original image every point in the plane projects to the same
// screen pixel as in the reflected view. Check a shifted view too.
const base={e:[.1,4.6,12.9],mat:new Float64Array([
  1,2,3,4, 5,6,7,8, 9,10,11,12, 13,14,15,16]),
  r:[1,0,.2],u:[.1,.6,.8],f:[0,.866,-.5]};
function project(m,x,y,z,j){
  return x*m[j]+y*m[j+4]+z*m[j+8]+m[j+12];
}
for(const z of [-.21,0,.108,9.52]){
  const r=reflectedBasis(base,z);
  for(let j=0;j<4;j++){
    assert(Math.abs(project(r.mat,4,-6,z,j)-project(base.mat,4,-6,z,j))<1e-10);
    assert(Math.abs(project(r.mat,2,3,z+3,j)-project(base.mat,2,3,z-3,j))<1e-10);
  }
  assert(Math.abs(r.e[2]+base.e[2]-2*z)<1e-10);
}
console.log('OK · 9 floor probes and 4 reflected views');
