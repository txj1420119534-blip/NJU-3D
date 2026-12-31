// Compare real colour buffers while the empty car moves outside and into
// the view. This controlled timing probe is separate from live UI tests.
const {chromium}=require('playwright');
const {createServer}=require('node:http');
const {once}=require('node:events');
const {join}=require('node:path');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [html,dir,mode]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');

function replay(name){
  const c=meta.cameras[name];
  surface.stepFree=true;
  const p=surface.snap(c.eye);
  const {car,floor}=lifts.nearby(p);
  const start=name==='LiftLobby'?3:name==='LibraryLift'?7:name==='MealCab'?1:0;
  if(start!==car.at){
    const q=[...car.spec.xy,car.spec.levels[car.at]+EYE];
    if(!lifts.request(q,start,0))throw Error('preposition');
    lifts.advance(q,1e6);
  }
  if(!lifts.request(p,floor,0)||lifts.job.passenger)throw Error('no empty car');
  const cam={...c,eye:p,target:V.add(p,V.sub(c.target,c.eye))};
  const job=lifts.job;
  const gl=renderer.gl;
  function read(){
    const pixels=new Uint8Array(gl.drawingBufferWidth*gl.drawingBufferHeight*4);
    gl.readPixels(0,0,gl.drawingBufferWidth,gl.drawingBufferHeight,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    if(gl.getError()!==gl.NO_ERROR||gl.isContextLost())throw Error('lost GL state');
    return pixels;
  }
  const log=[];
  // Include the first and last door motion, several floors, closed
  // destination, the first movement of the visible landing door and rest.
  const times=[0,job.door*.52,job.door+.14*job.ride,job.door+.49*job.ride,
               job.door+.86*job.ride,job.ride+job.door,job.duration-job.door*.53,
               job.duration-.5,job.duration];
  let previous=null;
  for(const t of times){
    lifts.advance(p,t);
    renderer.draw(cam,true,lifts.job);
    const {retained,landing}=renderer;
    const screen=read();
    const phase=lifts.job?.phase||'停站';
    const mirror=renderer.mirror.last?.kind||0;
    let different=0;
    if(retained){
      // A no-op in the same JS task must still show the last frame. Force
      // an ordinary submission for *this* transform and compare it too.
      if(!previous)throw Error('nothing to retain');
      renderer.draw(cam,true);
      const full=read();
      for(let j=0;j<full.length;j+=4){
        for(let k=0;k<3;k++)if(full[j+k]!==screen[j+k]||full[j+k]!==previous[j+k]){
          different++;break;
        }
      }
      renderer.landing=landing;
    }
    if(!screen.some((v,i)=>i%4!==3&&v>30))throw Error('blank frame');
    const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
    const moved=!!previous&&screen.some((v,i)=>i%4!==3&&v!==previous[i]);
    log.push({ms:t,phase,retained,different,moved,mirror,w,h});
    previous=screen;
  }
  if(lifts.job||car.at!==floor)throw Error('empty call failed');
  return {name,log};
}

async function run(){
  assert(['desktop','touch'].includes(mode));
  fs.mkdirSync(dir);
  const bytes=fs.readFileSync(html);
  const out={mode,html:sha(bytes),rows:[],errors:[],outside:[],retained:0,pixels:0,changed:0};
  const server=createServer((req,res)=>{
    if(req.method!=='GET'||req.url!=='/Suzhou.html'){res.writeHead(404);res.end();return;}
    res.writeHead(200,{'Content-Type':'text/html;charset=utf-8'});res.end(bytes);
  });
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  const url='http://127.0.0.1:'+server.address().port+'/Suzhou.html';
  let browser;
  try{
    const mobile=mode==='touch';
    browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||undefined,
      args:['--use-angle=swiftshader','--enable-unsafe-swiftshader',
            '--disable-background-networking','--disable-dev-shm-usage']});
    out.browser=browser.version();
    const page=await browser.newPage({viewport:mobile?{width:390,height:813}:{width:1152,height:720},
      isMobile:mobile,hasTouch:mobile,serviceWorkers:'block'});
    await page.route('**/*',r=>{
      if(r.request().url()===url)return r.continue();
      out.outside.push(r.request().url());return r.abort();
    });
    page.on('pageerror',e=>out.errors.push(e.message));
    page.setDefaultTimeout(140000);
    const response=await page.goto(url+'#view/LiftLobby');
    assert.equal(response.status(),200);
    await page.waitForFunction(()=>document.documentElement.dataset.ready==='yes'&&!redraw);
    Object.assign(out,await page.evaluate(()=>({model:meta.model,software:renderer.soft})));
    assert(out.software);
    for(const name of ['LiftLobby','LibraryLift','ReportStation','MealCab']){
      const row=await page.evaluate(replay,name);
      out.rows.push(row);
      assert(!row.log[0].retained&&!row.log.at(-1).retained);
      assert(row.log.some(f=>f.phase==='开门'&&f.moved&&!f.retained));
      if(name==='LiftLobby'||name==='LibraryLift')assert(row.log.some(f=>f.retained));
      for(const f of row.log)if(f.retained){
        out.retained++;out.pixels+=f.w*f.h;out.changed+=f.different;
        assert(!f.moved);
      }
      console.log(name,row.log.map(f=>f.retained?'=':f.moved?'*':'.').join(''),out.changed);
    }
    assert.deepEqual(out.outside,[]);assert.deepEqual(out.errors,[]);
    assert(out.pixels>0&&out.changed===0);
    out.ok=true;
  }finally{
    fs.writeFileSync(join(dir,'result.json'),JSON.stringify(out,null,1)+'\n',{flag:'wx'});
    if(browser)await browser.close();
    server.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
