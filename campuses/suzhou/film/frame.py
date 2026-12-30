"""Spawn the static CPU scene once for a sequence or selected stills."""
from pathlib import Path
import sys,io,math,json,subprocess,argparse,time,struct,hashlib
from PIL import Image

SURF=['plain','stone','brick','paving','paint','timber','metal','glass','clear',
      'water','asphalt','lawn','leaf','roof','tile','lamp','sport','turf','soil']


def prepare(model,job,data):
    with job.open("x") as out:
        print("SJ01",len(data["materials"]),len(data["parts"]),file=out)
        for n,c,r,k in data["materials"]:
            print(n,int(c,16),r,SURF.index(k),file=out)
        for p in data["parts"]:
            print(p["key"],p["offset"],p["vertices"],p["faces"],p["instances"],p["lod"],file=out)


def run(args):
    args.out.mkdir(parents=True,exist_ok=False)
    job=args.out/"layout.txt"
    model=args.model
    data=json.loads((model/"campus.json").read_text())
    prepare(model,job,data)
    frames=[]
    for key in args.cameras:
        if '-' in key and all(k.isdigit() for k in key.split('-')):
            a,b=map(int,key.split('-'));frames.extend(str(i) for i in range(a,b+1))
        else:frames.append(key)
    assert len(set(frames))==len(frames)
    cc=[]
    for k in frames:
        src=data["route"][int(k)-1] if k.isnumeric() else data["cameras"][k]
        params=[*src["eye"],*src["target"],src["lens"],src.get("ortho",0)]
        params.extend(src.get('offset', (0.,0.) if src.get('roll') else ()))
        if src.get('roll'):params.append(src['roll'])
        cc.append(params)
    w=args.width; h=getattr(args,'height',None)
    if h is None:
        h=round(w*9/16)
        h+=h%2
    if min(w,h)<1 or (args.movie and (w%2 or h%2)):
        raise ValueError('positive dimensions required, both even for 4:2:0 film')
    with (args.out/"camera.txt").open("x") as camfile:
        for c in cc:print(*c,file=camfile)
    full=[args.tool,model/"mesh.bin",job,args.out/"camera.txt",str(w),str(h),
          str(args.samples),str(args.threads),str(args.sun),str(args.ambient),str(args.exposure)]
    if args.motion:full.append('motion')
    video=None
    if args.movie:
        video=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-n','-f','rawvideo',
            '-pix_fmt','rgb24','-video_size',f'{w}x{h}','-framerate','24','-i','pipe:0',
            '-an','-c:v','libx264','-threads','1','-preset','medium','-crf',str(args.crf),
            '-pix_fmt','yuv420p','-movflags','+faststart',str(args.out/"shot.mp4")],stdin=subprocess.PIPE)
    proc=None
    jpeg=getattr(args,'preview_jpeg',False)
    checksums={}
    try:
        with (args.out/"renderer.log").open("w") as log:
            proc=subprocess.Popen(full,stdout=subprocess.PIPE,stderr=log)
            for j,k in enumerate(frames):
                buf=proc.stdout.read(w*h*3)
                if len(buf)!=w*h*3:
                    raise RuntimeError(f"truncated frame {k}. Read {args.out}/renderer.log")
                if video:
                    video.stdin.write(buf)
                if not video or j==0 or j==len(frames)-1 or j%96==0:
                    img=Image.frombytes("RGB",(w,h),buf)
                    checksums[k]=hashlib.sha256(buf).hexdigest()
                    if jpeg:
                        img.save(args.out/(k+".jpg"),quality=93,subsampling=0)
                    else:
                        img.save(args.out/(k+".png"),compress_level=3)
                    print(k,w,h,args.samples,flush=True)
            if proc.wait():raise RuntimeError("renderer failed")
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if video:
            video.stdin.close()
            if video.wait():raise RuntimeError("failed to encode film")
    (args.out/"run.json").write_text(json.dumps(dict(width=w,height=h,frames=frames,spp=args.samples,motion=args.motion,
        threads=args.threads,sun=args.sun,ambient=args.ambient,exposure=args.exposure,
        stills='jpg' if jpeg else 'png',rgb24_sha256=checksums,crf=args.crf if video else None,
        source_sha256=hashlib.sha256((model/"campus.json").read_bytes()).hexdigest())))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument("tool",type=Path)
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("cameras",nargs="+")
    ap.add_argument("-w","--width",type=int,default=720)
    ap.add_argument("--height",type=int,help="match the source crop for architectural survey views")
    ap.add_argument("-s","--samples",type=int,default=4)
    ap.add_argument("-j","--threads",type=int,default=1)
    ap.add_argument("--sun",type=float,default=1.)
    ap.add_argument("--ambient",type=float,default=1.)
    ap.add_argument("--exposure",type=float,default=1.)
    ap.add_argument("--movie",action="store_true")
    ap.add_argument("--motion",action="store_true")
    ap.add_argument("--preview-jpeg",action="store_true",
                    help="Save smaller preview stills. The video always receives RGB24.")
    ap.add_argument("--crf",type=int,default=16)
    run(ap.parse_args())
