/* Exercise the local twilight prints with the exact shipped document bytes.
   The single input is intercepted before lookup. No web service is involved. */
'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {chromium}=require('playwright')
const [src,out]=process.argv.slice(2)
const record=JSON.parse(fs.readFileSync(src.replace(/\.html$/,'.json'),'utf8'))
const material=record.stock, porch=material?.series==='portico', crown=material?.series==='crown'
const count=material?(crown?5:porch?8:14):7, last=count-1
const hash=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const local=process.argv.includes('--from-file')
const url=local?require('node:url').pathToFileURL(src).href:'https://gulou.invalid/Light.html'
const issues=[],profiles=[]
const wait=90000

async function run(browser,tag,width,height){
  const isMobile=width<700
  const proof={tag,width,height,names:[],downloads:0,photos:[],requests:0}
  const page=await browser.newPage({viewport:{width,height},isMobile,hasTouch:isMobile,
          offline:true,reducedMotion:'reduce',acceptDownloads:true})
  page.setDefaultTimeout(wait)
  page.on('pageerror',e=>issues.push(e.message.slice(0,200)))
  page.on('console',m=>{if(m.type()==='error')issues.push(m.text().slice(0,200))})
  // Optional on workstations where direct file previews are available.
  // The default serves exactly the supplied file through an offline fixture.
  if(local)page.on('request',req=>{
    const target=req.url().split('#')[0]
    if(target===url)proof.requests++
    else issues.push(target.slice(0,100))
  })
  else await page.route('**/*',async r=>{
    const target=r.request().url().split('#')[0]
    if(target!==url){issues.push(target.slice(0,100));return r.abort()}
    proof.requests++
    await r.fulfill({status:200,contentType:'text/html; charset=utf-8',path:src})
  })
  async function shot(name){
    const file=tag+'-'+name+'.jpg'
    await page.screenshot({path:path.join(out,file),quality:92})
    proof.names.push(file)
  }
  const loc=q=>page.locator(q)
  const box=q=>loc(q).boundingBox()
  const key=k=>page.keyboard.press(k)
  const click=async q=>isMobile?loc(q).tap():loc(q).click()
  const mode=async()=>loc('[data-mode][aria-pressed=true]').getAttribute('data-mode')
  const dial=async()=>Number(await loc('#grip').getAttribute('aria-valuenow'))
  async function ready(i){
    const p=record.plates[i]
    await page.waitForFunction(t=>document.querySelector('h2').textContent===t&&
           document.getElementById('gate').style.visibility==='visible',p.title)
    await page.evaluate(async()=>{await document.fonts.ready
      await Promise.all([...document.images].map(i=>i.decode()))})
    const info=await page.evaluate(()=>{
      const id=k=>document.getElementById(k)
      const bounds=k=>{const r=id(k).getBoundingClientRect()
        return [r.left,r.top,r.width,r.height].map(x=>Math.round(x*64))}
      return {scroll:document.documentElement.scrollWidth>innerWidth,day:bounds('day'),night:bounds('night'),
         image:['day','night'].map(k=>[id(k).naturalWidth,id(k).naturalHeight]),
         failure:!id('failure').hidden,selected:[...id('rail').children].findIndex(a=>a.getAttribute('aria-current')==='true'),
         outside:[...document.querySelectorAll('button,a')].filter(n=>n.getBoundingClientRect().right>innerWidth+1
              ||n.getBoundingClientRect().left< -1).map(n=>n.id||n.textContent)}
    })
    assert.equal(info.selected,i);assert.equal(info.failure,false)
    assert.deepEqual(info.day,info.night)
    assert.equal(info.scroll,false)
    assert.deepEqual(info.outside,[])
    assert.deepEqual(info.image,[p.day,p.night].map(s=>[s.width,s.height]))
  }
  async function save(i,which){
    const promise=page.waitForEvent('download')
    await click('#'+which[0]+'File')
    const d=await promise
    const disk=await d.path(),p=record.plates[i][which]
    assert.equal(await d.failure(),null)
    assert.equal(fs.statSync(disk).size,p.bytes)
    assert.equal(hash(disk),p.sha256)
    const suffix=material?(which==='day'?'old':'finish')+'.'+material.extension:which+'.webp'
    assert(d.suggestedFilename().endsWith('-'+suffix))
    proof.downloads++
  }
  async function drag(x1,y1,x2,y2){
    const rect=await box('#gate')
    const move=(x,y,n)=>page.mouse.move(rect.x+x*rect.width,rect.y+y*rect.height,{steps:n})
    await move(x1,y1,1)
    await page.mouse.down()
    await move(x2,y2,9)
    await page.mouse.up()
  }
  const startId=isMobile?(material?last:1):0
  await page.goto(url+(isMobile?'#'+(startId+1):''),{waitUntil:'domcontentloaded'})
  await ready(startId)
  assert.equal(await loc('#rail button').count(),count)
  assert.equal(await mode(),'split')
  assert.equal(await dial(),42)
  await shot('arrival')
  await click('summary')
  assert(await loc('details').evaluate(el=>el.open))
  assert.equal(await loc('details a').count(),material?7:2)
  if(material){
    assert.equal(await loc('#sun').textContent(),'原版')
    assert.equal(await loc('#wet').textContent(),'新版')
    assert.equal(await loc('h1').textContent(),crown?'北大楼塔顶':porch?'北大楼南檐':'砖石与叶脉')
    assert.equal(await loc('#edition').textContent(),material.edition)
  }
  await click('summary')
  await loc('#gate').evaluate(el=>el.scrollIntoView({block:'center'}))
  if(!isMobile){
    await drag(.42,.53,.69,.49)
    assert(Math.abs(await dial()-69)<=1)
    await loc('#grip').focus()
    await key('Shift+ArrowLeft')
    assert(Math.abs(await dial()-59)<=1)
    await key('Home');assert.equal(await dial(),4)
    await key('End');assert(Math.abs(await dial()-96)<=1)
    await key('d');assert.equal(await mode(),'day')
    await key('n');assert.equal(await mode(),'night')
    await key('Space');assert.equal(await mode(),'day')
    await key('s');assert.equal(await mode(),'split')
    await drag(.96,.51,.52,.55)
    assert(Math.abs(await dial()-52)<=1)
    await key('=');assert.equal(await loc('#gate').getAttribute('data-zoom'),'yes')
    await key('-');assert.equal(await loc('#gate').getAttribute('data-zoom'),'no')
    // Arrows on the focused divider move its handle. Elsewhere they
    // cycle the photos, including the wrap from first to last.
    await loc('#reset').focus()
    await key('ArrowLeft');await ready(last)
    await key('ArrowRight');await ready(0)
  }else{
    const area=await box('#gate')
    await page.touchscreen.tap(area.x+area.width*.63,area.y+area.height*.46)
    assert(Math.abs(await dial()-63)<=1)
  }
  for(let i=0;i<count;i++){
    if(isMobile||i>=9)await click('#rail button:nth-child('+(i+1)+')')
    else await key(String(i+1))
    await ready(i)
    const view=await box('#gate')
    assert(view.y>=-1&&view.y+view.height<=height+1)
    if(!isMobile){
      for(const which of ['day','night'])await save(i,which)
    }
    if((!isMobile&&(!material||i%4===0))||i===0||i===5)await shot('pair'+(i+1))
    proof.photos.push(record.plates[i].title)
  }
  for(const name of ['night','day','split']){
    await click('[data-mode='+name+']');assert.equal(await mode(),name)
  }
  if(material){
    for(const [k,n] of [['#twice',2],['#pixel',1]]){
      await click(k);await ready(last)
      const native=await box('#night')
      assert(Math.abs(native.width-n*record.width)<.1)
      assert.equal(await loc(k).getAttribute('aria-pressed'),'true')
    }
    await click('#reset')
  }
  const start=await box('#night')
  await click('#detail');await ready(last)
  const a=await box('#night')
  assert(a.width>=start.width*1.99)
  const detail=await box('#gate')
  assert(detail.y>=-1&&detail.y+detail.height<=height+1)
  await shot('close')
  if(!isMobile){
    // A chosen detail can be exactly on the left or right limit.
    // Move first into available space, then exercise the return trip.
    const sign=detail.x-a.x>a.x+a.width-detail.x-detail.width?1:-1
    const distance=.09*detail.width
    assert(distance>20)
    await drag(.24,.63,.24+sign*.09,.56)
    const b=await box('#night')
    assert(Math.abs((b.x-a.x)*sign-distance)<2)
    await ready(last)
    await drag(.24+sign*.09,.56,.24,.63)
    const restored=await box('#night')
    assert(Math.abs(restored.x-a.x)<2)
    await ready(last)
    await key('0')
  }else await click('#reset')
  assert(await loc('#minus').isDisabled())
  await click('#plus');await click('#minus')
  assert(await loc('#minus').isDisabled())
  await click('#expand')
  await loc('#exit').waitFor({state:'visible'})
  await click('#next');await ready(0)
  await click('#prev');await ready(last)
  for(const name of ['night','day','split']){
    await click('#cycle');assert.equal(await mode(),name)
  }
  await shot('wide')
  await click('#inspect')
  assert.equal(await loc('#gate').getAttribute('data-zoom'),'yes')
  await ready(last)
  await shot('enlarge')
  await click('#inspect')
  await click('#exit')
  await loc('#exit').waitFor({state:'hidden'})
  await ready(last)
  assert.equal(proof.requests,1)
  console.log(tag,proof.photos.length,'pairs',proof.downloads,'saved and verified')
  profiles.push(proof)
  await page.close()
}

async function main(){
  assert.equal(record.file,path.basename(src))
  assert.equal(fs.statSync(src).size,record.bytes)
  assert.equal(hash(src),record.sha256)
  assert.equal(record.plates.length,count)
  fs.mkdirSync(out)
  const b=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/chromium',
      timeout:wait,args:['--disable-background-networking','--disable-breakpad','--disable-dev-shm-usage','--disable-webgl']})
  try{
    await run(b,'desktop',1440,900)
    await run(b,'phone',390,844)
    await run(b,'small',320,694)
    await run(b,'landscape',667,375)
    assert.deepEqual(issues,[])
    fs.writeFileSync(path.join(out,'result.json'),JSON.stringify({sha256:record.sha256,profiles,issues},null,2),{flag:'wx'})
  }finally{await b.close()}
}
main().catch(e=>{console.error(e,issues);process.exitCode=1})
