// Retain the measured corners and principal point in a resizable viewer.
'use strict';
const vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const src=fs.readFileSync(path.join(__dirname,'draw.js'),'utf8');
const basis=vm.runInNewContext(src.slice(0,src.indexOf('function shaderPipeline'))+'\nframeBasis');
let trials=0;
for(const [w,h,f,cx,cy] of [[527,563,267.35462,254.6803,376.1483],
                            [546,563,251.989313,244.314767,464.827269],
                            [1080,742,546.20485,544.90658,560.21679],
                            [1014,796,561.60775,491.30163,700.03539]]){
  const cam={eye:[0,0,0],target:[0,1,0],lens:f*36/w,
             offset:[cx/w-.5,(cy-h/2)/w],gate:[w,h]};
  for(const [W,H] of [[w,h],[1152,720],[390,813],[2560,1080],[960,960]]){
    const {mat:m}=basis(cam,W/H);
    const scale=Math.min(W/w,H/h);
    for(const [u,v] of [[cx,cy],[0,0],[w,0],[0,h],[w,h]]){
      const x=(u-cx)/f,z=(cy-v)/f;
      const q=i=>m[i]*x+m[i+4]+m[i+8]*z+m[i+12];
      const X=(1+q(0)/q(3))*W/2,Y=(1-q(1)/q(3))*H/2;
      assert(Math.abs(X-W/2-(u-w/2)*scale)<.0002);
      assert(Math.abs(Y-H/2-(v-h/2)*scale)<.0002);
      trials++;
    }
  }
}
console.log(trials+' projected landmarks including shifts');
