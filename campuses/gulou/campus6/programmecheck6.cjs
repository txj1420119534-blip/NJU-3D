/* Play the actual publications under offline Chromium. The requested HTML
   and, for the sidecar edition, only the declared relative MP4s are served
   by interception, with byte ranges. No local web server or live URL. */
'use strict'
const {chromium}=require('playwright')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {execFileSync}=require('node:child_process')
const [file,base,news,out,how]=process.argv.slice(2)
const packed=how==='packed',quick=how==='quick',root='https://gulou.invalid/',address=root+'Theatre.html'
const wait=135000
function compareStill(src,picture,n,size){
   const img=fs.readFileSync(picture)
   assert.equal(img.subarray(1,4).toString(),'PNG')
   assert.deepEqual([img.readUInt32BE(16),img.readUInt32BE(20)],size)
   const w=384,h=Math.round(size[1]*w/size[0]),len=3*w*h
   function rgb(file,film){
     return execFileSync('ffmpeg',['-v','error','-xerror','-nostdin','-threads','1',
       ...(film?['-ss',String((n-1)/24)]:[]),'-i',file,'-an','-map','0:v:0','-filter_threads','1',
       '-vf','scale='+w+':'+h+':flags=area+accurate_rnd'+(film?':in_color_matrix=bt709':'')+',format=rgb24',
       '-frames:v',film?'3':'1','-threads','1','-f','rawvideo','-'],{maxBuffer:4*len})
   }
   const ref=rgb(src,true),decoded=rgb(picture,false)
   assert.equal(ref.length,3*len)
   assert.equal(decoded.length,len)
   const error=[0,1,2].map(offset=>{
     let acc=0
     for(let p=0;p<len;p++)acc+=(decoded[p]-ref[p+offset*len])**2
     return Math.round(Math.sqrt(acc/len)*1000)/1000
   })
   console.log('PNG',path.basename(src),n,'neighbour errors',error.join(' '))
   assert(error[1]<4)
   assert(error[1]<=Math.min(error[0],error[2])+.12)
   return {n,size,error}
}
const problems=[],passes=[]
const known=new Map()
const sha=async src=>{
  const h=createHash('sha256')
  for await(const block of fs.createReadStream(src))h.update(block)
  return h.digest('hex')
}
function failure(text){
   problems.push(String(text).slice(0,210))
   console.error(problems.at(-1))
}
function locationOf(k,filename){
   assert.equal(path.basename(filename),filename)
   return path.join(['North','FlightMobile','Ride'].includes(k)?news:base,filename)
}
async function run(browser,tag,width,height){
  const mobile=tag!=='desktop',profile={tag,width,height,files:[],captures:[],saves:[],stills:{},ranges:0,views:0}
  const page=await browser.newPage({viewport:{width,height},offline:true,isMobile:mobile,
                         hasTouch:mobile,reducedMotion:'reduce',acceptDownloads:true})
  page.setDefaultTimeout(wait)
  page.on('pageerror',failure)
  page.on('console',m=>{if(m.type()==='error')failure(m.text())})
  const prints=new Map()
  await page.route('**/*',async route=>{
    const req=route.request(),u=req.url().split('#')[0]
    const headers=req.headers()
    if(u===address&&req.method()==='GET'){
      profile.views++
      return route.fulfill({status:200,path:file,contentType:'text/html; charset=utf-8'})
    }
    if(u===root+'favicon.ico')return route.fulfill({status:204})
    if(packed||!prints.has(u)||req.method()!=='GET'){failure('Unlisted URL '+u);return route.abort()}
    const name=prints.get(u),n=fs.statSync(name).size,contentType='video/mp4'
    const r=headers.range
    if(!r)return route.fulfill({path:name,contentType})
    const m=/^bytes=(\d+)-(\d*)$/.exec(r)
    if(!m)return route.fulfill({status:416})
    const a=Number(m[1]),b=Math.min(n-1,a+4194303,m[2]?Number(m[2]):n-1)
    if(b<a)return route.fulfill({status:416})
    const body=Buffer.alloc(b+1-a)
    const fd=fs.openSync(name,'r')
    try{assert.equal(body.length,fs.readSync(fd,body,0,body.length,a))}
    finally{fs.closeSync(fd)}
    profile.ranges++
    return route.fulfill({status:206,body,contentType,headers:{
      'accept-ranges':'bytes','content-length':String(body.length),'content-range':'bytes '+a+'-'+b+'/'+n}})
  })
  // Keep the standalone HTML out of the node string heap. For the smaller
  // index we need to register the initial clip before parsing starts.
  if(!packed){
     const index=fs.readFileSync(file,'utf8')
     const data=JSON.parse(index.match(/id="films">(.+?)<\/script>/s)[1])
     for(const f of data)prints.set(root+f.copy.file,locationOf(f.key,f.copy.file))
  }
  const el=q=>page.locator(q)
  const click=async q=>mobile?el(q).tap():el(q).click()
  const key=k=>page.keyboard.press(k)
  const shot=async k=>{
    const name=tag+'-'+k+'.jpg'
    await page.screenshot({path:path.join(out,name),fullPage:true,quality:92})
    profile.captures.push(name)
  }
  await page.goto(address+(tag==='phone'?'#Gulou-830':''),{waitUntil:'domcontentloaded',timeout:wait})
  const list=await page.evaluate(()=>JSON.parse(document.getElementById('films').textContent)
    .map(({key,name,frames,copy,master,cuts,guide})=>({key,name,frames,copy,master,cuts,labels:guide.length})))
  assert.deepEqual(list.map(v=>v.key),list.length===3?['FlightMobile','Gulou','Dusk']:['North','Ride','Gulou','Dusk'])
  const load=async (i,master=false)=>{
    const f=list[i],which=master?'master':'copy',media=f[which]
    const p=locationOf(f.key,media.file)
    if(!known.has(p))known.set(p,await sha(p))
    assert.equal(known.get(p),media.digest)
    await page.waitForFunction(({key,which})=>{
      const v=document.querySelector('video')
      return v.dataset.edition===which&&v.dataset.loaded===key&&v.readyState>=1&&!v.seeking
    },{key:f.key,which})
    const info=await page.evaluate(async()=>{
       await document.fonts.ready
       await Promise.all([...document.images].map(i=>i.decode()))
       const v=document.querySelector('video'),$=id=>document.getElementById(id)
       const r=$('stage').getBoundingClientRect()
       return {size:[v.videoWidth,v.videoHeight],frames:v.duration*24,
         pos:[...document.querySelectorAll('.film')].findIndex(b=>b.getAttribute('aria-current')==='true'),
         keys:document.querySelectorAll('#chapterlist button').length,
         ext:document.documentElement.scrollWidth-innerWidth,ratio:r.width/r.height,
         incorrect:[...document.querySelectorAll('button,a,select,input')].filter(a=>{
           const b=a.getBoundingClientRect()
           return b.width>0&&(b.left< -1||b.right>innerWidth+1)
         }).map(a=>a.id||a.textContent),
         name:$('save').download,poster:!$('slate').hidden,toast:!$('toast').hidden,playing:!v.paused}
    })
    assert.equal(info.pos,i)
    assert.equal(info.name,media.file)
    assert.equal(info.keys,f.cuts.length)
    assert.equal(info.ext,0)
    assert.equal(info.toast,false)
    assert.deepEqual(info.incorrect,[])
    assert.deepEqual(info.size,media.size)
    assert(Math.abs(info.frames-f.frames)<.4)
    profile.files.push({file:media.file,frames:f.frames,px:info.size,chapters:info.keys,guide:f.labels})
    return info
  }
  const visibleFrame=async lower=>{
    await page.waitForFunction(n=>{
      const v=document.querySelector('video')
      return !v.paused&&!v.seeking&&!v.ended&&v.readyState>=2&&v.currentTime*24>=n
    },lower)
  }
  const still=async n=>{
    await page.waitForFunction(n=>{
      const v=document.querySelector('video')
      return v.paused&&v.readyState>=2&&!v.seeking&&Math.abs(v.currentTime*24-n)<.15
    },n)
  }
  const to=async n=>{
    await page.locator('#seek').evaluate((ctrl,n)=>{
       ctrl.value=n
       ctrl.dispatchEvent(new Event('input',{bubbles:true}))
    },n)
    await still(n)
  }
  const stop=async()=>{
     await page.evaluate(()=>document.querySelector('video').pause())
     await page.waitForFunction(()=>document.querySelector('video').paused&&!document.querySelector('video').seeking)
  }
  const save=async media=>{
     const result=page.waitForEvent('download')
     await click('#save')
     const item=await result
     assert.equal(item.suggestedFilename(),media.file)
     assert.equal(await item.failure(),null)
     const file=await item.path()
     assert.equal(await sha(file),media.digest)
     profile.saves.push(media.file)
  }
  const details=async n=>{
     await click('#details')
     await el('#frame').fill(String(n-1))
     await el('#frame').press('Enter')
     await still(n-1)
     await click('#inc')
     await still(n)
     assert.equal(await el('#frame').inputValue(),String(n))
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth),0)
     await shot('bench-'+n)
  }
  const extract=async(f,media,n)=>{
     await details(n)
     const result=page.waitForEvent('download')
     await click('#grab')
     const d=await result
     assert.equal(await d.failure(),null)
     assert.equal(d.suggestedFilename(),media.file.slice(0,-4)+'-F'+String(n).padStart(4,'0')+'.png')
     const png=await d.path()
     profile.stills[media.file]=compareStill(locationOf(f.key,media.file),png,n,media.size)
     await click('#details')
  }
  const initial=tag==='phone'?list.findIndex(v=>v.key==='Gulou'):0
  const start=await load(initial)
  if(!initial)assert(start.poster)
  else await still(830)
  await shot('entry')
  console.log(tag,'Opening',list[initial].key,start.size)
  if(mobile){
     await click(initial?'#play':'#open')
     await visibleFrame(initial?832:4)
     await stop()
     await click('.film[aria-current="true"]')
     await visibleFrame(3)
     await stop()
     await click('#sub')
     await to(18)
     assert(await el('#caption').isVisible())
     await shot('start')
     await click('#info')
     assert(await el('dialog').isVisible())
     await click('#x')
     await click('#auto')
     assert.equal(await el('#auto').getAttribute('aria-pressed'),'false')
     await click('#home')
     await load(0)
     await visibleFrame(3)
     await stop()
     await to(103)
     await shot('light')
     await details(104)
  }else{
     await click('#open')
     await visibleFrame(4)
     await key('k')
     await stop()
     await click('#volume')
     assert(await el('#movie').evaluate(x=>x.muted))
     await click('#volume')
     await click('#sub')
     await to(103)
     assert(await el('#caption').isVisible())
     await key('.');await still(104)
     await key(',');await still(103)
     await key('ArrowDown');await still(179)
     await key('ArrowUp');await still(103)
     await key('ArrowRight');await still(223)
     await key('ArrowLeft');await still(103)
     await el('#rate').selectOption('1.5')
     assert.equal(await el('#movie').evaluate(x=>x.playbackRate),1.5)
     await el('#rate').selectOption('1')
     await shot('chapter')
     await click('#full')
     await page.waitForFunction(()=>!!document.fullscreenElement)
     await shot('full')
     await click('#full')
     await page.waitForFunction(()=>!document.fullscreenElement)
     await el('#select').setInputFiles(locationOf(list[0].key,list[0].copy.file))
     await el('#toast').waitFor({state:'visible'})
     assert.equal(await el('#movie').getAttribute('data-edition'),'copy')
     await to(226)
     await click('#auto')
     await click('#play')
     await page.waitForFunction(()=>document.querySelector('video').ended)
     assert.equal(await el('#movie').getAttribute('data-key'),list[0].key)
     await click('#auto')
     await to(60)
     for(const [i,f] of list.entries()){
        const entry=await load(i)
        if(i){await visibleFrame(3);await stop()}
        const cue=f.cuts[1][0]
        await click('#chapterlist button:nth-child(2)')
        await visibleFrame(cue+2)
        await stop()
        await to(cue+12)
        await shot(f.key)
        if(!quick)await extract(f,f.copy,cue+12)
        if(packed)await save(f.copy)
        if(!quick){
           await el('#select').setInputFiles(locationOf(f.key,f.master.file))
           await load(i,true)
           await still(cue+12)
           await click('#play');await visibleFrame(cue+15);await stop()
           await to(cue+35)
           await shot(f.key+'-master')
           await extract(f,f.master,cue+35)
           await click('#edition')
           await load(i)
           await still(cue+35)
        }
        await to(f.frames-12)
        await click('#play')
        console.log(tag,f.key,'at tail',entry.size)
     }
     await page.waitForFunction(()=>document.querySelector('video').ended)
     assert.equal(await el('#movie').getAttribute('data-key'),'Dusk')
     await click('#home')
     await load(0)
     await visibleFrame(4)
     await stop()
  }
  assert.equal(profile.views,1)
  assert.deepEqual(problems,[])
  passes.push(profile)
  await page.close()
}
async function main(){
   fs.mkdirSync(out)
   const b=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/chromium',
        timeout:wait,args:['--disable-background-networking','--disable-breakpad','--disable-dev-shm-usage','--disable-webgl']})
   try{
      await run(b,'desktop',1440,900)
      await run(b,'phone',390,844)
      await run(b,'pocket',320,690)
      await run(b,'landscape',667,375)
      const log={sha256:await sha(file),bytes:fs.statSync(file).size,packed,passes,problems}
      fs.writeFileSync(path.join(out,'check.json'),JSON.stringify(log,null,2),{flag:'wx'})
   }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
