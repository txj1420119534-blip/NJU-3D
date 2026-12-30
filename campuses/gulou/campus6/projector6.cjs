/* Exercise both editions in an offline browser. The fourth argument, if
   present, names the sibling MP4 of a separate-file distribution. */
'use strict'
const {chromium}=require('playwright')
const fs=require('node:fs'),path=require('node:path')
const {createHash}=require('node:crypto'), assert=require('node:assert/strict')
const [html,master,out,print]=process.argv.slice(2)
const origin='https://gulou.invalid/'
async function project(page,seed,mobile){
 if(!print){
   if(mobile)await page.evaluate(n=>{location.hash='#F'+n},seed+31)
   return page.setContent(fs.readFileSync(html,'utf8'),{waitUntil:'domcontentloaded'})
 }
 assert.equal(path.dirname(path.resolve(html)),path.dirname(path.resolve(print)))
 const film=origin+encodeURIComponent(path.basename(print)), n=fs.statSync(print).size
 await page.route('**/*',async route=>{
   const req=route.request(),u=req.url()
   if(u===origin+'favicon.ico')return route.fulfill({status:204})
   if(u===origin+'Screen.html')return route.fulfill({contentType:'text/html',path:html})
   if(u!==film||req.method()!=='GET')return route.abort()
   const range=req.headers().range,contentType='video/mp4'
   if(!range)return route.fulfill({contentType,path:print})
   const m=/^bytes=(\d+)-(\d*)$/.exec(range)
   if(!m||+m[1]>=n)return route.fulfill({status:416})
   const a=+m[1],b=m[2]?Math.min(n-1,+m[2]):n-1
   if(a>b)return route.fulfill({status:416})
   const body=fs.readFileSync(print).subarray(a,b+1)
   return route.fulfill({status:206,contentType,body,headers:{
     'accept-ranges':'bytes','content-range':'bytes '+a+'-'+b+'/'+n,'content-length':String(body.length)}})
 })
 return page.goto(origin+'Screen.html'+(mobile?'#F'+(seed+31):''),{waitUntil:'domcontentloaded'})
}
const hash=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex')
async function examine(browser,mobile){
 const page=await browser.newPage({offline:true,isMobile:mobile,hasTouch:mobile,reducedMotion:'reduce',
    viewport:mobile?{width:390,height:844}:{width:1400,height:900}})
 const log=[],remote=[],errors=[]
 const tag=mobile?'phone':'screen'
 page.setDefaultTimeout(240000)
 page.on('request',r=>{
   if(print&&r.url().startsWith(origin))return
   if(!['file:','blob:','data:'].includes(new URL(r.url()).protocol))remote.push(r.url())
 })
 page.on('pageerror',e=>{errors.push(e.message);console.error(e)})
 page.on('console',m=>{if(m.type()==='error'){errors.push(m.text().slice(0,175));console.error(errors.at(-1))}})
 const snap=async name=>page.screenshot({path:path.join(out,tag+'-'+name+'.png'),fullPage:true,timeout:240000})
 const seed=mobile?JSON.parse(fs.readFileSync(master.slice(0,-4)+'.json','utf8')).start||0:0
 await project(page,seed,mobile)
 await page.waitForFunction(()=>document.querySelector('#film').dataset.loaded||
    !document.querySelector('#notice').hidden)
 const loaded=await page.evaluate(()=>[document.querySelector('#film').dataset.loaded,document.querySelector('#notice').textContent])
 console.log('Player',tag,loaded)
 assert.equal(loaded[0],'1024')
 await page.waitForFunction(()=>document.querySelector('video').readyState>=2)
 const qa=await page.evaluate(()=>({
   n:document.querySelectorAll('.shot').length,
   seek:document.querySelector('#scrub').max,master:data.full,
   dur:video.duration,fps:fps,screen:[innerWidth,document.documentElement.scrollWidth],
   marks:data.marks.length,meta:shots.map(s=>[s.first,s.stop,s.title]),from:start,
   last:stop,guide:data.subs.length,
   position:document.getElementById('atlas').getBoundingClientRect().toJSON()
 }))
 assert.equal(qa.screen[0],qa.screen[1])
 assert(Math.abs(qa.dur*qa.fps-1-Number(qa.seek))<.5)
 assert.equal(qa.n,qa.meta.length)
 assert(qa.n>=3)
 if(mobile){
   assert.equal(qa.from,seed)
   await page.waitForFunction(n=>!video.seeking&&video.paused&&
      Math.floor(video.currentTime*fps)===31&&Number($('plan').dataset.frame)===n,seed+31)
   qa.startBookmark=seed+31
 }
 await snap('entry')
 const anchor=Math.floor((qa.meta[1][0]+qa.meta[1][1])/2)
 await page.evaluate(k=>{location.hash='#F'+String(k).padStart(4,'0')},anchor)
 await page.waitForFunction(k=>!video.seeking&&video.paused&&
     Math.floor(video.currentTime*fps)===k-start&&Number($('plan').dataset.frame)===k,anchor)
 await page.evaluate(k=>{location.hash='#F'+k},qa.from)
 await page.waitForFunction(()=>video.paused&&!video.seeking&&video.currentTime<1/fps)
 qa.anchor=anchor
 await page.locator('#cc').click()
 await page.locator('#play').click()
 await page.waitForFunction(()=>video.currentTime>.35&&!video.paused)
 await page.locator('#play').click()
 await page.waitForFunction(()=>video.paused&&!video.seeking)
 await page.locator('#mute').click()
 assert.equal(await page.locator('video').evaluate(m=>m.muted),true)
 await page.locator('#mute').click()
 await page.locator('#rate').selectOption('1.25')
 assert.equal(await page.locator('video').evaluate(m=>m.playbackRate),1.25)
 await page.locator('#rate').selectOption('1')
 await page.locator('#entire').click()
 await snap('campus')
 await page.locator('#track').click()
 await page.locator('#plus').click()
 await page.locator('#minus').click()
 const rect=await page.locator('#plan').boundingBox()
 await page.mouse.move(rect.x+.48*rect.width,rect.y+.60*rect.height)
 await page.mouse.down()
 await page.mouse.move(rect.x+.55*rect.width,rect.y+.5*rect.height)
 await page.mouse.up()
 await page.locator('#track').click()
 const range=Array.from({length:qa.n},(_,i)=>i)
 const collect=mobile&&range.length>7?[0,1,3,11,21,41,47,49,51]:range
 for(const i of collect){
   const [f,g,title]=qa.meta[i]
   const f1=f-qa.from
   await page.locator('.shot').nth(i).click()
   await page.waitForFunction(v=>!video.seeking&&video.readyState>=2&&Math.floor(video.currentTime*fps+.001)===v,f1)
   const check=await page.evaluate(()=>{
     const canvas=document.createElement('canvas')
     canvas.width=64;canvas.height=27
     const ctx=canvas.getContext('2d')
     ctx.drawImage(video,0,0,64,27)
     const a=ctx.getImageData(0,0,64,27).data
     const avg=a.reduce((sum,v,i)=>sum+(i%4===1?v:0),0)/1728
     const active=document.querySelector('.shot[aria-current="true"]')
     return [Number($('plan').dataset.frame),Number(scrub.value),$('site').textContent,
        active.title,$('lens').textContent,$('alt').textContent,avg]
   })
   assert.equal(check[0],f)
   assert.equal(check[1],f1)
   assert.equal(check[2],title)
   assert(check[3].endsWith(title))
   assert(check[6]>4&&check[6]<252,JSON.stringify(check))
   log.push(check)
   if(i===2||qa.n>6&&[7,14,30,47].includes(i))await snap('cut'+pad(i+1))
 }
 await page.locator('#prev').click()
 await page.locator('#next').click()
 if(await page.locator('#section').isVisible()){
   // Confirm the actual ground measurement at every frame, without seeking
   // the movie 708 times. Test three physical, decoded frame seeks below.
   const info=await page.evaluate(()=>{
     const m=walk.trace
     return {first:walk.first,stop:walk.stop,count:m.length,risers:walk.risers.length,
       strikes:walk.strikes.length,distance:walk.horizontal_m,climb:walk.climb_m,
       residual:Math.max(...m.map(([d,z,e,h],i)=>Math.max(Math.abs(e-z-h),
             Math.abs(e-cameras[walk.first-start+i][2]))))}
   })
   assert.equal(info.count,708)
   assert.equal(info.risers,15)
   assert.equal(info.strikes,55)
   assert(info.residual<.003)
   await page.locator('#track').click()
   await page.locator('.shot').nth(0).click()
   await page.locator('#section').click()
   await page.waitForFunction(k=>!video.seeking&&Math.floor(video.currentTime*fps)===k-start&&
       Number($('plan').dataset.frame)===k&&$('section').getAttribute('aria-pressed')==='true',info.first)
   assert.equal(await page.locator('#alt').innerText(),'0 / 55')
   assert.equal(await page.locator('#plus').isVisible(),false)
   info.samples=[]
   for(const local of [209,452,677]){
     const pos=await page.evaluate(i=>[plotX(walk.trace[i][0]),h*.47],local)
     const action={position:{x:pos[0],y:pos[1]}}
     if(mobile)await page.locator('#plan').tap(action)
     else await page.locator('#plan').click(action)
     await page.waitForFunction(k=>!video.seeking&&video.paused&&
       Math.abs(Math.floor(video.currentTime*fps)+start-k)<9&&Number($('plan').dataset.frame)===frame,
       info.first+local)
     const sample=await page.evaluate(()=>{
       const k=frame-walk.first
       return {k,d:$('lens').textContent,h:$('bearing').textContent,n:$('alt').textContent,
         row:walk.trace[k],step:walk.strikes.filter(([f])=>f<k+1).length}
     })
     assert.equal(sample.n,sample.step+' / 55')
     assert.equal(sample.d,sample.row[0].toFixed(2)+' m')
     assert.equal(sample.h,sample.row[3].toFixed(2)+' m')
     info.samples.push(sample)
     if(local===452)await snap('walk')
   }
   await page.locator('#track').click()
   assert.equal(await page.locator('#plus').isVisible(),true)
   assert((await page.locator('#lens').innerText()).endsWith(' mm'))
   await page.evaluate(()=>{location.hash='#steps'})
   await page.waitForFunction(()=>!video.seeking&&frame===walk.first&&mode==='section')
   qa.walk=info
 }
 await page.locator('#chapter').selectOption({index:1})
 await page.waitForFunction(()=>!video.seeking&&Math.floor(video.currentTime*fps+.001)===0)
 assert.equal(await page.locator('#plus').isVisible(),true)
 await page.locator('#scrub').evaluate(r=>{r.value='14';r.dispatchEvent(new Event('input'))})
 await page.waitForFunction(()=>!video.seeking&&Number(scrub.value)===14)
 assert.notEqual(await page.locator('#caption').innerText(),'')
 await snap('subtitles')
 await page.locator('#showHelp').click()
 assert.equal(await page.locator('#guide').isVisible(),true)
 await page.keyboard.press('Escape')
 if(!mobile){
   await page.locator('#full').click()
   await page.waitForFunction(()=>document.fullscreenElement!==null)
   await snap('full')
   await page.evaluate(()=>document.exitFullscreen())
   await page.locator('#showQuality').click()
   await page.locator('#choice').setInputFiles({name:'wrong.mp4',mimeType:'video/mp4',buffer:Buffer.from('not the master')})
   await page.locator('#fileError').waitFor()
   await page.locator('#choice').setInputFiles(path.resolve(master))
   await page.waitForFunction(()=>film.dataset.loaded==='2048'&&video.readyState>=2&&!video.seeking)
   assert.equal(await page.locator('#scrub').inputValue(),'14')
   await snap('original')
   await page.locator('#showQuality').click()
   await page.locator('#resetSource').click()
   await page.waitForFunction(()=>film.dataset.loaded==='1024'&&video.readyState>=2&&!video.seeking)
   assert.equal(await page.locator('#scrub').inputValue(),'14')
 }
 await page.locator('#scrub').evaluate(r=>{r.value=String(Number(r.max)-2);r.dispatchEvent(new Event('input'))})
 await page.locator('#play').click()
 await page.waitForFunction(()=>video.ended)
 if(qa.last-qa.from<Number(qa.seek))assert.equal(await page.locator('#site').innerText(),'片尾')
 assert.deepEqual(errors,[])
 assert.deepEqual(remote,[])
 console.log('Checked',tag,log.length,'cuts',qa.dur,'seconds')
 await page.close()
 return {mobile,qa,log,errors,remote}
}
function pad(n){return String(n).padStart(2,'0')}
async function run(){
 fs.mkdirSync(out)
 const log={page:hash(html),master:hash(master),checks:[]}
 if(print)log.print=hash(print)
 const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',headless:true,
        timeout:240000,args:['--disable-background-networking','--disable-breakpad']})
 try{
    log.browser=b.version()
    for(const m of [false,true]){
      const check=await examine(b,m)
      assert.equal(check.qa.master,log.master)
      log.checks.push(check)
    }
    fs.writeFileSync(path.join(out,'verified.json'),JSON.stringify(log,null,2)+'\n',{flag:'wx'})
 }finally{await b.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
