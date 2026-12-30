// Check the initial URI and hash changes using the exact delivered HTML.
module.exports=async({mobile,page,log,sample,check})=>{
  const state=()=>page.evaluate(()=>({
    hash:location.hash,mode,id:selected?.id,frame,playing,active,
    rail:document.getElementById('shot').textContent,
    seek:+document.getElementById('seek').value,time:document.getElementById('time').textContent,
    title:document.getElementById('title').textContent,
    plane:study.active?study.view:null,key:study.active?study.asset.key:null,
    visible:!document.getElementById('ui').hidden,
    pass:renderer.gl.getError()===renderer.gl.NO_ERROR
  }));
  const follow=async hash=>{
    await page.evaluate(to=>new Promise(resolve=>{
      window.addEventListener('hashchange',()=>resolve(),{once:true});
      location.hash=to;
    }),hash);
    await page.waitForFunction(()=>!redraw);
    const q=await state();
    check(q.hash===hash&&q.pass&&!q.active,'invalid change '+hash);
    log.targets.push(q);
    return q;
  };
  await sample('linked');
  let q=await state();
  log.targets=[q];
  check(q.pass&&q.id===8&&!q.playing,'linked start');
  check(mobile?q.plane==='cross'&&q.key==='nanyong'&&!q.visible:
      q.mode==='walk'&&!q.key&&q.visible,'initial destination');
  log.parsed=await page.evaluate(()=>{
    const get=s=>catalogueDestination(s,meta);
    const counts={};
    const test=(k,v)=>{if(!v)throw Error(k);counts[k]=(counts[k]||0)+1;};
    for(const mark of meta.marks){
      const a=meta.studies.find(b=>b.key===mark.study);
      test(mark.relation,a&&(mark.relation==='primary'?a.id===mark.id&&!a.unit:a.id!==mark.id));
      for(const k of ['map','walk']){
        const d=get('#'+k+'/'+number(mark.id));
        test(k,d.kind===k&&d.mark===mark);
      }
    }
    for(const a of meta.studies){
      for(const v of ['iso','face','plan','cross','long']){
        const d=get('#asset/'+a.key+'/'+v);
        test('asset',d.kind==='asset'&&d.asset===a&&d.plane===v);
      }
    }
    meta.chapters.forEach((shot,i)=>test('shot',get('#shot/'+number(i+1)).frame===shot.first));
    meta.route.forEach((v,i)=>test('frame',get('#frame/'+(i+1)).frame===i+1));
    for(const k of Object.keys(meta.cameras))test('view',get('#view/'+k).key===k);
    for(const invalid of ['#view/constructor','#view/__proto__','#map/00','#walk/60',
        '#walk/8','#frame/-1','#frame/6331','#shot/60','#shot/00','#asset/pu/unknown',
        '#asset/pu/long/extra','#asset/../pu','#asset/nonexistent','#view/All?test',
        '#view/%41ll','#view/'+'a'.repeat(140)])test('invalid',get(invalid)===null);
    return counts;
  });
  q=await follow('#asset/pu_jia/face');
  check(q.key==='pu_jia'&&q.plane==='face'&&q.id===26&&!q.visible,'residence elevation');
  await sample('residence');
  await page.locator('#exitStudy').click();
  q=await state();check(q.id===26&&q.mode==='orbit'&&q.visible&&!q.key,'return to site');
  q=await follow('#shot/20');
  check(q.mode==='tour'&&!q.playing&&q.frame===await page.evaluate(()=>meta.chapters[19].first),'chapter link');
  q=await follow('#frame/2260');
  check(q.mode==='tour'&&q.frame===2260&&!q.playing,'stair frame');
  check(q.seek===2260&&q.rail===q.title&&q.time.startsWith('1:34 / '),'stair playhead');
  await sample('stairs');
  const prev=q;
  q=await follow('#frame/65535');
  check(q.mode===prev.mode&&q.frame===prev.frame&&q.title===prev.title,'invalid link changed the scene');
  q=await follow('#view/HillSky');check(q.visible&&!q.key,'roof camera');
  check(!q.playing&&q.frame===1&&q.seek===1&&q.time.startsWith('0:00 / ')&&
      q.rail==='播放校园漫游','stale playhead');
  check(await page.evaluate(()=>V.norm(V.sub(meta.cameras.HillSky.eye,camera.eye))<.001),'camera mismatch');
  q=await follow('#map/59');check(q.mode==='orbit'&&q.id===59,'water location');
  q=await follow('#walk/59');check(q.mode==='walk'&&q.id===59,'water walk');
  await sample('river');
  const pick=async id=>mobile?page.locator(id).tap():page.locator(id).click();
  await pick('#inspectAsset');
  q=await state();check(q.key==='zhi'&&q.id===59,'river context');
  check(await page.evaluate(()=>$('studyWarning').textContent.includes('邻近')&&
    $('studyWalk').textContent==='59 步行'),'context label');
  await pick('#studyWalk');
  q=await state();check(!q.key&&q.id===59&&q.mode==='walk','river return');
  q=await follow(mobile?'#walk/43':'#map/36');
  const n=mobile?43:36;
  await pick('#inspectAsset');
  q=await state();check(q.key===(mobile?'yong_jia':'yuanhe')&&q.id===n,'host');
  await sample('host');
  await pick('#studyWalk');
  q=await state();check(!q.key&&q.id===n&&q.mode==='walk','programme return');
  q=await follow('');check(q.mode==='orbit'&&q.title==='两区与庄里山','clear fragment');
};
