// Drive the live plate controls, compare pose ranges and return to the campus.
module.exports=async({mobile,page,log,sample,check})=>{
  const press=s=>mobile?page.locator(s).tap():page.locator(s).click();
  const current=async(name,key='nanyong',mode='iso')=>{
    const pic=await sample(name);
    const info=await page.evaluate(()=>{
      const b=study.basis;
      if(!study.active||!b)return null;
      const a=study.asset,p=study.painter,rect=study.frame.getBoundingClientRect();
      let [lo,hi]=a.bounds;
      const box=study.region;
      if(box){lo=[box[0],box[1],lo[2]];hi=[box[2],box[3],hi[2]];}
      let outside=0;
      for(let i=0;i<8;i++){
        const x=lo.map((q,j)=>i&(1<<j)?q:hi[j]);
        const [u,v]=b.screen(x);
        if(u<rect.left-.01||u>rect.right+.01||v<rect.top-.01||v>rect.bottom+.01)outside++;
      }
      const el=[...document.querySelectorAll('#study button,#assetSelect,#cutDepth,#studyLand')];
      const clipped=el.filter(e=>e.offsetWidth).filter(e=>{
        const r=e.getBoundingClientRect();
        return r.left<-.1||r.top<-.1||r.right>innerWidth+.1||r.bottom>innerHeight+.1;
      }).map(e=>e.id||e.textContent);
      return {key:a.key,view:study.view,filters:study.plane,scale:study.scale,
        window:box,oblique:study.tilted,stops:study.landings.length,
        pixel:b.pixel,parts:p.count,outside,clipped,gate:rect.width*rect.height};
    });
    check(info&&info.key===key&&info.view===mode,'study '+name);
    check(info.gate>10000&&info.pixel>0&&info.clipped.length===0,'clipped controls '+name+': '+info.clipped);
    check(info.scale!==1||!info.outside,'building clipped '+name);
    pic.plate=info;
    return info;
  };
  const before=await sample('campus');
  await press('#inspectAsset');
  await current('iso');
  if(!mobile){
    log.review=await page.evaluate(()=>{
      const painter=study.painter,stats=[];
      for(const asset of meta.studies){
        painter.prepare(asset);
        stats.push({key:asset.key,...painter.count});
      }
      painter.prepare(study.asset);
      return stats;
    });
    const count=await page.evaluate(()=>meta.cutmap?.buildings.tianshu?16530:15387);
    check(log.review.length===76&&log.review.reduce((n,a)=>n+a.instances,0)===count,
      'missing asset selection');
  }
  const mode=s=>press('[data-cut='+s+']');
  const option=s=>press('#studyQuick button:text-is("'+s+'")');
  await mode('plan');await current('ground','nanyong','plan');
  await option('B2');await current('basement','nanyong','plan');
  await option('车库');await current('garage','nanyong','plan');
  await option('下沉');await current('sunken','nanyong','plan');
  await option('4 层');await current('bridges','nanyong','plan');
  await press('#studyPrism');const deck=await current('plancut','nanyong','plan');
  check(deck.oblique&&deck.filters[2]===1&&!deck.stops,'unclipped deck');
  await mode('long');await current('ridge','nanyong','long');
  await press('#studyPrism');const slope=await current('slopecut','nanyong','long');
  check(slope.oblique&&slope.filters[0]===-1&&slope.filters[3]===.15,'wrong ridge');
  await press('#studyPrism');
  check(!(await current('ridgeback','nanyong','long')).oblique,'restore ridge');
  await mode('cross');await option('报告厅');await current('lecture','nanyong','cross');
  await press('#studyIn');
  check((await current('detail','nanyong','cross')).scale>1,'zoom');
  await press('#studyFit');await mode('face');await option('背面');
  await current('back','nanyong','face');
  for(const k of ['pu_jia','east_gate','library']){
    await page.selectOption('#assetSelect',k);await current(k,k,'face');
  }
  await press('#exitStudy');
  const returned=await sample('returned');
  check(returned.mode===before.mode&&returned.title===before.title&&
    returned.eye.every((v,i)=>v===before.eye[i]),'study changed the old tour position');
  await press('#inspectAsset');await press('#studyWalk');
  const walked=await sample('walk');
  check(walked.mode==='walk'&&walked.title.startsWith('04'),'return to library pin');
  await press('#inspectAsset');await mode('plan');await option('5 层');
  await current('reading','library','plan');
  if(!mobile){
    log.stations=await page.evaluate(()=>{
      const prefs=surface.stepFree,ans=[];
      try{
        for(const asset of meta.studies){
          for(const row of asset.landings||[]){
            const item={key:asset.key,name:row.ref||(row.lift?row.lift+'/'+row.storey:row.title),
                        walk:[],dx:[]};
            for(const mode of [false,true]){
              surface.stepFree=mode;
              const p=study.probe(row);
              item.walk.push(p?.site.key||null);
              item.dx.push(p&&p.site.z-row.xyz[2]);
            }
            ans.push(item);
          }
        }
      }finally{surface.stepFree=prefs;}
      return ans;
    });
    console.log('stations',log.stations.length,'blocked',JSON.stringify(log.stations.filter(q=>q.walk.includes(null))));
    const expected={library:20,nanyong:33,canteen_17:5};
    if(await page.evaluate(()=>!!meta.cutmap?.buildings.tianshu))
      Object.assign(expected,{tianshu:7,wenzheng:3});
    for(const [asset,n] of Object.entries(expected))
      check(log.stations.filter(row=>row.key===asset).length===n,asset+' pins');
    check(log.stations.length===Object.values(expected).reduce((x,y)=>x+y,0)&&
          !log.stations.some(q=>q.walk.includes(null)),'invalid walking target');
  }
  await press('#studyPins button.lift:visible >> nth=0');
  const lobby=await sample('landing');
  check(lobby.mode==='walk'&&lobby.title.includes('5 层电梯厅'),'walk to library lobby');
  await press('#inspectAsset');
  const keeper=await current('floor_resume','library','plan');
  check(Math.abs(keeper.filters[3]+20.93848)<.001,'study lost selected floor');
  await page.selectOption('#assetSelect','nanyong');
  await option('4 层');await current('north','nanyong','plan');
  const v=await page.locator('#studyLand option').filter({hasText:'回望西廊'}).getAttribute('value');
  await page.selectOption('#studyLand',v);
  const bridge=await sample('bridge');
  check(bridge.mode==='walk'&&Math.abs(bridge.eye[2]-15.42)<.08,'walk to bridge');
  if(mobile){
    await press('#toggleMap');await sample('touchMap');
    check(await page.evaluate(()=>{
      const a=$('mapBox').getBoundingClientRect(),b=$('stick').getBoundingClientRect();
      return !$('mapBox').hidden&&a.left>=b.right&&a.right<=$('jump').getBoundingClientRect().left;
    }),'touch map overlap');
    await press('#toggleMap');
  }
  await press('#inspectAsset');
  await page.selectOption('#assetSelect','canteen_17');
  await option('2 层');await current('meal','canteen_17','plan');
  await press('#studyPins button.lift:visible >> nth=0');
  const kitchen=await sample('upper');
  check(kitchen.mode==='walk'&&Math.abs(kitchen.eye[2]-5.6762)<.04,'walk to northern hall');
};
