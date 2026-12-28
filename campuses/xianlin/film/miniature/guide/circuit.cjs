// Run with Node 18+ against guide/library.py's output. No network/DOM.
'use strict';
const {readFileSync}=require('node:fs');
const {strict:assert}=require('node:assert');
const {createHash}=require('node:crypto');
const {aisleGrid}=require('../../../library/interchange/aisles.js');
global.aisleGrid=aisleGrid;
global.clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const {libraryWalk}=require('./inside.js');

async function check(file){
  const data=JSON.parse(readFileSync(file,'utf8'));
  assert.equal(createHash('sha256').update(Buffer.from(data.rows,'base64')).digest('hex'),data.sha256);
  assert.equal(data.stops.length,17);
  const lib=libraryWalk(data);
  const [gx,gy]=data.gate.world;
  const hall=lib.list.map(q=>lib.place(q));
  const gate={x:gx,y:gy};
  const levels=new Set();
  // Map taps must select the visible storey even where several floors
  // share the same plan. A camera smoothing operation must leave it intact.
  for(const p of hall){
    const k=lib.level(lib.ground(p.room));
    assert.equal(lib.pin(p.x,p.y,k).room.at,p.room.at);
    for(let j=0;j<data.levels.length;j++){
      const pick=lib.pin(p.x,p.y,j);
      if(pick)assert.equal(lib.level(lib.ground(pick.room)),j)
    }
  }
  assert.equal(lib.pin(420,360,0),null);
  let trips=0,distance=0,checks=0,max=0,offset=0,eyeStep=0;
  async function path(a,b){
    const {coords,legs}=await lib.join(a,b,[[gx,gy]],()=>false);
    assert(legs.length&&coords.length===legs.length+1);
    const error=(p,q)=>Math.hypot(p.x-q[0],p.y-q[1]);
    assert(error(a,coords[0])<.00001&&error(b,coords.at(-1))<.00001);
    let h=lib.ground(a.room||data.gate);
    lib.set(a.room);
    let previous=a.room?lib.steady():h;
    for(let i=0;i<legs.length;i++){
      const [x,y]=coords[i],[u,v]=coords[i+1];
      const d=Math.hypot(u-x,v-y);
      const leg=legs[i];
      const steps=Math.max(1,Math.ceil(d/.067));
      distance+=d;
      for(let j=1;j<=steps;j++){
        const e=x+(u-x)*j/steps,n=y+(v-y)*j/steps;
        const q=lib.next(e,n,h,leg);
        assert(q,'Unreachable step at '+e+','+n);
        lib.set(q);
        const z=lib.ground(q);
        assert.equal(lib.height(leg,e,n),z);
        const eye=lib.steady();
        offset=Math.max(offset,Math.abs(eye-z));
        eyeStep=Math.max(eyeStep,Math.abs(eye-previous));previous=eye;
        assert.equal(lib.ground(q),z);
        max=Math.max(max,Math.abs(z-h));h=z;checks++;
      }
    }
    assert.equal(lib.current.at,(b.room||data.gate).at);
    levels.add(lib.level(h));trips++
  }
  for(let i=0;i<hall.length;i++){
    await path(gate,hall[i]);
    await path(hall[i],hall[(i+5)%hall.length]);
    await path(hall[i],gate)
  }
  assert.equal(levels.size,5);assert(max<=.198001);
  assert(offset<=.104001&&eyeStep<max);
  console.log('Library corridors',{trips,levels:levels.size,checks,distance,max,offset,eyeStep});
}
check(process.argv[2]).catch(error=>{console.error(error);process.exitCode=1});
