/* Verify the exact self-contained page, both GLBs and saved comparison.
   The only HTTP response is an offline, byte-for-byte test fixture. */
'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {chromium}=require('playwright')
const [src,out,profile='desktop']=process.argv.slice(2)
const digest=body=>createHash('sha256').update(body).digest('hex')
const receipt=JSON.parse(fs.readFileSync(src.replace(/\.html$/,'.json')))
const url='https://gate.invalid/VI.html'
const silent=profile==='fallback'
const touch=profile==='phone'||profile==='small'
const width=touch?(profile==='small'?320:390):1440,height=touch?(width===320?695:844):916
const issues=[]
const record={name:profile,width,height,pictures:[],views:[],exports:[],issues,requests:0}
const timeout=180000

function glb(raw){
 assert.equal(raw.readUInt32LE(0),0x46546c67)
 assert.equal(raw.readUInt32LE(8),raw.length)
 const stop=20+raw.readUInt32LE(12)
 const doc=JSON.parse(raw.subarray(20,stop).toString('utf8'))
 assert.equal(raw.readUInt32LE(stop),raw.length-stop-8)
 assert.equal(doc.materials.length,24)
 assert.equal(doc.images.length,12)
 assert.equal(doc.nodes.length,16)
 return {doc,binary:digest(raw.subarray(stop+8))}
}
async function run(browser){
 const page=await browser.newPage({viewport:{width,height},offline:true,acceptDownloads:true,
     isMobile:touch,hasTouch:touch,deviceScaleFactor:1,reducedMotion:'reduce'})
 page.setDefaultTimeout(timeout)
 page.on('pageerror',e=>issues.push(String(e).slice(0,250)))
 page.on('console',m=>{if(m.type()==='error'||m.text().includes('INVALID_'))issues.push(m.text().slice(0,400))})
 await page.route('**/*',async route=>{
   const id=route.request().url().split('#')[0]
   if(id!==url){issues.push(id.slice(0,100));return route.abort()}
   record.requests++
   await route.fulfill({status:200,contentType:'text/html;charset=utf-8',path:src})
 })
 const get=q=>page.locator(q)
 const click=q=>touch?get(q).tap():get(q).click()
 const box=q=>get(q).boundingBox()
 const key=k=>page.keyboard.press(k)
 const attr=(q,a)=>get(q).getAttribute(a)
 const shot=async name=>{
   const file=name+'.jpg'
   await page.screenshot({path:path.join(out,file),quality:90,fullPage:touch})
   record.pictures.push(file)
 }
 async function ready(expectStill=silent){
   await page.evaluate(async()=>{
     await document.fonts.ready
     await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
   })
   const state=await page.evaluate(()=>{
     const extent=document.documentElement.scrollWidth
     const off=[...document.querySelectorAll('button,input,nav,canvas')].filter(element=>{
       const b=element.getBoundingClientRect()
       return b.width>0&&(b.right>innerWidth+1||b.left< -1)
     }).map(e=>e.id||e.tagName)
     const s=document.getElementById('scene'),active=document.getElementById('frame')
     return {extent,off,actual:innerWidth,engine:active.dataset.engine,
       id:active.dataset.id,faces:s.dataset.faces,views:document.querySelectorAll('#rail button').length,
       status:document.querySelector('#status').textContent,
       error:s.hidden?0:s.getContext('webgl2').getError()}
   })
   assert.deepEqual(state.off,[])
   assert(state.extent<=state.actual)
   assert.equal(state.actual,width)
   assert.equal(state.error,0)
   assert.equal(state.engine,expectStill?'cycles':'webgl2')
   assert.equal(state.views,5)
   if(!silent)assert.equal(state.faces,'44200')
   return state
 }
 async function save(button,type){
   const wait=page.waitForEvent('download')
   await click(button)
   const item=await wait
   assert.equal(await item.failure(),null)
   const raw=fs.readFileSync(await item.path())
   record.exports.push({name:item.suggestedFilename(),bytes:raw.length,sha256:digest(raw)})
   if(type==='image'){
     assert.equal(raw.readUInt32BE(0),0x89504e47)
     assert(raw.readUInt32BE(16)>210&&raw.readUInt32BE(20)>180)
     fs.writeFileSync(path.join(out,'Frame.png'),raw,{flag:'wx'})
   }
   if(type==='edited'){
     fs.writeFileSync(path.join(out,'Edit.glb'),raw,{flag:'wx'})
   }
   return raw
 }
 async function pixels(){
   const value=await page.evaluate(()=>{
     const c=document.getElementById('scene'),g=c.getContext('webgl2')
     const rgba=new Uint8Array(c.width*c.height*4)
     g.readPixels(0,0,c.width,c.height,g.RGBA,g.UNSIGNED_BYTE,rgba)
     let low=255,high=0,crc=154117
     for(let i=0;i<rgba.length;i+=68){
        const lum=Math.round((rgba[i]*5+rgba[i+1]*10+rgba[i+2])/16)
        low=Math.min(low,lum); high=Math.max(high,lum)
        crc=Math.imul(crc^rgba[i],16777619)>>>0
     }
     return {low,high,crc}
   })
   assert(value.high-value.low>16)
   return value.crc
 }
 async function drag(x0,y0,x1,y1){
   const a=await box('#surface')
   const move=(x,y,n)=>page.mouse.move(a.x+a.width*x,a.y+a.height*y,{steps:n})
   await move(x0,y0,1);await page.mouse.down();await move(x1,y1,4);await page.mouse.up()
 }
 await page.goto(url+(touch?'#3':''),{waitUntil:'domcontentloaded'})
 await page.waitForFunction(()=>document.body.dataset.ready==='yes'||document.querySelector('#loading').textContent.includes('无法'))
 assert.deepEqual(issues,[])
 assert.equal(await attr('body','data-ready'),'yes')
 await ready();await shot('start')
 console.log(profile,'loaded',receipt.texture_size)
 if(!touch&&!silent){
   const base=await pixels()
   await click('summary')
   await click('#floor');await ready()
   assert.notEqual(base,await pixels())
   await click('#floor');await ready()
   assert.equal(base,await pixels())
   await click('summary')
   await page.evaluate(()=>window.scrollTo(0,0))
 }
 const names=['Gate','Letters','Red','Gold','Step']
 for(let j=0;j<5;j++){
    await click('#rail button:nth-child('+(j+1)+')')
    const details=await ready()
    assert.equal(details.id,names[j])
    record.views.push(details.id)
    if(j===1||j===4)await shot(details.id)
 }
 await click('#rail button:nth-child(3)')
 await click('[data-mode=pair]');await ready()
 assert(await get('#bar').isVisible())
 if(!touch){
   await drag(.5,.53,.698,.45)
   assert(Math.abs(Number(await attr('#bar','aria-valuenow'))-70)<=1)
   await get('#bar').focus();await key('Home')
   assert.equal(await attr('#bar','aria-valuenow'),'4')
   await key('End');await key('Shift+ArrowLeft')
   assert(Math.abs(Number(await attr('#bar','aria-valuenow'))-86)<=1)
   await drag(.864,.46,.44,.42)
 }
 await ready();await shot('pair')
 console.log(profile,'matched',record.views)
 if(silent){
   assert(await get('#lighting').isHidden());assert(await get('#still').isVisible())
   assert(await get('#proofs').isVisible());assert(await get('#switch').isHidden())
   await save('#export','image')
 }else{
   await click('#switch');await ready(true)
   assert(await get('#proofs').isVisible())
   assert(await get('#lighting').isHidden())
   await shot('proofs')
   await click('#switch');await ready()
   assert(await get('#proofs').isHidden())
   assert(await get('#bar').isVisible())
   await click('[data-mode=new]');await ready()
   const current=await pixels()
   await click('[data-mode=old]');await ready()
   const plain=await pixels()
   assert.notEqual(plain,current)
   await click('[data-mode=new]');await click('[data-light="2"]');await ready()
   assert.notEqual(await pixels(),current)
   if(!touch){
     const a=await pixels()
     await drag(.72,.44,.59,.51);await ready()
     assert.notEqual(a,await pixels())
     const before=await get('#scale').textContent()
     await page.mouse.wheel(0,-123);await ready()
     assert.notEqual(await get('#scale').textContent(),before)
     await click('#fit');await ready()
     assert.equal(await get('#scale').textContent(),before)
   }else{
     const c=await page.context().newCDPSession(page)
     const p=await box('#surface')
     const coords=k=>({x:p.x+k*p.width,y:p.y+p.height*.49})
     for(let s=0;s<4;s++){
       await c.send('Input.dispatchTouchEvent',{type:s?'touchMove':'touchStart',touchPoints:[coords(.7-s*.08)]})
     }
     await c.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
     await c.detach();await ready()
   }
   const prints=[]
   for(const j of [0,1,2,3]){
     await click('[data-pass="'+j+'"]');await ready()
     prints.push(await pixels())
     if(j===2&&!touch)await shot('normals')
   }
   assert.equal(new Set(prints).size,4)
   console.log(profile,'inspected',prints)
   await click('#reset');await ready()
   await click('#full');await get('#wideTag').waitFor({state:'visible'})
   await click('#next');assert.equal((await ready()).id,'Gold')
   await click('#back');assert.equal((await ready()).id,'Red')
   await click('#quit');await get('#wideTag').waitFor({state:'hidden'})
   await ready();await click('[data-mode=pair]')
   if(!touch){
     const initial=await save('#model','original')
     assert.equal(digest(initial),receipt.model)
     const a=glb(initial)
     await get('#depth').focus();await key('End')
     await get('#rough').focus();await key('Home');await ready()
     await save('#export','image')
     const adjusted=await save('#model','edited')
     const b=glb(adjusted)
     assert.deepEqual(a.doc.nodes,b.doc.nodes)
     assert.deepEqual(a.doc.meshes,b.doc.meshes)
     assert.equal(a.binary,b.binary)
     assert.equal(b.doc.asset.extras.bench.input,receipt.model)
     let count=0
     a.doc.materials.forEach((m,i)=>{
       const n=b.doc.materials[i]
       if(m.normalTexture){
          count++
          assert.equal(n.normalTexture.scale,m.normalTexture.scale*2)
          assert.equal(n.pbrMetallicRoughness.roughnessFactor,m.pbrMetallicRoughness.roughnessFactor*.25)
       }else assert.deepEqual(n,m)
     })
     assert.equal(count,19);record.modified=count
   }
 }
 assert.equal(record.requests,1);assert.deepEqual(issues,[])
 await page.close()
}
async function main(){
 assert.equal(receipt.file,path.basename(src))
 assert.equal(digest(fs.readFileSync(src)),receipt.sha256)
 fs.mkdirSync(out)
 const args=['--disable-background-networking','--disable-breakpad','--disable-dev-shm-usage']
 if(silent)args.push('--disable-webgl')
 else args.push('--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader')
 const b=await chromium.launch({headless:true,timeout,executablePath:process.env.CHROME||'/usr/bin/chromium',args})
 try{
    await run(b)
    fs.writeFileSync(path.join(out,'checked.json'),JSON.stringify(record,null,2),{flag:'wx'})
    console.log('Checked',profile,record.views,record.exports.map(e=>e.name))
 }finally{await b.close()}
}
main().catch(e=>{console.error(e,issues);process.exitCode=1})
