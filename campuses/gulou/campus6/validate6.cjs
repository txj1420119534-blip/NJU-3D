// Optional Khronos glTF validator. Supply a path to the separately installed
// package with NODE_PATH. No network or external resources are needed.
const fs = require('node:fs');
const path = require('node:path');
const v = require('gltf-validator');
const {execFileSync} = require('node:child_process');
const file = process.argv[2], out = process.argv[3];
if (!file || !out) throw Error('validate6.cjs scene.glb report.json');
if (file.endsWith('.zip')) {
    verifyParts(file, out).catch(error=>{console.error(error);process.exitCode=1;});
} else v.validateBytes(new Uint8Array(fs.readFileSync(file)), {
    uri: path.basename(file),
    maxIssues: 96,
    writeTimestamp: false,
}).then(report => {
    fs.writeFileSync(out, JSON.stringify(report,null,2)+'\n',{flag:'wx'});
    const r = report.issues;
    console.log(v.version(),file,'errors',r.numErrors,'warnings',r.numWarnings,
        'infos',r.numInfos,'hints',r.numHints,'truncated',r.truncated);
    for (const m of r.messages.slice(0,3)) console.log(m.code, m.pointer, m.message);
    if (r.numErrors || r.truncated) process.exitCode=1;
}).catch(error => {console.error(error);process.exitCode=1;});

async function verifyParts(file, out) {
    const data = item=>execFileSync('unzip',['-p',path.resolve(file),item],{maxBuffer:167772160});
    const index = JSON.parse(data('index.json').toString('utf8'));
    const results = {};
    let failures=0;
    for (const name of Object.keys(index)) {
        if (!/^[a-z0-9_]+\.glb$/i.test(name)) throw Error('Unexpected GLB name');
        const bytes=data(name);
        const sha=require('node:crypto').createHash('sha256').update(bytes).digest('hex');
        if (sha!==index[name].sha256) throw Error(name+' digest');
        const r=await v.validateBytes(new Uint8Array(bytes),{uri:name,maxIssues:24,writeTimestamp:false});
        results[name]={sha256:sha,issues:r.issues};
        if (r.issues.numErrors||r.issues.truncated) failures++;
    }
    if (Object.keys(results).length!==131) throw Error('Building inventory');
    fs.writeFileSync(out,JSON.stringify({version:v.version(),files:131,failures,results},null,2)+'\n',{flag:'wx'});
    console.log('Validated buildings',Object.keys(results).length,'failures',failures);
    if (failures) process.exitCode=1;
}
