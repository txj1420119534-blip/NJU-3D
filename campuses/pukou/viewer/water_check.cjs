// Numerical checks independent of WebGL. Use the same functions as the guide.
'use strict';
const {product,view,projection,reflectedClip,mirrorWeight,waterCoverage}=require('./view.js');
const assert=require('node:assert/strict');
function project(m,pt){
 const v=[...pt,1];
 return v.map((_,i)=>v.reduce((sum,x,j)=>sum+x*m[4*j+i],0));
}
function unit(v){return v.map(x=>x/Math.hypot(...v));}
const result={views:0,points:0,depthChecks:0,screenError:0,masks:0};
for(const level of [-6.12,1.12]){
 const [x,y]=level>0?[-733.,112.]:[-91.,-352.];
 const ring=[[x-25,y-23],[x+25,y-23],[x+25,y+23],[x-25,y+23]];
 const pool={origin:[x-25,y-23,level-.317],span:[50,46,.317],rings:[ring]};
 for(const ratio of [16/9,1,9/16])for(const f of [18,29.4,43]){
  const proj=projection(ratio,f,.094,11700);
  const eye=[x,y-38,level+2.3],forward=unit([0,38,-2.3]);
  const clip=product(proj,view(eye,forward));
  const bounds=waterCoverage([ring],level,clip);
  assert(bounds>.01&&bounds<=1);
  assert(mirrorWeight(pool,eye,clip)>.2);
  // Reversing winding doesn't change area. Two adjoining ponds sharing
  // one water level must not be counted as one bounding rectangle.
  const halves=[[[x-25,y-23],[x,y-23],[x,y+23],[x-25,y+23]],
                [[x+25,y-23],[x,y-23],[x,y+23],[x+25,y+23]]];
  assert(Math.abs(waterCoverage(halves,level,clip)-bounds)<1.e-9);
  for(const [p,v] of [[eye,[0,-1,0]],[[x,y,level+64],[0,0,-1]],
                      [[x,y,level-.25],[0,1,0]],[[x,y-164,level+5],[0,1,0]]]){
   assert.equal(mirrorWeight(pool,p,product(proj,view(p,v))),0);
  }
  const down=product(proj,view([x,y,level+5],[0,0,-1]));
  assert(Math.abs(waterCoverage([ring],level,down)-1)<1.e-9);
  result.masks+=8;
  for(const height of [.41,1.64,8.92,36.])for(const az of [.3,.994,2.568,3.31,4.812]){
   const eye=[x+Math.cos(az)*31,y+Math.sin(az)*31,level+height];
   const d=unit([x-eye[0],y-eye[1],level-eye[2]]);
   const c=product(proj,view(eye,d));
   const m=reflectedClip(c,level,d,18/(f*ratio));
   result.views++;
   for(const dx of [-5,-1.1,0,4.6])for(const dy of [-7,0,9]){
    const a=x+dx,b=y+dy;
    // Follow a reflected ray through a fixed pixel from the water
    // to 2.6 times its path length. Depth must increase continuously.
    let last=-1;
    for(const t of [.851,1,1.071,1.5,2.6]){
     const p=[eye[0]+t*(a-eye[0]),eye[1]+t*(b-eye[1]),level+height*(t-1)];
     const q=project(m,p);
     const orig=project(c,[p[0],p[1],2*level-p[2]]);
     const depth=q[2]/q[3];
     assert(q[3]>0);
     if(t<=1)assert(depth< -1);
     else {
      assert(depth>last);
      if(Math.max(Math.abs(q[0]),Math.abs(q[1]))<=q[3])assert(depth<=1);
      last=depth;
     }
     for(let i=0;i<2;i++){
      result.screenError=Math.max(result.screenError,Math.abs(q[i]/q[3]-orig[i]/orig[3]));
     }
     result.points++;
    }
    result.depthChecks++;
   }
  }
 }
}
assert(result.screenError<.00001);
console.log(JSON.stringify(result));
