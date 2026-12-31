"""Bounded Embree batches with resumable encoding and frame-count checks."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import struct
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


def camera_table(source,frames,compact):
    """Bind the encoded frames to their route and caption timeline.

    Default mode uses the inline rows. An explicit replacement rig is
    convenient when several tours share the same large campus file.
    """
    if not 0<len(frames)<=500000:raise ValueError("Invalid camera count")
    with source.open("rb") as f:
        magic,materials,count,_=struct.unpack("<4sIII",f.read(16))
        if magic not in (b"PKE2",b"PKER") or not 1<=materials<=65536:
            raise ValueError("Unknown scene header")
        f.seek(materials*4,1)
        raw=bytearray()
        for i,row in enumerate(frames):
            if len(row)!=7 or not all(isfinite(v) for v in row) or row[6]<=0:
                raise ValueError(("Invalid camera row",i))
            data=struct.pack("<7f",*row)
            x,y,z,u,v,w,lens=struct.unpack("<7f",data)
            if (x-u)**2+(y-v)**2<=1.e-12 or lens<=0:
                raise ValueError(("Camera has no horizontal direction or focal length",i))
            raw.extend(data)
        if not compact:
            if count!=len(frames) or f.read(len(raw))!=raw:
                raise ValueError("Embedded cameras differ from route. Use --compact to replace them.")
            return None
        # A seven-number route cannot carry a survey image's roll.
        if magic!=b"PKE2":raise ValueError("Choose a standard PKE2 scene for a compact tour")
    return struct.pack("<4sII",b"PKV1",len(frames),0)+raw


def bind(path,data,resume):
    if path.exists():
        if not resume or path.stat().st_size!=len(data) or path.read_bytes()!=data:
            raise RuntimeError("Different or stale render input "+str(path))
    else:
        with path.open("xb") as f:f.write(data)


def next_recording(path):
    # A process can be interrupted after the log was opened but before
    # the encoder created the MP4. Preserve both types of partial files.
    index=0
    while True:
        suffix="" if not index else "-"+str(index)
        recording=path.with_suffix(".partial"+suffix+".mp4")
        if not recording.exists() and not recording.with_suffix(".txt").exists():return recording
        index+=1


def check_stream(path,width,height,fps,count):
    info=probe(path)
    n,d=map(int,info["r_frame_rate"].split("/"))
    if (int(info["nb_read_frames"])!=count or n!=fps*d or
        info["width"]!=width or info["height"]!=height or info["pix_fmt"]!="yuv420p"):
        raise RuntimeError(("Incomplete or different stream",path,info))
    return info


def subtitles(traj):
    fps=traj["fps"]
    captions="WEBVTT\n\n"
    previous=0
    for cue in traj.get("captions",traj["shots"]):
        start=cue["first"]
        stop=start+cue["count"]
        if not previous<=start<stop<=len(traj["frames"]):
            raise ValueError(("Invalid caption interval",cue))
        captions+=f'{stamp(start,fps)} --> {stamp(stop,fps)}\n{cue["title"]}\n\n'
        previous=stop
    return captions.encode("utf-8")


def run(a):
    traj=json.loads(a.route.read_text())
    fps=traj["fps"];end=len(traj["frames"])
    if not 1<=fps<=120 or a.batch<1:raise ValueError("Invalid frame rate or batch")
    if not (8<=a.width<=8192 and 8<=a.height<=4096) or a.width%2 or a.height%2:
        raise ValueError("Use even dimensions for yuv420p")
    table=camera_table(a.scene,traj["frames"],getattr(a,"compact",False))
    captions=subtitles(traj)
    a.out.mkdir(parents=True,exist_ok=True)
    conf=dict(width=a.width,height=a.height,spp=a.spp,fps=fps,frames=end,batch=a.batch,
              scene_sha256=digest(a.scene),route_sha256=digest(a.route),binary_sha256=digest(a.engine))
    if getattr(a,"strata",False):conf["stratified"]=True
    if a.sun:conf["sun"]=direction(a.sun)
    if table is not None:
        camera=a.out/"camera.pkv"
        conf.update(camera_sha256=sha256(table).hexdigest(),camera_file=camera.name)
    settings=a.out/"job.json"
    if settings.exists():
        if not a.resume or json.loads(settings.read_text())!=conf:raise RuntimeError("Use a fresh directory or same job with --resume")
    else:
        if any(a.out.iterdir()):raise RuntimeError("Use an empty render directory")
        with settings.open("x") as f:json.dump(conf,f,indent=2)
    if table is not None:bind(camera,table,a.resume)
    credits="drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:text='© OpenStreetMap contributors   ·   Copernicus GLO-30':fontsize=12:fontcolor=white@0.9:box=1:boxcolor=black@0.38:boxborderw=3:x=w-tw-14:y=h-th-10"
    chunks=[]
    for i in range(0,end,a.batch):
        j=min(i+a.batch,end)
        chunk=a.out/f"shot-{i:04}-{j:04}.mp4"
        if not chunk.exists():
            # Keep interrupted encodings separately for diagnosis.
            recording=next_recording(chunk)
            log=recording.with_suffix(".txt")
            cmd=[str(a.engine),str(a.scene),str(a.width),str(a.height),str(a.spp),str(a.threads),str(i),str(j),str(fps)]
            if a.sun:cmd.extend(map(str,conf["sun"]["working"]))
            if table is not None:cmd.extend(("--rig",str(camera)))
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
            check_stream(recording,a.width,a.height,fps,j-i)
            recording.rename(chunk)
            print("finished",chunk.name,chunk.stat().st_size,flush=True)
        else:
            check_stream(chunk,a.width,a.height,fps,j-i)
        chunks.append(chunk.name)
    txt=a.out/"concat.txt"
    bind(txt,"".join(f"file '{f}'\n" for f in chunks).encode("ascii"),a.resume)
    video=a.out/"Pukou-tour.mp4"
    if not video.exists():
        recording=next_recording(video)
        title=traj.get("metadata",{}).get("title","校园漫游 01")
        if traj.get("metadata",{}).get("retimed"):title="南一门至科学会堂 · 变速长镜头"
        sp.run(["ffmpeg","-v","error","-n","-f","concat","-safe","1","-i",str(txt),"-c","copy","-movflags","+faststart",
                "-metadata","title=NJU-3D | 南京大学浦口校区 | "+title,
                "-metadata","comment=Approximation, interiors inferred. © OpenStreetMap contributors https://www.openstreetmap.org/copyright and Copernicus GLO-30. See accompanying NOTICE.txt",str(recording)],check=True)
        info=check_stream(recording,a.width,a.height,fps,end)
        recording.rename(video)
    else:
        info=check_stream(video,a.width,a.height,fps,end)
    vtt=a.out/"Pukou-tour.zh.vtt"
    bind(vtt,captions,a.resume)
    report=a.out/"video.json"
    bind(report,json.dumps(dict(info,sha256=digest(video)),indent=2).encode("ascii"),a.resume)
    notice=a.out/"NOTICE.txt"
    bind(notice,(Path(__file__).resolve().parents[1]/"survey"/"NOTICE.txt").read_bytes(),a.resume)
    print(info,flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for n in ("engine","scene","route","out"):ap.add_argument(n,type=Path)
    ap.add_argument("--width",type=int,default=1280)
    ap.add_argument("--height",type=int,default=720)
    ap.add_argument("--spp",type=int,default=2,choices=(1,2,3,4,8,16))
    ap.add_argument("--strata",action="store_true",help="Balanced subpixel samples (automatic above 4)")
    ap.add_argument("--compact",action="store_true",help="Use a separate camera.pkv on a shared PKE2 scene")
    ap.add_argument("--threads",type=int,default=2)
    ap.add_argument("--batch",type=int,default=168)
    ap.add_argument("--resume",action="store_true")
    ap.add_argument("--sun",help="Approximate daylight direction, China time YYYY-MM-DDTHH:MM")
    ap.add_argument("--lock",type=Path)
    run(ap.parse_args())
