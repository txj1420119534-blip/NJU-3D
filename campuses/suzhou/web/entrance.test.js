// Verify the two reading buildings on the packaged offline page. Travel via
// the same menu, playback controls, section stops and fragment parser.
module.exports=async({mobile,page,log,sample,check,factor=1})=>{
  const hit=q=>mobile?page.tap(q):page.click(q);
  const planner=async()=>{await hit('#places');await hit('#guideTab');};
  const state=()=>page.evaluate(()=>{
    const t=guide.trip;
    return {active:guide.active,inside:guide.indoor.active,running:guide.running,
      key:t.spec.key,error:t.error,done:t.done,rate:guide.multiple,free:surface.stepFree,
      title:$('title').textContent,rides:t.rides,eye:camera.eye,step:t.count,
      walk:t.travelled,gl:renderer.gl.getError(),job:!!lifts.job,
      metres:t.spec.metres,
      position:$('pos').textContent,visible:!$('mapBox').hidden};
  });
  const start=await state();
  check(start.key==='bridge'&&start.inside&&start.active&&start.free&&!start.running,'initial bridge');
  if(!start.visible)await hit('#toggleMap');
  await sample('bridge');
  const initialMap=await state();
  check(initialMap.visible&&initialMap.position==='无台阶 · 余 '+Math.ceil(initialMap.metres)+' m',
    'mislabelled level walk');
  await hit('#walkEnd');
  check(!(await state()).free,'restore default');
  log.plans=await page.evaluate(()=>{
    const plans=[],{plan}=guide.indoor;
    const keys=['bridge','highhall','canopy','upper','spiral','folds','return'];
    for(const k of keys){
      if(catalogueDestination('#indoor/'+k,meta)?.key!==k)throw Error('missing link '+k);
      const t=meta.indoor.find(p=>p.key===k);
      const {building,profile,route,levels}=t;
      if(t.events.length||profile.length!==route.length)throw Error('bad itinerary '+k);
      const slices=plan.doc.buildings[building];
      const order=[],parts=[];
      for(const z of profile){
        const current=plan.nearest(t,z);
        const {ink,base}=plan.paths(current);
        if(!ink||!base||!current.lines.length||!current.fill.length)throw Error('empty '+building);
        const f=slices.indexOf(current)+1;
        if(order.at(-1)!==f){
          order.push(f);
          parts.push([current.label,current.z,current.lines.length/4,current.fill.length]);
        }
      }
      if(order.join()!=levels.join())throw Error('bad floor order '+k);
      plans.push({k,building,stairs:t.stairs,order,parts,metres:t.metres});
    }
    return plans;
  });
  log.points=await page.evaluate(()=>{
    const a=meta.studies.filter(t=>['tianshu','wenzheng'].includes(t.key));
    return a.flatMap(t=>t.landings.map(p=>{
      const check=study.probe(p);
      return {building:t.key,name:p.title,ref:p.ref,xyz:p.xyz,eye:check?.eye,floor:check?.site?.key};
    }));
  });
  console.log('entrance points',JSON.stringify(log.points));
  check(log.points.length===10&&log.points.every(p=>p.eye&&Math.abs(p.eye[2]-1.63-p.xyz[2])<.065),
    'wrong landing or blocked point');
  await hit('#help');await hit('#stepFree');await hit('#close');
  check((await state()).free,'manual step-free mode');
  await planner();
  for(const row of log.plans){
    await page.selectOption('#walkKind',row.k);
    check(await page.isDisabled('#goWalk')===row.stairs,'mode lock '+row.k);
    const estimate=await page.innerText('#walkEstimate');
    check(estimate.includes(row.stairs?'退出无台阶':'无台阶'),estimate);
  }
  await sample('lock');
  await page.selectOption('#walkKind','upper');await hit('#goWalk');
  await page.waitForFunction(()=>guide.trip?.spec.key==='upper'&&guide.trip.travelled>.3);
  await hit('#walkEnd');
  const received=await state();
  check(received.free&&!received.active&&!received.job&&!received.error,'lost step-free preference');
  await hit('#help');await hit('#stepFree');await hit('#close');
  check(!(await state()).free,'ordinary mode');
  await planner();
  const key=mobile?'folds':'return';
  await page.selectOption('#walkKind',key);
  check(!(await page.isDisabled('#goWalk')),'unexpected stair lock');
  await sample('stairs');
  await hit('#goWalk');
  if(!(await state()).visible)await hit('#toggleMap');
  for(let i=0;i<3;i++)await hit('#pace');
  await page.waitForFunction(z=>guide.trip.eye[2]>=z&&!guide.trip.error,mobile?12.51:6.24,
                             {timeout:660000*factor});
  await hit('#walkPlay');
  const middle=await state();
  check(middle.active&&middle.inside&&!middle.running&&!middle.free&&!middle.job&&
        middle.key===key&&middle.rate===8&&!middle.error,'stairs pause');
  await sample('upstairs');
  check(middle.visible&&/^需走楼梯 · 余 [0-9]+ m$/.test(middle.position),'mislabelled stairs');
  check((await state()).step===middle.step,'advanced during pause');
  await hit('#walkPlay');
  await page.waitForFunction(()=>!guide.active,undefined,{timeout:1200000*factor});
  const stop=await state();
  check(stop.done&&!stop.error&&!stop.job&&!stop.free&&!stop.rides&&!stop.gl&&
        Math.abs(stop.eye[2]-1.63-(mobile?.018:.038))<.001,'stair arrival');
  await sample('downstairs');
  log.entry={start,initialMap,received,middle,stop};
  // Transfer a real section choice into a walking position in each building.
  for(const [asset,storey,count] of [['wenzheng',2,1],['tianshu',2,3]]){
    await hit('#inspectAsset');
    await page.selectOption('#assetSelect',asset);
    await hit('[data-cut=plan]');
    await hit('#studyQuick button:text-is("'+storey+' 层")');
    const keys=await page.evaluate(()=>study.landings.map(x=>x.xyz));
    check(keys.length===count,'pins '+asset);
    await sample('cut-'+asset);
    await page.selectOption('#studyLand','0');
    const arrive=await page.evaluate(()=>({mode,eye:camera.eye,active:study.active}));
    const [x,y,z]=keys[0];
    check(!arrive.active&&arrive.mode==='walk'&&Math.hypot(arrive.eye[0]-x,arrive.eye[1]-y)<.001&&
          Math.abs(arrive.eye[2]-z-1.63)<.065,'section entrance '+asset);
    await sample('walk-'+asset);
  }
};
