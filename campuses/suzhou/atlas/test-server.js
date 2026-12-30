// This server is private to one test. It only serves explicitly listed
// delivery files from the selected directory and never accepts writes.
const fs=require('node:fs');
const path=require('node:path');
const {createServer}=require('node:http');
const {createHash}=require('node:crypto');
const {strict:assert}=require('node:assert');
module.exports=function library(dir,log){
  const root=fs.realpathSync(dir);
  const read=name=>fs.readFileSync(path.join(root,name),'utf8');
  const paths=new Map(read('SHA256SUMS').trim().split('\n').map(s=>{
    const [sha,p]=s.split('  ');
    assert(/^[a-f0-9]{64}$/.test(sha)&&/^[a-zA-Z0-9_./-]+$/.test(p));
    assert(!p.includes('..')&&!p.startsWith('/')&&fs.realpathSync(path.join(root,p))===path.join(root,p));
    return [p,sha];
  }));
  const types={'.html':'text/html; charset=utf-8','.txt':'text/plain; charset=utf-8',
    '.jpg':'image/jpeg','.png':'image/png','.mp4':'video/mp4','.json':'application/json',
    '.csv':'text/csv','.glb':'model/gltf-binary','.zip':'application/zip'};
  const file=read('index.html');
  log.sha256=createHash('sha256').update(file).digest('hex');
  assert.equal(log.sha256,paths.get('index.html'));
  const server=createServer((req,res)=>{
    const fn=req.url.slice(1);
    if(req.url==='/favicon.ico'){res.writeHead(204);res.end();return;}
    if(!paths.has(fn)||!['HEAD','GET'].includes(req.method)){
      log.missing.push(req.url);res.writeHead(404);res.end();return;
    }
    const file=path.join(root,fn), size=fs.statSync(file).size;
    const headers={'Content-Type':types[path.extname(file)]||'application/octet-stream',
      'Cache-Control':'private, max-age=3600','Accept-Ranges':'bytes','X-Content-Type-Options':'nosniff'};
    let start=0,end=size-1,code=200;
    if(req.headers.range){
      const m=/^bytes=(\d+)-(\d*)$/.exec(req.headers.range);
      if(!m||+m[1]>=size){
        res.writeHead(416,{'Content-Range':'bytes */'+size});res.end();return;
      }
      start=+m[1];end=Math.min(end,m[2]?+m[2]:end);code=206;
      headers['Content-Range']='bytes '+start+'-'+end+'/'+size;
      log.ranges=(log.ranges||0)+1;
    }
    headers['Content-Length']=end-start+1;
    res.writeHead(code,headers);
    if(req.method==='HEAD'){res.end();return;}
    const stream=fs.createReadStream(file,{start,end});
    res.on('close',()=>stream.destroy());
    stream.pipe(res);
  });
  return {server,file,root};
};
