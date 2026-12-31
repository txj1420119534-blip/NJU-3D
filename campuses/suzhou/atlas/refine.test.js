'use strict';
// Run after refine_test.py creates a new set of synthetic rays.
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {inflateSync,deflateSync}=require('node:zlib');
const {SurfaceImage}=require('./measure.js');
const read=name=>readFileSync(join(process.argv[2],name));
async function run(){
  const {frames,parts}=JSON.parse(read('index.json'));
  let count=0,invalid=0;
  for(const [key,v] of Object.entries(frames)){
    const bytes=read(key+'.z'),raw=read(key+'.f32');
    const decode=(meta,buf)=>new SurfaceImage(meta,parts).unpack(buf.toString('base64'));
    const image=await decode(v,bytes);
    const n=v.width*v.height;
    assert.equal(raw.length,16*n);
    for(let i=0;i<n;i++){
      const x=i%v.width,y=Math.floor(i/v.width);
      for(let j=0;j<2;j++){
        const p=image.sample(x,y,!!j),k=16*i+8*j;
        const first=raw.readUInt32LE(k),z=raw.readFloatLE(k+4);
        if(!first){assert.equal(p,null);continue;}
        assert.equal(p.placement,first);
        assert.equal(p.layered,first!==raw.readUInt32LE(k^8)||z!==raw.readFloatLE((k^8)+4));
        const scale=Math.hypot(...v.basis[1].map((s,t)=>s+x*v.basis[2][t]+y*v.basis[3][t]));
        const error=Math.abs(z-p.depth);
        assert(error<=.005&&scale*error<=p.quant+1e-12);
        count++;
      }
    }
    for(const [field,value] of [['codec','x'],['divisions',0],['exact',0],
                              ['first_code',65537],['restored',-1],['front',-1]]){
      await assert.rejects(decode({...v,precision:{...v.precision,[field]:value}},bytes));
      invalid++;
    }
    for(const tweak of [
      buf=>buf.writeUInt32LE(n,10*n),
      buf=>buf.writeFloatLE(NaN,10*n+4),
      buf=>buf.writeUInt32LE(buf.readUInt32LE(10*n),10*n+12),
      buf=>buf.writeInt8(-128,8*n+1)
    ]){
      const body=inflateSync(bytes);tweak(body);
      const changed=deflateSync(body);
      await assert.rejects(decode({...v,bytes:changed.length},changed));
      invalid++;
    }
  }
  assert(count>17000&&invalid===50);
  console.log('decoded',count,'browser hits. Rejected',invalid,'malformed streams or records.');
}
run().catch(e=>{console.error(e);process.exitCode=1;});
