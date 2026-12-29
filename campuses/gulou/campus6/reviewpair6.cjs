/* Verify all plates and exercise the standalone comparison off-line. */
'use strict';
const { chromium }=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [html,out]=process.argv.slice(2);
const sha=data=>createHash('sha256').update(data).digest('hex');

async function inspect(b,file,small){
    const page=await b.newPage({isMobile:small,hasTouch:small,offline:true,
        viewport:small?{width:390,height:844}:{width:1360,height:870}});
    const errors=[],requests=[],proof=[];
    page.setDefaultTimeout(240000);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,140))});
    page.on('request',r=>requests.push(r.url().slice(0,60)));
    await page.setContent(file.toString('utf8'));
    async function shown(name=''){
        await page.waitForFunction(name=>document.getElementById('stage').dataset.error||
            (!document.getElementById('stage').classList.contains('busy')&&(!name||
             document.getElementById('stage').dataset.name===name)),name);
        const stat=await page.evaluate(async()=>{
            const a=document.getElementById('stage');
            const ok=document.getElementById('before'),other=document.getElementById('after');
            if(a.dataset.error)throw Error(a.dataset.error);
            await Promise.all([ok.decode(),other.decode()]);
            return {topic:a.dataset.name,mode:a.dataset.mode,title:document.title,scroll:document.body.scrollWidth,
                available:innerWidth,width:a.clientWidth,height:a.clientHeight,image:ok.naturalWidth,
                figure:other.naturalWidth,focus:document.getElementById('catalog').value,
                shared:getComputedStyle(ok).transform===getComputedStyle(other).transform,
                ratio:document.getElementById('grip').getAttribute('aria-valuenow'),
                count:document.getElementById('catalog').options.length,
                refs:document.querySelectorAll('#sources a').length};
        });
        if(errors.length)throw Error(errors.join(' '));
        assert.equal(stat.focus,stat.topic);
        assert.ok(stat.shared&&stat.count===31&&stat.refs>0);
        assert.ok(stat.scroll<=stat.available+1,'horizontal overflow');
        assert.equal(stat.image,1280);assert.equal(stat.figure,1280);
        assert.ok(Math.abs(stat.width*27/64-stat.height)<1.25);
        return stat;
    }
    async function save(tag,name){
        const data=await shown(name);
        const f=(small?'m-':'d-')+tag+'.png';
        const bytes=await page.screenshot({path:path.join(out,f)});
        proof.push({...data,file:f,hash:sha(bytes)});
        console.log(f,data.topic,data.mode,data.width,data.ratio,bytes.length,flushObject);
        return data;
    }
    const flushObject=small?'mobile':'desktop';
    await save('open','aerial');
    await page.locator('#catalog').selectOption('avenue');
    await shown('avenue');
    const plate=page.locator('#stage');
    const p=await plate.boundingBox();
    const cx=p.x+p.width*.5,cy=p.y+p.height*.5;
    if(small){
        await page.touchscreen.tap(p.x+p.width*.73,cy);
        const value=(await save('drag','avenue')).ratio;
        assert.ok(Math.abs(+value-73)<=2);
        await page.locator('#more').tap();
        await page.setViewportSize({width:844,height:390});
        await save('wide','avenue');
        await page.locator('#next').tap();
        await save('inscription','lineage');
    }else{
        await page.mouse.move(cx,cy);
        await page.mouse.down();
        await page.mouse.move(p.x+p.width*.325,cy,{steps:4});
        await page.mouse.up();
        const value=(await save('drag','avenue')).ratio;
        assert.ok(Math.abs(+value-32)<=2);
        await page.locator('#grip').focus();
        await page.keyboard.press('ArrowRight');
        assert.ok(+(await shown()).ratio>+value);
        await page.locator('#more').click();
        const old=await page.locator('#after').evaluate(node=>getComputedStyle(node).transform);
        await page.mouse.move(cx+25,cy+40);await page.mouse.down();
        await page.mouse.move(cx+93,cy-40,{steps:4});await page.mouse.up();
        assert.notEqual(await page.locator('#after').evaluate(node=>getComputedStyle(node).transform),old);
        await page.keyboard.press('1');
        assert.equal((await save('five','avenue')).mode,'V');
        await page.keyboard.press('3');
        assert.equal((await save('six','avenue')).mode,'VI');
        await page.keyboard.press('0');
        await page.keyboard.press('ArrowRight');
        await save('inscription','lineage');
        const names=await page.locator('#catalog option').evaluateAll(opts=>opts.map(o=>o.value));
        for(const name of names){
            await page.locator('#catalog').selectOption(name);
            const t=await shown(name);
            assert.equal(t.mode,'both');assert.equal(t.ratio,'50');
        }
        await save('end','reading');
        await page.locator('#next').click();
        await shown('aerial');
        await page.locator('#about').click();
        assert.equal(await page.locator('#guide').isVisible(),true);
        await page.keyboard.press('Escape');
    }
    assert.deepEqual(requests,[]);assert.deepEqual(errors,[]);
    await page.close();
    return {small,proof,requests,errors};
}

async function run(){
    fs.mkdirSync(out);
    const file=fs.readFileSync(html);
    const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',headless:true,
        timeout:210000,args:['--disable-background-networking','--disable-breakpad']});
    try{
        const record={input:sha(file),bytes:file.length,browser:browser.version(),checks:[]};
        for(const small of [false,true])record.checks.push(await inspect(browser,file,small));
        fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'});
    }finally{
        await browser.close();
    }
}
run().catch(e=>{console.error(e);process.exitCode=1});
