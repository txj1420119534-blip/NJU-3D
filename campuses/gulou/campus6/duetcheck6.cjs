// Exercise the exact stand-alone release in an offline browser fixture.
// There is a single response. The moving halves must be in ONE video.
'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {chromium}=require('playwright')
const [src,out,profile='desktop']=process.argv.slice(2)
const digest=b=>createHash('sha256').update(b).digest('hex')
const book=JSON.parse(fs.readFileSync(src.replace(/\.html$/,'.json')))
const phone=['phone','small','landscape'].includes(profile)
const [width,height]=({desktop:[1440,900],phone:[390,844],small:[320,695],landscape:[667,375],still:[1120,830]})[profile]
const url='https://reel.invalid/duet.html'
const info={profile,width,height,requests:0,saved:[],issues:[],positions:[],shots:[]}
const timeout=180000
async function check(browser){
 const page=await browser.newPage({viewport:{width,height},isMobile:phone,hasTouch:phone,offline:true,
     acceptDownloads:true,deviceScaleFactor:1,reducedMotion:'reduce'})
 page.setDefaultTimeout(timeout)
 if(profile==='still')await page.addInitScript(()=>{HTMLMediaElement.prototype.canPlayType=()=>''})
 page.on('pageerror',e=>info.issues.push(String(e).slice(0,180)))
 page.on('console',m=>{if(m.type()==='error')info.issues.push(m.text().slice(0,180))})
 await page.route('**/*',async r=>{
   if(r.request().url().split('#')[0]!==url){info.issues.push(r.request().url().slice(0,95));return r.abort()}
   info.requests++
   await r.fulfill({path:src,contentType:'text/html;charset=utf-8',status:200})
 })
 const get=s=>page.locator(s)
 const click=s=>phone?get(s).tap():get(s).click()
 const key=k=>page.keyboard.press(k)
 const attr=(s,k)=>get(s).getAttribute(k)
 const frame=async()=>Number(await attr('#view','data-frame'))
 const shot=async name=>{
    const file=path.join(out,name+'.jpg')
    await page.screenshot({path:file,quality:92,fullPage:phone})
    info.shots.push(name)
 }
 async function tick(){
   await page.evaluate(async()=>{
     await document.fonts.ready
     await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
   })
 }
 async function ready(still=false){
   await page.waitForFunction(still=>{
     const el=document.getElementById('view'),video=document.getElementById('roll')
     if(!document.getElementById('wait').hidden)return false
     if(still)return el.dataset.mode==='stills'&&photos&&cache===active
     return el.dataset.mode==='reel'&&video.readyState>=2&&!video.seeking&&latest===current
   },still)
   await tick()
   const state=await page.evaluate(()=>{
     const sel=q=>document.querySelector(q)
     const overflow=[...document.querySelectorAll('button,input,nav,canvas')].filter(element=>{
       const b=element.getBoundingClientRect()
       return b.width>0&&(b.left< -1||b.right>innerWidth+1)
     }).map(e=>e.id||e.tagName)
     const pic=sel('canvas'),ctx=pic.getContext('2d')
     const raw=ctx.getImageData(0,0,pic.width,pic.height).data
     let lo=255,hi=0,k=10287
     for(let i=0;i<raw.length;i+=124){
       lo=Math.min(lo,raw[i]);hi=Math.max(hi,raw[i])
       k=Math.imul(k^raw[i],16777619)>>>0
     }
     const a=sel('#view').dataset
     return {actual:innerWidth,extent:document.documentElement.scrollWidth,overflow,lo,hi,k,
             shot:a.shot,mode:a.mode,frame:Number(a.frame),size:[roll.videoWidth,roll.videoHeight]}
   })
   assert.equal(state.actual,width)
   assert(state.extent<=width)
   assert.deepEqual(state.overflow,[])
   assert(state.hi-state.lo>40)
   if(!still)assert.deepEqual(state.size,[book.atlas.width,book.atlas.double_height])
   return state
 }
 async function save(i,k){
    const start=page.waitForEvent('download')
    await click(k?'#later':'#earlier')
    const download=await start
    assert.equal(await download.failure(),null)
    const hash=digest(fs.readFileSync(await download.path()))
    assert.equal(hash,book.shots[i].pictures[k].sha256)
    info.saved.push({file:download.suggestedFilename(),sha256:hash})
 }
 await page.goto(url)
 await page.waitForFunction(()=>document.body.dataset.ready==='yes')
 assert.deepEqual(info.issues,[])
 const offline=profile==='still'
 await ready(offline)
 await shot('start')
 assert.equal(await get('#rail button').count(),book.shots.length)
 if(!offline){
    assert.equal(await frame(),0)
    const start=await ready()
    await click('#forward');assert.equal((await ready()).frame,1)
    await click('#back');assert.equal((await ready()).frame,0)
    await click('[data-cut=a]');const a=await ready()
    await click('[data-cut=b]');const b=await ready()
    assert.equal(new Set([a.k,b.k,start.k]).size,3)
    await click('[data-cut=both]')
    await click('#loop');await click('#speed')
    assert.equal(await attr('#loop','aria-pressed'),'true')
    assert.equal(await page.evaluate(()=>roll.playbackRate),.5)
    await click('#play')
    await page.waitForFunction(()=>!roll.paused&&latest>=3)
    await click('#play')
    const result=await ready()
    assert(result.frame>0&&result.frame<book.shots[0].frames)
    info.paused=result.frame
    await click('#loop');await click('#speed')
    await click('#full');await page.waitForFunction(()=>document.body.classList.contains('wide'))
    await click('#full');await page.waitForFunction(()=>!document.body.classList.contains('wide'))
    await ready()
 }
 if(!phone){
   const box=await get('#view').boundingBox()
   await page.mouse.move(box.x+box.width*.5,box.y+box.height*.55)
   await page.mouse.down()
   await page.mouse.move(box.x+box.width*.65,box.y+box.height*.56,{steps:3})
   await page.mouse.up()
   assert(Number(await attr('#handle','aria-valuenow'))>=63)
   await get('#handle').focus();await key('Home')
   assert.equal(await attr('#handle','aria-valuenow'),'2')
   await key('End');await key('Shift+ArrowLeft')
   assert.equal(await attr('#handle','aria-valuenow'),'88')
   await key('Home')
   for(let j=0;j<5;j++)await key('Shift+ArrowRight')
 }
 console.log(profile,'first frames',info.paused)
 for(const [i,s] of book.shots.entries()){
    if(book.shots.length>1)await click('#rail button:nth-child('+(i+1)+')')
    else if(!offline){await get('#seek').focus();await key('Home')}
    let r=await ready(offline)
    if(!offline){
      if(i>0){
        await click('#back');assert.equal((await ready()).frame,s.first-1)
        await click('#forward');assert.equal((await ready()).frame,s.first)
      }
      assert.equal(r.frame,s.first);assert.equal(r.shot,s.name)
      await click('#stepView')
    }
    r=await ready(true)
    assert.equal(r.shot,s.name);assert.equal(r.frame,s.key)
    await click('#actual')
    assert.equal(await attr('#actual','aria-pressed'),'true')
    const zoomed=await ready(true)
    if(book.shots.length>1||phone||book.shots[0].pictures[0].size[0]>1440)
       assert.notEqual(r.k,zoomed.k)
    info.positions.push([s.name,r.frame,zoomed.k])
    if(i===0||s.name==='leaf')await shot('crop-'+s.name)
    if(profile==='desktop'){
      await save(i,0);await save(i,1)
    }
    if(!offline){
      await click('#stepView')
      assert.equal((await ready()).frame,s.key)
    }
    assert.deepEqual(info.issues,[])
 }
 if(!offline){
    await get('#seek').focus();await key('End')
    assert.equal((await ready()).frame,book.frames-1)
    await key('Home');assert.equal((await ready()).frame,0)
 }
 assert.equal(info.requests,1)
 assert.deepEqual(info.issues,[])
 await page.close()
}
async function main(){
 assert.equal(book.file,path.basename(src))
 assert.equal(digest(fs.readFileSync(src)),book.sha256)
 fs.mkdirSync(out)
 const b=await chromium.launch({headless:true,timeout,executablePath:process.env.CHROME||'/usr/bin/chromium',
    args:['--disable-background-networking','--disable-breakpad','--disable-dev-shm-usage','--disable-webgl']})
 try{
    await check(b)
    fs.writeFileSync(path.join(out,'checks.json'),JSON.stringify(info,null,2),{flag:'wx'})
    console.log('Verified',profile,info.positions.length,'angles',info.saved.length,'exact pictures')
 }finally{await b.close()}
}
main().catch(e=>{console.error(e,info);process.exitCode=1})
