// Compare ordered draw commands from the release stream. A kept group must
// preserve the original index range, LOD and the order of its instances.
// This is an inventory. Separate WebGL tests compare actual framebuffer bytes.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const [html,out]=process.argv.slice(2),bytes=fs.readFileSync(html);
const sha=b=>createHash('sha256').update(b).digest('hex');
function block(name){
  const i=bytes.indexOf('<script id="'+name+'" ');
  assert(i>0);
  return bytes.toString('utf8',bytes.indexOf('>',i)+1,bytes.indexOf('</script>',i));
}
const meta=JSON.parse(block('data'));
const data=gunzipSync(Buffer.from(block('buffer'),'base64'));
assert.equal(data.length,meta.bytes);
const raw=data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength);
const names=['reflection.js','sectors.js','cover.js','recall.js','draw.js','walk.js','lifts.js','path.js','levelwalk.js'];
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const scripts=names.map(name=>{
  const code=read(name);assert(bytes.includes(code),'different script '+name);
  return code;
}).join('\n');
assert(bytes.includes(read('app.js')));
const {Renderer,bindPart,frameBasis,PlanarMirror,mirrorSurfaces,
       hasMirrorReceiver,reflectedBasis}=new Function(scripts+
  '\nreturn {Renderer,bindPart,frameBasis,PlanarMirror,mirrorSurfaces,hasMirrorReceiver,reflectedBasis};')();
let current,opaque;
const state={createVertexArray:()=>({}),
  bindVertexArray:vao=>{current=vao;},depthMask:b=>{opaque=b;}};
const gl=new Proxy(state,{get:(t,k)=>t[k]??(()=>{})});
const groups=meta.parts.map((p,n)=>{
  const g=bindPart(gl,p,raw,true);
  g.vao.id=n;g.vao.group=g;return g;
});
const receiver=mirrorSurfaces(groups);
const mirror=new PlanarMirror(gl,meta.reflectors,true,meta.floors);
const scene=Object.assign(Object.create(Renderer.prototype),{groups,soft:true,gl,occlusion:true});
const total={model:meta.model,html:sha(bytes),stream:sha(data),js:sha(scripts),
  triangles:0,kept:0,calls:0,retained:0,instances:0,mirrors:0,reflected:0,scenes:[]};
function pair(cam,view,width,clip,mask){
  let i=0;
  const seen=[];
  function count(after){
    opaque=true;
    let sum=0;
    state.drawElementsInstanced=(_,n,type,offset,copies)=>{
      const g=current.group;
      sum+=copies*n/3;
      if(!after){
        seen.push({id:current.id,n,offset,opaque,copies,level:g.level,
          transforms:g.p.instances===1?null:g.buf.slice(0,copies*5)});
        total.calls++;
        return;
      }
      const found=()=>seen[i].id===current.id&&seen[i].offset===offset&&seen[i].opaque===opaque;
      while(i<seen.length&&!found())i++;
      assert(i<seen.length,'unexpected draw '+g.p.key);
      const row=seen[i++];
      assert.equal(row.n,n,g.p.key+' index range');
      assert.equal(row.level,g.level,g.p.key+' LOD');
      assert(copies<=row.copies&&copies>=1);
      if(row.transforms){
        let k=0;
        for(let j=0;j<5*copies;j+=5){
          while(k<row.transforms.length){
            let m=0;
            while(m<5&&row.transforms[k+m]===g.buf[j+m])m++;
            if(m===5)break;
            k+=5;
          }
          assert(k<row.transforms.length,g.p.key+' reordered instances');
          k+=5;
        }
      }
      total.retained++;total.instances+=copies;
    };
    const n=scene.objects(cam,view,width,false,after?mask:null);
    assert.equal(sum,n,'draw count');
    return n;
  }
  const before=count(false);
  const after=clip===false?0:count(true);
  assert(after<=before,'non-subset');
  return {before,after};
}
const places=Array.from({length:59},(_,i)=>'At'+String(i+1).padStart(2,'0'));
const extra=['ReportStation','MealCab','WaterShift','LinkA19','LinkG08',
             'ReportRear','MoonAxis','ArcSeats','ParkCourt','BambooShade','LinkPorch'];
for(const [cw,ch] of [[1152,720],[390,813]])for(const moving of [true,false]){
  const base=Math.min(1,Math.sqrt(578000/(cw*ch))),ratio=base*(moving?.57:1);
  const w=Math.round(cw*ratio),h=Math.round(ch*ratio);
  const series={cw,ch,moving,w,h,before:0,after:0,frames:[]};
  for(const key of [...places,...extra]){
    const cam=meta.cameras[key],view=frameBasis(cam,w/h);
    view.displayWidth=Math.round(cw*base);
    const mask=scene.coverage(cam,view,w),plane=mirror.choose(view);
    const frame={key,main:pair(cam,view,w,true,mask)};
    if(plane){
      total.mirrors++;
      const keep=!mask||hasMirrorReceiver(receiver,mask,plane,mask.planes);
      if(keep)total.reflected++;
      const v=reflectedBasis(view,plane.z),sub=Math.min(1,480/Math.max(w,h));
      const mw=Math.round(w*sub);
      frame.mirror=pair(cam,v,mw,keep,scene.coverage(cam,v,mw,plane.z));
      frame.kind=plane.kind;
    }
    assert(frame.main.after>0);
    if(key==='WaterShift')assert(frame.kind===9&&frame.mirror?.after>0,'missing water reflection');
    for(const k of ['before','after'])series[k]+=frame.main[k]+(frame.mirror?.[k]||0);
    series.frames.push(frame);
  }
  total.triangles+=series.before;total.kept+=series.after;
  console.log(cw,ch,moving,w,h,series.frames.length,series.before,series.after);
  total.scenes.push(series);
}
assert(total.triangles>total.kept&&total.kept>0);
assert(total.mirrors>=total.reflected&&total.reflected>0);
console.log('totals',total.triangles,total.kept,total.calls,total.retained,total.instances);
fs.writeFileSync(out,JSON.stringify(total)+'\n',{flag:'wx'});
