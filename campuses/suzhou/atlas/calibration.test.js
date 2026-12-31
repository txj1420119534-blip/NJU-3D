// Exercise all matching source crops, including groups with no visible
// held-out observations. The source hyperlink is inspected, never fetched.
const assert=require('node:assert/strict');
module.exports=async({page,save,click,show,data,log,touch,canvas})=>{
  const report={cameras:0,groups:0,cases:0,empty:0,marks:0,held:0,clearHeld:0,touch};
  const text=async id=>(await page.locator('#'+id).textContent()).trim();
  for(const [name,d] of Object.entries(data.calibration||{})){
    const index=data.pictures.findIndex(v=>v.camera===name);
    assert(index>=0);
    const pos=String(index+1).padStart(2,'0');
    const tile=page.locator('#pictures button').nth(index);
    if(touch)await tile.tap();else await tile.click();
    await page.waitForFunction(p=>location.hash==='#views/'+p,pos);
    assert.equal(await text('measurePicture'),'量距与校准');
    await show(name);
    report.cameras++;
    await click('#photoMode');
    assert.equal(await page.getAttribute('#photoMode','aria-pressed'),'true');
    assert.equal(await page.getAttribute('#gateSource','href'),d.url);
    assert(await page.isHidden('#measureSide'));
    assert.equal(await page.isVisible('#gateTabs'),d.studies.length>1);
    for(const [i,group] of d.studies.entries()){
      if(i)await click('#gateTabs button:nth-child('+(i+1)+')');
      assert((await text('gateStats')).includes(group.name));
      if(name==='PondG14'){
        assert((await text('gateStats')).includes('同图复核'));
        assert((await text('gateRelated')).includes('14 个旧读点'));
      }
      if(name==='FieldV127'&&group.rows[0].part==='mountain_screen'){
        assert((await text('gateStats')).includes('后续复用'));
        assert((await text('gateRelated')).includes('坡道拟合'));
      }
      for(const s of [group.fit,group.other]){
        const shown=s.visible_rms_px===null?'无可见点':s.visible_rms_px.toFixed(2)+' px';
        assert((await text('gateStats')).includes(shown));
      }
      report.groups++;
      report.marks+=group.rows.length;
      for(const [check,clear] of [[false,false],[true,false],[true,true],[false,true]]){
        if(await page.isChecked('#onlyCheck')!==check)await click('#onlyCheck');
        if(await page.isChecked('#onlyClear')!==clear)await click('#onlyClear');
        const rows=group.rows.filter(p=>(!check||!p.fit)&&(!clear||!p.sight.blocked));
        const [at,count]=(await text('gatePos')).split(' / ').map(Number);
        assert.equal(count,rows.length);
        report.cases++;
        if(check&&clear)report.clearHeld+=count;
        if(check&&!clear)report.held+=count;
        assert(await page.evaluate(()=>{
          const panel=document.querySelector('.probeSide');
          return panel.scrollWidth<=panel.clientWidth+1;
        }),'sidebar overflow '+name);
        if(!count){
          assert.equal(at,0);
          assert(await page.isDisabled('#gateNext'));
          assert(await page.isHidden('#gateZoom'));
          report.empty++;
          continue;
        }
        assert.equal(await text('gateTarget'),rows[at-1].label);
        assert((await text('gateError')).includes(rows[at-1].error_px.toFixed(2)+' px'));
        if(name==='PondG14')assert((await text('gateError')).includes('同图复核'));
        if(name==='Passage786'&&check&&clear)assert.equal(count,32);
        if(check&&clear&&name==='FieldV127'&&group.rows[0].part==='mountain_screen'){
          assert.equal(count,1);
          assert((await text('gateError')).includes('复用点'));
          assert((await text('gateSight')).includes('坡道拟合时复用'));
        }
        if(check&&clear&&name==='PoolA16')assert((await text('gateSight')).includes('灌木'));
        if(count>1){
          await click('#gateNext');
          const next=at%count;
          assert.equal(await text('gateTarget'),rows[next].label);
          assert.equal(await text('gatePos'),(next+1)+' / '+count);
          await click('#gatePrev');
          assert.equal(await text('gatePos'),at+' / '+count);
        }
        if(!i&&!check&&!clear){
          // Test a point well away from the image boundary and zoom strip.
          const {width:w,height:h}=await canvas.boundingBox();
          const k=Math.min(w/d.width,h/d.height);
          const xy=([x,y])=>({x:w/2+(x-d.width/2)*k,y:h/2+(y-d.height/2)*k});
          const candidate=rows.map((p,j)=>{
            const pos=xy(p.mark);
            let delta=Infinity;
            for(const q of rows)if(q!==p)for(const r of [q.px,q.mark]){
              const t=xy(r);
              delta=Math.min(delta,Math.hypot(t.x-pos.x,t.y-pos.y));
            }
            return {j,pos,delta};
          }).filter(({pos:p})=>p.x>=9&&p.y>=9&&p.x<w-8&&p.y<h-8&&
                              (p.x>185||p.y<h-55)).sort((a,b)=>b.delta-a.delta)[0];
          if(candidate&&candidate.delta>4){
            const position=candidate.pos;
            if(touch)await canvas.tap({position});else await canvas.click({position});
            assert.equal(await text('gatePos'),(candidate.j+1)+' / '+count);
          }
          await save('gate-'+name);
          await click('#gateZoom');
          assert(!(await page.isDisabled('#probeFit')));
          if(name==='LinkA19'||name==='FieldV127')await save('gate-'+name+'-detail');
          await click('#probeFit');
          assert(await page.isDisabled('#probeFit'));
          if(rows.some(p=>p.alternatives)){
            const example=rows.findIndex(p=>p.alternatives);
            const now=+(await text('gatePos')).split(' / ')[0]-1;
            const delta=(example+count-now)%count;
            for(let j=0;j<Math.min(delta,count-delta);j++)
              await click(delta<count-delta?'#gateNext':'#gatePrev');
            assert.equal(await text('gatePos'),(example+1)+' / '+count);
            for(let j=1;j<=rows[example].alternatives.length;j++){
              const button='#gateCorners button:nth-child('+j+')';
              await click(button);
              assert.equal(await page.locator(button).getAttribute('aria-pressed'),'true');
              assert((await text('gateCorners')).includes('蓝色十字'));
            }
            await save('gate-'+name+'-returns');
            await click('#gateNext');
            assert(!(await text('gateCorners')).includes('蓝色十字'));
            await click('#probeFit');
          }
          if(!touch){
            await canvas.focus();
            const at=+(await text('gatePos')).split(' / ')[0];
            await page.keyboard.press('ArrowRight');
            assert.equal(await text('gatePos'),(at%count+1)+' / '+count);
          }
        }
      }
      await click('#onlyClear');
    }
    await click('#pickMode');
    assert(await page.isVisible('#measureSide'));
    assert(await page.isHidden('#surveySide'));
    await click('#probeExit');
    await page.locator('#probe').waitFor({state:'hidden'});
  }
  if(!data.preview){
    assert.equal(report.cameras,data.north?16:10);assert.equal(report.groups,data.north?19:13);
    assert.equal(report.cases,data.north?76:52);assert.equal(report.marks,data.north?498:311);
    assert.equal(report.held,data.north?175:126);assert.equal(report.clearHeld,data.north?137:101);
  }
  (log.surveys??=[]).push(report);
  console.log('calibration',JSON.stringify(report));
};
