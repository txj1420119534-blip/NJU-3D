"""Exercise the camera binding, FFmpeg batches and resume guard on a small mesh."""
from argparse import ArgumentParser,Namespace
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from instance_test import fixture,write
from render import run,camera_table,digest,probe,subtitles,check_stream
from checkvideo import audit


def refuses(fn,fragment):
    try:fn()
    except (ValueError,RuntimeError) as e:
        if fragment not in str(e):raise
    else:raise ValueError(("Expected to reject",fragment))


def test(engine,folder):
    pieces,views=fixture()
    source=folder/"master.pk4"
    inline=folder/"inline.pk4"
    write(source,pieces,views)
    before=digest(source)
    frames=views[-6:]+views[-10:-6][::-1]+views[-4:]
    write(inline,pieces,frames)
    refuses(lambda:camera_table(source,frames,False),"Embedded cameras")
    refuses(lambda:camera_table(inline,frames[::-1],False),"Embedded cameras")
    refuses(lambda:camera_table(source,[[0.,0.,0.,0.,0.,1.,38.]],True),"horizontal")
    route=folder/"route.json"
    shots=[dict(title="两侧",key="sides",first=0,count=6),
           dict(title="回转",key="turn",first=6,count=len(frames)-6)]
    with route.open("x") as f:json.dump(dict(fps=24,frames=frames,shots=shots),f)
    refuses(lambda:subtitles(dict(fps=24,frames=frames,shots=shots[::-1])),"caption interval")
    args=Namespace(engine=engine,scene=inline,route=route,out=folder/"normal",
                   width=480,height=270,spp=2,threads=2,batch=6,
                   sun="2026-10-04T15:17",strata=True,lock=None,resume=False)
    normal=args.out
    run(args)
    args.compact=True
    args.scene=source
    args.out=folder/"compact"
    run(args)
    movie=args.out/"Pukou-tour.mp4"
    refuses(lambda:check_stream(movie,400,270,24,len(frames)),"different stream")
    rig=args.out/"camera.pkv"
    for name in ("Pukou-tour.zh.vtt","NOTICE.txt","concat.txt"):
        if (normal/name).read_bytes()!=(args.out/name).read_bytes():raise ValueError(name)
    # Frame digests compare decoded imagery, independently of MP4 headers.
    def decoded(path):
        return subprocess.check_output(["ffmpeg","-v","error","-xerror","-threads","1",
            "-i",str(path),"-threads","1","-f","framemd5","-"])
    if decoded(movie)!=decoded(normal/movie.name):raise ValueError("Different frames")
    # Simulate an interruption during two complete chunks, using new
    # paths. Earlier outputs are never edited or deleted by the test.
    original=args.out
    args.out=folder/"resume"
    args.out.mkdir()
    for name in ["job.json","camera.pkv","shot-0000-0006.mp4","shot-0006-0012.mp4"]:
        (args.out/name).hardlink_to(original/name)
    interrupted=["shot-0012-0014.partial.txt","shot-0012-0014.partial-1.mp4","Pukou-tour.partial.mp4"]
    for name in interrupted:(args.out/name).write_bytes(b"interrupted")
    args.resume=True
    run(args)
    run(args)
    for name in interrupted:
        if (args.out/name).read_bytes()!=b"interrupted":raise ValueError(name)
    if decoded(args.out/movie.name)!=decoded(movie):raise ValueError("Resumed frames")
    args.spp=3
    refuses(lambda:run(args),"same job")
    args.spp=2
    args.out=folder/"stale"
    args.out.mkdir()
    (args.out/"job.json").hardlink_to(original/"job.json")
    (args.out/rig.name).write_bytes(rig.read_bytes()[:-2])
    refuses(lambda:run(args),"stale render input")
    if digest(source)!=before:raise ValueError("Original geometry changed")
    audit(movie,route,folder/"decode",3)
    return dict(total=len(frames),chunks=3,frames_equal=True,source_sha256=before,
                resumed=True,rig_bytes=rig.stat().st_size,rejections=7,preserved=len(interrupted),
                video=probe(movie),mp4_sha256=digest(movie))


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("engine",type=Path)
    parser.add_argument("out",type=Path,help="New test directory")
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    with redirect_stdout(StringIO()),TemporaryDirectory(dir=a.out) as tmp:
        root=Path(tmp)
        result=test(a.engine,root)
        for name in ("review.jpg","decode.json"):(a.out/name).hardlink_to(root/"decode"/name)
    with (a.out/"result.json").open("x") as f:json.dump(result,f,indent=2)
    print(result)
