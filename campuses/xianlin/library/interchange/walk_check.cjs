// Run with Node 22+ against a local Rooms.html. Read only its single data line.
// No browser, page execution, network access or third-party code is required.
'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {aisleGrid}=require('./aisles.js');

async function check(page){
  const match=fs.readFileSync(page,'utf8').match(/^const A=(\{.*\});$/m);
  assert(match,'Choose the floor atlas generated with --walk');
  const {walk,angle}=JSON.parse(match[1]);
  assert(walk&&angle===9.88&&walk.offset.length===3);
  const raw=Buffer.from(walk.rows,'base64');
  assert.equal(createHash('sha256').update(raw).digest('hex'),walk.sha256);
  assert.equal(walk.checks.treads,30);
  assert.equal(walk.checks.flights.length,16);
  const grid=aisleGrid(walk),stops=walk.stops;
  assert.equal(stops.length,17);
  // Ascend from the exterior to the hall, visit the other floors, and
  // return through the courtyard to the first tread. A higher landing
  // above the eye is never a shortcut to another floor.
  const order=[0,3,4,5,6,7,8,9,10,11,12,13,14,15,16,2,1,0];
  let metres=0,crossings=0,stopped=0,rise=0;
  for(let i=1;i<order.length;i++){
    const origin=grid.point(stops[order[i-1]].at),dest=stops[order[i]].at;
    const path=await grid.plan(origin,dest);
    let at=origin;
    for(const target of path.slice(1)){
      const a=at;
      const dx=target.x-a.x,dy=target.y-a.y;
      assert.equal(grid.trace(at,target.x,target.y)?.at,target.at);
      // Walk in increments shorter than half a cell, just as a slow
      // visitor might. Repeat the checks in the reverse direction.
      const steps=Math.ceil(Math.hypot(dx,dy)*3.19);
      for(let j=1;j<=steps;j++){
        const next=grid.trace(at,a.x+dx*j/steps,a.y+dy*j/steps);
        assert(next);
        assert.equal(grid.trace(next,at.x,at.y)?.at,at.at);
        const z=Math.abs(grid.metres(next)[2]-grid.metres(at)[2]);
        rise=Math.max(z,rise);
        assert(z<=walk.rise*.001+1e-6);
        if(next.at!==at.at){
          crossings++;
          for(const d of [-1,1,-walk.width,walk.width]){
            if(grid.link(next.at,d)<0)stopped++;
          }
        }
        metres+=Math.hypot(next.x-at.x,next.y-at.y)*grid.step;
        at=next;
      }
    }
    assert.equal(at.at,dest);
  }
  assert(stopped>0&&crossings>0&&rise>.15);
  console.log(JSON.stringify({reach:walk.reach,legs:order.length-1,metres,crossings,rise,stopped}));
}
check(process.argv[2]).catch(err=>{console.error(err);process.exitCode=1});
