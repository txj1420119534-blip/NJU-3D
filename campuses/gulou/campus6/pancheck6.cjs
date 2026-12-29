/* Check packaged views offline in Chromium, including the fallback renderer.
 * Use the adjacent geometric test to compare the observed pixels to known rays.
 */
'use strict'
const {chromium}=require('playwright')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const [file,out,mode='desktop']=process.argv.slice(2)
const bytes=fs.readFileSync(file)
const meta=JSON.parse(fs.readFileSync(file.slice(0,-4)+'json','utf8'))
const sha256=createHash('sha256').update(bytes).digest('hex')
const wait=300000
assert.equal(sha256,meta.sha256)
assert.ok(['desktop','pocket','canvas','phone'].includes(mode))
const software=mode==='canvas'||mode==='phone',phone=mode==='pocket'||mode==='phone'
const size=phone?{width:390,height:844}:{width:1366,height:768}
const prefix=path.join(out,mode+'-')
async function audit(page){
 const data={sha256,mode,size,stills:[],errors:[],requests:[],samples:[],test:{},nodes:[]}
 const problems=data.errors
 page.on('pageerror',e=>problems.push(e.message))
 page.on('console',m=>{if(m.type()==='error')problems.push(m.text().slice(0,160))})
 page.on('request',r=>{if(!r.url().startsWith('data:'))data.requests.push(r.url().slice(0,110))})
 await page.setContent(bytes.toString('utf8'),{waitUntil:'load',timeout:wait})
 const snap=async k=>{
   const name=mode+'-'+k+'.png'
   await page.screenshot({path:path.join(out,name),timeout:wait})
   data.stills.push(name)
 }
 const state=async()=>page.evaluate(()=>{
  const c=document.querySelector('canvas')
  const pos=c.dataset.position.split(' ').map(Number)
  return {index:pos[0],yaw:pos[1],pitch:pos[2],fov:pos[3],w:c.width,h:c.height,engine:c.dataset.engine,
   title:document.querySelector('h1').textContent,caption:document.querySelector('#tc').textContent}
 })
 const ready=async i=>{
  await page.waitForFunction(index=>{
   const c=document.querySelector('canvas')
   if(document.querySelector('#notice').textContent.includes('无法打开'))throw Error('Gallery failed')
   return c.dataset.ready==='1'&&Number(c.dataset.position.split(' ')[0])===index
  },i,{timeout:wait})
  const s=await state()
  assert.equal(s.engine,software?'Canvas':'WebGL')
  assert.ok(s.w>100&&s.h>100)
  return s
 }
 const sample=async tag=>{
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
  const s=await state()
  const pixels=await page.evaluate(()=>{
   const screen=document.querySelector('#sky'),buf=document.createElement('canvas')
   buf.width=screen.width;buf.height=screen.height
   const g=buf.getContext('2d',{willReadFrequently:true})
   g.drawImage(screen,0,0)
   const a=g.getImageData(0,0,buf.width,buf.height),result=[]
   for(let i=0;i<11;i++)for(let j=0;j<17;j++){
    const x=Math.floor(buf.width*(j+.424)/17)
    const y=Math.floor(buf.height*(i+.673)/11)
    const t=(x+y*buf.width)*4
    result.push([x,y,a.data[t],a.data[t+1],a.data[t+2]])
   }
   return result
  })
  assert.ok(pixels.some(p=>p[2]+p[3]+p[4]>55),tag+' underexposed')
  data.samples.push({tag,...s,pixels})
 }
 const change=async (index,section='list')=>{
  await page.locator('#'+section+' button').nth(index-1).click()
  const view=await ready(index)
  const checks=await page.evaluate(()=>{
   const get=s=>document.querySelector(s).getBoundingClientRect()
   const title=get('#title'),right=get('#reset'),left=get('#minus')
   return {current:document.querySelectorAll('#list [aria-current=true]').length,
     overflow:document.documentElement.scrollWidth-innerWidth,
     collision:title.right>left.left&&title.top<right.bottom&&title.bottom>left.top}
  })
  assert.equal(checks.current,1)
  assert.equal(checks.overflow,0)
  assert.ok(!checks.collision,view.title+' collides with zoom')
  return view
 }
 await ready(meta.start)
 await page.keyboard.press('r')
 await sample('home')
 await snap('home')
 const ns=phone?[1,4,6,9,10,11,12]:Array.from({length:meta.nodes},(_,i)=>i+1)
 for(const i of ns){
  const st=await change(i)
  data.nodes.push(st)
  await sample('start-'+i)
  if(!phone||[4,11].includes(i))await snap(String(i).padStart(2,'0'))
  console.log(mode,st.index,st.title,st.yaw,st.pitch)
 }
 await page.locator('#openmap').click()
 assert.equal(await page.locator('#drawing [role=button]').count(),meta.nodes)
 await snap('map')
 await page.locator('#drawing [role=button]').nth(5).click()
 await ready(6)
 await page.keyboard.press('m')
 await change(9,'places')
 await page.locator('#openhelp').click()
 await snap('guide')
 await page.keyboard.press('Escape')
 await page.locator('#plus').click()
 await page.waitForFunction(()=>Number(document.querySelector('canvas').dataset.position.split(' ')[3])<60)
 await page.locator('#minus').click()
 await page.waitForFunction(()=>Number(document.querySelector('canvas').dataset.position.split(' ')[3])===64)
 await page.locator('#compass').click()
 await page.waitForFunction(()=>document.querySelector('#heading').textContent==='000°')
 await page.keyboard.press('h')
 assert.equal(await page.locator('body.quiet').count(),1)
 await sample('north')
 await snap('unframed')
 if(!phone){
  const key=async s=>{await page.keyboard.press(s)}
  // Move the viewing direction across meridians, four cube seams and both poles.
  for(let i=0;i<4;i++){
   for(let j=0;j<9;j++)await key('ArrowRight')
   await sample('turn-'+i)
  }
  for(let j=0;j<8;j++)await key('Shift+ArrowUp')
  await page.waitForFunction(()=>document.querySelector('#sky').dataset.position.split(' ')[2]==='90.000')
  await sample('up')
  for(let j=0;j<15;j++)await key('Shift+ArrowDown')
  await page.waitForFunction(()=>document.querySelector('#sky').dataset.position.split(' ')[2]==='-90.000')
  await sample('down')
  await key('n')
  await page.mouse.move(478,335);await page.mouse.down()
  await page.mouse.move(826,387,{steps:4});await page.mouse.up()
  await sample('drag')
  await page.mouse.wheel(0,-120)
  await page.waitForFunction(()=>Number(document.querySelector('#sky').dataset.position.split(' ')[3])<63)
  await key('r')
  await page.waitForFunction(()=>Number(document.querySelector('#sky').dataset.position.split(' ')[3])===64)
  await key(']');await ready(10)
  await key('[');await ready(9)
  await key('h')
 }else{
  await page.touchscreen.tap(196,400)
  assert.equal(await page.locator('body.quiet').count(),0)
  const client=await page.context().newCDPSession(page)
  const touch=(type,list)=>client.send('Input.dispatchTouchEvent',{type,touchPoints:list.map(([x,y],id)=>({x,y,id}))})
  await touch('touchStart',[[164,363],[222,395]])
  await touch('touchMove',[[102,323],[278,436]])
  await touch('touchEnd',[])
  await page.waitForFunction(()=>Number(document.querySelector('#sky').dataset.position.split(' ')[3])<53)
  await sample('pinch')
  await page.setViewportSize({width:844,height:390})
  await snap('landscape')
  await page.setViewportSize({width:320,height:694})
  await change(12)
  await snap('small')
 }
 assert.deepEqual(data.requests,[])
 assert.deepEqual(problems,[])
 fs.writeFileSync(prefix+'check.json',JSON.stringify(data,null,1),{flag:'wx'})
 console.log('Verified',mode,data.samples.length,'views',data.stills.length,'screenshots')
}
async function run(){
 fs.mkdirSync(out,{recursive:false})
 const args=['--disable-background-networking','--disable-dev-shm-usage','--disable-gpu-watchdog','--disable-breakpad']
 if(software)args.push('--disable-webgl')
 else args.push('--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader')
 const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',headless:true,timeout:wait,args})
 try{
  const page=await b.newPage({viewport:size,offline:true,hasTouch:phone,isMobile:phone,reducedMotion:'reduce'})
  page.setDefaultTimeout(wait)
  await audit(page)
 }finally{await b.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
