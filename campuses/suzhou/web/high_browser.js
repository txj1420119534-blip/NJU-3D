// Local acceptance run for the two new lift circuits. Only this HTML file
// is served, only over loopback. All movement uses the packaged driver.
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const crypto=require('node:crypto'),assert=require('node:assert/strict');
const {createServer}=require('node:http');
const {once}=require('node:events');
const [file,run,out,device]=process.argv.slice(2);
const touch=device==='touch';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const digest=f=>hash(fs.readFileSync(f));
const targets={twin:[763,991,1483,1925,2345],topwalk:[441,976,1374,2669]};
async function test(){
  assert(['desktop','touch'].includes(device));
  const packed=read(path.join(path.dirname(file),'checked.json'));
  const paths=read(path.join(run,'routes.json'));
  const samples=path.join(run,'samples.txt');
  const expected=read(path.join(run,'check.json')).results;
  const eyes=new Map(fs.readFileSync(samples,'utf8').trim().split('\n').map(str=>{
    const [i,,n,...p]=str.split(' ').map(Number);
    return [paths[i-1].key+n,p];
  }));
  assert.equal(digest(file),packed.viewer);
  assert.equal(eyes.size,expected.slice(0,2).reduce((v,w)=>v+w.contacts,0));
  fs.mkdirSync(out);
  const doc={source:packed.viewer,device,positions:digest(samples),cases:{},errors:[],network:[]};
  const record=k=>fs.writeFileSync(path.join(out,k+'.json'),JSON.stringify(doc,null,2)+'\n',{flag:'wx'});
  const item='/Suzhou-Walk.html';
  const host=createServer((req,res)=>{
    if(req.method!=='GET'||req.url!==item){res.writeHead(404).end();return;}
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8',
      'Content-Length':packed.bytes,'Cache-Control':'no-store'});
    fs.createReadStream(file).on('error',e=>res.destroy(e)).pipe(res);
  });
  let browser;
  try{
    host.listen(0,'127.0.0.1');await once(host,'listening');
    const url='http://127.0.0.1:'+host.address().port+item;
    browser=await chromium.launch({executablePath:process.env.CHROME||undefined,headless:true,
      args:['--enable-unsafe-swiftshader','--use-angle=swiftshader',
        '--disable-dev-shm-usage','--disable-background-networking']});
    doc.browser=browser.version();
    const page=await browser.newPage({viewport:touch?{width:390,height:813}:{width:1152,height:720},
      isMobile:touch,hasTouch:touch,serviceWorkers:'block'});
    page.setDefaultTimeout(360000);
    page.on('pageerror',e=>doc.errors.push(e.message));
    await page.route('**/*',r=>{
      const u=r.request().url().split('#')[0];
      if(u===url||u.startsWith('data:')||u.startsWith('blob:'))return r.continue();
      doc.network.push(u.split(':')[0]);return r.abort();
    });
    await page.goto(url+'#indoor/twin',{waitUntil:'domcontentloaded'});
    await page.waitForFunction(()=>document.documentElement.dataset.ready);
    assert.equal(await page.evaluate(()=>document.documentElement.dataset.ready),'yes');
    doc.catalog=await page.evaluate(()=>{
      if(meta.indoor.length!==17||guide.checked.size!==360||!guide.indoor.active)
        throw Error('wrong edition');
      for(const t of meta.indoor){
        const spot='#indoor/'+t.key;
        if(catalogueDestination(spot,meta)?.key!==t.key||!guide.indoor.items.has(t.key)||
           !Array.from($('walkKind').options).some(o=>o.value===t.key))throw Error(spot);
      }
      return meta.indoor.slice(-2);
    });
    assert.deepEqual(doc.catalog,paths);
    delete doc.catalog;
    for(const [key,steps] of Object.entries(targets)){
      if(key==='topwalk'){
        await page.evaluate(()=>{location.hash='#indoor/topwalk';});
        await page.waitForFunction(()=>guide.trip?.spec.key==='topwalk'&&guide.active&&!guide.running);
      }
      const cases=doc.cases[key]={};
      for(const step of steps){
        await page.evaluate(({step,key})=>{
          const t=guide.trip;
          if(!t||t.spec.key!==key||t.count>=step||guide.running||!surface.stepFree)throw Error('start');
          let frames=0;
          while(t.count<step&&frames++<12000){
            const n=t.count;
            t.advance(t.part.car ? .057 : (t.stride-t.budget+1.e-9)/1.55,1);
            if(t.count<n||t.count>n+1||t.done||t.error)throw Error('stride '+n);
          }
          if(step!==t.count||lifts.job)throw Error('lost landing');
          renderer.cache=null;
          guide.indoor.orient(0,true);guide.controls();invalidate(false);
        },{step,key});
        await page.waitForFunction(()=>!redraw);
        const a=await page.evaluate(()=>({
          title:$('title').textContent,eye:camera.eye,yaw,pitch,rate:guide.multiple,
          step:guide.trip.count,metres:guide.trip.travelled,rides:guide.trip.rides,
          triangles:renderer.last,gl:renderer.gl.getError(),software:renderer.soft
        }));
        assert(!a.gl&&a.triangles>1000&&step===a.step&&a.rate===1&&a.rides>=1);
        assert(Math.hypot(...a.eye.map((x,j)=>x-eyes.get(key+step)[j]))<.00001);
        const png=await page.screenshot({path:path.join(out,key+step+'.png')});
        cases[step]={...a,sha256:hash(png)};
        console.log(device,key,step,a.triangles,a.rides);
      }
      const receipt=await page.evaluate(()=>{
        const t=guide.trip;
        let frames=0;
        while(guide.active&&frames++<10000)guide.indoor.update(.057);
        invalidate(false);
        return {walk:t.travelled,contacts:t.count,rides:t.rides,calls:t.calls,
          closed:!guide.active&&!lifts.job&&!guide.indoor.active&&!surface.stepFree&&t.done&&!t.error};
      });
      const ref=expected.find(t=>t.name===key&&t.rate===1);
      assert(receipt.closed&&receipt.rides===ref.rides&&receipt.calls===ref.calls&&
        receipt.contacts===ref.contacts&&Math.abs(receipt.walk-ref.walk)<.0001);
      cases.end=receipt;
    }
    assert.deepEqual(doc.errors,[]);assert.deepEqual(doc.network,[]);
    assert.equal(digest(file),packed.viewer);
    record('proof');
    console.log('verified',device,doc.source);
  }catch(e){
    record('incomplete');throw e;
  }finally{
    if(browser)await browser.close();
    host.close();
  }
}
test().catch(e=>{console.error(e);process.exitCode=1;});
