// Use real input on the assembled page, including a pause in a moving lift.
module.exports=async({mobile,page,log,sample,check,factor=1})=>{
  const hit=q=>mobile?page.tap(q):page.click(q);
  const state=()=>page.evaluate(()=>({
    active:guide.active,running:guide.running,inside:guide.indoor.active,stepFree:surface.stepFree,
    key:guide.trip.spec?.key,title:$('title').textContent,part:guide.trip.part?.type,
    rides:guide.trip.rides,job:lifts.job?.phase,car:lifts.job?.car.spec.key,
    passenger:lifts.job?.passenger,eye:camera.eye,walk:guide.trip.travelled,
    error:guide.trip.error,gl:renderer.gl.getError(),at:lifts.cars.find(c=>c.spec.key==='west').at
  }));
  const begin=await state();
  check(begin.active&&!begin.running&&begin.inside&&begin.stepFree&&begin.key==='lift','did not enter');
  const links=await page.evaluate(()=>{
    const bad=['#indoor/other','#indoor/__proto__','#indoor/../lift','#indoor/lift?x=1','#indoor/%63ourts'];
    const size=meta.cutmap.buildings.tianshu?15:8;
    return meta.indoor.length===size&&meta.indoor.every(t=>catalogueDestination('#indoor/'+t.key,meta).key===t.key)
      &&bad.every(s=>!catalogueDestination(s,meta));
  });
  check(links,'programme links');
  log.sections=await page.evaluate(()=>{
    const {plan,legs}=guide.indoor;
    const floors=Object.entries(plan.doc.buildings).flatMap(([key,group])=>group.map(row=>{
      const nearest=plan.nearest(meta.indoor.find(s=>plan.key(s)===key),row.z);
      if(nearest!==row||!row.lines.length||row.lines.length%4)throw Error('invalid slice');
      const shape=plan.paths(row);
      if(!shape.ink||!shape.base)throw Error('invalid canvas layer');
      return [key,row.label,row.z,row.lines.length/4];
    }));
    let rides=0;
    for(const p of meta.indoor){
      const lines=legs.get(p.key);
      let length=0;
      for(const [i,line] of lines.entries()){
        if(i){
          const last=lines[i-1].at(-1);
          if(last[0]!==line[0][0]||last[1]!==line[0][1]||
             Math.abs(length-p.events[i-1].at)>.001)throw Error('lost boarding point');
          rides++;
        }
        for(let n=1;n<line.length;n++)
          length+=Math.hypot(line[n][0]-line[n-1][0],line[n][1]-line[n-1][1]);
      }
      if(Math.abs(length-p.metres)>.001)throw Error('incomplete guide map');
    }
    return {floors,rides,rooms:meta.indoor.filter(p=>p.building).length};
  });
  check(log.sections.floors.length===(log.sections.rooms?24:19)&&log.sections.rides===34,'missing floor plan');
  await sample('landing');
  await hit('#places');await hit('#guideTab');
  await page.selectOption('#walkKind','courts');
  check(await page.isHidden('#walkEnds')&&await page.isVisible('#liftNote'),'indoor preview');
  await sample('courts');
  await page.selectOption('#walkKind','lift');
  await sample('plan');
  await hit('#close');
  if(mobile)await hit('#toggleMap');
  for(let n=0;n<3;n++)await hit('#pace');
  await hit('#walkPlay');
  await page.waitForFunction(()=>lifts.job?.passenger&&lifts.job.phase==='上行',undefined,{timeout:150000*factor});
  if(mobile)await hit('#walkPlay');
  else await page.keyboard.press('Space');
  const cabin=await state();
  check(!cabin.running&&cabin.passenger&&cabin.active&&cabin.car==='west'&&!cabin.error,'pause in lift');
  await sample('moving');
  check(cabin.eye[2]===(await state()).eye[2],'paused car moved');
  await hit('#walkPlay');
  await page.waitForFunction(()=>!guide.active,undefined,{timeout:200000*factor});
  const arrived=await state();
  check(!arrived.stepFree&&!arrived.error&&!arrived.job&&!arrived.gl&&arrived.at===3&&
        arrived.rides===1&&Math.abs(arrived.eye[2]-1.63-13.79)<.002,'fourth floor');
  await sample('balcony');
  await hit('#places');await hit('#guideTab');
  await page.selectOption('#walkKind','courts');
  await hit('#goWalk');
  await page.waitForFunction(()=>guide.active&&guide.trip.travelled>.2);
  await hit('#walkEnd');
  const manual=await state();
  check(!manual.active&&!manual.stepFree&&!manual.gl&&manual.key==='courts'&&!manual.error,'return to hand control');
  await sample('manual');
  log.indoor={begin,cabin,arrived,manual};
};
