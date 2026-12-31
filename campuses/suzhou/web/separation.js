// A seated marker's torso cylinder can extend beyond its actual back.
// Require a separating plane for the complete, uncut candidate triangle
// and every vertex in the complete seated mesh, with 2 mm to spare.
// No exception by place, object name, material or seat type.
function clearBehind(test,T){
  const {seat,x,y,a,scale,rear}=test;
  if(!(seat>0&&scale>0&&rear<0)||T.length!==3)return null;
  const c=Math.cos(a),s=Math.sin(a);
  const gap=rear*scale-Math.max(...T.map(([u,v])=>(u-x)*c+(v-y)*s));
  return Number.isFinite(gap)&&gap>.002?gap:null;
}
if(typeof module!=='undefined')module.exports={clearBehind};
