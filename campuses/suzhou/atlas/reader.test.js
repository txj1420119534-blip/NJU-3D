const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const {once}=require('node:events');
const {strict:assert}=require('node:assert');
const [dir,dest,mode='complete']=process.argv.slice(2);
const log={errors:[],outside:[],missing:[],screens:[],sizes:[],mode};
const {server,file}=require('./test-server.js')(dir,log);
const D=JSON.parse(file.split('<script id="index" type="application/json">')[1].split('</script>')[0]);
const preview=D.preview;
assert(!preview||mode!=='complete','a proof needs the complete media');
const format=(n)=>String(n).padStart(2,'0');
const hash=(url)=>new URL(url).hash;
const h264=async(page,screen,go)=>{
  await go('route');
  const support=await page.locator('#movie').evaluate(v=>v.canPlayType('video/mp4; codecs="avc1.640028"'));
  assert(support,'H.264 decoder');
  await page.waitForFunction(()=>document.getElementById('movie').readyState>=2);
  await screen('film');
  const count=D.chapters.length;
  const seek=async i=>{
    const expected=D.chapters[i];
    const ref=page.locator('#shots button').nth(i);
    await ref.click();
    await page.waitForFunction(([frame,index])=>{
      const v=document.getElementById('movie');
      return !v.seeking&&v.readyState>=2&&Math.abs(24*v.currentTime-frame+1)<.015&&
        document.getElementById('match').hash==='#frame/'+frame&&
        document.getElementById('shotLink').hash==='#shot/'+index;
    },[expected.first,format(i+1)]);
    assert.equal(await page.locator('#shotTitle').textContent(),expected.title);
  };
  const tests=mode==='complete'?D.chapters.map((_,i)=>i):[0,count-1];
  for(const i of tests)await seek(i);
  await page.locator('#nextShot').click();
  await page.waitForFunction(()=>document.getElementById('shotLink').hash==='#shot/01');
  const first=D.chapters[0];
  const nearEnd=first.last/24-.33;
  await page.locator('#movie').evaluate(async(v,t)=>{v.muted=true;v.currentTime=t;await v.play();},nearEnd);
  await page.waitForFunction(()=>document.getElementById('shotLink').hash==='#shot/02');
  await page.locator('#movie').evaluate(v=>v.pause());
  await page.waitForFunction(()=>{
    const t=document.getElementById('movie').currentTime;
    return +document.getElementById('match').hash.slice(7)===Math.floor(t*24+.0001)+1;
  });
  const state=await page.evaluate(()=>({
    frame:+document.getElementById('match').hash.slice(7),
    time:document.getElementById('movie').currentTime,
    duration:document.getElementById('movie').duration,
    warning:!document.getElementById('movieError').hidden
  }));
  assert(!state.warning&&Math.abs(state.duration-D.chapters.at(-1).last/24)<.05);
  assert.equal(state.frame,Math.floor(24*state.time+.0001)+1);
  log.movie={...state,chapters:count,sought:tests.length};
};
async function inspect(browser,base,viewport,touch){
  const context=await browser.newContext({viewport,hasTouch:touch,isMobile:touch,deviceScaleFactor:1,locale:'zh-CN'});
  const page=await context.newPage();
  const suffix=touch?'-touch':'';
  // Read the centres of the seven painted numbers. Click the visible ink
  // using viewport coordinates, independent of the route projection code.
  if(D.courts)await page.addInitScript(()=>{
    const label=CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText=function(...args){
      const [text,x,y]=args;
      if(this.canvas.id==='levelPlan'&&/^[1-7]$/.test(text)){
        (this.canvas.spots??={})[text]=[x,y];
      }
      return label.apply(this,args);
    };
  });
  page.setDefaultTimeout(30000);
  await page.route('**/*',route=>{
    const url=route.request().url();
    if(url.startsWith(base))return route.continue();
    log.outside.push(url);return route.abort('blockedbyclient');
  });
  page.on('pageerror',e=>log.errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')log.errors.push(m.text().slice(0,200));});
  const click=async selector=>touch?page.locator(selector).tap():page.locator(selector).click();
  const go=async name=>{
    await click('[data-section="'+name+'"]');
    await page.locator('#'+name).waitFor({state:'visible'});
  };
  const screen=async name=>{
    await page.evaluate(async()=>{
      await document.fonts.ready;
      await Promise.all([...document.images].filter(img=>img.src&&img.loading!=='lazy'&&img.getClientRects().length)
        .map(img=>img.decode()));
    });
    const size=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth]);
    const key=name+suffix;
    log.screens.push({key,hash:hash(page.url()),size});
    await page.screenshot({path:path.join(dest,key+'.png'),fullPage:true});
    console.log('view',key,hash(page.url()),size.join('/'));
    assert(size[1]<=size[0]+1,'unexpected overflow '+key);
  };
  try{
    const start=preview&&!D.places[7].photo?1:8;
    await page.goto(base+'index.html#map/'+format(start),{waitUntil:'load'});
    await page.locator('#placeName').filter({hasText:D.places[start-1].name}).waitFor();
    assert.equal(await page.locator('.pin').count(),59);
    await screen('start');
    const hidden=await page.locator('.pin').evaluateAll(pins=>pins.flatMap(pin=>{
      const r=pin.querySelector('circle').getBoundingClientRect();
      const el=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      return el?.closest('.pin')===pin?[]:[pin.dataset.id];
    }));
    console.log('overlap',suffix,hidden);
    assert.deepEqual(hidden,[]);
    await click('.pin[data-id="14"]');
    assert.equal(hash(page.url()),'#map/14');
    await click('#zoomIn');
    const p=await page.locator('#plan').boundingBox();
    const old=await page.locator('#plan').getAttribute('viewBox');
    await page.mouse.move(p.x+p.width*.41,p.y+p.height*.28);
    await page.mouse.down();
    await page.mouse.move(p.x+p.width*.58,p.y+p.height*.32,{steps:6});
    await page.mouse.up();
    assert.notEqual(await page.locator('#plan').getAttribute('viewBox'),old);
    await click('#labels');
    assert.equal(await page.locator('#labels').getAttribute('aria-pressed'),'false');
    await click('#fit');await click('#labels');
    if(D.guide){
      await click('#between summary');
      await page.locator('#takeWalk').waitFor();
      await page.selectOption('#origin','08');
      await page.selectOption('#goal','04');
      await page.waitForFunction(()=>location.hash==='#map/08/04');
      assert.equal(await page.locator('#takeWalk').getAttribute('href'),'Suzhou.html#journey/08/04');
      await page.locator('#chainage').fill('537');
      const q=await page.evaluate(()=>({
        text:document.getElementById('readout').textContent,
        distance:document.getElementById('metres').textContent,
        line:document.querySelector('#walkLine polyline').points.length,
        height:document.querySelector('#vertical polyline').points.length
      }));
      assert(q.text.includes('标高')&&q.line>12);
      if(!preview)assert(q.height>650);
      log['profile'+suffix]=q;
      await screen('way');
      await click('#swap');
      assert.equal(await page.locator('#takeWalk').getAttribute('href'),'Suzhou.html#journey/04/08');
      await page.selectOption('#origin','58');
      await page.selectOption('#goal','57');
      await screen('mountain');
      assert.equal(hash(page.url()),'#map/58/57');
      await click('#between summary');
      await page.waitForFunction(()=>location.hash==='#map/58');
    }
    await page.locator('#find').fill('朴园');
    await click('#results button:has-text("朴园")');
    assert.equal(hash(page.url()),'#map/26');
    assert.equal(await page.locator('#walk').getAttribute('href'),'Suzhou.html#walk/26');
    await page.locator('#find').fill('01');
    await page.locator('#find').press('Enter');
    assert.equal(hash(page.url()),'#map/01');
    if(!preview||D.places[0].photo){
      await click('#arrivalZoom');
      await click('#actual');
      await screen('zoom');
      await click('#dismiss');
    }else assert(await page.locator('#arrivalZoom').isDisabled());
    await page.locator('#find').fill('59');
    await page.locator('#find').press('Enter');
    assert.match(await page.locator('#related').textContent(),/邻近.*知园/);
    await click('#related');
    assert.equal(hash(page.url()),'#assets/zhi/1');
    await click('#locate');
    assert.equal(hash(page.url()),'#map/59');
    await page.locator('#find').fill('08');
    await page.locator('#find').press('Enter');
    if(D.indoor){
      await click('#startInside');
      assert.equal(hash(page.url()),'#inside/courts/1');
      assert.equal(await page.locator('#walkInside').getAttribute('href'),'Suzhou.html#indoor/courts');
      assert.equal(await page.locator('#courtStops button').count(),7);
      for(const [i,p] of D.courts.entries()){
        const b=page.locator('#courtStops button').nth(i);
        await b.click();
        assert.equal(await b.getAttribute('aria-pressed'),'true');
        assert.equal(await page.locator('#courtLink').getAttribute('href'),'Suzhou.html#view/'+p.camera);
        const shown=await page.locator('#levelOutput').textContent();
        assert(Math.abs(+shown.split(' ')[1]-p.at)<.1,[p.key,p.at,shown].join(' '));
        assert((await page.locator('#courtAbout').textContent()).startsWith(p.label+' · 到达观景点'));
      }
      await page.locator('#legPosition').fill('463');
      const at=Number((await page.locator('#levelOutput').textContent()).split(' ')[1]);
      const distance=await page.locator('#courtAbout').textContent();
      assert(distance.startsWith('中央光廊 · 沿线再走 '));
      assert(Math.abs(D.courts[3].at-at-Number(distance.split(' ')[3]))<.11,distance);
      await page.locator('#legPosition').fill('600');
      assert((await page.locator('#courtAbout').textContent()).startsWith('东北院 · 已走过 '));
      const plan=page.locator('#levelPlan');
      await plan.scrollIntoViewIfNeeded();
      for(const i of [6,1,5,2,7,4,3]){
        const position=await plan.evaluate((c,n)=>{
          const [x,y]=c.spots[n],box=c.getBoundingClientRect();
          const s=Math.min(box.width/c.width,box.height/c.height);
          return {x:box.width/2+(x-c.width/2)*s,y:box.height/2+(y-c.height/2)*s};
        },i);
        if(touch)await plan.tap({position});else await plan.click({position});
        assert.equal(await page.locator('#courtStops button').nth(i-1).getAttribute('aria-pressed'),'true');
        assert((await page.locator('#courtAbout').textContent()).includes('到达观景点'));
      }
      log['courts'+suffix]=D.courts.map(q=>[q.label,q.at,q.camera]);
      await page.locator('#courtStops button').nth(3).click();
      await screen('courts');
      await click('#stageForward');
      assert.equal(hash(page.url()),'#inside/courts/2');
      assert.equal(await page.locator('#levelPlan').getAttribute('data-slice'),'2F');
      await click('#stageBack');
      await click('#levelPlus');await click('#levelMinus');
      await page.selectOption('#itineraryChoice','spine');
      await click('#stages button:nth-child(11)');
      assert.equal(hash(page.url()),'#inside/spine/11');
      await page.locator('#legPosition').fill('581');
      await screen('report');
      await page.selectOption('#itineraryChoice','reading');
      await click('#stages button:last-child');
      assert.equal(await page.locator('#cutInside').getAttribute('href'),'Suzhou.html#asset/library/plan');
      assert.equal(await page.locator('#levelPlan').getAttribute('data-slice'),'8F');
      await screen('reading');
      const counts=await page.evaluate(()=>{
        const route=document.getElementById('itineraryChoice');
        const step=document.getElementById('legPosition');
        const plan=document.getElementById('levelPlan');
        const badges=[];
        for(const item of [...route.options]){
          route.value=item.value;
          route.dispatchEvent(new Event('change'));
          const name=item.value;
          if(!document.getElementById('walkInside').href.endsWith('#indoor/'+name))throw Error('journey');
          for(const b of document.querySelectorAll('#stages button')){
            b.click();
            const floor=plan.dataset.slice;
            for(const s of [0,500,1000]){
              step.value=s;
              step.dispatchEvent(new Event('input'));
              const msg=document.getElementById('levelOutput').textContent;
              if(!msg.includes('标高')||/NaN|Infinity/.test(msg))throw Error('unmeasured leg');
            }
            badges.push([name,floor]);
          }
        }
        return badges;
      });
      assert.equal(counts.length,D.north?57:42);
      log['legs'+suffix]=counts;
      if(D.north){
        const plans=[];
        for(const tour of D.indoor.slice(8)){
          const labels=tour.levels.map(f=>f+'F');
          assert.deepEqual(counts.filter(c=>c[0]===tour.key).map(c=>c[1]),labels);
          await page.selectOption('#itineraryChoice',tour.key);
          assert.equal(await page.locator('#stairProfile').isVisible(),tour.stairs);
          assert.equal(await page.locator('#cutInside').getAttribute('href'),
                       'Suzhou.html#asset/'+tour.building+'/plan');
          assert.match(await page.locator('#levelKicker').innerText(),
                       tour.stairs?/楼梯行程.*楼梯换层/:/无台阶行程.*同层步行/);
          const trace=D.paths[tour.key].trace,stages=D.paths[tour.key].sections;
          for(const [i,{first,last}] of stages.entries()){
            await click('#stages button:nth-child('+(i+1)+')');
            const expected='#inside/'+tour.key+'/'+(i+1);
            assert.equal(hash(page.url()),expected);
            if(i===2&&tour.key==='folds'){
              await page.reload({waitUntil:'load'});
              assert.equal(hash(page.url()),expected);
              assert.equal(await page.locator('#levelPlan').getAttribute('data-slice'),labels[i]);
              assert.equal(await page.locator('#stages [aria-current=step] span').innerText(),'03');
            }
            for(const [step,j] of [[0,first],[1000,last]]){
              await page.locator('#legPosition').fill(String(step));
              const out=await page.locator('#levelOutput').textContent();
              const z=trace[j][3];
              assert(out.endsWith('标高 '+z.toFixed(2)+' m'),[expected,out,z].join(' '));
              assert.equal(await page.locator('#levelPlan').getAttribute('data-slice'),labels[i]);
              plans.push([tour.key,i+1,step,z,labels[i]]);
            }
            if((tour.key==='folds'&&i===2)||(tour.key==='return'&&i===1)){
              await page.locator('#legPosition').fill('493');
              await screen(tour.key);
              await click('#levelPlus');await click('#levelReset');
            }
          }
          if(tour.stairs){
            const moving=await page.evaluate(()=>{
              const get=id=>document.getElementById(id);
              const ui=get('stairPosition'),now=get('stageTitle');
              const track=[];
              for(let i=0;i<=100;i++){
                ui.value=i*100;
                ui.dispatchEvent(new Event('input'));
                track.push([location.hash,get('levelPlan').dataset.slice,now.textContent,
                            +ui.value,ui.getAttribute('aria-valuetext')]);
              }
              return track;
            });
            const series=[...new Set(moving.map(p=>p[0]))];
            assert.deepEqual(series,stages.map((_,i)=>'#inside/'+tour.key+'/'+(i+1)));
            assert(moving.every(([key,floor,action,value,label],i)=>
              labels[series.indexOf(key)]===floor&&Math.abs(value-100*i)<=1&&
              label.includes('标高')&&label.endsWith(action.slice(-2))));
            assert.deepEqual([...new Set(moving.map(p=>p[2].slice(-2)))].sort(),
                             ['上楼','平层','下楼'].sort());
            const range=page.locator('#stairPosition');
            await range.press('Home');
            assert.equal(hash(page.url()),series[0]);
            const area=await range.boundingBox();
            const pos={x:area.width/2,y:area.height/2};
            if(touch)await range.tap({position:pos});
            else await range.click({position:pos});
            assert.equal(hash(page.url()),series[(series.length-1)/2]);
            assert.match(await page.locator('#stageTitle').innerText(),/平层/);
            if(tour.key==='folds'){
              const start=moving.findIndex(p=>p[2].endsWith('上楼'));
              await range.fill(String(100*(start+1)));
              await screen('upstairs');
            }
            (log['profileChecks'+suffix]??={})[tour.key]=moving.length;
          }
        }
        assert.equal(plans.length,30);
        log['levels'+suffix]=plans;
      }
      await go('map');
    }
    await click('#related');
    assert.equal(hash(page.url()),'#assets/nanyong/1');
    assert.match(await page.locator('#assetNote').innerText(),/虎丘大道.*路障/);
    assert.equal(await page.locator('#registry button').count(),76);
    await screen('sheet');
    assert.equal(await page.locator('.record').evaluate(p=>p.scrollTop),0,'cropped asset title');
    await page.locator('#findAsset').fill('pu_jia');
    await page.locator('#findAsset').press('Enter');
    assert.equal(hash(page.url()),'#assets/pu_jia/1');
    assert.equal(await page.locator('#cuts a').nth(3).getAttribute('href'),'Suzhou.html#asset/pu_jia/cross');
    await click('#assetNote button:has-text("朴园")');
    assert.equal(hash(page.url()),'#assets/pu/1');
    if(D.north){
      const garden=D.assets.find(a=>a.key==='west_garden').images.filter(a=>a.group==='水榭近景');
      if(!preview||garden.length){
        assert.equal(garden.length,7);
        await page.locator('#findAsset').fill('west_garden');
        await page.locator('#findAsset').press('Enter');
        await click('#assetTabs button:has-text("水榭近景")');
        assert.match(await page.locator('#assetNote').innerText(),/入口铺地/);
        for(const photo of garden){
          await click('#angles button:has-text("'+photo.label+'")');
          assert.equal(await page.locator('#plate').getAttribute('src'),photo.src);
          await page.locator('#plate').evaluate(el=>el.decode());
          assert.match(await page.locator('#plate').getAttribute('alt'),/水榭近景/);
          const picked=page.locator('#angles button[aria-current]');
          if(!touch)await picked.hover();
          assert.equal(await picked.innerText(),photo.label);
          const ratio=await picked.evaluate(el=>{
            const ink=getComputedStyle(el);
            const luminance=rgb=>rgb.match(/[\d.]+/g).slice(0,3).reduce((s,v,i)=>{
              const c=v/255;
              return s+[.2126,.7152,.0722][i]*(c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
            },0);
            const a=luminance(ink.color),b=luminance(ink.backgroundColor);
            return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
          });
          assert(ratio>=4.5,'selected angle is illegible');
          (log['gardenContrast'+suffix]??=[]).push(ratio);
        }
        await click('#angles button:has-text("俯视")');
        if(touch){
          for(const width of [320,360,480,390]){
            await page.setViewportSize({width,height:844});
            const rows=await page.locator('#angles button').evaluateAll(nodes=>{
              const result={};
              for(const el of nodes){
                const b=el.getBoundingClientRect();
                if(b.right>innerWidth||b.left<0||el.scrollWidth>el.clientWidth+1)
                  throw Error('cropped angle '+el.innerText);
                (result[Math.round(b.top)]??=[]).push(el.innerText);
              }
              return Object.values(result);
            });
            assert.deepEqual(rows,[['六视图','斜视','俯视'],['正面','背面','左面','右面']]);
            (log.gardenRows??={})[width]=rows;
          }
        }
        await screen('garden');
        await click('#assetTabs button:has-text("整栋图版")');
        assert.equal(await page.locator('#plate').getAttribute('src'),'plates/west_garden/plate.jpg');
      }
      for(const [key,trip] of [['wenzheng','return'],['tianshu','folds']]){
        await page.locator('#findAsset').fill(key);
        await page.locator('#findAsset').press('Enter');
        assert.equal(hash(page.url()),'#assets/'+key+'/1');
        await click('#assetInside');
        assert.equal(hash(page.url()),'#inside/'+trip+'/1');
        await go('assets');
      }
      await page.locator('#findAsset').fill('pu');
      await page.locator('#findAsset').press('Enter');
      assert.equal(hash(page.url()),'#assets/pu/1');
    }
    if(!preview){
      await click('#assetTabs button:has-text("逐面")');
      await click('#angles button:has-text("背面")');
      assert.equal(await page.locator('#plate').getAttribute('src'),'plates/pu/Asset_Back.jpg');
      await click('#plateZoom');await click('#following');await click('#dismiss');
      await page.locator('#findAsset').fill('east_gate');await page.locator('#findAsset').press('Enter');
      await click('#assetTabs button:has-text("局部对照")');
      await screen('detail');
    }
    await go('views');await screen('gallery');
    await click('#nextPicture');await click('#pictureZoom');
    await click('#last');await click('#dismiss');
    if(!touch)await h264(page,screen,go);
    else {await go('route');await screen('film');}
    await go('read');await screen('notes');
    await go('map');
    await page.goBack();
    assert.equal(hash(page.url()),'#read');
    await page.goForward();
    assert(hash(page.url()).startsWith('#map/'));
    if(!touch)await sizes(page,go);
  }finally{await context.close();}
}
async function sizes(page,go){
  for(const [width,height] of [[320,568],[568,320],[390,844],[650,902],[651,923],[768,1024],[980,700],[981,690],[1199,790],[1280,720],[1440,960],[1920,1080]]){
    await page.setViewportSize({width,height});
    for(const id of ['map',...(D.indoor?['inside']:[]),'views','assets','route','read']){
      await go(id);
      if(id==='assets'){
        await page.locator('#findAsset').fill('');
        assert.equal(await page.locator('#registry button').count(),76);
      }
      const {w,cut}=await page.evaluate(()=>{
        const cut=[];
        for(const v of document.querySelectorAll('button,a,h1,h2')){
          const b=v.getBoundingClientRect();
          if(!b.width||!b.height)continue;
          if(v.scrollWidth-v.clientWidth>2&&v.clientWidth>0)cut.push(v.id||v.textContent.slice(0,33));
        }
        const footer=document.querySelector('footer').getBoundingClientRect().top;
        for(const grid of document.querySelectorAll('.assets,.film,.viewBody')){
          if(grid.hidden||!grid.offsetWidth||innerWidth<=980)continue;
          const box=grid.getBoundingClientRect();
          for(const col of grid.children){
            const rect=col.getBoundingClientRect();
            if(rect.bottom>Math.min(box.bottom,footer)+1)cut.push('tall '+col.className);
          }
          const photo=grid.querySelector('.photo');
          if(photo&&(photo.clientHeight<200||photo.getBoundingClientRect().bottom>footer+1))
            cut.push('outside '+grid.className);
          if(grid.id==='assets'){
            const list=document.querySelector('#registry');
            if(list.clientHeight<180||list.scrollHeight<=list.clientHeight||
               getComputedStyle(list).overflowY!=='auto')cut.push('registry not scrollable');
          }
        }
        return {w:document.documentElement.scrollWidth,cut};
      });
      log.sizes.push({width,height,id,w,cut});
      if(w>width+1||cut.length)console.log('recheck',width,id,w,cut);
    }
  }
}
async function run(){
  fs.mkdirSync(dest);
  server.listen(0,'127.0.0.1');await once(server,'listening');
  const base='http://127.0.0.1:'+server.address().port+'/';
  let browser;
  try{
    browser=await chromium.launch({executablePath:process.env.CHROME||undefined,headless:true,
      args:['--disable-dev-shm-usage','--disable-background-networking']});
    log.browser=browser.version();
    await inspect(browser,base,{width:1440,height:925},false);
    await inspect(browser,base,{width:390,height:844},true);
    for(const key of ['outside','missing','errors'])assert.deepEqual(log[key],[],key);
    assert(!log.sizes.some(v=>v.w>v.width+1||v.cut.length),'width errors');
    log.ok=true;
  }finally{
    fs.writeFileSync(path.join(dest,'proof.json'),JSON.stringify(log,null,2),{flag:'wx'});
    if(browser)await browser.close();
    server.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
