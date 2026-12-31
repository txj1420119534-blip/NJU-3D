// Observe the browser's animation frames passively. In particular the
// direction indicator must become visible *during* a live call and ride.
// No simulation time, pose, or keyboard state is written by this probe.
module.exports=async function observe(page){
  await page.evaluate(()=>{
    const data={rides:[],frames:0,walking:0,maximumMs:0,stepMs:0};
    let previous=null,now=-1,position=camera.eye.slice(),row=null,running=true;
    function read(t){
      if(!running)return;
      data.frames++;
      if(now>=0)data.maximumMs=Math.max(data.maximumMs,t-now);
      now=t;
      const j=lifts.job;
      if(j&&j!==previous){
        row={key:j.car.spec.key,from:j.from,to:j.to,passenger:j.passenger,
             stages:[],direction:[],heights:[],frames:0,retained:0};
        data.rides.push(row);
      }
      if(j){
        const time=j.presented||0;
        data.stepMs=Math.max(data.stepMs,time-(row.presented||0));
        row.presented=time;
        const sign=j.car.display?.direction;
        if(j.phase!==row.stages.at(-1)){
          row.stages.push(j.phase);row.heights.push(camera.eye[2]);
        }
        if(sign!==undefined&&!row.direction.includes(sign))row.direction.push(sign);
        row.frames++;
        if(renderer.retained)row.retained++;
      }else if(Math.hypot(position[0]-camera.eye[0],position[1]-camera.eye[1])>1e-5){
        data.walking++;
      }
      previous=j;
      position=camera.eye.slice();
      requestAnimationFrame(read);
    }
    globalThis.finishRideProbe=()=>{running=false;return data;};
    requestAnimationFrame(read);
  });
  return ()=>page.evaluate(()=>globalThis.finishRideProbe());
};

module.exports.verify=function(data,report,check){
  const ids=report?[false,true,true]:[true,false];
  check(data.rides.length===ids.length&&data.stepMs<=540.001&&data.walking>0,'live ride trace');
  for(const [i,v] of data.rides.entries()){
    const sign=Math.sign(v.to-v.from);
    check(v.passenger===ids[i]&&v.frames>=3,'live ride order');
    check(!v.passenger||!v.retained,'passenger image reused');
    check(v.stages.join(' ')===(sign>0?'关门 上行 开门':'关门 下行 开门'),'door sequence');
    check(v.direction.includes(sign),'live indicator');
    const delta=v.heights[2]-v.heights[0];
    const target=v.passenger?v.to-v.from:0;
    check(Math.abs(delta-target)<.001,'passenger displacement');
  }
};
