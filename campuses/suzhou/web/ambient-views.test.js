// Framebuffer comparison at identical real camera positions on the offline viewer.
// Read bytes synchronously, before the non-preserved canvas is presented.
const fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');

function frame([name,settled]){
  const r=renderer,gl=r.gl,feature=r.contact;
  const view=meta.cameras[name];
  if(!view)throw Error(name);
  const states=[],pictures=[],pixels=[];
  const low=!settled;
  for(const choice of [false,true]){
    feature.active=choice;
    const begin=performance.now();
    const basis=r.draw(view,low);
    const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
    const buf=new Uint8Array(w*h*4);
    gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,buf);
    const elapsed=performance.now()-begin;
    if(gl.getError()!==0||feature.failed)throw Error('WebGL '+(feature.failed||name));
    if(gl.getParameter(gl.FRAMEBUFFER_BINDING)!==null||
       !gl.isEnabled(gl.DEPTH_TEST)||gl.getParameter(gl.ACTIVE_TEXTURE)!==gl.TEXTURE0)
      throw Error('WebGL state leaked');
    states.push({triangles:r.last,applied:feature.applied,mirror:r.mirror.last,w,h,
      mat:[...basis.mat],elapsed});
    pixels.push(buf);
    if(!low)pictures.push(r.canvas.toDataURL('image/png'));
  }
  const [a,b]=pixels;
  let dark=0,light=0,total=0,peak=0,changed=0;
  for(let i=0;i<a.length;i+=4){
    if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2]||a[i+3]!==b[i+3])changed++;
    const d=(a[i]-b[i]+a[i+1]-b[i+1]+a[i+2]-b[i+2])/3;
    if(d>=3)dark++;
    if(d<=-3)light++;
    total+=d;peak=Math.max(peak,d);
  }
  return {name,settled,states,pictures,dark,light,changed,mean:total*4/a.length,peak,
    offset:view.offset,ortho:view.ortho,eye:view.eye,pixels:a.length/4};
}

module.exports=async({mobile,page,sample,log,out,check})=>{
  const tap=id=>mobile?page.tap(id):page.click(id);
  const shots=mobile?['TianshuStair','GateInside','ArcSeats']:
    ['TianshuRead','WenzhengHall','ArcSeats','TierTurn','BambooShade','PondG14','CourtG15'];
  await page.evaluate(key=>setCamera(key),shots[0]);
  await sample('near');
  await tap('#help');
  const light=page.locator('#contacts');
  check(await light.getAttribute('aria-pressed')==='true','initial contact state');
  await tap('#contacts');
  check(await light.getAttribute('aria-pressed')==='false','off');
  await tap('#close');await sample('disabled');
  await tap('#help');await tap('#contacts');
  check(await light.getAttribute('aria-pressed')==='true','on');
  await tap('#close');await sample('restored');
  const folder=path.join(out,'buffers');
  fs.mkdirSync(folder);
  log.lighting=[];
  for(const [key,full] of [...shots.map(k=>[k,true]),['HallFace',true],['All',true],[shots[0],false]]){
    const row=await page.evaluate(frame,[key,full]);
    const [a,b]=row.states;
    const on=full&&shots.includes(key);
    check(!a.applied&&b.applied===on,key+' viewport');
    check(a.triangles===b.triangles&&a.w===b.w&&a.h===b.h&&
          JSON.stringify(a.mat)===JSON.stringify(b.mat)&&
          JSON.stringify(a.mirror)===JSON.stringify(b.mirror),'scene changed');
    row.images=[];
    for(const [i,pic] of row.pictures.entries()){
      const file=key+'-'+i+'.png';
      const bytes=Buffer.from(pic.split(',')[1],'base64');
      fs.writeFileSync(path.join(folder,file),bytes,{flag:'wx'});
      row.images.push({file,sha256:createHash('sha256').update(bytes).digest('hex')});
    }
    delete row.pictures;
    log.lighting.push(row);
    console.log(key,full?'full':'moving',row.dark,row.light,row.mean,a.elapsed,b.elapsed);
    if(on)check(row.dark>25&&row.mean>0&&row.light<=.002*row.pixels,key+' contact');
    else check(!row.changed,key+' bypass');
  }
  check(log.lighting.some(p=>p.states[1].applied),'no coverage');
};
