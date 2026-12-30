/* Offline integration checks against the packaged page. Use a fresh output
 * directory and a local browser. Node Playwright is a test-only
 * dependency; the user-facing HTML is self-contained. */
'use strict';
const { chromium }=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [html,out,which='desktop']=process.argv.slice(2);
const hash=data=>createHash('sha256').update(data).digest('hex');

async function check(page,report){
    const started=Date.now();
    const traces=[],errors=[];
    const saved=report.stills=[];
    page.setDefaultTimeout(480000);
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,800))});
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>traces.push(r.url().slice(0,100)));
    const bytes=fs.readFileSync(html);
    report.input=hash(bytes);
    report.bytes=bytes.length;
    const backend=process.env.BACKEND;
    if(backend){
        if(!['webgl','cpu'].includes(backend))throw Error('BACKEND must be webgl or cpu');
        await page.evaluate(fragment=>{location.hash=fragment},backend);
    }else if(which==='retakes')await page.evaluate(()=>{location.hash='F1960'});
    await page.setContent(bytes.toString('utf8'));
    await page.waitForFunction(()=>document.getElementById('welcome').hidden||document.body.dataset.error);
    const error=await page.evaluate(()=>document.body.dataset.error);
    if(error)throw Error(error);
    async function save(tag){
        await page.waitForFunction(()=>!tour.waiting&&!tour.playing&&!engine.queued());
        await page.evaluate(async()=>{
            await delayDraw();
            engine.gl?.finish();
            engine.check();
        });
        const frame=await page.screenshot({path:path.join(out,tag+'.png')});
        const stat=await page.evaluate(()=>({
            mode:tour.mode,light:tour.light,shot:tour.frame,p:tour.current.p,
            title:byId('location').textContent,view:[innerWidth,innerHeight],
            marks:[...byId('markers').children].filter(b=>!b.hidden).map(b=>b.textContent),
            draw:engine.stats,render:engine.counter,software:engine.cpu,
            width:document.body.scrollWidth,alive:!engine.gl?.isContextLost()
        }));
        if(errors.length)throw Error(errors.join('\n'));
        assert.ok(stat.alive&&stat.draw.faces>1000&&frame.length>15000,tag);
        assert.ok(stat.width<=stat.view[0]+2,'Horizontal overflow');
        saved.push({tag,hash:hash(frame),...stat});
        console.log(Math.round((Date.now()-started)/1000),tag,stat.title,stat.draw.faces,stat.render,stat.draw.ms||'WebGL');
        return stat;
    }
    await save('intro');
    report.backend=await page.evaluate(()=>engine.gl?'webgl':'cpu');
    if(backend)assert.equal(report.backend,backend);
    // Verify search, floor entry points, geometric picking and guided views
    // without forcing a GPU pass for each of the 131 possible destinations.
    const audit=report.audit=await page.evaluate(()=>{
        const r=new Navigation(world,engine);
        r.invalidate=()=>{};
        let door=0,chosen=0,nearby=0;
        const inactive=[];
        for(const b of world.buildings){
            if(tour.chart.pick(...b.place)?.id===b.id)chosen++;
            if(r.toDoor(b))door++;else inactive.push(b.name);
            if(!Number.isFinite(b.height+b.radius)||b.height<=0||b.radius<1)throw Error('Footprint '+b.name);
        }
        for(const stop of r.stops)if(r.toStop(stop))nearby++;
        let maxEye=0,views=0,success=0,invalid=[];
        for(let n=0;n<world.sample_count;n++){
            const path=r.path(n);
            if(!Number.isFinite(path.lens+path.pitch+path.yaw+norm3(path.p))||path.lens<=0)throw Error('Bad lens');
            views++;
        }
        for(const cut of world.cuts.filter(v=>['gate','arch','canopy','avenue','threshold','corridor'].includes(v.name))){
            const p=r.path(cut.first);
            const z=r.grid.lookup(...p.p);
            r.stand([p.p[0],p.p[1],z],0,0);
            for(let n=cut.first;n<cut.stop;n++){
                const {p}=r.path(n);
                const dz=r.grid.lookup(...p);
                if(dz===null){invalid.push(n);continue}
                r.move(p[0]-r.foot.x,p[1]-r.foot.y);
                if(Math.hypot(r.foot.x-p[0],r.foot.y-p[1])>.014)invalid.push(n);
                else success++;
                maxEye=Math.max(maxEye,Math.abs(r.foot.ground+1.61-p[2]));
            }
        }
        tour.legend();tour.release();
        byId('toast').hidden=true;
        return {door,chosen,nearby,inactive,success,invalid,maxEye,views,stage:world.camera,
            mesh:world.mesh.length,plants:world.botanical,cuts:world.cuts.length,
            count:world.buildings.length,moving:world.moving.length,
            retakes:world.additions||null,open:world.mesh.filter(m=>m.door==='open').length,
            closed:world.mesh.filter(m=>m.door==='closed').length};
    });
    console.log(JSON.stringify(audit).slice(0,530));
    assert.equal(audit.views,5742);
    assert.equal(audit.count,131);
    assert.equal(audit.cuts,52);
    assert.equal(audit.nearby,12);
    assert.equal(audit.moving,audit.retakes?143:43);
    assert.equal(audit.door,131);
    assert.equal(audit.chosen,131);
    assert.deepEqual(audit.invalid,[]);
    assert.equal(audit.success,1230);
    const click=selector=>page.locator(selector).click();
    const mode=m=>click('#modes [data-mode="'+m+'"]');
    const seek=async n=>page.evaluate(n=>{
        const s=byId('progress');s.value=n;s.dispatchEvent(new Event('input'));
    },n);
    if(which==='retakes'){
        assert.equal(audit.open,4);assert.equal(audit.closed,8);
        assert.ok(audit.retakes&&audit.retakes.track===audit.stage);
        if(!backend){
            assert.equal(saved[0].shot,1960);
            assert.equal(saved[0].mode,'director');
        }
        const inserts=audit.retakes.windows?[481,2699,2700,2745,2789,2790,2829,2867,2868]:[];
        for(const n of [1961,720,1206,1287,3285,3375,...inserts,4901]){
            await page.evaluate(n=>{location.hash='F'+String(n).padStart(4,'0')},n);
            await page.waitForFunction(n=>tour.frame===n&&tour.mode==='director'&&!tour.playing,n);
            const frame=await save('frame'+n);
            assert.equal(frame.shot,n);
            const bay=n>=2700&&n<2790?2700:n>=2790&&n<2868?2790:0;
            assert.equal(await page.evaluate(()=>windowBay(tour.frame)),bay);
            if(bay)assert.equal(frame.draw.faces<980000,true);
            assert.equal(await page.evaluate(()=>closedArts(tour.frame)),n===3285||n===3375);
        }
        await mode('walk');
        const entered=await save('resume');
        assert.equal(entered.mode,'walk');
        const separation=await page.evaluate(()=>norm3(minus(tour.current.p,tour.path(4901).p)));
        report.rejoin_m=separation;
        assert.ok(separation<1.62);
    }
    if(which==='desktop'){
        await click('#mini');await save('chart');
        await click('#plan button.close');
        await click('#catalog');await click('[data-category="main"]');
        assert.equal(await page.locator('#places button').count(),11);
        await page.locator('#find').fill('北大楼');
        assert.equal(await page.locator('#places button').count(),1);
        await click('#places button');
        assert.equal((await save('north')).title,'北大楼');
        // Read the actual ID attachment. A tree may occlude the exact
        // centre, so try a compact grid across the tower.
        const pick=report.pick=await page.evaluate(()=>{
            const r=canvas.getBoundingClientRect();
            for(const dy of [0,-.09,.09,-.17,.17])for(const dx of [0,.09,-.09,.16,-.16,.23,-.23]){
                const x=r.left+(.5+dx)*r.width,y=r.top+(.5+dy)*r.height;
                const id=engine.pick(x,y);
                if(id>=0&&id===tour.selection)return {id,x,y};
            }
            return null;
        });
        assert.ok(pick,'North building should be pickable from its orbit');
        await click('#atdoor');
        assert.equal((await save('entry')).mode,'walk');
        const measure=report.step=await page.evaluate(()=>{
            const {x,y}=tour.foot;
            const event=action=>canvas.dispatchEvent(new KeyboardEvent(action,{code:'KeyW',bubbles:true}));
            event('keydown');
            tour.tick(performance.now(),.15);
            event('keyup');tour.release();
            return Math.hypot(x-tour.foot.x,y-tour.foot.y);
        });
        assert.ok(measure>.016&&measure<.255);
        await click('#presets button:nth-child(3)');await save('avenue');
        await click('#light');await save('daytime');
        await click('#light');await save('dusk');
        await click('#light');
    }
    if(which==='screen'||which==='desktop'){
        await page.evaluate(()=>{byId('modes').lastElementChild.click();byId('go').click()});
        for(const n of (which==='screen'?[4230,4345,4451,4520,4980,5410]:[39,246,795,1860,3375,4230,4451,4980,5160,5410])){
            await seek(n);
            let shot=await save('frame'+n);
            assert.equal(shot.shot,n);
        }
        await click('#chapters');
        assert.equal(await page.locator('#places button').count(),52);
        await save('list');
        await page.locator('#find').fill('走进北大楼');await click('#places button');
        await click('#next');await click('#prev');
        assert.equal(await page.evaluate(()=>tour.shot),47);
        await page.keyboard.press('h');
        assert.equal(await page.locator('#show').isVisible(),true);
        await click('#show');
    }
    if(which==='mobile'){
        await click('#catalog');await save('list');
        await click('#drawer .close');await mode('walk');
        await save('walk');
        assert.equal(await page.locator('#pad').isVisible(),true);
        await click('#mini');await save('chart');
        await click('#plan .close');
        await page.evaluate(()=>{byId('modes').lastElementChild.click();byId('go').click()});
        await seek(794);await save('bike');
        await page.setViewportSize({width:844,height:390});
        await save('wide');
    }
    assert.equal(traces.length,0,'Network request');
    assert.deepEqual(errors,[]);
    report.elapsed=(Date.now()-started)/1000;
    report.errors=errors;
    report.requests=traces;
}

async function run(){
    if(!html||!out||!['desktop','screen','mobile','init','retakes'].includes(which))throw Error('node rehearse6.cjs input.html fresh-folder [desktop|screen|mobile|init|retakes]');
    fs.mkdirSync(out);
    const browser=await chromium.launch({
        executablePath:process.env.CHROME||'/usr/bin/chromium',headless:true,timeout:250000,
        args:['--disable-background-networking','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader',
            '--disable-gpu-watchdog','--disable-breakpad']
    });
    try{
        const mobile=which==='mobile';
        const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1216,height:720},
            offline:true,isMobile:mobile,hasTouch:mobile});
        const report={browser:browser.version(),scenario:which};
        await check(page,report);
        fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
    }finally{
        await browser.close();
    }
}
run().catch(e=>{console.error(e);process.exitCode=1});
