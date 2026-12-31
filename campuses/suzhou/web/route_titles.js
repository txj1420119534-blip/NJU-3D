// Exercise the actual packed label at compact widths. The quick pass
// uses the unchanged page chrome. The walk pass starts all 17 journeys
// with WebGL and the original controller in the complete HTML.
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {createServer}=require('node:http');
const {once}=require('node:events');
const [folder,out,mode]=process.argv.slice(2);
const load=p=>fs.readFileSync(path.join(folder,p));
const digest=data=>createHash('sha256').update(data).digest('hex');
const info=JSON.parse(load('checked.json'));
const route='/Suzhou-Walk.html';
const full=mode==='walk';
const widths=[320,355,360,365,366,390,405,412,426,427,520,650,651,813,1152];
function checked(){
  const bytes=load(route.slice(1));
  assert.equal(digest(bytes),info.viewer);
  const data=bytes.indexOf('<script id="data"'),stop=bytes.indexOf('</script>',data);
  const names=JSON.parse(bytes.subarray(bytes.indexOf('>',data)+1,stop)).indoor;
  assert.equal(names.length,17);
  const js=fs.readFileSync(path.join(__dirname,'route_caption.js'));
  assert(bytes.includes(js));
  const sample=bytes.subarray(0,data).toString('utf8')+
    '<script>const meta={indoor:'+JSON.stringify(names)+'};const $=id=>document.getElementById(id);'+
    "$('wait').hidden=true;$('ui').hidden=false;document.body.dataset.mode='walk';"+
    "$('kind').textContent='步行';"+js.toString('utf8')+'</script></body></html>';
  return full?bytes:Buffer.from(sample);
}
async function test(){
  assert(['labels','walk'].includes(mode));
  const file=checked();
  fs.mkdirSync(out);
  const report={viewer:info.viewer,mode,errors:[],network:[],groups:{},shots:{}};
  function store(k){fs.writeFileSync(path.join(out,k+'.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});}
  const host=createServer((req,res)=>{
    if(req.method!=='GET'||req.url!==route){res.writeHead(404).end();return;}
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Content-Length':file.length,
      'Cache-Control':'no-store'}).end(file);
  });
  let browser;
  try{
    host.listen(0,'127.0.0.1');await once(host,'listening');
    const url='http://127.0.0.1:'+host.address().port+route;
    browser=await chromium.launch({executablePath:process.env.CHROME||undefined,headless:true,
      args:['--enable-unsafe-swiftshader','--use-angle=swiftshader',
        '--disable-dev-shm-usage','--disable-background-networking']});
    report.browser=browser.version();
    const page=await browser.newPage({viewport:{width:390,height:813},hasTouch:true,isMobile:true,
      serviceWorkers:'block'});
    page.setDefaultTimeout(480000);
    page.on('pageerror',e=>report.errors.push(e.message));
    await page.route('**/*',r=>{
      const u=r.request().url().split('#')[0];
      if(u===url||u.startsWith('data:')||u.startsWith('blob:'))return r.continue();
      report.network.push(u.split(':')[0]);return r.abort();
    });
    await page.goto(url+(full?'#indoor/topwalk':''),{waitUntil:'domcontentloaded'});
    if(full){
      await page.waitForFunction(()=>document.documentElement.dataset.ready);
      assert.equal(await page.evaluate(()=>document.documentElement.dataset.ready),'yes');
      assert(await page.evaluate(()=>guide.indoor.active&&guide.trip.spec.key==='topwalk'&&
        !guide.running&&guide.checked.size===360));
    }
    await page.evaluate(()=>document.fonts.ready);
    const capture=async name=>{
      if(full)await page.waitForFunction(()=>!redraw);
      const shot=await page.screenshot({path:path.join(out,name+'.png'),animations:'disabled'});
      report.shots[name]=digest(shot);
    };
    if(full)await capture('arrival');
    for(const width of (full?[390,813,320,427,390]:widths)){
      const height=width===813?390:width>720?720:813;
      await page.setViewportSize({width,height});
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))));
      const summary=await page.evaluate(({width,full})=>{
        const short={topwalk:'南雍楼 · 五层至花园',highhall:'天枢楼 · 折窗阅览厅'};
        const results={};
        if(innerWidth!==width)throw Error('viewport '+innerWidth);
        const tag=$('title');
        const check=t=>{
          const shown=tag.textContent;
          const expected=(width<=426&&short[t.key])||t.title;
          const rect=tag.getBoundingClientRect();
          const fits=rect.x>=0&&rect.right<innerWidth&&rect.width>10&&
            tag.scrollWidth<=tag.clientWidth&&rect.right<=$('toggleMap').getBoundingClientRect().left&&
            document.body.scrollWidth<=innerWidth;
          return {shown,expected,full:tag.title,fit:fits,capacity:tag.clientWidth,width:tag.scrollWidth};
        };
        if(full&&guide.indoor.active){
          const active=check(guide.trip.spec);
          if(active.shown!==active.expected||!active.fit)throw Error('resize '+JSON.stringify(active));
        }
        for(const t of meta.indoor){
          if(full){
            guide.indoor.start(t.key,false);
            if(!guide.active||!guide.indoor.active||!surface.stepFree&&!t.stairs||
               guide.trip.spec.key!==t.key||guide.running||guide.trip.count||
               $('walkKind').selectedOptions[0].textContent!==t.title)throw Error('selection '+t.key);
          }else writeWalkTitle(t.title);
          const first=check(t);
          if(first.shown!==first.expected||first.full!==t.title)throw Error('label '+JSON.stringify(first));
          writeWalkTitle(tag.textContent);
          if(tag.textContent!==first.shown||tag.title!==t.title)throw Error('repeat '+t.key);
          results[t.key]=first;
          if(full)guide.release();else writeWalkTitle('自由步行');
          if(tag.title||tag.dataset.walkLabel||tag.textContent!=='自由步行')throw Error('stale '+t.key);
        }
        if(full)guide.indoor.start('topwalk',false);else writeWalkTitle(meta.indoor.at(-1).title);
        return results;
      },{width,full});
      const bad=Object.entries(summary).filter(([,v])=>!v.fit).map(([k])=>k);
      console.log(width,Object.keys(summary).length,bad);
      if(report.groups[width])assert.deepEqual(report.groups[width],summary);
      report.groups[width]=summary;
      assert.equal(Object.keys(summary).length,17);
      assert.deepEqual(bad,[]);
      if(width===813||width===320)await capture('width'+width);
    }
    if(full){
      await capture('return');
      const released=await page.evaluate(()=>{
        guide.release();
        return !guide.active&&!guide.indoor.active&&!lifts.job&&
          $('title').textContent==='自由步行'&&!$('title').title&&renderer.gl.getError()===0;
      });
      assert(released);
    }
    assert.deepEqual(report.errors,[]);assert.deepEqual(report.network,[]);
    assert.equal(digest(load(route.slice(1))),report.viewer);
    store('checked');console.log('checked',mode,report.viewer);
  }catch(e){store('incomplete');throw e;}
  finally{
    if(browser)await browser.close();
    host.close();
    if(host.closeAllConnections)host.closeAllConnections();
  }
}
test().catch(e=>{console.error(e);process.exitCode=1;});
