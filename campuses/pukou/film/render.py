"""Bounded Embree batches with resumable encoding and frame-count checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'survey'))
from sun import direction


def probe(path):
    r=sp.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames",
                       "-show_entries","stream=width,height,r_frame_rate,nb_read_frames,pix_fmt,duration",
                       "-print_format","json",str(path)])
    return json.loads(r)["streams"][0]


def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for part in iter(lambda:f.read(1<<20),b""):h.update(part)
    return h.hexdigest()


def stamp(frame,fps):
    ms=round(frame/fps*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}"


def run(a):
    traj=json.loads(a.route.read_text())
    fps=traj["fps"];end=len(traj["frames"])
    a.out.mkdir(parents=True,exist_ok=True)
    conf=dict(width=a.width,height=a.height,spp=a.spp,fps=fps,frames=end,batch=a.batch,
              scene_sha256=digest(a.scene),route_sha256=digest(a.route),binary_sha256=digest(a.engine))
    if getattr(a,"strata",False):conf["stratified"]=True
    if a.sun:conf["sun"]=direction(a.sun)
    settings=a.out/"job.json"
    if settings.exists():
        if not a.resume or json.loads(settings.read_text())!=conf:raise RuntimeError("Use a fresh directory or same job with --resume")
    else:settings.write_text(json.dumps(conf,indent=2))
    credits="drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:text='© OpenStreetMap contributors   ·   Copernicus GLO-30':fontsize=12:fontcolor=white@0.9:box=1:boxcolor=black@0.38:boxborderw=3:x=w-tw-14:y=h-th-10"
    chunks=[]
    for i in range(0,end,a.batch):
        j=min(i+a.batch,end)
        chunk=a.out/f"shot-{i:04}-{j:04}.mp4"
        if not chunk.exists():
            # Keep interrupted encodings separately for diagnosis.
            recording=chunk.with_suffix(".partial.mp4")
            k=0
            while recording.exists():
                k+=1;recording=chunk.with_suffix(f".partial-{k}.mp4")
            log=recording.with_suffix(".txt")
            cmd=[str(a.engine),str(a.scene),str(a.width),str(a.height),str(a.spp),str(a.threads),str(i),str(j),str(fps)]
            if a.sun:cmd.extend(map(str,conf["sun"]["working"]))
            if conf.get("stratified"):cmd.append("--strata")
            if a.lock:cmd=["flock",str(a.lock)]+cmd
            print("render",i,j,flush=True)
            with log.open("x") as output:
                with sp.Popen(cmd,stdout=sp.PIPE,stderr=output) as run:
                    ff=sp.run(["ffmpeg","-v","error","-nostdin","-n","-threads","1","-f","rawvideo",
                               "-pixel_format","rgb24","-video_size",f"{a.width}x{a.height}","-framerate",str(fps),
                               "-i","pipe:0","-vf",credits+",scale=out_color_matrix=bt709,format=yuv420p","-filter_threads","1",
                               "-threads","1","-c:v","libx264","-preset","fast","-crf","16","-colorspace","bt709",
                               "-color_trc","bt709","-color_primaries","bt709",str(recording)],stdin=run.stdout)
                    run.stdout.close()
                    if run.wait() or ff.returncode:raise RuntimeError(log)
            if int(probe(recording)["nb_read_frames"])!=j-i:raise RuntimeError("incomplete chunk")
            recording.rename(chunk)
            print("finished",chunk.name,chunk.stat().st_size,flush=True)
        elif int(probe(chunk)["nb_read_frames"])!=j-i:raise RuntimeError("incomplete earlier chunk")
        chunks.append(chunk.name)
    txt=a.out/"concat.txt"
    if not txt.exists():txt.write_text("".join(f"file '{f}'\n" for f in chunks))
    video=a.out/"Pukou-tour.mp4"
    if not video.exists():
        title=traj.get("metadata",{}).get("title","校园漫游 01")
        if traj.get("metadata",{}).get("retimed"):title="南一门至科学会堂 · 变速长镜头"
        sp.run(["ffmpeg","-v","error","-n","-f","concat","-safe","1","-i",str(txt),"-c","copy","-movflags","+faststart",
                "-metadata","title=NJU-3D | 南京大学浦口校区 | "+title,
                "-metadata","comment=Approximation, interiors inferred. © OpenStreetMap contributors https://www.openstreetmap.org/copyright and Copernicus GLO-30. See accompanying NOTICE.txt",str(video)],check=True)
    info=probe(video)
    if int(info["nb_read_frames"])!=end:raise RuntimeError("wrong film length")
    captions="WEBVTT\n\n"
    for shot in traj.get("captions",traj["shots"]):
        start=shot["first"]
        captions+=f'{stamp(start,fps)} --> {stamp(start+shot["count"],fps)}\n{shot["title"]}\n\n'
    vtt=a.out/"Pukou-tour.zh.vtt"
    if not vtt.exists():vtt.write_text(captions)
    report=a.out/"video.json"
    if not report.exists():report.write_text(json.dumps(dict(info,sha256=digest(video)),indent=2))
    notice=a.out/"NOTICE.txt"
    if not notice.exists():notice.write_text((Path(__file__).resolve().parents[1]/"survey"/"NOTICE.txt").read_text())
    print(info,flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for n in ("engine","scene","route","out"):ap.add_argument(n,type=Path)
    ap.add_argument("--width",type=int,default=1280)
    ap.add_argument("--height",type=int,default=720)
    ap.add_argument("--spp",type=int,default=2,choices=(1,2,3,4,8,16))
    ap.add_argument("--strata",action="store_true",help="Balanced subpixel samples (automatic above 4)")
    ap.add_argument("--threads",type=int,default=2)
    ap.add_argument("--batch",type=int,default=168)
    ap.add_argument("--resume",action="store_true")
    ap.add_argument("--sun",help="Approximate daylight direction, China time YYYY-MM-DDTHH:MM")
    ap.add_argument("--lock",type=Path)
    run(ap.parse_args())
