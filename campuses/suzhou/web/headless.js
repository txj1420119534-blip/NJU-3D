// Optional offline integration proof. No remote requests and no browser login.
const {chromium}=require("playwright");
const {mkdirSync,writeFileSync,readFileSync,statSync,createReadStream}=require("node:fs");
const {pathToFileURL}=require("node:url");
const {createHash}=require("node:crypto");
const {createServer}=require("node:http");
const {once}=require("node:events");
const path=require("node:path");

const [source,out,part="desktop",open="chunks"]=process.argv.slice(2);
const check=(ok,what)=>{if(!ok)throw new Error(what);};
// Rendering and the independent GLB audit can share a CPU-only worker.
// Extend Playwright I/O deadlines only. Keep scene times and checks intact.
const factor=Number(process.env.SUZHOU_IO_FACTOR||1);
check(Number.isInteger(factor)&&factor>=1&&factor<=4,'I/O scale 1..4');

async function inspect(){
  check(/^(chunks|file|loopback)$/.test(open),'choose file, loopback or chunks');
  check(/^(basic|desktop|mobile|film|detail|optics|paving-touch|(indoor|entrance|ambient|guide|links|study|landings|arrival|lift|library|report|meal17|floor|ridge|westroom|bamboo|stonepool|labs|sport|bay)(-touch)?)$/.test(part),'unknown test');
  const entrance=part==='entrance'||part==='entrance-touch';
  const indoor=part==='indoor'||part==='indoor-touch';
  const guided=part==='guide'||part==='guide-touch';
  const linked=part==='links'||part==='links-touch';
  if(linked||guided||indoor||entrance)check(open!=='chunks','test initial links with loopback or file');
  const sha256=createHash("sha256").update(readFileSync(source)).digest("hex");
  mkdirSync(out);
  const browser=await chromium.launch({
    executablePath:process.env.CHROME||undefined,headless:true,
    args:["--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-dev-shm-usage","--disable-background-networking"]
  });
  const log={source:path.basename(source),sha256,open,browser:browser.version(),part,screens:[],issues:[],network:[]};
  const start=Date.now();
  const stamp=()=>+((Date.now()-start)*.001).toFixed(2);
  let server,url,finishTrace;
  try{
    if(open==='loopback'){
      // One known document from this run, on loopback for one test only.
      // Never expose a directory listing, other files or a public listener.
      server=createServer((req,res)=>{
        if(req.method!=='GET'||req.url!=='/Suzhou.html'){res.writeHead(404);res.end();return;}
        res.writeHead(200,{'Content-Type':'text/html; charset=utf-8',
          'Content-Length':statSync(source).size,'Cache-Control':'no-store'});
        createReadStream(source).on('error',e=>res.destroy(e)).pipe(res);
      });
      server.listen(0,'127.0.0.1');
      await once(server,'listening');
      url='http://127.0.0.1:'+server.address().port+'/Suzhou.html';
    }
    const mobile=part==="mobile"||part.endsWith("-touch");
    const page=await browser.newPage({viewport:mobile?{width:390,height:813}:{width:1152,height:720},
                                      isMobile:mobile,hasTouch:mobile,offline:!server,serviceWorkers:"block"});
    if(server)await page.route('**/*',route=>route.request().url()===url?route.continue():route.abort());
    page.setDefaultTimeout(53000*factor);
    page.on('pageerror',err=>{log.issues.push(err.message);console.error(err.message);});
    page.on('request',r=>{if(/^https?:/.test(r.url())&&r.url()!==url)log.network.push(r.url());});
    page.on('console',m=>{if(m.type()==='error'){log.issues.push(m.text());console.error(m.text());}});
    if(open==='file'||server){
      if(!server)url=pathToFileURL(path.resolve(source)).href;
      const initial=entrance?'#indoor/bridge':indoor?'#indoor/lift':guided?'#journey/08/44':linked?(mobile?'#asset/nanyong/cross':'#walk/08'):'';
      const response=await page.goto(url+initial,{waitUntil:"domcontentloaded",timeout:75000*factor});
      if(server)check(response?.status()===200,'failed to load local HTML');
      check(page.url()===url+initial,'standalone page changed location');
    }else{
      // A single protocol message can be smaller than the base64 mesh.
      const content=readFileSync(path.resolve(source),'utf8'),chunk=2*1024*1024;
      await page.evaluate(()=>{document.open();});
      for(let pos=0;pos<content.length;pos+=chunk){
        await page.evaluate(text=>document.write(text),content.slice(pos,pos+chunk));
      }
      await page.evaluate(()=>document.close());
    }
    await page.waitForFunction(()=>document.documentElement.dataset.ready,undefined,{timeout:75000*factor});
    console.log('document initialized',stamp());
    const done=await page.evaluate(()=>[document.documentElement.dataset.ready,document.getElementById('state').textContent]);
    check(done[0]==='yes',done[1]);log.load=stamp();
    const sample=async name=>{
      await page.waitForFunction(()=>!redraw,undefined,{timeout:48000*factor});
      const data=await page.evaluate(()=>({
        mode,eye:camera.eye,active,title:document.getElementById("title").textContent,frame,
        panel:(lifts.job?.car??lifts.nearby(camera.eye)?.car)?.display?.label,
        mirror:renderer.mirror.last,offset:camera.offset,triangles:renderer.last,error:renderer.gl.getError(),software:renderer.soft,detail:renderer.detailed,shadows:renderer.shadows,width:innerWidth,height:innerHeight
      }));
      check(!data.error,'WebGL error '+data.error);
      if(['mobile','desktop'].includes(part)&&['start','entry'].includes(name)){
        data.visibility=await page.evaluate(require('./silhouette.js'));
      }
      await page.screenshot({path:path.join(out,name+'.png'),timeout:40000*factor});
      log.screens.push({name,...data,seconds:stamp()});
      console.log(name,data.mode,data.title,data.triangles,stamp());
      return data;
    };
    async function camera(name){
      await page.click('#places');await page.click('#cameraTab');
      await page.fill('#search',name);await page.locator('#rows button').first().click();
    }
    if(['basic','mobile','desktop'].includes(part))await sample('start');
    if(linked)await require('./links.test.js')({mobile,page,log,sample,check});
    if(guided)await require('./guide.test.js')({mobile,page,log,sample,check,factor});
    if(indoor)await require('./indoor.test.js')({mobile,page,log,sample,check,factor});
    if(entrance)await require('./entrance.test.js')({mobile,page,log,sample,check,factor});
    if(part==='ambient'||part==='ambient-touch')
      await require('./ambient-views.test.js')({mobile,page,log,sample,check,out});
    if(part==='paving-touch')await require('./paving.test.js')({page,log,sample,check,out});
    if(part==='landings'||part==='landings-touch')
      await require('./landings.test.js')({mobile,page,log,sample,check,out});
    if(part==='study'||part==='study-touch')
      await require('./study.test.js')({mobile,page,log,sample,check});
    if(part==='arrival'||part==='arrival-touch'){
      // Run all list actions against the decoded, offline viewer. Only the
      // representative screenshots below force a draw of each scene.
      log.pairs=await page.evaluate(()=>{
        const [x,X,y,Y]=mapBounds;
        const records=[];
        for(const p of meta.marks){
          $('places').click();$('poiTab').click();
          $('search').value=String(p.id);
          $('search').dispatchEvent(new Event('input'));
          if($('rows').childElementCount!==1)throw Error('search '+p.id);
          $('rows').querySelector('button').click();
          const [u,v]=p.xy;
          if(mode!=='orbit'||selected!==p||target[0]!==u||target[1]!==v||
             u<x||u>X||v<y||v>Y)throw Error('mark '+p.id);
          $('changeView').click();
          const [a,b,z]=meta.cameras[p.walk].eye;
          if(mode!=='walk'||selected!==p||a<x||a>X||b<y||b>Y||
             Math.hypot(a-camera.eye[0],b-camera.eye[1],z-camera.eye[2])>.001)
            throw Error('start '+p.id);
          records.push({id:p.id,key:p.walk,eye:camera.eye,xy:p.xy});
        }
        $('home').click();
        return records;
      });
      check(log.pairs.length===59,'incomplete index');
      const hit=selector=>mobile?page.tap(selector):page.click(selector);
      await hit('#help');await hit('#stepFree');await hit('#close');
      await hit('#places');await hit('#walkTab');
      await page.fill('#search','园');
      await sample('starts');
      await page.fill('#search','08');
      if(mobile)await hit('#rows button');
      else await page.keyboard.press('Enter');
      const a=await sample('steps');
      check(a.mode==='walk'&&a.title.includes('南雍楼'),'wrong 08');
      if(mobile)await hit('#changeView');
      else await page.keyboard.press('g');
      const b=await sample('pin');
      check(b.mode==='orbit'&&b.title==='南雍楼','wrong pin');
      await hit('[data-mode=walk]');
      check(await page.evaluate(()=>selected?.id===8&&mode==='walk'),'lost start');
      for(const [id,name] of [['57','hill'],['59','bank']]){
        await hit('#places');await hit('#poiTab');
        await page.fill('#search',id);await hit('#rows button');await hit('#changeView');
        const c=await sample(name);
        check(c.mode==='walk'&&c.title.startsWith(id)&&(id!=='57'||c.eye[2]>45),name);
      }
      await hit('#home');
      check(await page.isHidden('#changeView'),'unrelated jump');
      check(await page.evaluate(()=>surface.stepFree),'lost movement setting');
    }
    if(part==='mobile'||part==='desktop'){
      await page.click('#places');await page.fill('#search','大礼堂');
      await sample('search');
      await page.locator('#rows button').first().click();
      const a=await sample('hall');check(a.title==='大礼堂','bad search');
      await camera('Foyer');
      const b=await sample('entry');check(b.mode==='walk','walk mode');
      if(!mobile){
        await page.keyboard.down('w');await page.waitForTimeout(1030);await page.keyboard.up('w');
        const c=await sample('inside');check(Math.hypot(...c.eye.map((x,i)=>x-b.eye[i]))>.005,'W key');
      }else{
        const bounds=await page.locator('#stick').boundingBox();
        check(bounds&&bounds.height>25,'joystick bounds');
        await page.mouse.move(bounds.x+bounds.width/2,bounds.y+13);
        await page.mouse.down();await page.waitForTimeout(1100);await page.mouse.up();
        const moved=await sample('stick');
        check(Math.hypot(...moved.eye.map((x,i)=>x-b.eye[i]))>.005,'joystick did not move');
        await page.locator('[data-mode=fly]').tap();
        const c=await sample('touch');check(c.mode==='fly','mobile mode');
      }
    }
    if(/^(lift|library|report|meal17)(-touch)?$/.test(part)){
      const library=part.startsWith('library'),report=part.startsWith('report'),meal=part.startsWith('meal17');
      await page.click('#help');
      await page.click('#stepFree');
      await page.click(report?'#reportLift':library?'#libraryLift':meal?'#mealLift':'#liftStart');
      const a=await sample('lobby');
      check(a.mode==='walk'&&await page.evaluate(()=>surface.stepFree),'level-access profile');
      const probe=require('./rides.test.js');
      finishTrace=await probe(page);
      const go=async (key,enter)=>{
        if(mobile){
          const pad=await page.locator('#stick').boundingBox();
          await page.mouse.move(pad.x+pad.width/2,pad.y+pad.height*(enter?.12:.88));
          await page.mouse.down();
        }else await page.keyboard.down(key);
        try{
          await page.waitForFunction(enter?()=>lifts.nearby(camera.eye)?.inside:
            ()=>lifts.nearby(camera.eye)?.outside,undefined,{timeout:60000*factor});
        }finally{
          if(mobile)await page.mouse.up();else await page.keyboard.up(key);
        }
      };
      if(report){
        check(a.panel==='B2','expected car in the lower basement');
        if(mobile)await page.locator('#liftActions button').tap();
        else await page.keyboard.press('l');
        await page.waitForFunction(()=>!lifts.job&&lifts.nearby(camera.eye)?.car.at===2);
        const c=await sample('called');
        check(c.panel==='1'&&Math.abs(c.eye[2]-a.eye[2])<.001,'call moved visitor');
      }
      await go('w',true);
      const boarded=await sample('cabin');
      check(boarded.panel==='1','boarding display');
      if(report){
        for(const [key,i,height] of [['0',1,-4.103],['b',0,-8.035]]){
          if(mobile)await page.locator('#liftActions button').nth(i).tap();
          else await page.keyboard.press(key);
          await page.waitForFunction(()=>lifts.job?.car.display?.direction===-1);
          await page.waitForFunction(n=>!lifts.job&&lifts.nearby(camera.eye)?.floor===n,i);
          const q=await sample('B'+(2-i));
          check(q.panel==='B'+(2-i),'basement display');
          check(Math.abs(q.eye[2]-a.eye[2]-height)<.018,'basement height');
        }
        await go('s',false);
        await sample('exit');
        for(const key of ['ReportRear','ReportRise','ReportRamp']){
          await camera(key);
          const c=await sample(key);
          check(c.mode==='walk','missing basement surface '+key);
        }
      }else{
        const index=library?7:meal?1:3;
        if(mobile)await page.locator('#liftActions button').nth(index).tap();
        else await page.keyboard.press(String(index+1));
        await page.waitForFunction(()=>lifts.job?.car.display?.direction===1&&lifts.job.car.display.floor>0);
        log.riding=await page.evaluate(()=>[lifts.job.car.display.label,lifts.job.car.display.direction,camera.eye[2]]);
        await page.screenshot({path:path.join(out,'riding.png'),timeout:40000*factor});
        await page.waitForFunction(i=>!lifts.job&&lifts.nearby(camera.eye)?.floor===i,index);
        const b=await sample(library?'eight':meal?'two':'four');
        check(b.panel===String(index+1),'arrival display');
        check(Math.abs(b.eye[2]-a.eye[2]-(library?33.981:meal?3.9772:13.79))<.018,'floor height');
        await go('s',false);
        await sample('exit');
        // Return on a different floor and call the now absent car.
        await camera(library?'LibraryLift':meal?'MealCab':'LiftLobby');
        if(mobile)await page.locator('#liftActions button').tap();
        else await page.keyboard.press('l');
        await page.waitForFunction(()=>!lifts.job&&lifts.nearby(camera.eye)?.car.at===0);
        const c=await sample('called');
        check(c.panel==='1','recall display');
        check(Math.abs(c.eye[2]-a.eye[2])<.001,'call moved visitor');
        if(meal)for(const [key,z] of [['MealHall',.069],['MealRamp',4.0462],['MealCorner',4.0462]]){
          await camera(key);
          const v=await sample(key);
          check(v.mode==='walk'&&Math.abs(v.eye[2]-1.63-z)<.003,'missing floor at '+key);
        }
      }
    }
    if(finishTrace){
      log.manual=await finishTrace();
      finishTrace=null;
      require('./rides.test.js').verify(log.manual,part.startsWith('report'),check);
    }
    if(part==='film'){
      await page.click('#chapters');
      await page.locator('#rows button').filter({hasText:'覆土坡屋顶'}).click();
      const a=await sample('startRoof');
      await page.click('#play');await page.waitForTimeout(1200);await page.click('#play');
      const b=await sample('play');
      check(a.mode==='tour'&&b.frame>a.frame,'playback');
      await page.click('#next');const c=await sample('step');check(c.frame>b.frame,'advance');
      await page.click('#home');await page.click('#help');await page.click('#shade');await page.click('#close');
      const reset=await sample('simple');
      check(reset.frame===1&&await page.evaluate(()=>!playing&&+$('seek').value===1&&
        $('shot').textContent==='播放校园漫游'&&$('time').textContent.startsWith('0:00 / ')),'home playhead');
    }
    if(part==='floor'||part==='floor-touch'){
      await camera('MoonPass');
      const start=await sample('screen');
      check(start.mirror?.kind===19&&start.mirror.z===0,'ground reflection');
      await page.click('#help');await page.click('#reflection');await page.click('#close');
      const off=await sample('matte');
      check(!off.mirror&&off.eye.every((v,i)=>v===start.eye[i]),'mirror toggle moved camera');
      await page.click('#help');
      for(const id of ['quality','shade','reflection']){
        const control=page.locator('#'+id);
        if(await control.getAttribute('aria-pressed')!=='true')await control.click();
      }
      await page.click('#close');
      const detailed=await sample('daylight');
      check(detailed.detail&&detailed.shadows&&detailed.mirror?.kind===19,'detail receiver');
      await camera('WaterShift');
      const lake=await sample('pond');
      check(lake.mirror?.kind===9&&lake.mirror.z===.108,'water after stone');
    }
    if(part==='ridge'||part==='ridge-touch'){
      for(const name of ['LinkA19','LinkG08','LinkNorth','LinkDrop','SpineLong','EastFloor','ArcShift']){
        await camera(name);
        const a=await sample(name);
        check(a.triangles>0&&a.eye.every(Number.isFinite),name+' empty frame');
        if(['LinkA19','LinkG08','ArcShift'].includes(name)){
          check(a.offset?.length===2&&a.mode==='fly',name+' film offset');
        }
      }
    }
    if(part==='westroom'||part==='westroom-touch'){
      for(const name of ['FieldA13','FieldV127','FieldRise','ScreenClass','ScreenRail','ScreenGap']){
        await camera(name);
        const a=await sample(name);
        check(a.triangles>0&&a.eye.every(Number.isFinite),name+' empty frame');
        if(['FieldA13','FieldV127'].includes(name)){
          check(a.offset?.length===2&&a.mode==='fly',name+' missing film gate');
        }else check(a.mode==='walk',name+' floor contact');
      }
    }
    if(part==='bamboo'||part==='bamboo-touch'){
      for(const name of ['GroveA16','BambooShade','BambooSide','BambooInside','BambooRail']){
        await camera(name);
        const a=await sample(name);
        check(a.triangles>0&&a.eye.every(Number.isFinite),name+' empty frame');
        if(name==='GroveA16'){
          check(a.offset?.length===2&&a.mode==='fly',name+' missing film gate');
          check(await page.evaluate(()=>String(camera.gate)==='546,563'),'A16R crop');
        }else check(a.mode==='walk',name+' floor contact');
      }
    }
    if(part==='stonepool'||part==='stonepool-touch'){
      for(const name of ['PoolA16','PoolTurn','PoolBank','RoadA12']){
        await camera(name);
        const a=await sample(name);
        check(a.triangles>0&&a.eye.every(Number.isFinite),name+' empty frame');
        if(['PoolA16','RoadA12'].includes(name)){
          check(a.offset?.length===2&&a.mode==='fly',name+' missing film gate');
        }else check(a.mode==='walk',name+' floor contact');
        if(name==='PoolA16'||name==='PoolTurn')
          check(a.mirror?.kind===9&&a.mirror.z===.043&&a.mirror.triangles>0,name+' pond reflection');
      }
    }
    if(part==='labs'||part==='labs-touch'){
      for(const key of ['LabGoal','LabTwoFlight','LabTwoDeck','LabTwoUnder','QuadCourt','QuadUpper']){
        await camera(key);
        const a=await sample(key);
        check(a.triangles>0&&a.eye.every(Number.isFinite),key+' empty scene');
        if(key==='LabGoal'||key==='LabTwoFlight'){
          check(a.offset?.length===2&&a.mode===(key==='LabGoal'?'fly':'orbit'),key+' registration');
        }else check(a.mode==='walk',key+' contact');
      }
    }
    if(part==='sport'||part==='sport-touch'){
      for(const name of ['PoolFlight','PoolLink','PoolFront','PoolLane','CourtEnd',
                         'ShuttleGate','FieldWestPhoto','FieldMouth','FieldBridge']){
        await camera(name);
        const a=await sample(name);
        check(a.triangles>0&&a.eye.every(Number.isFinite),name+' empty frame');
        if(name==='PoolFlight'||name==='FieldWestPhoto'){
          check(a.offset?.length===2&&a.mode===(name==='PoolFlight'?'orbit':'fly'),name+' offset');
        }else check(a.mode==='walk',name+' walkway');
        if(name==='PoolLane'){
          check(a.mirror?.kind===9&&Math.abs(a.mirror.z+.073)<.001,'swimming reflections');
        }
        if(name==='PoolFront'&&!mobile){
          await page.keyboard.down('w');await page.waitForTimeout(1290);await page.keyboard.up('w');
          const moved=await sample('doorway');
          check(Math.hypot(...moved.eye.map((x,i)=>x-a.eye[i]))>.005,'pool walk');
        }
      }
    }
    if(part==='bay'||part==='bay-touch'){
      for(const key of ['Taihu','Bay','RiverView','TechV195']){
        await camera(key);
        const shot=await sample(key);
        check(shot.mode==='orbit',key+' aerial mode');
        const state=await page.evaluate(k=>{
          const c=meta.cameras[k];
          return {lens:camera.lens,roll:camera.roll,
            same:c.lens===camera.lens&&c.roll===camera.roll&&
                 c.eye.every((v,i)=>Math.abs(v-camera.eye[i])<1.e-7)&&
                 c.target.every((v,i)=>Math.abs(v-camera.target[i])<1.e-7),
            context:renderer.groups.filter(g=>g.p.key.startsWith('taihu_')&&
              g.number>0&&g.p.slices[0][1][g.level]>0)
              .map(g=>g.p.key)};
        },key);
        Object.assign(shot,state);
        check(state.same,key+' lost lens or pose');
        check(state.context.includes('taihu_water')&&state.context.includes('taihu_town'),
              key+' missing bay or town');
      }
      await camera('ZhiStair');
      check((await sample('stair')).mode==='walk','Zhi lobby floor');
      await camera('ZhiGardenWalk');
      check((await sample('garden')).mode==='walk','Zhi garden route');
    }
    if(part==='optics'){
      for(const key of ['WaterShift','WestShift','HallShift','DiningShift']){
        await camera(key);
        const screen=await sample(key);
        check(screen.offset?.length===2&&screen.mode==='fly','missing film offset');
        if(key==='WaterShift')check(screen.mirror?.z===.108,'pond is not reflected');
      }
      await camera('WaterShift');
      await page.click('#help');
      await page.click('#reflection');
      await page.click('#close');
      check(!(await sample('no_reflection')).mirror,'mirror bypass');
      await page.click('#help');
      for(const id of ['quality','shade','reflection']){
        const control=page.locator('#'+id);
        if(await control.getAttribute('aria-pressed')!=='true')await control.click();
      }
      await page.click('#close');
      const shot=await sample('optical');
      check(shot.detail&&shot.shadows&&shot.mirror?.z===.108,'lit water');
    }
    if(part==='detail'){
      await page.click('#help');
      for(const id of ['quality','shade']){
        const control=page.locator('#'+id);
        if(await control.getAttribute('aria-pressed')!=='true')await control.click();
      }
      await page.click('#close');
      for(const k of ['Steps','Roof','EastAir','Shore','Office']){
        await camera(k);const a=await sample(k);
        check(a.detail&&a.shadows,'detailed shader');
      }
    }
    check(log.network.length===0,'unexpected remote request');
    check(!log.issues.length,'browser errors');
    check(log.screens.length>0,'no screenshots');
    for(const s of log.screens){
      if(!s.visibility)continue;
      const {trees,people}=s.visibility;
      if(s.name==='start')check(trees.steady.total>9000,'hill trees missing at overview');
      if(s.name==='entry')check(people.steady.total>4,'no people selected near entrance');
      for(const set of [trees,people]){
        check(!set.different,'display scale changed visibility');
        for(const v of [set.steady,set.moving]){
          check(!v.duplicates&&!v.partial,'partial or duplicated silhouette');
        }
      }
    }
    log.ok=true;
  }finally{
    if(finishTrace)log.manual=await finishTrace().catch(()=>null);
    if(server)server.close();
    writeFileSync(path.join(out,'proof.json'),JSON.stringify(log,null,2)+'\n',{flag:'wx'});
    await browser.close();
  }
}
inspect().catch(e=>{console.error(e);process.exitCode=1;});
