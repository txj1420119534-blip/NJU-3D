// Optical check on a real patch of the east gate forecourt. Compare one
// hardware-sample and 4x MSAA with a fresh 8x8 render of every reference pixel.
const {writeFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const path=require('node:path');

function studyPaving(){
  const r=renderer,pass=r.contact,gl=r.gl,canvas=r.canvas;
  const W=390,H=813,x=284,y=449,w=62,h=34,scale=8;
  const spec=meta.cameras.GateInside;
  if(!r.soft||gl.getParameter(gl.SAMPLES)!==0||canvas.clientWidth!==W||canvas.clientHeight!==H)
    throw Error('expect a single-sample software touch canvas');
  if(!r.detailed||!r.detailAA||pass.samples!==4||!pass.applied)
    throw Error('expected 4x MSAA from the surface detail toggle');
  const records=[];
  const read=(a,b,c,d)=>{
    const u=new Uint8Array(c*d*4);
    gl.readPixels(a,gl.drawingBufferHeight-b-d,c,d,gl.RGBA,gl.UNSIGNED_BYTE,u);
    if(gl.getError()||gl.isContextLost())throw Error('reading crop');
    return u;
  };
  const crops=[];
  let basis;
  for(const n of [0,4]){
    pass.dispose();
    pass.samples=n;
    const start=performance.now();
    const view=r.draw(spec);
    if(!pass.applied||pass.failed||gl.drawingBufferWidth!==W||gl.drawingBufferHeight!==H)
      throw Error('contact resolve '+pass.failed);
    gl.bindFramebuffer(gl.FRAMEBUFFER,pass.image);
    crops.push(read(x,y,w,h));
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    const picture=canvas.toDataURL('image/png').split(',')[1];
    records.push({n,triangles:r.last,mat:[...view.mat],picture,ms:performance.now()-start});
    basis=view;
  }
  const full={...spec,lens:18*W/(basis.sx*w),
    offset:[(W/2-x)/w-.5,(H/2-y-h/2)/w]};
  const save=canvas.style.cssText;
  canvas.style.setProperty('width',w*scale+'px','important');
  canvas.style.setProperty('height',h*scale+'px','important');
  // Crop the frustum, leaving the camera fixed. No source pixel interpolation.
  pass.active=false;
  const ref=r.draw(full);
  if(canvas.width!==w*scale||canvas.height!==h*scale)throw Error('reference canvas size');
  const high=read(0,0,w*scale,h*scale);
  const reference=canvas.toDataURL('image/png').split(',')[1];
  canvas.style.cssText=save;
  pass.active=true;
  const errors=[];
  for(const i of [0,.5,1])for(const j of [0,.5,1]){
    const a=(2*(x+w*i)/W-1-basis.ox)*basis.sx;
    const b=(1-2*(y+h*j)/H-basis.oy)*basis.sy;
    errors.push(Math.abs(a-(2*i-1-ref.ox)*ref.sx),Math.abs(b-(1-2*j-ref.oy)*ref.sy));
  }
  if(Math.max(...errors)>1e-6)throw Error('misregistered reference');
  const bins=Array.from({length:w*h},()=>[0,0,0]);
  for(let j=0;j<h*scale;j++)for(let i=0;i<w*scale;i++){
    const q=bins[Math.floor(j/scale)*w+Math.floor(i/scale)];
    for(let c=0;c<3;c++)q[c]+=high[(j*scale*w+i)*4+c]/(scale*scale);
  }
  const metrics=crops.map(values=>{
    let peak=0,n=0,sum=0,energy=0,spikes=0;
    for(let i=0;i<w*h;i++){
      let d=0;
      for(let c=0;c<3;c++){
        const e=values[i*4+c]-bins[i][c];
        sum+=Math.abs(e);energy+=e*e;n++;d+=e/3;
      }
      peak=Math.max(peak,Math.abs(d));
      if(Math.abs(d)>60)spikes++;
    }
    return {mean:sum/n,rms:Math.sqrt(energy/n),peak,spikes,n};
  });
  // Keep the actual pre-occlusion bytes for independent decoded comparison.
  // gl.readPixels starts at the bottom. PNG row zero is the top.
  for(const [i,row] of records.entries())row.crop=[...crops[i]];
  return {records,reference,metrics,error:Math.max(...errors),roi:[x,y,w,h],scale};
}

module.exports=async({page,log,sample,check,out})=>{
  await page.evaluate(()=>setCamera('GateInside'));
  const basic=await sample('forecourt');
  check(basic.software&&!basic.detail&&await page.evaluate(()=>renderer.contact.samples===0),
        'single-sample baseline');
  const toggle=async()=>{
    await page.tap('#help');await page.tap('#quality');await page.tap('#close');
  };
  await toggle();
  const steady=await sample('detailed');
  check(steady.detail&&JSON.stringify(basic.eye)===JSON.stringify(steady.eye),'detail or view');
  const test=await page.evaluate(studyPaving);
  for(const row of test.records){
    const b=Buffer.from(row.picture,'base64');
    row.sha256=createHash('sha256').update(b).digest('hex');
    writeFileSync(path.join(out,'paving-'+row.n+'.png'),b,{flag:'wx'});
    const src=Buffer.from(row.crop);
    writeFileSync(path.join(out,'paving-'+row.n+'.rgba'),src,{flag:'wx'});
    row.input=createHash('sha256').update(src).digest('hex');
    delete row.crop;
    delete row.picture;
  }
  const hi=Buffer.from(test.reference,'base64');
  writeFileSync(path.join(out,'reference.png'),hi,{flag:'wx'});
  test.reference=createHash('sha256').update(hi).digest('hex');
  log.paving=test;
  const [a,b]=test.records;
  check(a.triangles===b.triangles&&JSON.stringify(a.mat)===JSON.stringify(b.mat),'draw changed');
  console.log('reference',test.error,test.metrics,a.ms,b.ms);
  const [single,multi]=test.metrics;
  check(single.rms>multi.rms&&single.spikes>multi.spikes,'no improvement');
  await toggle();
  const end=await sample('restored');
  check(!end.detail&&JSON.stringify(basic.eye)===JSON.stringify(end.eye)&&
        await page.evaluate(()=>renderer.contact.samples===0&&renderer.contact.applied&&
                                !renderer.contact.buffers.length),'reset');
};
