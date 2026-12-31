// Validate real gestures, navigation handover and the model-bound trip.
module.exports=async({mobile,page,log,sample,check,factor=1})=>{
  const hit=q=>mobile?page.tap(q):page.click(q);
  const state=()=>page.evaluate(()=>({
    playing,mode,selected:selected?.id,active:guide.active,running:guide.running,
    ids:guide.plan.ids,metres:guide.trip.travelled,eye:camera.eye,
    error:guide.trip.error,pace:guide.multiple,normal:!$('player').hidden
  }));
  const choose=async(a,b)=>{
    await page.selectOption('#walkFrom',String(a));
    await page.selectOption('#walkTo',String(b));
  };
  log.control=await page.evaluate(()=>{
    let count=0;
    for(const a of meta.marks){
      for(const b of meta.marks){
        const d=catalogueDestination('#journey/'+number(a.id)+'/'+number(b.id),meta);
        if(a===b){if(d!==null)throw Error('identical endpoints');continue;}
        const r=guide.paths.route(a.id,b.id);
        if(!r||d.kind!=='journey'||d.a!==a.id||d.b!==b.id)throw Error('missing route');
        count++;
      }
    }
    for(const invalid of ['#journey/01/00','#journey/08/60','#journey/08/09/10',
        '#journey/8/06','#journey/%31/03','#journey/51/57?x=1']){
      if(catalogueDestination(invalid,meta)!==null)throw Error(invalid);
    }
    return {count,id:meta.guide.model,links:meta.guide.edges.length};
  });
  check(log.control.count===3422,'incomplete journeys');
  const a=await state();
  check(a.active&&!a.running&&a.mode==='walk'&&a.ids[0]===8&&a.ids.at(-1)===44&&!a.metres,'initial trip');
  await sample('start');
  if(mobile)await hit('#toggleMap');
  await hit('#pace');await hit('#pace');await hit('#pace');
  await hit('#walkPlay');
  await page.waitForFunction(()=>guide.trip.travelled>1);
  if(mobile)await hit('#walkPlay');
  else await page.keyboard.press('Space');
  const q=await state();
  check(!q.running&&q.active&&q.metres>1&&q.metres<300&&!q.error&&q.pace===8,'pause');
  await sample('paused');
  log.gl=await page.evaluate(()=>({
    error:renderer.gl.getError(),soft:renderer.soft,batch:!!renderer.batch,
    split:renderer.groups.filter(g=>g.sectors).length
  }));
  check(!log.gl.error&&(!log.gl.soft||log.gl.split>0),'WebGL error during motion');
  check((await state()).metres===q.metres,'pause shifted');
  if(mobile)await hit('#walkEnd');
  else{
    await page.keyboard.down('w');await page.waitForFunction(()=>!guide.active);await page.keyboard.up('w');
  }
  const z=await state();
  check(!z.active&&z.normal&&z.mode==='walk','resume free walk');
  await hit('#places');await hit('#guideTab');
  await choose(8,4);
  await sample('planner');
  await hit('#reverseWalk');
  check(await page.evaluate(()=>$('walkFrom').value==='4'&&$('walkTo').value==='8'),'reverse');
  await choose(4,4);check(await page.isDisabled('#goWalk'),'same endpoints');
  await choose(24,43);await hit('#goWalk');
  const startTime=Date.now();
  try{
    await page.waitForFunction(()=>!guide.active,undefined,{timeout:115000*factor});
  }catch(error){
    console.error('unfinished walk',await state());throw error;
  }
  const done=await state();
  done.seconds=(Date.now()-startTime)*.001;
  console.log('short walk',done.metres,done.seconds);
  check(!done.running&&done.normal&&done.mode==='walk'&&done.selected===43&&!done.error,'arrival');
  check(await page.evaluate(()=>V.norm(V.sub(camera.eye,meta.cameras.At43.eye))<.001),'end drift');
  check(await page.evaluate(()=>{
    const target=meta.cameras.At43;
    return V.dot(V.unit(V.sub(camera.target,camera.eye)),V.unit(V.sub(target.target,target.eye)))>.999999
      &&Math.abs(camera.lens-target.lens)<.0001;
  }),'door not in view');
  await sample('arrived');
  await hit('#help');await hit('#stepFree');await hit('#close');
  await hit('#places');await hit('#guideTab');
  check(await page.isDisabled('#goWalk'),'incompatible with level-access mode');
  await hit('#close');await hit('#help');await hit('#stepFree');await hit('#close');
  await page.evaluate(()=>{location.hash='#journey/14/39';});
  await page.waitForFunction(()=>guide.active&&guide.plan.ids[0]===14&&!guide.running);
  const deck=await state();
  check(await page.evaluate(()=>V.norm(V.sub(camera.eye,meta.cameras.At14.eye))>9&&
    V.norm(V.sub(camera.eye,meta.guide.stops[14]))<.001),'alternate deck');
  await sample('deck');
  await page.evaluate(()=>{location.hash='#view/At14';});
  await page.waitForFunction(()=>!guide.active&&selected?.id===14);
  check(await page.evaluate(()=>V.norm(V.sub(camera.eye,meta.cameras.At14.eye))<.001),'original photo point');
  await hit('#places');await hit('#cameraTab');
  check(await page.isVisible('#search')&&!await page.isVisible('#planner'),'reset drawer');
  await hit('#close');
  log.journey={initial:a,paused:q,release:z,arrival:done,deck};
};
