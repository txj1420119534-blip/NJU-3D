'use strict';
// Use the same decoder as the page and the independent, uncompressed
// world-space samples produced by the mesh test in pick.py.
const assert=require('node:assert/strict');
const {readFileSync,writeFileSync}=require('node:fs');
const {join}=require('node:path');
const {createHash}=require('node:crypto');
const {SurfaceImage,quantBound,upperLabel}=require('./measure.js');
const [folder,out]=process.argv.slice(2);
const read=name=>readFileSync(join(folder,name));
const json=name=>JSON.parse(read(name));
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const peak=(obj,key,value)=>{obj[key]=Math.max(obj[key]||0,value);};
const add=(obj,key,value)=>{obj[key]=(obj[key]||0)+value;};

function check(m){
  const [printed,unit]=upperLabel(m).split(' ');
  assert(['mm','m'].includes(unit));
  const factor=unit==='m'?1:1000;
  assert(+printed>=m*factor-1e-11&&+printed<=m*factor+(factor===1?.001:.01)+1e-11);
}
async function validate(){
  const src=json('index.json');
  const report={mesh:src.model,scene:src.scene,project:src.project,table:digest(read('index.json')),
    decoder:digest(readFileSync(join(__dirname,'measure.js'))),
    witness_rounding_m:1e-6,totals:{},views:{}};
  const totals=report.totals;
  for(const [key,frame] of Object.entries(src.frames)){
    const bytes=read(key+'.z'),points=read(key+'.json');
    assert.equal(digest(bytes),frame.sha256);
    assert.equal(digest(points),frame.witnesses);
    const view=await new SurfaceImage(frame,src.parts).unpack(bytes.toString('base64'));
    const [id,z,after,back]=view.layers;
    const stats={pixels:id.length,bytes:frame.bytes,covered:0,raw_secondary:frame.raw_secondary,
      secondary:0,matches:0,pairs:0,max_forward_m:frame.far_m,
      worst_depth_rounding_m:frame.quantisation_m,triangle_gap_m:frame.surface_gap_m};
    for(let i=0;i<id.length;i++){
      if(id[i])stats.covered++;
      if(view.different(i))stats.secondary++;
    }
    assert.equal(stats.pixels,frame.width*frame.height);
    assert.equal(stats.covered,frame.covered);
    assert.equal(stats.secondary,frame.secondary);
    assert(stats.raw_secondary>=stats.secondary);
    const fine=frame.precision;
    if(fine){
      // Re-encode the integer and binary32 arrays after both XOR reversals.
      const hash=createHash('sha256');
      assert.equal(require('node:os').endianness(),'LE');
      for(const m of [...view.layers,...view.residual])hash.update(m);
      const buf=Buffer.alloc(12);
      stats.restored=0;
      stats.exact_pairs=view.exact.size;
      stats.finer_hits=fine.front+fine.back;
      for(const [i,[a,b]] of view.exact){
        buf.writeUInt32LE(i);buf.writeFloatLE(a,4);buf.writeFloatLE(b,8);
        hash.update(buf);
        const x=i%view.w,y=Math.floor(i/view.w);
        const p=view.sample(x,y),r=view.sample(x,y,true);
        assert(p&&r&&p.layered&&r.layered&&p.depth!==r.depth&&p.quant===0&&r.quant===0);
        assert.equal(p.depth,a);assert.equal(r.depth,b);
        assert(distance(p.xyz,r.xyz)>0);
        if(p.placement===r.placement&&z[i]===back[i])stats.restored++;
      }
      assert.equal(stats.restored,fine.restored);
      assert.equal(stats.exact_pairs,fine.exact);
      assert.equal(hash.digest('hex'),fine.decoded_sha256);
      assert.equal(stats.secondary,stats.raw_secondary);
      assert(stats.worst_depth_rounding_m<=.005);
    }
    let other=[null,null];
    for(const record of JSON.parse(points)){
      const {x,y,position,pass_id,placement}=record;
      const p=view.sample(x,y,!!pass_id);
      assert(p&&p.placement===placement&&p.index===record.source_index&&p.row.key===record.key);
      const error=distance(position,p.xyz);
      const q=x+view.w*y,code=(pass_id?back:z)[q];
      const factor=fine&&code>=fine.first_code?254:1;
      const expected=view.exact.has(q)?0:distance(p.xyz,frame.basis[0])*
                     (Math.exp(frame.step/2/factor+1e-12)-1);
      assert(Math.abs(p.quant-expected)<1e-9);
      assert(error<=p.quant+report.witness_rounding_m,
             key+' '+[x,y]+' '+error+' > '+p.quant);
      check(p.quant);
      assert.equal(quantBound(p,p),0);
      peak(stats,'witness_displacement_m',error);
      peak(stats,'witness_pixel_fraction',error/p.scale);
      peak(stats,'largest_witness_bound_m',p.quant);
      const previous=other[pass_id];
      if(previous){
        const diff=Math.abs(distance(position,previous.position)-distance(p.xyz,previous.p.xyz));
        const bound=quantBound(p,previous.p);
        assert(diff<=bound+2*report.witness_rounding_m);
        check(bound);
        peak(stats,'pair_distance_change_m',diff);
        stats.pairs++;
      }
      other[pass_id]={p,position};
      stats.matches++;
    }
    assert.equal(stats.matches,frame.matches);
    for(const [name,v] of Object.entries(stats)){
      if(['pixels','bytes','covered','raw_secondary','secondary','matches','pairs',
          'finer_hits','exact_pairs','restored'].includes(name))
        add(totals,name,v);
      else peak(totals,name,v);
    }
    report.views[key]=stats;
  }
  for(const value of [0,1e-15,.099999,.1,.1000001,10,500])check(value);
  assert([56,75].includes(Object.keys(report.views).length));
  assert(totals.witness_pixel_fraction<.27);
  console.log('witnesses and consecutive pairs by layer',Object.keys(report.views).length,totals);
  writeFileSync(out,JSON.stringify(report,null,1)+'\n',{flag:'wx'});
}
validate().catch(e=>{console.error(e);process.exitCode=1;});
