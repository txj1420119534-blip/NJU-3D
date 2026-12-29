"""Build a new, local, verified archive. No upload, deletion, or Git writes.

Tracked source is read from a specific commit. The build queue, previews,
references, photos, binary caches and shell logs are never copied wholesale.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
CAMPUS="campuses/pukou"
ASSET_TYPES={".py",".cpp",".sh",".css",".js",".html",".md",".txt",".json",
             ".geojson",".jpg",".png"}
OUTPUT_TYPES={".blend",".glb",".fbx",".html",".md",".txt",".json",".jpg",
              ".png",".vtt",".mp4"}
TEXT={"exchange":"整校和独立 GLB、可编辑分件、换轴与分区索引。各物件请按 manifest 的原点和轴序放置。独立 GLB 保留场地方向。引擎换轴只在读取原始 glTF 顶点时应用一次。未经 Unity 或 UE5 运行测试。",
      "studio":"可编辑场景、轨迹、离线 WebGL 2 校园导览和自建模型实渲。先打开 Guide.html 或 Pukou.blend。Tour.blend 的时间轴可查看相机运动。按 G 步行，按斜杠查找地点或路线，按 R 回全校。软件光栅化时请等待加载。",
      "movie":"真实三维相机逐帧渲染的静音影片。播放器打开 Pukou-tour.mp4，可加载同目录的中文字幕。decode/review.jpg 是抽取的实际解码画面。"}


def ensure(ok, reason):
    if not ok:raise ValueError(reason)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(stream):
    h=sha256()
    for chunk in iter(lambda:stream.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()


def fingerprint(path):
    with path.open("rb") as f:return digest(f)


def safe(name):
    p=PurePosixPath(name)
    return (not p.is_absolute() and ".." not in p.parts and p.as_posix()==name
            and "\\" not in name and ":" not in name and not name.startswith("."))


def inspect(archive):
    """Read every entry through the ZIP decoder. No extraction."""
    with ZipFile(archive) as z:
        meta=json.loads(z.read("INDEX.json"))
        names=z.namelist()
        expected=meta["files"]
        ensure(len(names)==len(set(names)),"Duplicate names")
        ensure(set(expected)|{"INDEX.json"}==set(names),"Unexpected entries")
        total=0
        for name,item in expected.items():
            ensure(safe(name),"Bad path")
            ensure(z.getinfo(name).file_size==item["bytes"],"Size mismatch "+name)
            with z.open(name) as f:ensure(digest(f)==item["sha256"],"Hash mismatch "+name)
            total+=item["bytes"]
    return dict(file=archive.name,archiveBytes=archive.stat().st_size,
                sha256=fingerprint(archive),kind=meta["kind"],commit=meta["sourceRevision"],
                verifiedMembers=len(expected),verifiedBytes=total)


def tracked(commit):
    ensure(re.fullmatch("[0-9a-fA-F]{7,40}",commit),"Specify a Git commit")
    def git(*args):
        return subprocess.check_output(["git","-C",str(REPO),*args])
    rev=git("rev-parse","--verify",commit+"^{commit}").decode().strip()
    data=git("archive","--format=tar",rev,"--",CAMPUS)
    files={}
    with tarfile.open(fileobj=BytesIO(data)) as t:
        for item in t:
            if not item.isfile():continue
            path=PurePosixPath(item.name)
            ensure(path.is_relative_to(CAMPUS) and path.suffix in ASSET_TYPES,"Review "+item.name)
            files["source/"+item.name]=t.extractfile(item).read()
    ensure("source/"+CAMPUS+"/survey/NOTICE.txt" in files,"Missing licence")
    return rev,files


def plan(root,kind,browser,browser_run=None):
    selected={}
    def add(name,source=None):
        path=root/(source or name)
        ensure(path.resolve(strict=True).is_relative_to(root),"Outside build")
        ensure(path.is_file() and path.suffix in OUTPUT_TYPES and not path.is_symlink(),"Review "+str(path))
        ensure(name not in selected,"Repeated "+name)
        selected[name]=path
    def folder(glob):
        for path in sorted(root.glob(glob)):
            if path.is_file():add(path.relative_to(root).as_posix())
    if kind=="movie":
        for f in ("Pukou-tour.mp4","Pukou-tour.zh.vtt","NOTICE.txt","video.json",
                  "decode/decode.json","decode/review.jpg"):add(f,"film/"+f)
        video=read_json(selected["video.json"])
        tests=read_json(selected["decode/decode.json"])
        ensure(video["sha256"]==tests["sha256"]==fingerprint(selected["Pukou-tour.mp4"]),"Film mismatch")
        ensure(tests["frames"] and int(tests["nb_read_frames"])==int(video["nb_read_frames"]),"Frame count")
        return selected
    add("NOTICE.txt")
    add("check.json")
    geo=read_json(root/"check.json")
    ensure(not geo["errors"] and geo["mode"]=="campus","Incomplete scene")
    if kind=="exchange":
        manifest=root/"exchange"/"manifest.json"
        m=read_json(manifest)
        tag=fingerprint(manifest)
        audit=read_json(root/"exchange"/"verification.json")
        ensure(not audit["exceptions"],"Failed exchange")
        ensure(len(audit["independentRereads"])==len(m["assets"])==geo["assets"],"Missing rereads")
        ensure(geo["evaluated_triangles"]==audit["importedTriangleCount"],"Triangles changed")
        ensure(fingerprint(root/"exchange"/"Pukou.glb")==m["glbHash"],"Changed GLB")
        for key,r in m["assets"].items():
            ensure(fingerprint(root/"exchange"/r["asset"])==r["glbSha256"],"Asset "+key)
            if "source" in r:
                ensure(fingerprint(root/"exchange"/r["source"])==r["sourceSha256"],"Source "+key)
            if "lod1" in r:
                low=r["lod1"]
                ensure(fingerprint(root/"exchange"/low["path"])==low["sha256"],"LOD1 "+key)
        for sub in ("exchange","engines","fbx"):folder(sub+"/**/*")
        for key,item in read_json(selected["fbx/fbx-check.json"])["assets"].items():
            ensure(item["sourceSha256"]==m["assets"][key]["sourceSha256"],"FBX source "+key)
            ensure(fingerprint(selected["fbx/"+item["path"]])==item["sha256"],"FBX "+key)
        add("tiles.json")
        add("streams.json")
        ensure(tag==read_json(selected["streams.json"])["summary"]["manifestSha256"]
               ==read_json(selected["tiles.json"])["manifestSha256"]
               ==read_json(selected["engines/audit.json"])["manifestSha256"]
               ==read_json(selected["fbx/fbx-check.json"])["parentManifestSha256"],"Different builds")
    else:
        for name in ("Pukou.blend","Tour.blend","Tour-check.json","shots.json","arrival.json",
                     "walk-1.json","revisit.json","clearance.json","walk-1-metrics.json",
                     "arrival-metrics.json","revisit-metrics.json","sight/sight.json"):add(name)
        ensure(fingerprint(root/"Tour.blend")==read_json(root/"Tour-check.json")["sha256"],"Changed tour")
        if (root/"exchange"/"manifest.json").is_file():
            ensure(fingerprint(root/"Pukou.blend")==read_json(root/"exchange"/"manifest.json")["sourceHash"],
                   "Changed assembly")
        add("Guide.html","Guide"+browser+".html")
        web="browser"+(browser_run or browser)
        run=read_json(root/web/"test.json")
        ensure(not run["errors"] and all(t[0]!="error" for t in run["console"]),"Browser failure")
        for suffix in ("/test.json","/*.png"):folder(web+suffix)
        for pattern in ("coverage/*.png","coverage/index.txt","compare/v*.png",
                        "afternoon/v*.png","cycles*/*.png","cycles*/render.json"):folder(pattern)
    return selected


def publish(args):
    target=args.out
    report=target.with_suffix(".verified.json")
    ensure(target.suffix==".zip" and not target.exists() and not report.exists(),"Use a new .zip path")
    ensure(re.fullmatch("[A-Za-z0-9_-]+",args.browser),"Unsafe browser suffix")
    ensure(not args.browser_run or re.fullmatch("[A-Za-z0-9_-]+",args.browser_run),"Unsafe test suffix")
    rev,files=tracked(args.commit)
    files.update(plan(args.root.resolve(strict=True),args.kind,args.browser,args.browser_run))
    files["START.md"]=("# 南京大学浦口校区 · 第一轮重建\n\n"+TEXT[args.kind]+
        "\n\n源码提交 "+rev+"。复建入口为 source/campuses/pukou/README.md。"
        "实景和估算的区别见 survey/README.md。摄影原片不在包内。"
        "保留 NOTICE.txt 中的署名和使用条件。此包不代表完成了异地归档。\n").encode()
    meta=dict(kind=args.kind,sourceRevision=rev,files={})
    with ZipFile(target,"x",compression=ZIP_DEFLATED,compresslevel=3) as z:
        for name,source in sorted(files.items()):
            ensure(safe(name),"Check filename "+name)
            raw=source if isinstance(source,bytes) else source.read_bytes()
            ensure(len(raw)>0,"Empty "+name)
            meta["files"][name]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
            mode=ZIP_STORED if Path(name).suffix in {".mp4",".jpg",".png",".blend"} else ZIP_DEFLATED
            z.writestr(name,raw,compress_type=mode,compresslevel=3 if mode==ZIP_DEFLATED else None)
            del raw
        z.writestr("INDEX.json",json.dumps(meta,ensure_ascii=False,indent=2))
    result=inspect(target)
    with report.open("x",encoding="utf8") as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
    print(result)


if __name__=="__main__":
    parser=ArgumentParser()
    sub=parser.add_subparsers(dest="action",required=True)
    new=sub.add_parser("build")
    new.add_argument("kind",choices=tuple(TEXT))
    new.add_argument("root",type=Path)
    new.add_argument("out",type=Path)
    new.add_argument("--commit",required=True)
    new.add_argument("--browser",default="2")
    new.add_argument("--browser-run",help="Separate suffix for a new set of Chromium checks")
    check=sub.add_parser("verify")
    check.add_argument("archive",type=Path)
    args=parser.parse_args()
    if args.action=="verify":print(inspect(args.archive))
    else:publish(args)
