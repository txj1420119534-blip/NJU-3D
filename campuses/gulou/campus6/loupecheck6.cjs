/* Offline checks for both editions of the album. The synthetic origin is
 * intercepted inside Chromium. No file server or network access needed. */
'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('playwright')
const {createHash}=require('node:crypto')
const [file,out]=process.argv.slice(2)
const folder=path.dirname(file)
const bytes=fs.readFileSync(file)
const sha=createHash('sha256').update(bytes).digest('hex')
const edition=JSON.parse(bytes.toString('utf8').split('id="edition">')[1].split('</script>')[0])
const items=edition.images
assert.equal(items.length,30)
const records={sha,embedded:edition.embedded,proof:edition.proof,layouts:[]}
const origin='https://album.test/'
const safe=new Set(items.filter(r=>/^\d\d-[a-z_]+\.jpg$/.test(r.file)).map(r=>r.file))
assert.equal(safe.size,edition.embedded?0:30)
const wait=180000
const issues=[]
async function audit(b,mode,w,h,dpr){
 const mobile=mode!=='desk'
 const viewport={width:w,height:h}
 const p=await b.newPage({viewport,deviceScaleFactor:dpr,hasTouch:mobile,
      isMobile:mobile,offline:true,reducedMotion:'reduce'})
 const audit={mode,viewport,dpr,files:[],pictures:[],views:[]}
 p.on('pageerror',e=>issues.push(e.message))
 p.on('console',m=>{if(m.type()==='error')issues.push(m.text().slice(0,180))})
 p.setDefaultTimeout(wait)
 await p.route('**/*',async route=>{
    const url=route.request().url().split('#')[0]
    if(url===origin+'Gulou.html')
       return route.fulfill({status:200,contentType:'text/html; charset=utf-8',body:bytes})
    if(url.startsWith(origin)&&safe.has(url.slice(origin.length))){
        const jpeg=url.slice(origin.length)
        audit.files.push(jpeg)
        return route.fulfill({status:200,contentType:'image/jpeg',path:path.join(folder,jpeg)})
    }
    if(url===origin+'favicon.ico')return route.fulfill({status:204})
    issues.push(url.slice(0,130));return route.abort()
 })
 const snap=async label=>{
   const name=mode+'-'+label+'.jpg'
   await p.screenshot({path:path.join(out,name),quality:94,type:'jpeg',scale:'css'})
   audit.pictures.push(name)
 }
 const press=k=>p.keyboard.press(k)
 const pin=async(id,n)=>{
   if(!edition.plan)return
   await p.waitForFunction(([id,n])=>{
     const c=document.getElementById(id)
     return Number(c.dataset.index)===n&&c.clientWidth>20
   },[id,n],{timeout:35000})
   const rgba=await p.evaluate(id=>{
     const c=document.getElementById(id)
     const [x,y]=c.dataset.pin.split(',').map(Number)
     const sx=Math.floor(x*c.width/c.clientWidth),sy=Math.floor(y*c.height/c.clientHeight)
     return Array.from(c.getContext('2d').getImageData(sx,sy,1,1).data)
   },id)
   assert.deepEqual(rgba,[255,207,117,255])
 }
 const click=k=>p.locator('#'+k).click()
 const arrive=i=>p.waitForFunction(n=>document.querySelector('#image').style.opacity==='1'&&
     !document.querySelector('#notice').textContent&&
     document.querySelector('#count').textContent===String(n).padStart(2,'0')+' / 30',i)
 const check=async i=>{
    await arrive(i)
    const r=items[i-1]
    const d=await p.evaluate(()=>{
        const q=x=>document.querySelector(x),pic=q('#image').getBoundingClientRect()
        const st=q('#stage').getBoundingClientRect(),sel=q('nav [aria-current=true]').getBoundingClientRect()
        return {size:[q('#image').naturalWidth,q('#image').naturalHeight],
           title:q('#title').textContent,hash:location.hash,hidden:q('#panel').hidden,
           inside:pic.width<=st.width+1&&pic.height<=st.height+1,
           contact:!!q('#reel').offsetWidth,
           tab:sel.left>=-1&&sel.right<=innerWidth+1,
           scroll:[document.body.scrollWidth,document.body.scrollHeight,innerWidth,innerHeight],
           overflow:document.body.scrollWidth>innerWidth||document.body.scrollHeight>innerHeight}
    })
    assert.deepEqual(d.size,r.size)
    assert.equal(d.title,r.title)
    assert.equal(d.hash,'#'+r.code)
    assert.ok(d.inside&&!d.overflow,JSON.stringify(d))
    if(d.contact)assert.ok(d.tab,JSON.stringify(d))
    audit.views.push(i)
 }
 await p.goto(origin+'Gulou.html#'+items[0].code,{waitUntil:'load'})
 await check(1)
 if(mode==='portrait'||mode==='small')await pin('bearing',1)
 await snap('cover')
 if(mode==='desk'){
   for(let i=2;i<=30;i++){
     await press('ArrowRight')
     await check(i)
   }
   await press('Home')
   await arrive(1)
 }else{
   await click('next');await check(2)
   await click('prev');await check(1)
 }
 await press('1')
 assert.equal(await p.textContent('#zoom'),'100%')
 const native=await p.evaluate(()=>document.querySelector('#image').getBoundingClientRect().width*window.devicePixelRatio)
 assert.ok(Math.abs(native-items[0].size[0])<.01)
 await snap('pixel')
 await press('0')
 await click('blind')
 assert.equal(await p.isVisible('#bearing'),false)
 assert.equal(await p.isVisible('#vignette'),false)
 assert.equal(await p.textContent('#title'),'')
 await click('prev')
 await arrive(30)
 assert.equal(await p.textContent('#title'),'')
 assert.equal(await p.getAttribute('nav [aria-current=true]','aria-label'),'30')
 await snap('quiz')
 await click('info')
 await pin('location',30)
 assert.equal(await p.isVisible('#panel'),true)
 assert.equal(await p.textContent('#title'),items[29].title)
 assert.equal(await p.textContent('#story'),items[29].body)
 await snap('note')
 await click('close')
 await click('quiet')
 assert.equal(await p.isVisible('#bearing'),false)
 assert.equal(await p.isVisible('header'),false)
 await snap('clear')
 await click('show')
 assert.equal(await p.isVisible('header'),true)
 await press('Home')
 await arrive(1)
 if(mode==='desk'){
   assert.equal(new Set(audit.files).size,safe.size)
   await p.locator('nav button').nth(14).click()
   await check(15)
   await p.locator('#stage').dblclick()
   assert.equal(await p.evaluate(()=>document.querySelector('#stage').classList.contains('grab')),true)
   await press('Escape')
 }
 if(mode==='portrait'){
   const client=await p.context().newCDPSession(p)
   const touch=(type,points)=>client.send('Input.dispatchTouchEvent',{
      type:'touch'+type,touchPoints:points.map(([x,y],id)=>({x,y,id}))})
   await touch('Start',[[299,326]])
   await touch('Move',[[232,316]])
   await touch('Move',[[71,317]])
   await touch('End',[])
   await check(2)
   const dim=()=>p.evaluate(()=>document.querySelector('#image').getBoundingClientRect().width)
   const before=await dim()
   await touch('Start',[[160,340],[230,340]])
   await touch('Move',[[130,340],[260,340]])
   await touch('Move',[[90,340],[300,340]])
   await touch('End',[])
   assert.ok(await dim()>before*2.4)
   await snap('pinch')
   await click('fit')
   assert.ok(Math.abs(await dim()-before)<1)
 }
 assert.deepEqual(issues,[])
 records.layouts.push(audit)
 fs.writeFileSync(path.join(out,mode+'.json'),JSON.stringify(audit,null,1),{flag:'wx'})
 console.log(mode,audit.views.length,audit.pictures.length,audit.files.length)
 await p.close()
}
async function run(){
 fs.mkdirSync(out,{recursive:false})
 const args=['--disable-background-networking','--disable-dev-shm-usage','--disable-gpu','--disable-breakpad']
 const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',headless:true,timeout:wait,args})
 try{
    await audit(b,'desk',1440,900,1)
    await audit(b,'portrait',390,844,3)
    await audit(b,'small',320,694,2)
    await audit(b,'side',844,390,2)
    assert.deepEqual(issues,[])
    fs.writeFileSync(path.join(out,'verification.json'),JSON.stringify(records,null,1),{flag:'wx'})
    console.log('Verified',records.sha,records.layouts.length,'displays')
 }finally{await b.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
