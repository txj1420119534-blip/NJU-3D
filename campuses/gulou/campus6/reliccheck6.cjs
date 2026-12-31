/* Exercise the sealed HTML on a synthetic offline origin. The comparison
   target is an independent, CPU-side reconstruction from the stored bytes. */
'use strict'
const {chromium}=require('playwright')
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const {createHash}=require('node:crypto')
const digest=x=>createHash('sha256').update(x).digest('hex')
const [src,dir,mode='desktop']=process.argv.slice(2)
const sleep=220000
const url='https://surface.invalid/1919.html'
const specs={desktop:[1440,900],phone:[390,844],small:[320,670],landscape:[844,390],fallback:[1080,774],sample:[1330,908]}
const [width,height]=specs[mode],mobile=['phone','small','landscape'].includes(mode)
const record=JSON.parse(fs.readFileSync(src.replace(/\.html$/,'.json')))
const proof={file:record.file,mode,width,height,issues:[],shots:{},requested:0}
const errors=proof.issues
const folder=k=>path.join(dir,k)
async function check(browser){
 const page=await browser.newPage({viewport:{width,height},hasTouch:mobile,isMobile:mobile,
      acceptDownloads:true,offline:true,deviceScaleFactor:1,reducedMotion:'reduce'})
 const loc=q=>page.locator(q),box=q=>loc(q).boundingBox(),click=q=>mobile?loc(q).tap():loc(q).click()
 const attr=(q,id)=>loc(q).getAttribute(id),key=s=>page.keyboard.press(s)
 page.setDefaultTimeout(sleep)
 page.on('console',m=>{
   if(m.type()==='error'||(m.type()==='warning'&&!m.text().match(/GPU stall|software WebGL|SwiftShader|readpixels|ReadPixels/i))){
      errors.push(m.text().slice(0,480));console.log(errors.at(-1))
   }
 })
 page.on('pageerror',e=>{errors.push(String(e).slice(0,512));console.log(errors.at(-1))})
 await page.route('**/*',async route=>{
   if(route.request().url()!==url){
      errors.push(route.request().url().slice(0,130));return route.abort()
   }
   proof.requested++
   await route.fulfill({status:200,contentType:'text/html;charset=utf-8',path:src})
 })
 const shot=async (name,whole=false)=>{
   await page.waitForFunction(()=>!dirty||!renderer)
   assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
   const options={type:'jpeg',quality:89,path:folder(name+'.jpg'),animations:'disabled'}
   const data=whole?await page.screenshot(options):await loc('#stage').screenshot(options)
   proof.shots[name]=digest(data)
 }
 const save=async()=>{
   const pr=page.waitForEvent('download')
   await click('#export')
   const d=await pr
   assert.equal(d.suggestedFilename(),record.study?'Gulou-Study.glb':
       record.source.original_texture?'Gulou-1919-S.glb':'Gulou-1919.glb')
   const data=fs.readFileSync(await d.path())
   assert.equal(data.length,record.glb.bytes)
   assert.equal(digest(data),record.glb.sha256)
   assert.equal(data.readUInt32LE(8),data.length)
   const doc=JSON.parse(data.subarray(20,20+data.readUInt32LE(12)))
   assert.equal(doc.images.length,3)
   assert.equal(doc.materials.length,2)
   assert.equal(doc.meshes[0].primitives.length,2)
   const start=data.readUInt32LE(12)+28
   for(const [idx,kind] of ['albedo','orm','normals'].entries()){
     const it=doc.bufferViews[doc.images[idx].bufferView]
     const tex=data.subarray(start+it.byteOffset,start+it.byteOffset+it.byteLength)
     assert.equal(digest(tex),record.channels[kind].sha256)
   }
   proof.download=digest(data)
 }
 await page.goto(url,{waitUntil:'load'})
 await page.waitForFunction(()=>document.querySelector('#stage').dataset.ready!=null)
 if(mode==='fallback'){
   assert.equal(await attr('#stage','data-ready'),'poster')
   assert(await loc('#problem').isVisible())
   assert(!(await loc('#controls').isVisible()))
   assert(await loc('#still').isVisible())
   await shot('still',true)
   await save()
 }else{
   assert.equal(await attr('#stage','data-ready'),'yes')
   await page.waitForFunction(()=>Number(document.querySelector('#stage').dataset.frame)>0)
   assert(!(await loc('#problem').isVisible()))
   await shot('opening',true)
   assert.equal(await attr('[data-view=all]','aria-pressed'),'true')
   const a=await box('#stage')
   assert(a.x>=-1&&a.x+a.width<=width+1)
   if(mode!=='sample'){
     await click('[data-view=date]');await shot('year')
     await click('[data-lamp="2"]');await shot('reverse')
     assert.equal(await loc('#az').inputValue(),'64')
     assert(proof.shots.year!==proof.shots.reverse)
     await click('[data-mode="1"]')
     assert(await loc('#grain').isDisabled())
     if(mode==='desktop')await shot('matte')
     if(!mobile){
       for(const [k,label] of [[2,'base'],[3,'normals'],[4,'roughness']]){
         await click('[data-mode="'+k+'"]')
         assert(await loc('#az').isDisabled())
         await shot(label)
       }
     }
     await click('[data-mode="0"]')
     await click('[data-view=tool]')
     await loc('#grain').focus();await key('Home')
     assert.equal(await loc('#grain').inputValue(),'0')
     await shot('tool')
     await click('[data-view=back]')
     if(mode==='desktop')await shot('return')
     await click('#reset')
     await page.waitForFunction(()=>!dirty&&view.z===1)
     await click('#plus')
     // The zoom label is committed with the next GL frame, after the tap.
     await page.waitForFunction(()=>!dirty&&view.z>1)
     const zm=parseFloat(await loc('#zoom').textContent())
     assert.equal(zm,1.3)
     if(!mobile){
       const c=await box('#scene')
       const p=()=>page.evaluate(()=>[view.yaw,view.pitch,view.panX,view.panY])
       const before=await p()
       await page.mouse.move(c.x+.35*c.width,c.y+.54*c.height)
       await page.mouse.down();await page.mouse.move(c.x+c.width*.61,c.y+c.height*.4,{steps:2});await page.mouse.up()
       const mid=await p()
       assert(Math.abs(mid[0]-before[0])>22)
       await page.keyboard.down('Shift')
       await page.mouse.down();await page.mouse.move(c.x+c.width*.34,c.y+c.height*.46);await page.mouse.up()
       await page.keyboard.up('Shift')
       const end=await p()
       assert(Math.abs(mid[2]-end[2])>.11)
       await key('2');await key('q')
       assert.equal(await attr('[data-view=date]','aria-pressed'),'true')
       assert.equal(await attr('[data-lamp="0"]','aria-pressed'),'true')
     }
     await click('#large')
     await page.waitForFunction(()=>full)
     if(mode==='desktop'||mode==='phone')await shot('large')
     await click('#large');await page.waitForFunction(()=>!full)
     await click('#proof');assert(await loc('#still').isVisible())
     if(mode==='desktop'||mode==='small')await shot('plate',true)
     await click('#proof');assert(await loc('#scene').isVisible())
     await click('#reset')
     assert.equal(await attr('[data-mode="0"]','aria-pressed'),'true')
     if(!mobile)await save()
   }
   assert.equal(await attr('#stage','data-ready'),'yes')
   proof.frames=Number(await attr('#stage','data-frame'))
 }
 assert.deepEqual(errors,[]);assert.equal(proof.requested,1)
 await page.close()
}
async function run(){
 fs.mkdirSync(dir)
 assert.equal(record.sha256,digest(fs.readFileSync(src)))
 const args=['--disable-background-networking','--disable-breakpad','--disable-dev-shm-usage']
 if(mode==='fallback')args.push('--disable-webgl')
 else args.push('--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader')
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/chromium',timeout:sleep,args})
 try{
   await check(b)
   fs.writeFileSync(folder('checked.json'),JSON.stringify(proof,null,2)+'\n',{flag:'wx'})
   console.log(mode,'shots',Object.keys(proof.shots).length,'draws',proof.frames,'export',proof.download)
 }finally{await b.close()}
}
run().catch(e=>{console.error(e,errors);process.exitCode=1})
