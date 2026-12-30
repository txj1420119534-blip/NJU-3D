// Layout-only pass for narrow phone, landscape and compact tablet. Generate
// controls through BuildingStudy. Renderer proof lives separately in headless.js.
const {chromium}=require('playwright');
const {readFileSync,mkdirSync,writeFileSync}=require('node:fs');
const path=require('node:path');
const read=name=>readFileSync(path.join(__dirname,name),'utf8');
const file=readFileSync(process.argv[2]),out=process.argv[3];
const start=file.indexOf('<script id="data"');
if(start<0)throw Error('HTML without embedded data');
const meta=JSON.parse(file.toString('utf8',file.indexOf('>',start)+1,file.indexOf('</script>',start)));
const sizes=[[320,568],[360,740],[375,667],[390,813],[430,932],[568,320],[592,334],
             [640,360],[667,375],[730,402],[812,375],[844,390],[896,414],
             [768,1024],[820,1060],[915,520],[1040,610],[1152,720],[1440,900]];
async function run(){
  mkdirSync(out);
  const browser=await chromium.launch({executablePath:process.env.CHROME||undefined,
    headless:true,args:['--disable-dev-shm-usage','--disable-background-networking']});
  const summary=[];
  try{
    const page=await browser.newPage({offline:true,isMobile:true,hasTouch:true});
    const template=read('index.html').split('<script')[0].replace('@@CSS@@',read('style.css'));
    await page.setContent(template+'</body></html>');
    await page.evaluate(info=>{window.meta=info;window.selected=null;},
                        {studies:meta.studies,marks:meta.marks});
    await page.addScriptTag({content:
      'const $=id=>document.getElementById(id),number=x=>String(x).padStart(2,"0");'+
      'const clamp=(x,l,h)=>Math.min(h,Math.max(x,l)),invalidate=()=>{};\n'+read('study.js')+
      '\nconst study=new BuildingStudy();study.painter={prepare(){}};'+
      '$("wait").hidden=true;study.choose("nanyong");study.mode("plan");'});
    for(const [width,height] of sizes){
      await page.setViewportSize({width,height});
      for(const scene of ['campus','study']){
        const info=await page.evaluate(scene=>{
          $('ui').hidden=scene!=='campus';$('study').hidden=scene!=='study';
          const bounds=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];};
          const controls=scene==='campus'?'header button,.controls button,#bottom button,#player input,#jump button':
                         '#study button,#study select,#cutDepth';
          const elements=[...document.querySelectorAll(controls)]
            .filter(e=>e.offsetWidth&&e.offsetHeight&&e.parentElement!==$('studyPins'));
          const problems=[],label=e=>e.id||e.textContent.trim();
          for(const el of elements){
            const [x,y,u,v]=bounds(el);
            if(x<-.02||u>innerWidth+.02||y<-.02||v>innerHeight+.02)problems.push('outside '+label(el));
            const hit=document.elementFromPoint((x+u)*.5,(y+v)*.5);
            if(!hit||!el.contains(hit))problems.push('covered '+label(el));
          }
          if(scene==='study'&&$('studyFrame').clientHeight<130)problems.push('short '+$('studyFrame').clientHeight);
          const collisions=scene==='study'?[['studyPrism','studyLand']]:[];
          for(const [l,r] of collisions){
            const a=bounds($(l)),b=bounds($(r));
            if(Math.min(a[2],b[2])>Math.max(a[0],b[0])&&Math.min(a[3],b[3])>Math.max(a[1],b[1]))
              problems.push('overlap '+l+' '+r);
          }
          return {viewport:[innerWidth,innerHeight],controls:elements.length,
            frame:bounds($('studyFrame')),problems};
        },scene);
        summary.push({scene,width,height,...info});
        if(width!==info.viewport[0])info.problems.push('width mismatch');
        if(info.problems.length||width===568||width===320||width===640||width===730){
          console.log(scene,width,height,info.problems.join(', '));
          await page.screenshot({path:path.join(out,scene+width+'.png')});
        }
      }
    }
  }finally{await browser.close();}
  writeFileSync(path.join(out,'screens.json'),JSON.stringify(summary,null,1)+'\n',{flag:'wx'});
  if(summary.some(s=>s.problems.length))process.exitCode=1;
  else console.log('layout checked',summary.length,'cases');
}
run().catch(err=>{console.error(err);process.exitCode=1;});
