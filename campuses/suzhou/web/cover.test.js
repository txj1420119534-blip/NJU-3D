// Compare the two draw lists on the same software WebGL context. Read actual
// colour bytes before compositing any DOM controls. All network IO is local.
const {chromium}=require('playwright');
const {createServer}=require('node:http');
const {once}=require('node:events');
const {join}=require('node:path');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [html,dir,mode,...names]=process.argv.slice(2);
const sha=data=>createHash('sha256').update(data).digest('hex');
const log={mode,errors:[],outside:[],pixels:0,mismatch:0,frames:[]};
const write=(name,payload)=>fs.writeFileSync(join(dir,name),payload,{flag:'wx'});
// A single test may ask for the same door at the lobby and inside.
function frame({name,low}){
  const [key,location]=name.split('/');
  const c=meta.cameras[key],cam={...c,eye:[...c.eye],target:[...c.target]};
  if(location){
    surface.stepFree=true;
    const p=surface.snap(c.eye);
    const old=lifts.nearby(p);
    if(!old)throw Error('no landing '+name);
    if(old.car.at!==old.floor){
      if(!lifts.request(p,old.floor,0))throw Error('failed call');
      lifts.advance(p,1e6);
    }
    const dir=V.unit([...V.sub(cam.target,p).slice(0,2),0]);
    let n=0;
    while(location!=='open'&&!lifts.nearby(p)?.inside){
      if(n++>20)throw Error('failed to board '+name);
      const q=surface.move(p,.318*dir[0],.318*dir[1]);
      p.splice(0,3,...q);
    }
    cam.target=V.add(p,V.sub(c.target,c.eye));
    cam.eye=p;
  }
  const gl=renderer.gl;
  const test=enabled=>{
    renderer.occlusion=enabled;
    const t=performance.now();
    renderer.draw(cam,low);
    const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
    const bytes=new Uint8Array(w*h*4);
    gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,bytes);
    const cost=performance.now()-t;
    const image=canvas.toDataURL('image/png').split(',')[1];
    const status=gl.getError();
    if(!image||status||gl.isContextLost())throw Error('GL state '+status);
    return {w,h,cost,triangles:renderer.last,mirror:renderer.mirror.last,bytes,image};
  };
  const before=test(false),after=test(true);
  if(before.w!==after.w||before.h!==after.h)throw Error('dimensions changed');
  let changes=0,peak=0,absolute=0,first=null;
  const a=before.bytes,b=after.bytes;
  for(let i=0;i<a.length;i+=4){
    if(a[i]===b[i]&&a[i+1]===b[i+1]&&a[i+2]===b[i+2])continue;
    changes++;
    if(!first)first=[(i/4)%before.w,before.h-Math.floor(i/4/before.w)-1];
    for(let j=0;j<3;j++){
      const d=Math.abs(a[i+j]-b[i+j]);
      peak=Math.max(peak,d);absolute+=d;
    }
  }
  delete before.bytes;delete after.bytes;
  return {eye:cam.eye,target:cam.target,lens:cam.lens,changes,peak,absolute,first,before,after};
}
async function run(){
  assert(['desktop','touch','desktop-still','touch-still','both','both-touch'].includes(mode));
  assert(names.length&&names.every(k=>/^[a-zA-Z][a-zA-Z0-9_]*(\/(open|car))?$/.test(k)));
  const bytes=fs.readFileSync(html);
  log.html=sha(bytes);
  fs.mkdirSync(dir);
  const server=createServer((req,res)=>{
    if(req.method!=='GET'||req.url!=='/Suzhou.html'){res.writeHead(404);res.end();return;}
    res.writeHead(200,{'content-type':'text/html; charset=utf-8','content-length':bytes.length});
    res.end(bytes);
  });
  let browser;
  try{
    server.listen(0,'127.0.0.1');await once(server,'listening');
    const url='http://127.0.0.1:'+server.address().port+'/Suzhou.html';
    browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||undefined,
      args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking','--disable-dev-shm-usage']});
    log.browser=browser.version();
    const touch=mode.includes('touch');
    const page=await browser.newPage({viewport:touch?{width:390,height:813}:{width:1152,height:720},
      isMobile:touch,hasTouch:touch,serviceWorkers:'block'});
    await page.route('**/*',r=>{
      if(r.request().url()===url)return r.continue();
      log.outside.push(r.request().url());return r.abort();
    });
    page.on('pageerror',e=>log.errors.push(e.message));
    page.setDefaultTimeout(145000);
    const response=await page.goto(url+'#view/'+names[0].split('/')[0]);
    assert.equal(response.status(),200);
    await page.waitForFunction(()=>document.documentElement.dataset.ready==='yes'&&!redraw);
    const info=await page.evaluate(()=>({model:meta.model,software:renderer.soft,cover:renderer.occlusion}));
    assert(info.software&&info.cover);
    Object.assign(log,info);
    const modes=mode.startsWith('both')?[true,false]:[!mode.endsWith('still')];
    for(const name of names)for(const low of modes){
      const row=await page.evaluate(frame,{name,low});
      const file=name.replace('/','-')+(low?'-moving':'-still');
      for(const k of ['before','after']){
        const pic=Buffer.from(row[k].image,'base64');
        delete row[k].image;
        row[k].png=sha(pic);write(file+'-'+k+'.png',pic);
        row[k].total=row[k].triangles+(row[k].mirror?.triangles||0);
      }
      log.pixels+=row.before.w*row.before.h;
      log.mismatch+=row.changes;
      log.frames.push({name,low,...row});
      console.log(file,row.before.total,row.after.total,row.changes,'changed','peak',row.peak,
                  'ms',Math.round(row.before.cost),Math.round(row.after.cost));
    }
    assert.deepEqual(log.errors,[]);assert.deepEqual(log.outside,[]);
    assert.equal(log.mismatch,0);
    log.ok=true;
  }finally{
    write('result.json',JSON.stringify(log,null,2)+'\n');
    if(browser)await browser.close();
    server.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
