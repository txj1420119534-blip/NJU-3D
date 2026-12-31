// Recover the same original image pixels through the numeric and nudge
// controls on different devices. A freehand touch is not sub-pixel input.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {readFileSync,mkdirSync,writeFileSync}=require('node:fs');
const {join}=require('node:path');
const {once}=require('node:events');
const {createHash}=require('node:crypto');
const [dir,out,ref=join(__dirname,'../evidence/points-n8')]=process.argv.slice(2);
const log={mode:'loopback',errors:[],outside:[],missing:[],cases:[]};
const {server}=require('./test-server.js')(dir,log);
const read=k=>JSON.parse(readFileSync(join(ref,k+'.json'),'utf8'));
const ab=read('points'),mobile=read('points-touch'),layer=read('layer');
const digest=a=>createHash('sha256').update(JSON.stringify(a)).digest('hex');

async function test(browser,url,width,height,touch,dpr){
  const context=await browser.newContext({hasTouch:touch,isMobile:touch,deviceScaleFactor:dpr,
    locale:'zh-CN',viewport:{width,height}});
  const row={width,height,touch,dpr,invalid:0,layouts:[]};
  log.cases.push(row);
  const page=await context.newPage();
  page.setDefaultTimeout(80000);
  page.on('console',e=>{if(e.type()==='error')log.errors.push(e.text().slice(0,160));});
  page.on('pageerror',e=>log.errors.push(e.message));
  await context.route('**/*',r=>{
    if(r.request().url().startsWith(url))return r.continue();
    log.outside.push(r.request().url());return r.abort();
  });
  const $=k=>page.locator('#'+k);
  const click=k=>touch?$(k).tap():$(k).click();
  const show=async key=>{
    await click('measurePicture');
    await page.locator('#probe[data-ready="'+key+'"]').waitFor({state:'visible'});
    assert(!await $('pixelEdit').evaluate(d=>d.open));
    await click('pixelEdit summary');
    assert(await $('pixelB').isDisabled());
    assert(await $('pixelZoom').isDisabled());
  };
  const input=async(x,y)=>{
    await $('pixelX').fill(String(x));
    await $('pixelY').fill(String(y));
  };
  const submit=async(x,y)=>{
    await input(x,y);
    if(!touch)await $('pixelY').press('Enter');
    else await click('pixelApply');
  };
  const exported=async()=>{
    const link=await $('probeFile').getAttribute('href');
    assert(link);
    return JSON.parse(decodeURIComponent(link.split(',')[1]));
  };
  const capture=async label=>{
    const file=label+'-'+width+'.png';
    await $('pixelForm').scrollIntoViewIfNeeded();
    await page.screenshot({path:join(out,file),scale:'css'});
  };
  const fit=async(w,h)=>{
    await page.setViewportSize({width:w,height:h});
    await page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok))));
    const report=await page.evaluate(()=>{
      const side=document.querySelector('.probeSide'),form=document.querySelector('#pixelForm');
      const nodes=[...form.querySelectorAll('input,button')];
      return {w:innerWidth,h:innerHeight,overflow:side.scrollWidth-side.clientWidth,
        form:form.scrollWidth-form.clientWidth,min:Math.min(...nodes.map(el=>el.clientWidth)),
        height:Math.min(...nodes.map(el=>el.clientHeight))};
    });
    row.layouts.push(report);
    assert(report.overflow<=1&&report.form<=1&&report.min>=32&&report.height>=36,JSON.stringify(report));
  };
  try{
    await page.goto(url+'index.html#views/01',{timeout:150000});
    await page.evaluate(()=>document.fonts.ready);
    await show('All');
    await submit(...ab.points[0].pixel);
    assert(await $('pixelB').isEnabled());
    await click('pixelB');
    await submit(...mobile.points[1].pixel);
    assert.deepEqual(await exported(),mobile);
    await click('pixelLeft');
    assert.deepEqual(await exported(),ab);
    row.before=mobile.delta.distance_m;
    row.after=ab.delta.distance_m;
    row.pair=digest(await exported());
    await capture('ab');
    for(const key of ['pixelRight','pixelLeft','pixelDown','pixelUp'])await click(key);
    assert.deepEqual(await exported(),ab);
    await click('pixelA');
    await click('pixelZoom');
    assert(await $('probeFit').isEnabled());
    await click('pixelUp');
    await click('pixelDown');
    assert.deepEqual(await exported(),ab);
    await capture('zoom');
    await click('probeFit');
    for(const p of [['',1],[2,' '],[-1,0],[14.8,33],['3e1',0],['0x22',1],
                    [ab.size[0],1],[1,ab.size[1]],[9999999,1]]){
      await submit(...p);
      assert.equal(await $('pixelNote').getAttribute('data-error'),'true');
      assert.deepEqual(await exported(),ab);
      row.invalid++;
    }
    await input(0,0);await click('pixelLeft');
    assert.deepEqual(await exported(),ab);
    row.invalid++;
    await click('pixelB');
    await fit(width,height);
    for(const [w,h] of (touch?[[320,568],[568,320],[375,667],[736,414]]:[[800,650],[1024,768],[1920,1080]])){
      await fit(w,h);
    }
    await fit(width,height);
    await click('probeClear');
    assert(await $('pixelB').isDisabled());
    assert(await $('probeFile').isHidden());
    await click('probeExit');
    await click('nextPicture');
    await show('RidgeAbove');
    await click('probeGlass');
    await submit(...layer.points[0].pixel);
    assert.deepEqual(await exported(),layer);
    row.behind=digest(await exported());
    await click('pixelZoom');
    await capture('layer');
    await click('probeGlass');
    const surface=await exported();
    assert(!surface.through&&surface.points[0].placement!==layer.points[0].placement);
    await click('probeGlass');
    assert.deepEqual(await exported(),layer);
    await click('probeExit');
    console.log('verified',width,height,row.before,row.after,row.invalid,row.layouts.length);
  }catch(e){
    await page.screenshot({path:join(out,'failed-'+width+'.png'),scale:'css'});
    throw e;
  }finally{await context.close();}
}

async function run(){
  mkdirSync(out);
  server.listen(0,'127.0.0.1');await once(server,'listening');
  let browser;
  try{
    browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||undefined,
       args:['--disable-dev-shm-usage','--disable-background-networking']});
    log.browser=browser.version();
    const url='http://127.0.0.1:'+server.address().port+'/';
    await test(browser,url,1440,925,false,1);
    await test(browser,url,390,844,true,2);
    for(const key of ['outside','missing','errors'])assert.deepEqual(log[key],[]);
    for(const key of ['pair','behind'])assert.equal(log.cases[0][key],log.cases[1][key]);
    log.ok=true;
  }finally{
    writeFileSync(join(out,'proof.json'),JSON.stringify(log,null,1)+'\n',{flag:'wx'});
    if(browser)await browser.close();
    server.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
