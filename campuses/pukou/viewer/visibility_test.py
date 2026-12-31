"""Compare desktop and walking passes with a previous trusted renderer.

Use the locally built HTML for the encoded data, never as an executable.
The default scripts must match the packed file. Optional --renderer must
point to a trusted previous checkout's view.js in a directory containing
only its own JS files. Uses offline software WebGL 2 in Chromium.

For fixed poses, read back a pixel to finish rendering before recording
time. For walking rows, poll the same fence as the UI. The three poses
saved for review along each segment are excluded from those timings.
"""
import argparse
import base64
from hashlib import sha256
import re
from statistics import median
from pathlib import Path
import json

from playwright.sync_api import sync_playwright

PREP="""
async () => {
 const canvas=document.getElementById('campus');
 const [scene,buffer,offset]=await decode();
 const start=performance.now();
 const paint=renderer(canvas,scene,buffer,offset);
 const gl=canvas.getContext('webgl2');
 window.survey={canvas,gl,scene,paint};
 return {count:scene.mesh.length,load_ms:performance.now()-start};
}
"""
DRAW="""
async ([id,move]) => {
 const {canvas,gl,scene,paint}=window.survey;
 const q=scene.cameras[id];
 if(!q||q.ortho)throw Error(id);
 const camera={eye:q.eye.slice(),direction:unit(sub(q.target,q.eye)),span:0,lens:q.lens};
 scene.works=Boolean(id===scene.metadata.works?.view);
 for(let n=0;!paint.complete();n++){
  if(n>4500)throw Error('GPU did not finish');
  await new Promise(f=>requestAnimationFrame(f));
 }
 const start=performance.now();
 const ok=paint(camera,move);
 const sent=performance.now();
 if(!ok)throw Error("Not drawn");
 const w=canvas.width,h=canvas.height;
 const pixel=new Uint8Array(4);
 gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
 const end=performance.now(),error=gl.getError();
 if(error||gl.isContextLost())throw Error("WebGL: "+error);
 const stats={...canvas.dataset,w,h,issue_ms:sent-start,complete_ms:end-start};
 return {stats,image:canvas.toDataURL("image/png").split(',')[1]};
}
"""


RUN="""
async ([id,first,count,step]) => {
 const {paint,gl,canvas,scene}=window.survey;
 const track=scene.walking;
 const path=track.shots.find(x=>x.key===id);
 if(!path||first<0||first+step*(count-1)>=path.count)throw Error(id+" samples out of bounds");
 const times=[],eyes=[],faces=[],images=[];
 scene.works=false;
 async function wait(){
  for(let i=0;!paint.complete();i++){
   if(i>3000)throw Error("Frame fence stalled");
   await new Promise(r=>requestAnimationFrame(r));
  }
 }
 await wait();
 for(let i=0;i<count;i++){
  const v=track.frames[first+path.first+i*step];
  const eye=v.slice(0,3),camera={eye,span:0,direction:unit(sub(v.slice(3,6),eye)),lens:v[6]};
  const start=performance.now();
  const ok=paint(camera,true);
  const sent=performance.now();
  if(!ok)throw Error("Stale GPU fence");
  const capture=!i||i===Math.floor(count/2)||i===count-1;
  // The canvas is not preserved across composites. Capture only
  // three poses, before yielding, and keep them out of the sample.
  const picture=capture?canvas.toDataURL("image/png").split(",")[1]:null;
  await wait();
  const end=performance.now();
  if(gl.getError()||gl.isContextLost())throw Error("Lost context");
  if(picture)images.push([i,picture]);
  else times.push([sent-start,end-start]);
  eyes.push(eye);faces.push(Number(canvas.dataset.drawnFaces));
 }
 return {times,eyes,faces,images,w:canvas.width,h:canvas.height};
}
"""


def readback(guide,renderer,out,keys,width=960,height=540,mode="both",walks=()):
    if any(not re.fullmatch("[A-Za-z0-9_]+",item) for item in keys):
        raise ValueError("Invalid camera")
    if len(set(keys))!=len(keys) or min(width,height)<=0:
        raise ValueError("Duplicate camera or invalid size")
    for walk in walks:
        if not re.fullmatch("[A-Za-z0-9_]+/[0-9]+/[0-9]+/[0-9]+",walk):
            raise ValueError("Invalid path range")
        if int(walk.split("/")[2])<4 or int(walk.split("/")[3])<=0:
            raise ValueError("Set COUNT >= 4 and STEP > 0")
    out.mkdir()
    html=guide.read_bytes()
    src=renderer or Path(__file__).with_name("view.js")
    source=src.read_text()
    support=src.with_name("coverage.js")
    helper=support.read_text() if support.is_file() else ""
    if renderer is None:
        for script in (source,helper):
            if not script or ("<script>"+script+"</script>").encode() not in html:
                raise ValueError("Repack the guide after changing its sources")
    tag=b'<script id="data" type="application/octet-stream">'
    if html.count(tag)!=1:raise ValueError("Expected one embedded scene")
    data=html.split(tag,1)[1].split(b"<",1)[0]
    archive=sha256(html).hexdigest()
    del html
    base64.b64decode(data,validate=True)
    code=source.split("if(typeof document==='undefined'&&typeof module!=='undefined')")[0]
    if "async function main()" not in code or "else main().catch" in code:raise ValueError("Unexpected viewer")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=[
            "--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader",
            "--disable-dev-shm-usage","--disable-background-networking",
            "--renderer-process-limit=1","--disable-extensions"])
        ctx=browser.new_context(viewport={"width":width,"height":height},offline=True)
        page=ctx.new_page()
        page.set_default_timeout(420000)
        report=dict(chromium=browser.version,errors=[],frames={},html_sha256=archive,
                    source_sha256=sha256(source.encode()).hexdigest(),
                    coverage_sha256=sha256(helper.encode()).hexdigest() if helper else None,
                    payload_sha256=sha256(data).hexdigest(),viewport=[width,height])
        page.on("pageerror",lambda err:report["errors"].append(str(err)))
        page.set_content('<style>body{margin:0;overflow:hidden}</style>'
                         '<canvas id="campus" style="width:100vw;height:100vh"></canvas>'
                         '<script id="data" type="application/octet-stream"></script>'
                         '<script>'+helper+'</script><script>'+code+'</script>')
        # Split the payload before transferring it to the offline page.
        # decode() still receives the byte-identical embedded string.
        size=2**21
        for i in range(0,len(data),size):
            page.evaluate("text=>{el('data').append(text);}",data[i:i+size].decode('ascii'))
        report.update(page.evaluate(PREP))
        print({k:v for k,v in report.items() if k!="frames"},flush=True)
        for index,key in enumerate([keys[0],*keys]):
            if not index:
                stats=page.evaluate(DRAW,[key,True])["stats"]
                print("Warmup",key,stats["w"],stats["h"],stats["complete_ms"],flush=True)
                report["warmup"]=stats
                continue
            for pass_ in (["move","stop"] if mode=="both" else [mode]):
                record=page.evaluate(DRAW,[key,pass_=="move"])
                name=key+"-"+pass_
                datum=record["stats"]
                report["frames"][name]=datum
                with (out/(name+".png")).open("xb") as image:
                    image.write(base64.b64decode(record["image"],validate=True))
                print(name,datum["drawnFaces"],datum["drawnDraws"],round(datum["complete_ms"]),flush=True)
        for part in walks:
            key,first,count,step=part.split("/")
            params=[key,*map(int,[first,count,step])]
            run=page.evaluate(RUN,params)
            for index,image in run.pop("images"):
                path=out/(key+"-"+str(int(first)+int(step)*index)+".png")
                with path.open("xb") as f:f.write(base64.b64decode(image,validate=True))
            run["samples"]=params
            report.setdefault("walking",[]).append(run)
            spans=sorted(pair[1] for pair in run["times"])
            print(key,"navigation",len(spans),round(min(spans)),round(median(spans)),
                  round(max(spans)),round(sum(spans)/len(spans)),flush=True)
        browser.close()
        (out/"timing.json").write_text(json.dumps(report,indent=2))
        if report["errors"]:raise ValueError(report["errors"])


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("guide",type=Path)
    ap.add_argument("--renderer",type=Path,help="Trusted local view.js for a reference run only")
    ap.add_argument("out",type=Path)
    ap.add_argument("keys",nargs="+")
    ap.add_argument("--width",default=960,type=int)
    ap.add_argument("--height",default=540,type=int)
    ap.add_argument("--mode",choices=("move","stop","both"),default="both")
    ap.add_argument("--walks",action="append",default=[],metavar="KEY/FIRST/COUNT/STEP")
    readback(**vars(ap.parse_args()))
