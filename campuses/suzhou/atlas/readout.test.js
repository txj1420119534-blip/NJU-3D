// Run the survey controls before waiting for the Cycles queue. No photographs,
// substitutes for finished renders, or network access are needed here.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const text=file=>readFileSync(join(__dirname,file),'utf8');
const data=JSON.parse(readFileSync(process.argv[2],'utf8'));
async function run(){
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||undefined,
    args:['--disable-dev-shm-usage','--disable-background-networking']});
  const errors=[];
  try{
    const page=await browser.newPage({offline:true});
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',request=>errors.push(request.url()));
    const host=text('index.html').match(/<dialog id="probe"[\s\S]+?<\/dialog>/)[0];
    await page.setContent('<!doctype html><meta charset="UTF-8"><body>'+host+'</body>');
    await page.addScriptTag({content:text('calibration.js')});
    const result=await page.evaluate(data=>{
      const $=name=>document.getElementById(name);
      const box=$('probe'),canvas=$('sampling');
      box.showModal();
      canvas.width=720;canvas.height=440;
      const v={$,box,canvas,view:true,cx:360,cy:220,baseScale:.35,factor:1,mag:1,
        center(){this.mag=1;this.u=1;this.v=2;},
        draw(){if(g.active)g.paint(canvas.getContext('2d'),0,0,this.baseScale);}};
      const g=new GateOverlay(v);
      const check=(ok,t)=>{if(!ok)throw Error('readout '+t)};
      const seen={groups:0,observations:0,visible:0,held_out:0,visible_held_out:0,
                  reused:0,corner:0,cases:0,empty:0};
      for(const [name,d] of Object.entries(data.cameras)){
        g.reset(d);g.ready();v.mag=2;v.u=17;v.v=31;
        $('photoMode').click();
        for(const [i,group] of d.studies.entries()){
          seen.groups++;
          $('gateTabs').children[i].click();
          for(const [held,free] of [[false,false],[true,false],[true,true],[false,true]]){
            $('onlyCheck').checked=held;$('onlyClear').checked=free;
            $('onlyClear').onchange();
            const filtered=group.rows.filter(p=>(!held||!p.fit)&&(!free||!p.sight.blocked));
            check(filtered.length===g.rows.length,'selection count');
            seen.cases++;
            if(!filtered.length){
              check($('gateNext').disabled&&$('gateZoom').hidden,'empty state');
              seen.empty++;
            }
            for(const row of filtered){
              const p=g.current;
              check(p===g.rows[g.at]&&filtered.includes(p),'active');
              check($('gateError').textContent.includes(p.error_px.toFixed(2)),'rounded residual');
              check($('gateSight').textContent.includes(p.sight.blocked?'前景遮挡':'视线通达'),'visibility');
              if(!held&&!free){
                seen.observations++;
                if(!p.fit)seen.held_out++;
                if(!p.sight.blocked){seen.visible++;if(!p.fit)seen.visible_held_out++;}
                if($('gateError').textContent.includes('复用点')){
                  check(name==='FieldV127'&&['lower','upper'].includes(p.feature)&&!p.fit,'reused');
                  check($('gateSight').textContent.includes('坡道拟合时复用'),'caution');
                  seen.reused++;
                }
                if(name==='PoolA16'&&p.feature==='corner_flashing'){
                  check($('gateSight').textContent.includes('灌木'),'undergrowth');
                  seen.corner++;
                }
              }
              $('gateZoom').click();
              check(Number.isFinite(v.u+v.v)&&v.mag>1,'finite focus');
              if(filtered.length>1){
                const at=g.at;
                $('gateNext').click();
                check(g.at===(at+1)%filtered.length,'wraparound');
              }
            }
          }
          $('onlyClear').click();
        }
        $('pickMode').click();
        check(!g.active&&v.u===17&&v.v===31&&v.mag===2,'restore picking');
      }
      g.reset(null);g.ready();
      check($('gateMode').hidden&&$('surveySide').hidden&&!$('measureSide').hidden,'no camera');
      return seen;
    },data);
    for(const k of ['groups','observations','visible','held_out','visible_held_out']){
      assert.equal(result[k],data.stats[k],k);
    }
    assert.equal(result.reused,2);assert.equal(result.corner,1);
    assert.equal(result.cases,52);assert(result.empty>0);assert.deepEqual(errors,[]);
    console.log(result);
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
