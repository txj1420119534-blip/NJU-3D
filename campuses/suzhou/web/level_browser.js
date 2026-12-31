// Browser integration for the optional N8 document. Only serve the one input
// on a temporary loopback address. No service worker or external requests.
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const crypto=require('node:crypto'),assert=require('node:assert/strict');
const {createServer}=require('node:http');
const {once}=require('node:events');
const [source,controls,scan,out,device]=process.argv.slice(2);
const touch=device==='touch';
assert(['touch','desktop'].includes(device));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));

async function verify(){
  const file=path.basename(source);
  assert.equal(file,'Suzhou-Level.html');
  const proof=read(controls),rays=read(scan);
  const manifest=read(path.join(path.dirname(source),'level.json'));
  assert.equal(manifest.version,'SZ01-level-viewer/1');
  assert.equal(manifest.base,proof.viewer);
  assert.equal(manifest.proof,proof.screened);
  assert.equal(manifest.bearing,rays.code['bearing.js']);
  assert.equal(manifest.pairs,proof.count);
  assert.equal(manifest.bytes,fs.statSync(source).size);
  const reference=rays.sample.find(p=>p.step===275);
  const record={file,device,source:hash(fs.readFileSync(source)),controls:hash(fs.readFileSync(controls)),
    scan:hash(fs.readFileSync(scan)),shots:{},errors:[],network:[]};
  assert.equal(record.source,manifest.viewer);
  fs.mkdirSync(out);
  const save=(name,data)=>fs.writeFileSync(path.join(out,name),JSON.stringify(data,null,2)+'\n',{flag:'wx'});
  const server=createServer((req,res)=>{
    if(req.method!=='GET'||req.url!=='/'+file){res.writeHead(404).end();return;}
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8',
      'Content-Length':fs.statSync(source).size,'Cache-Control':'no-store'});
    fs.createReadStream(source).on('error',e=>res.destroy(e)).pipe(res);
  });
  let browser;
  try{
    server.listen(0,'127.0.0.1');
    await once(server,'listening');
    const url='http://127.0.0.1:'+server.address().port+'/'+file;
    browser=await chromium.launch({executablePath:process.env.CHROME||undefined,headless:true,
      args:['--enable-unsafe-swiftshader','--use-angle=swiftshader',
            '--disable-dev-shm-usage','--disable-background-networking']});
    record.browser=browser.version();
    const page=await browser.newPage({viewport:touch?{width:390,height:813}:{width:1152,height:720},
      isMobile:touch,hasTouch:touch,serviceWorkers:'block'});
    page.setDefaultTimeout(240000);
    page.on('pageerror',e=>record.errors.push(e.message));
    page.on('console',e=>{if(e.type()==='error')record.errors.push(e.text());});
    await page.route('**/*',r=>{
      if(r.request().url()===url)return r.continue();
      record.network.push(r.request().url().split(':')[0]);return r.abort();
    });
    const link='#level/54/35';
    const res=await page.goto(url+link,{waitUntil:'domcontentloaded'});
    assert.equal(res.status(),200);
    await page.waitForFunction(()=>document.documentElement.dataset.ready);
    assert.equal(await page.evaluate(()=>document.documentElement.dataset.ready),'yes');
    const hit=selector=>touch?page.tap(selector):page.click(selector);
    const planner=async()=>{await hit('#places');await hit('#guideTab');};
    const select=(id,value)=>page.selectOption('#'+id,String(value));
    const state=()=>page.evaluate(()=>({
      hash:location.hash,id:selected?.id,active:guide.active,running:guide.running,
      level:guide.levelRun,inside:guide.indoor.active,saved:guide.savedGrade,
      free:surface.stepFree,pressed:$('stepFree').getAttribute('aria-pressed'),
      key:guide.trip?.spec?.key,ids:guide.plan?.ids,step:guide.trip?.count,
      travelled:guide.trip?.travelled,rate:guide.multiple,error:guide.trip?.error,
      normal:!$('player').hidden,title:$('title').textContent,detail:$('title').title,mode,
      over:$('title').scrollWidth-$('title').clientWidth,
      eye:camera.eye,yaw:Math.atan2(Math.sin(yaw),Math.cos(yaw))*180/Math.PI,
      lens:camera.lens,gl:renderer.gl.getError(),triangles:renderer.last,software:renderer.soft
    }));
    const capture=async name=>{
      await page.waitForFunction(()=>!redraw);
      const data=await state();
      assert(!data.gl&&!data.error&&data.triangles>1000,name+' has no WebGL scene or a collision error');
      const png=await page.screenshot({path:path.join(out,name+'.png')});
      record.shots[name]={...data,sha256:hash(png)};
      console.log(device,name,data.title,data.triangles,data.travelled);
      return data;
    };
    const follow=async id=>{
      await page.evaluate(v=>new Promise(resolve=>{
        if(location.hash===v)throw Error('unchanged link');
        window.addEventListener('hashchange',()=>resolve(),{once:true});
        location.hash=v;
      }),id);
      await page.waitForFunction(()=>!redraw);
      return state();
    };
    const a=await capture('linked');
    assert(a.detail==='无台阶 · 54 东园 → 35 国际学术交流中心'&&a.over<=0);
    assert.equal(a.title,touch?'无台阶 54→35':a.detail);
    assert(a.hash===link&&a.active&&!a.running&&a.level&&a.free&&!a.inside&&a.mode==='walk'&&
      !a.travelled&&a.ids[0]===54&&a.ids.at(-1)===35&&a.pressed==='true');
    record.table=await page.evaluate(()=>{
      let tested=0,blocked=0;
      for(let a=1;a<=59;a++)for(let b=1;b<=59;b++){
        const p=guide.verified(a,b);
        if(!p){blocked++;continue;}
        if(!p.ids.length||p.ids[0]!==a||p.ids.at(-1)!==b||
           !guide.verified(b,a)||p.check.minimum<.3851)throw Error('unverified selection');
        tested++;
      }
      return {tested,blocked,stations:guide.unique,model:meta.model};
    });
    assert.equal(record.table.model,rays.model);
    assert.equal(record.table.tested+record.table.blocked,59*59);
    assert.equal(record.table.tested,proof.count);
    assert.equal(record.table.blocked,proof.refused);
    assert.deepEqual(record.table.stations,manifest.stations);
    record.widths=await page.evaluate(()=>{
      const el=$('current'),title=$('title'),old=el.style.maxWidth,rows=[];
      try{
        for(const width of [148,189,215,404]){
          el.style.maxWidth=width+'px';
          guide.routeTitle();
          rows.push({width,caption:title.textContent,over:title.scrollWidth-title.clientWidth});
        }
      }finally{
        el.style.maxWidth=old;
        dispatchEvent(new Event('resize'));
      }
      return rows;
    });
    for(const row of record.widths){
      assert(row.over<=0&&row.caption.includes('54')&&row.caption.includes('35'));
    }
    assert.equal((await state()).title,a.title);
    assert(!record.table.stations.includes(1));
    for(let i=0;i<3;i++)await hit('#pace');
    await hit('#walkPlay');
    await page.waitForFunction(()=>guide.trip.travelled>=2);
    if(touch)await hit('#walkPlay');else await page.keyboard.press('Space');
    const p=await capture('paused');
    assert(p.title===a.title&&p.detail===a.detail&&p.over<=0);
    assert(!p.running&&p.level&&p.free&&p.active&&p.rate===8&&p.travelled>=2);
    assert.equal((await state()).travelled,p.travelled);
    if(touch)await hit('#walkEnd');
    else{
      await page.keyboard.down('w');
      await page.waitForFunction(()=>!guide.active);
      await page.keyboard.up('w');
    }
    const handed=await state();
    assert(!handed.detail);
    assert(!handed.active&&!handed.level&&!handed.free&&handed.normal&&handed.pressed==='false');
    record.handed=handed;
    await follow('#walk/01');
    assert.equal((await state()).id,1);
    await planner();
    await select('walkKind','level');
    const unavailable=await page.evaluate(()=>({
      marker:selected?.id,from:$('levelFrom').value,to:$('levelTo').options.length,
      note:$('routeNote').textContent,go:$('goWalk').disabled,reverse:$('levelReverse').disabled
    }));
    assert(unavailable.marker===1&&!unavailable.from&&!unavailable.to&&unavailable.go&&
           unavailable.reverse&&unavailable.note.includes('01 号尚无'));
    record.unavailable=unavailable;
    await capture('unsupported');
    await select('levelFrom',54);
    await select('levelTo',35);
    await hit('#levelReverse');
    const options=await page.evaluate(()=>{
      const from=+$('levelFrom').value,to=+$('levelTo').value;
      const admitted=Array.from($('levelTo').options,v=>+v.value);
      const shown=guide.unique.filter(id=>guide.verified(from,id));
      const panel=$('planner'),box=$('levelEnds'),route=$('routePreview');
      return {from,to,admitted,shown,hidden:box.hidden||route.hidden||$('goWalk').disabled,
        message:$('routeNote').textContent,description:$('waypoints').textContent,
        overflow:panel.scrollWidth-panel.clientWidth};
    });
    assert.equal(options.from,35);assert.equal(options.to,54);
    assert.deepEqual(options.admitted,options.shown);
    assert(!options.hidden&&options.message.includes('实地导航')&&options.description&&options.overflow<=2);
    record.planner=options;
    await capture('preview');
    await hit('#goWalk');
    await page.waitForFunction(()=>guide.levelRun&&guide.running&&guide.trip.travelled>.15);
    await hit('#walkEnd');
    assert(!(await state()).free);
    await hit('#help');await hit('#stepFree');await hit('#close');
    assert((await state()).free);
    const returned=await follow('#level/35/54');
    assert(returned.title.includes('35')&&returned.title.includes('54')&&returned.over<=0);
    assert(returned.active&&returned.level&&returned.free&&returned.saved);
    await hit('#walkEnd');
    assert((await state()).free);
    await hit('#help');await hit('#stepFree');await hit('#close');
    assert(!(await state()).free);
    const ordinary=await follow('#journey/08/44');
    assert(ordinary.active&&!ordinary.level&&!ordinary.inside&&!ordinary.free&&ordinary.ids.at(-1)===44);
    await hit('#walkEnd');
    const invalid=await follow('#level/01/35');
    assert(!invalid.active&&!invalid.free);
    const stairs=await follow('#indoor/return');
    assert(stairs.inside&&stairs.key==='return'&&stairs.active&&!stairs.running&&!stairs.free);
    // Advance the packaged collision engine deterministically to the
    // documented pause. Never overwrite its eye, yaw, pitch or travelled arc.
    await page.evaluate(()=>{
      const t=guide.trip;
      while(t.count<275){
        const old=t.count;
        t.advance((t.stride-t.budget+1e-9)/1.55,1);
        if(t.count!==old+1||t.done||t.error)throw Error('failed approach at '+old);
      }
      guide.indoor.orient(0,true);
      guide.controls();invalidate(false);
    });
    const doorway=await capture('turn');
    assert(doorway.inside&&doorway.step===275&&!doorway.running&&doorway.lens===21.5);
    assert(Math.hypot(...doorway.eye.map((v,i)=>v-reference.eye[i]))<1e-6);
    assert(Math.abs(doorway.yaw-reference.new_deg)<.00001);
    assert(Math.abs(doorway.travelled-reference.distance)<1e-6);
    await hit('#walkEnd');
    const end=await state();
    assert(!end.free&&!end.inside&&!end.active&&end.normal&&!end.gl);
    assert.deepEqual(record.errors,[]);assert.deepEqual(record.network,[]);
    assert.equal(hash(fs.readFileSync(source)),record.source);
    save('proof.json',record);
    console.log('verified',device,record.source);
  }catch(e){
    save('incomplete.json',record);
    throw e;
  }finally{
    if(browser)await browser.close();
    server.close();
  }
}
verify().catch(error=>{console.error(error);process.exitCode=1;});
