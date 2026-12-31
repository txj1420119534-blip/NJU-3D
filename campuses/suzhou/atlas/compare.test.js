'use strict';
// Verify the delivered left and right pixels, not only slider attributes.
// Run through the same file allowlist as the atlas and surface tests.
const {chromium}=require('playwright');
const {PNG}=require('pngjs');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {once}=require('node:events');
const {createHash}=require('node:crypto');
const [source,dest,mode]=process.argv.slice(2);
const log={mode:mode||'delivery',missing:[],outside:[],errors:[],cases:[]};
const {server,file,root}=require('./test-server.js')(source,log);
const D=JSON.parse(file.split('<script id="index" type="application/json">')[1].split('</script>')[0]);
const paired=D.pictures.map((p,i)=>({...p,i})).filter(p=>p.earlier);
const digest=buf=>createHash('sha256').update(buf).digest('hex');
const number=n=>String(n).padStart(2,'0');
const ratio=()=>Number(document.getElementById('pairPercent').value);
function pixels(A,B,AB){
  const [a,b,both]=[A,B,AB].map(buf=>PNG.sync.read(buf));
  for(const view of [a,b])assert(view.width===both.width&&view.height===both.height);
  const {width,height}=both;
  const result={left:0,right:0,wrong:0,compared:0};
  for(let y=2;y<height-2;y++)for(let x=2;x<width-2;x++){
    if(Math.abs(x-width/2)<34)continue;
    const j=(x+y*width)*4,old=x<width/2;
    let distinct=false,wrong=false;
    for(let k=j;k<j+3;k++){
      distinct||=Math.abs(a.data[k]-b.data[k])>20;
      wrong||=Math.abs(both.data[k]-(old?a:b).data[k])>1;
    }
    result.compared++;
    if(distinct)result[old?'left':'right']++;
    if(wrong)result.wrong++;
  }
  assert(result.left>20&&result.right>20,'test scene did not cover both sides');
  assert.equal(result.wrong,0,'split changed image scale or blended pixels');
  return result;
}
async function inspect(browser,base,width,height,touch){
  const context=await browser.newContext({viewport:{width,height},isMobile:touch,hasTouch:touch,
      deviceScaleFactor:1,locale:'zh-CN'});
  const page=await context.newPage();
  page.setDefaultTimeout(120000);
  await page.route('**/*',route=>{
    const url=route.request().url();
    if(url.startsWith(base))return route.continue();
    log.outside.push(url);return route.abort();
  });
  page.on('pageerror',e=>log.errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')log.errors.push(m.text().slice(0,200));});
  const rec={width,height,touch,views:[],layouts:[]};
  log.cases.push(rec);
  const tag=touch?'touch':'desk';
  const click=sel=>touch?page.locator(sel).tap():page.locator(sel).click();
  const save=name=>page.screenshot({path:path.join(dest,tag+'-'+name+'.png')});
  const frame=page.locator('#pairFrame');
  const ready=async i=>{
    const p=paired[i];
    await frame.waitFor({state:'visible'});
    const ok=await page.evaluate(p=>{
      const $=id=>document.getElementById(id);
      return $('compare').open&&$('pairName').textContent===p.title&&$('pairLoading').hidden&&
        $('pairNew').getAttribute('src')===p.src&&$('pairOld').getAttribute('src')===p.earlier.src&&
        ['pairOld','pairNew'].every(k=>$(k).naturalWidth===p.earlier.width&&$(k).naturalHeight===p.earlier.height);
    },p);
    assert(ok,p.camera);
    assert.equal(await page.evaluate(ratio),50);
    rec.views.push(p.camera);
  };
  const layout=async (width,height)=>{
    await page.setViewportSize({width,height});
    await page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok))));
    const size=await page.evaluate(()=>{
      const $=id=>document.getElementById(id);
      const rect=id=>$(id).getBoundingClientRect();
      const box=rect('compare'),frame=rect('pairFrame'),stage=rect('pairStage');
      return {width:innerWidth,height:innerHeight,doc:document.documentElement.scrollWidth,
        dialog:[box.width,box.height],area:[stage.width,stage.height],
        overflow:$('compare').scrollWidth-$('compare').clientWidth,
        y:$('compare').scrollHeight-$('compare').clientHeight,
        clipped:frame.left<stage.left-1||frame.right>stage.right+1||
                frame.top<stage.top-1||frame.bottom>stage.bottom+1,
        off:box.right>innerWidth+1||box.bottom>innerHeight+1||box.left<0||box.top<0,
        image:[frame.width,frame.height]};
    });
    rec.layouts.push(size);
    assert(size.width===width&&size.height===height&&size.doc<=width+1&&!size.off&&
          size.overflow<=1&&!size.clipped&&size.image[0]>145,JSON.stringify(size));
  };
  try{
    await page.goto(base+'index.html#views/01',{waitUntil:'domcontentloaded',timeout:180000});
    await click('#comparePicture');
    await ready(0);
    for(const [w,h] of (touch?[[320,568],[375,667],[740,360],[844,390],[390,844]]:
                             [[768,768],[1024,650],[1366,820]]))await layout(w,h);
    if(touch)assert(rec.layouts.at(-1).dialog[1]<.78*height,'excess portrait whitespace');
    await save('split');
    const grab=()=>frame.screenshot({animations:'disabled'});
    const split=await grab();
    await click('#pairBefore');assert.equal(await page.evaluate(ratio),100);
    const old=await grab();
    await click('#pairAfter');assert.equal(await page.evaluate(ratio),0);
    const now=await grab();
    rec.pixels=pixels(old,now,split);
    await click('#pairHalf');
    await page.locator('#pairPercent').focus();
    await page.keyboard.press('ArrowLeft');
    assert.equal(await page.evaluate(ratio),49);
    await page.keyboard.press('Home');assert.equal(await page.evaluate(ratio),0);
    await page.keyboard.press('End');assert.equal(await page.evaluate(ratio),100);
    await click('#pairHalf');
    const rect=await frame.boundingBox();
    const at=t=>({x:rect.x+rect.width*t,y:rect.y+rect.height*.54});
    if(touch){
      const cdp=await context.newCDPSession(page);
      const send=(type,val)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:val?[at(val)]:[]});
      await send('touchStart',.5);await send('touchMove',.23);await send('touchMove',.18);
      await send('touchEnd');
      await cdp.detach();
    }else{
      const move=t=>page.mouse.move(at(t).x,at(t).y);
      await move(.5);await page.mouse.down();await move(.18);await page.mouse.up();
    }
    rec.drag=await page.evaluate(ratio);
    assert(Math.abs(rec.drag-18)<=1,'incorrect drag '+rec.drag);
    await click('#pairSize');
    const native=await frame.boundingBox();
    assert(native.width===paired[0].earlier.width&&native.height===paired[0].earlier.height);
    const large=await page.locator('#pairStage').boundingBox();
    if(touch)assert(large.height>rec.layouts.at(-1).area[1]*1.5,'small detail viewport');
    await save('native');
    await click('#pairSize');
    await click('#pairBack');await ready(paired.length-1);
    await click('#pairNext');await ready(0);
    for(let i=1;i<paired.length;i++){
      await click('#pairNext');await ready(i);
      if(paired[i].camera==='GardenBridge')await save('occlusion');
    }
    await click('#pairOpen');
    const final=paired.at(-1);
    assert.equal(await page.locator('#pictureTitle').textContent(),final.title);
    assert.equal(new URL(page.url()).hash,'#views/'+number(final.i+1));
    await save('page');
    await click('#comparePicture');await ready(paired.length-1);
    await page.keyboard.press('Escape');
    assert(!(await page.locator('#compare').isVisible()));
    assert.equal(await page.evaluate(()=>document.body.style.overflow),'');
    assert.equal(await page.locator('#pictureTitle').textContent(),final.title);
    if(mode!=='trial')assert(await page.locator('#measurePicture').isVisible());
    console.log(tag,rec.views.length,'checks',rec.pixels,'drag',rec.drag);
  }finally{await context.close();}
}
(async()=>{
  fs.mkdirSync(dest);
  assert.equal(paired.length,mode==='trial'?6:19);
  for(const p of paired){
    assert(p.src!==p.earlier.src);
    if(mode!=='trial'){
      assert.equal(digest(fs.readFileSync(path.join(root,p.earlier.src))),p.earlier.sha256);
      assert.equal(digest(fs.readFileSync(path.join(root,p.src))),p.earlier.after);
    }
  }
  server.listen(0,'127.0.0.1');await once(server,'listening');
  const base='http://127.0.0.1:'+server.address().port+'/';
  let browser;
  try{
    browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||undefined,
              args:['--disable-dev-shm-usage','--disable-background-networking']});
    log.browser=browser.version();
    await inspect(browser,base,1366,820,false);
    await inspect(browser,base,390,844,true);
    for(const k of ['missing','outside','errors'])assert.deepEqual(log[k],[]);
    log.ok=true;
  }finally{
    fs.writeFileSync(path.join(dest,'proof.json'),JSON.stringify(log,null,2),{flag:'wx'});
    if(browser)await browser.close();
    server.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
