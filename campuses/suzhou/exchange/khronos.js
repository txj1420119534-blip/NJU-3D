// Verify the recovered GLBs, including embedded resources. Use NODE_PATH for
// an isolated install of the Khronos NPM package. The assets are never sent.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const validator=require('gltf-validator');
const [source,out,mode='all']=process.argv.slice(2);
const load=name=>fs.readFileSync(path.join(source,name));
const save=(name,obj)=>fs.writeFileSync(path.join(out,name+'.json'),
  JSON.stringify(obj,null,2)+'\n',{flag:'wx'});

async function main(){
  if(!['all','campus','individual'].includes(mode))throw Error('choose all, campus or individual');
  const manifest=JSON.parse(load('manifest.json'));
  fs.mkdirSync(out);
  const result={validator:validator.version(),mode,assets:[],errors:0,warnings:0,infos:0,hints:0,truncated:0};
  // Read one document at a time. Keep the large campus last.
  for(const item of manifest.entries.sort((a,b)=>a.bytes-b.bytes)){
    const name=item.name;
    if(!/^(Suzhou|suzhou_[a-z0-9_]+)\.glb$/.test(name))throw Error('invalid asset name');
    if(mode!=='all'&&((name==='Suzhou.glb')!==(mode==='campus')))continue;
    const bytes=load(name);
    if(bytes.length!==item.bytes||crypto.createHash('sha256').update(bytes).digest('hex')!==item.sha256)
      throw Error('check bytes '+name);
    const report=await validator.validateBytes(bytes,{
      uri:name,format:'glb',writeTimestamp:false,maxIssues:16384,validateResources:true,
      externalResourceFunction:()=>Promise.reject(new Error('expected a self-contained GLB'))
    });
    const a=report.issues;
    const record={name,sha256:item.sha256,errors:a.numErrors,warnings:a.numWarnings,
      infos:a.numInfos,hints:a.numHints,truncated:+a.truncated};
    save(name,report);
    if(report.validatorVersion!==result.validator||!report.info||
        report.info.totalTriangleCount!==item.unique_triangles)
      throw Error('check validator version and primitive totals '+name);
    for(const k of ['errors','warnings','infos','hints','truncated'])result[k]+=record[k];
    result.assets.push(record);
    console.log(name,report.info.totalTriangleCount,a.numErrors,a.numWarnings,a.numInfos,a.numHints);
  }
  if(!result.assets.length)throw Error('no inputs');
  save('summary',result);
  console.log('assets',result.assets.length,'errors',result.errors,'warnings',result.warnings,
    'info',result.infos,'hints',result.hints,'truncated',result.truncated);
  if(result.errors||result.warnings||result.truncated)throw Error('inspect all reported issues');
}
main().catch(err=>{console.error(err);process.exitCode=1;});
