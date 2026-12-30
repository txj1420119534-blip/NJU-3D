/* Browser proof of a local extracted Tour. Every request is intercepted. */
'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {pathToFileURL}=require('node:url')
const {chromium}=require('playwright')
const [dir,record,out]=process.argv.slice(2)
const archive=JSON.parse(fs.readFileSync(record,'utf8'))
const files=archive.assets
const root='https://gulou.invalid/'
const wait=280000
const mime={html:'text/html; charset=utf-8',mp4:'video/mp4',txt:'text/plain',srt:'application/x-subrip'}
const known=name=>/^[\w.-]+\.(?:html|txt|mp4|srt)$/.test(name)&&Object.hasOwn(files,name)
const checksum=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const problems=[],proof=[]
async function test(b,shape,w,h,launch){
 const p=await b.newPage({viewport:{width:w,height:h},isMobile:w<650,hasTouch:w<650,offline:true,reducedMotion:'reduce'})
 p.setDefaultTimeout(wait)
 const data={shape,w,h,links:0,reached:[],names:[]}
 p.on('pageerror',e=>problems.push(e.message.slice(0,200)))
 p.on('console',m=>{if(m.type()==='error')problems.push(m.text().slice(0,200))})
 await entries(p)
 async function snap(tag){
    const name=shape+'-'+tag+'.jpg'
    await p.screenshot({path:path.join(out,name),quality:90,timeout:wait})
    data.names.push(name)
 }
 const goto=()=>p.goto(root+'index.html',{waitUntil:'domcontentloaded'})
 await goto()
 const audit=await p.evaluate(async()=>{
   await Promise.all([...document.images].map(el=>{el.loading='eager';return el.decode()}))
   const links=[...document.links]
   return {targets:links.map(a=>a.getAttribute('href')),
       outside:links.filter(a=>a.getBoundingClientRect().right>innerWidth+1).map(a=>a.innerText),
       scroll:document.documentElement.scrollWidth>innerWidth,width:innerWidth,images:document.images.length}
 })
 assert.deepEqual(audit.targets,archive.links)
 assert.deepEqual(audit.outside,[])
 assert(!audit.scroll)
 assert.equal(audit.images,archive.trial?13:14)
 data.links=audit.targets.length
 await snap('entry')
 if(!archive.trial){
   await p.locator('#rain').evaluate(n=>n.scrollIntoView())
   await snap('evening')
 }
 await p.locator('#places').evaluate(n=>n.scrollIntoView())
 await snap('positions')
 if(launch)await traverse(p,snap,data)
 proof.push(data)
 console.log(shape,data.links,data.reached.length,data.names.length)
 await p.close()
}
async function entries(p){
 await p.route('**/*',async route=>{
   const u=route.request().url().split('#')[0]
   const name=u.slice(root.length)
   if(u===root+'favicon.ico')return route.fulfill({status:204})
   if(!u.startsWith(root)||!known(name)){
      problems.push(u.slice(0,100))
      return route.abort()
   }
   const full=path.join(dir,name)
   const ext=name.split('.').at(-1),contentType=mime[ext]
   const range=route.request().headers().range
   if(ext==='mp4'&&range){
     const m=/^bytes=(\d+)-(\d*)$/.exec(range)
     assert(m)
     const n=files[name].bytes,s=Number(m[1]),e=Math.min(n-1,m[2]?Number(m[2]):n-1)
     const body=fs.readFileSync(full).subarray(s,e+1)
     return route.fulfill({status:206,contentType,headers:{
        'accept-ranges':'bytes','content-range':'bytes '+s+'-'+e+'/'+n,'content-length':String(body.length)
     },body})
   }
   return route.fulfill({status:200,contentType,path:full})
 })
}
async function traverse(p,snap,data){
    const enter=async (name,fn)=>{
      await p.goto(root+'index.html',{waitUntil:'domcontentloaded'})
      await p.locator('a[href="'+name+'"]').first().click()
      await p.waitForURL(root+name)
      await p.waitForFunction(fn)
      await snap('target'+data.reached.length)
      data.reached.push(name)
    }
    await enter('Screen.html#F0481',()=>document.querySelector('#film').dataset.loaded==='1024'
         &&Number(document.querySelector('#plan').dataset.frame)===481&&document.querySelector('video').readyState>=2
         &&!document.querySelector('video').seeking&&document.querySelector('video').paused)
    if(archive.linked){
       await p.locator('#crossing').click()
       await p.waitForURL(root+'Gulou-06.html#F0481')
       await p.waitForFunction(()=>document.querySelector('#welcome').hidden
          &&tour.mode==='director'&&!tour.playing&&!tour.waiting&&tour.frame===481)
       await snap('director')
       await p.evaluate(()=>{location.hash='F0795'})
       await p.waitForFunction(()=>tour.frame===795&&!tour.waiting)
       await p.locator('#crossing').click()
       await p.waitForURL(root+'Screen.html#F0795')
       await p.waitForFunction(()=>document.querySelector('#plan').dataset.frame==='795'
          &&document.querySelector('video').readyState>=2&&!document.querySelector('video').seeking)
       await snap('rejoined')
       data.reached.push('Gulou-06.html#F0481','Screen.html#F0795')
    }
    await enter('Gulou-360.html#9',()=>document.querySelector('#sky').dataset.ready==='1'
         &&document.querySelector('#sky').dataset.position.split(' ')[0]==='9')
    await enter('Gulou-Prints.html#rabe',()=>document.querySelector('#image').style.opacity==='1'
         &&document.querySelector('#count').textContent==='15 / 30')
    await enter('Gulou-06-Compare.html#hall',()=>document.querySelector('#stage').dataset.name==='hall'
         &&document.title.length>0&&Array.from(document.images).some(i=>i.naturalWidth>500))
}
// On an unmanaged browser --file can also exercise file links directly.
// In a managed environment use the same offline entries as on desktop.
async function touch(b,raw){
 const p=await b.newPage({viewport:{width:320,height:694},isMobile:true,hasTouch:true,
                           offline:true,reducedMotion:'reduce'})
 p.setDefaultTimeout(wait)
 const url=s=>raw?pathToFileURL(path.join(dir,s)).href:root+s
 if(!raw)await entries(p)
 p.on('pageerror',e=>problems.push(e.message.slice(0,200)))
 p.on('request',r=>{
   const u=r.url()
   if((raw||!u.startsWith(root))&&!u.startsWith('file:')&&!u.startsWith('blob:')&&!u.startsWith('data:'))
     problems.push(u.slice(0,120))
 })
 const names=[]
 async function link(name,to){
   const a=p.locator('#crossing')
   await a.scrollIntoViewIfNeeded()
   await p.waitForFunction(h=>document.querySelector('#crossing')?.getAttribute('href')===h,to)
   const bounds=await a.evaluate(el=>{
     const r=el.getBoundingClientRect()
     return {inside:r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&r.top>=0,
             visible:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el,
             overflow:document.documentElement.scrollWidth-innerWidth}
   })
   assert(bounds.inside&&bounds.visible&&bounds.overflow<=0,JSON.stringify(bounds))
   const file='touch-'+name+'.jpg'
   await p.screenshot({path:path.join(out,file),quality:90})
   names.push(file)
   await a.tap()
 }
 const f=archive.trial?481:4901
 const stamp='#F'+String(f).padStart(4,'0')
 const screen=url('Screen.html')+stamp
 const inFilm=()=>p.waitForFunction(n=>document.querySelector('#plan')?.dataset.frame===String(n)
   &&document.querySelector('video').readyState>=2&&!document.querySelector('video').seeking,f)
 await p.goto(screen,{waitUntil:'domcontentloaded'})
 await inFilm()
 await link('film','Gulou-06.html'+stamp)
 await p.waitForURL(url('Gulou-06.html')+stamp)
 await p.waitForFunction(n=>document.querySelector('#welcome')?.hidden&&tour.mode==='director'
       &&!tour.playing&&!tour.waiting&&tour.frame===n,f)
 await link('walk','Screen.html'+stamp)
 await p.waitForURL(screen)
 await inFilm()
 proof.push({shape:'touch',raw,w:320,h:694,frame:f,names,links:2})
 console.log('touch',raw?'file':'archive',f,names.length)
 await p.close()
}
async function run(){
 fs.mkdirSync(out)
 for(const [name,row] of Object.entries(files)){
   assert(known(name))
   assert.equal(checksum(path.join(dir,name)),row.sha256)
 }
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/chromium',timeout:wait,
     args:['--disable-background-networking','--disable-breakpad','--disable-dev-shm-usage','--disable-webgl']})
 try{
    await test(b,'desktop',1440,900,true)
    await test(b,'phone',390,844,false)
    await test(b,'narrow',320,694,false)
    if(archive.linked)await touch(b,process.argv.includes('--file'))
    assert.deepEqual(problems,[])
    fs.writeFileSync(path.join(out,'result.json'),JSON.stringify({archive:archive.sha256,proof,problems},null,1),{flag:'wx'})
 }finally{await b.close()}
}
run().catch(e=>{console.error(e);if(problems.length)console.error(problems);process.exitCode=1})
