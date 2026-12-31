// Exercise the offline delivery over read-only loopback. Each validation point
// is from the raw camera rays and a second check against the source triangle.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {readFileSync,mkdirSync,writeFileSync}=require('node:fs');
const {once}=require('node:events');
const {join}=require('node:path');
const {createHash}=require('node:crypto');
const [source,out]=process.argv.slice(2);
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const log={mode:'loopback',errors:[],missing:[],outside:[],views:{},samples:0};
const {server,file,root}=require('./test-server.js')(source,log);
const data=JSON.parse(file.split('<script id="index" type="application/json">')[1]
                     .split('</script>')[0]);
async function decode(page){
  for(const [name,frame] of Object.entries(data.measures)){
    const buf=readFileSync(join(root,'proof/measures',name+'.json'));
    assert.equal(hash(buf),frame.witnesses);
    const checked=await page.evaluate(async({name,points})=>{
      const D=JSON.parse(document.getElementById('index').textContent);
      const view=await new SurfaceImage(D.measures[name],D.surfaces)
                      .unpack(document.getElementById('depth-'+name).textContent);
      let worst=0,covered=0,secondary=0;
      const [id,z,after,back]=view.layers;
      for(let n=0;n<id.length;n++){
        if(id[n])covered++;
        if(view.different(n))secondary++;
      }
      for(const r of points){
        const p=view.sample(r.x,r.y,!!r.pass_id);
        if(!p||p.placement!==r.placement||p.row.key!==r.key||p.index!==r.source_index)
          throw Error('incorrect part at '+name+' '+r.x+','+r.y);
        const error=Math.hypot(...p.xyz.map((v,i)=>v-r.position[i]));
        if(error>p.scale*.27+.00001)throw Error('position shifted '+name+' '+error);
        // Witness positions are printed to 1 µm per axis.
        if(!Number.isFinite(p.quant)||error>p.quant+1e-6)
          throw Error('log-depth envelope '+name+' '+error+' '+p.quant);
        worst=Math.max(worst,error);
      }
      for(const t of view.frame.visible){
        if(!view.sample(t.x,t.y).owners.includes(t.key))throw Error('wrong visible building '+t.key);
      }
      return {covered,secondary,count:points.length,worst_m:worst,owners:view.frame.visible.length};
    },{name,points:JSON.parse(buf)});
    assert.equal(checked.covered,frame.covered);assert.equal(checked.secondary,frame.secondary);
    assert(frame.secondary<=frame.raw_secondary);
    assert.equal(checked.count,frame.matches);
    log.views[name]=checked;log.samples+=checked.count;
    console.log(name,checked.count,checked.worst_m,checked.owners);
  }
}
async function test(browser,touch,viewport,url){
  const context=await browser.newContext({hasTouch:touch,isMobile:touch,deviceScaleFactor:1,locale:'zh-CN',viewport});
  await context.route('**/*',r=>{
    if(r.request().url().startsWith(url))return r.continue();
    log.outside.push(r.request().url());return r.abort();
  });
  const page=await context.newPage();
  page.setDefaultTimeout(35000);
  page.on('pageerror',e=>log.errors.push(e.message));
  page.on('console',msg=>{if(msg.type()==='error')log.errors.push(msg.text().slice(0,150));});
  const suffix=touch?'-touch':'';
  const save=async name=>page.screenshot({path:join(out,name+suffix+'.png')});
  const click=async q=>touch?page.tap(q):page.click(q);
  const canvas=page.locator('#sampling');
  async function tap(x,y,frame){
    const {width:w,height:h}=await canvas.boundingBox();
    const k=Math.min(w/frame.width,h/frame.height);
    const position={x:w/2+(x+.5-frame.width/2)*k,y:h/2+(y+.5-frame.height/2)*k};
    if(touch)await canvas.tap({position});else await canvas.click({position});
  }
  async function show(key){
    await click('#measurePicture');
    await page.locator('#probe[data-ready="'+key+'"]').waitFor({state:'visible'});
    assert.equal(await page.locator('#probeView').getAttribute('href'),'Suzhou.html#view/'+key);
    assert.equal(await page.evaluate(()=>document.querySelector('#probe').matches(':modal')),true);
  }
  try{
    await page.goto(url+'index.html#views/01');
    await page.locator('#measurePicture').waitFor();
    await page.evaluate(()=>document.fonts.ready);
    if(!touch)await decode(page);
    await show('All');
    const air=data.measures.All;
    const coords=k=>air.visible.find(p=>p.key===k);
    const library=coords('library'),nanyong=coords('nanyong');
    assert(library.x<nanyong.x&&library.radius>=10&&nanyong.radius>=10);
    for(const p of [library,nanyong])await tap(p.x,p.y,air);
    assert(await page.isVisible('#probeSpan'));
    assert(await page.isVisible('#probeLimit'));
    assert.equal(await page.locator('#pickPoints>div').count(),2);
    const text=await page.locator('#pickPoints').innerText();
    assert(text.includes('南雍楼')&&text.includes('图书馆'),text);
    const read=await page.locator('#probeTotal').innerText();
    assert(+read.split(' ')[0]>500&&+read.split(' ')[0]<950,read);
    log['distance'+suffix]=read;
    await save('two');
    const download=page.waitForEvent('download');
    await click('#probeFile');
    const saved=await download;
    assert(/^Suzhou-All-\d+x\d+-\d+x\d+\.json$/.test(saved.suggestedFilename()));
    const exportFile=join(out,'points'+suffix+'.json');
    await saved.saveAs(exportFile);
    const doc=JSON.parse(readFileSync(exportFile,'utf8'));
    assert.equal(doc.quantisation.method,air.precision?.codec||'SZ01-log-depth/1');
    assert.equal(doc.quantisation.points_m.length,2);
    assert(doc.quantisation.points_m.every(v=>v>=0&&v<1));
    assert.equal(doc.quantisation.distance_m,doc.quantisation.points_m.reduce((a,b)=>a+b,0));
    assert.equal(doc.mesh_sha256,data.model);
    assert.equal(doc.scene_sha256,data.scene);
    assert.equal(doc.lookup_sha256,air.sha256);
    assert(doc.points[0].assets.includes('library')&&doc.points[1].assets.includes('nanyong'));
    for(const p of doc.points)assert(p.asset_id.endsWith('_'+p.key+'_01'));
    const diff=doc.points[1].xyz_m.map((v,i)=>v-doc.points[0].xyz_m[i]);
    assert.deepEqual(doc.delta.xyz_m,diff);
    assert(Math.abs(Number.parseFloat(read)-Math.hypot(...diff))<=.5);
    assert(Math.abs(doc.delta.horizontal_m-Math.hypot(diff[0],diff[1]))<1e-7);
    await click('#probePlus');
    assert(await page.locator('#probeFit').isEnabled());
    await click('#probeFit');
    await click('#probeClear');
    assert.equal(await page.locator('#pickPoints>div').count(),0);
    assert(await page.isHidden('#probeFile'));
    // The camera pixel selected by a finger may differ from a desktop
    // mouse click. The named anchors must be identical on both layouts.
    for(const k of ['library','nanyong'])await click('#probeTargets button[data-key="'+k+'"]');
    const encoded=await page.locator('#probeFile').getAttribute('href');
    const anchored=JSON.parse(decodeURIComponent(encoded.split(',')[1]));
    assert.deepEqual(anchored.points.map(p=>p.pixel),[library,nanyong].map(p=>[p.x,p.y]));
    if(touch)assert.deepEqual(anchored,log.anchor);
    else log.anchor=anchored;
    await click('#probeClear');
    await click('#probeTargets button[data-key="nanyong"]');
    await click('#pickPoints button');
    assert(new URL(page.url()).hash==='#assets/nanyong/1',page.url());
    await click('[data-section="views"]');
    await click('#nextPicture');
    await show('RidgeAbove');
    const top=data.measures.RidgeAbove;
    // Locate a substantial region where glass and what is behind it belong
    // to different objects. Avoid depending on a particular pixel at an edge.
    const p=await page.evaluate(async()=>{
      const D=JSON.parse(document.getElementById('index').textContent);
      const v=await new SurfaceImage(D.measures.RidgeAbove,D.surfaces)
        .unpack(document.getElementById('depth-RidgeAbove').textContent);
      const [a,z,b,t]=v.layers;
      for(let y=Math.ceil(.34*v.h);y<.8*v.h;y+=5){
        for(let x=Math.ceil(.51*v.w);x<.94*v.w;x+=5){
          const n=y*v.w+x;
          if(!a[n]||!b[n]||b[n]===a[n]||t[n]-z[n]<100)continue;
          let ok=true;
          for(let j=-5;j<=5;j++)for(let i=-5;i<=5;i++){
            const m=n+j*v.w+i;
            if(!b[m]||a[m]!==a[n]||a[m]===b[m])ok=false;
          }
          if(ok)return [x,y];
        }
      }
    });
    assert(p,'no comparison through the glass');
    await tap(...p,top);
    const at=()=>page.locator('#pickPoints>div').first().getAttribute('data-at');
    const glass=await at();
    await click('#probeGlass');
    const wall=await at();
    assert(wall&&wall!==glass);
    log['transmit'+suffix]={p,glass,wall};
    const encodedLayer=await page.locator('#probeFile').getAttribute('href');
    const behind=JSON.parse(decodeURIComponent(encodedLayer.split(',')[1]));
    assert(behind.through&&behind.points[0].layered);
    writeFileSync(join(out,'layer'+suffix+'.json'),JSON.stringify(behind,null,2)+'\n',{flag:'wx'});
    await click('#probeInk');await click('#probePlus');await save('through');
    if(!touch){
      await canvas.focus();await page.keyboard.press('ArrowLeft');
      await page.keyboard.press('Enter');
      assert(await page.isVisible('#probeSpan'));
      await page.keyboard.press('Escape');
    }else await click('#probeExit');
    await page.locator('#probe').waitFor({state:'hidden'});
    await require('./calibration.test.js')({page,save,click,show,data,log,touch,canvas});
  }finally{await context.close();}
}
async function run(){
  mkdirSync(out);
  server.listen(0,'127.0.0.1');await once(server,'listening');
  const url='http://127.0.0.1:'+server.address().port+'/';
  let browser;
  try{
    browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||undefined,
          args:['--disable-dev-shm-usage','--disable-background-networking']});
    log.browser=browser.version();
    await test(browser,false,{width:1440,height:925},url);
    await test(browser,true,{width:390,height:844},url);
    assert.deepEqual(log.errors,[]);assert.deepEqual(log.outside,[]);
    assert.deepEqual(log.missing,[]);
    log.ok=true;
  }finally{
    writeFileSync(join(out,'result.json'),JSON.stringify(log,null,1)+'\n',{flag:'wx'});
    if(browser)await browser.close();
    server.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
