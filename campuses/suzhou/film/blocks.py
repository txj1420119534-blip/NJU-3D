"""Verify interrupted long chapters from a separate 24-frame movie.py run.

The main run, its source.json and all existing takes are read-only. A
successful import adds a NEW take. Its non-default GOP boundaries, provenance
and all source ranges are explicit. Never complete a partial take in place.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from movie import digest,jsonfile,verify


def require(ok,why):
    if not ok:raise ValueError(why)


def read(p):
    require(p.is_file() and not p.is_symlink(),p)
    return json.loads(p.read_text())


def decoded(path):
    """Hash every native YUV420 frame, including at closed-GOP boundaries."""
    proc=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',path,
                         '-map','0:v:0','-fps_mode','passthrough','-pix_fmt','yuv420p',
                         '-threads','1','-f','framehash','-hash','sha256','-'],
                        check=True,stdout=subprocess.PIPE,text=True)
    out=[]
    for line in proc.stdout.splitlines():
        if line.startswith('#'):continue
        stream,dts,pts,duration,size,value=map(str.strip,line.split(','))
        require(stream=='0' and int(pts)==len(out) and int(duration)==1 and
                int(size)>0 and re.fullmatch('[a-f0-9]{64}',value),('decode continuity',line))
        out.append(value)
    require(out,('missing video',path))
    return out


def same_frames(clips,whole,n):
    frames=[value for clip in clips for value in decoded(clip)]
    require(len(frames)==n and decoded(whole)==frames,('join changed decoded frames',whole))
    return sha256(''.join(frames).encode('ascii')).hexdigest()


def settings(root):
    src=read(root/'film/source.json')
    alt=read(root/'film-blocks/source.json')
    require(src['checkpoint']==0 and src['preview_jpeg'] is True and
            src['script']==digest(HERE/'frame.py') and src['job']==digest(HERE/'movie.py')
            and src['width']==1920 and src['height']==1080 and src['fps']==24 and
            src['threads']==4 and src['crf']==17 and src['frames']==6330 and
            alt==dict(src,checkpoint=24),'unrelated takes or ray settings')
    return alt


def audit_run(run,source,first,last):
    n=last-first+1
    require(1<=n<=24 and run['frames']==list(map(str,range(first,last+1))) and
            run['source_sha256']==source['scene'] and run['motion'] is True and
            [run[k] for k in ['width','height','spp','threads','crf','stills','sun','ambient','exposure']]
            ==[1920,1080,source['samples'],4,17,'jpg',1.,1.,1.],('settings',first))
    saved=run['rgb24_sha256']
    require(saved.keys()=={str(first),str(last)} and
            all(re.fullmatch('[a-f0-9]{64}',h) for h in saved.values()),('samples',first))


def numbered(parent,prefix):
    found=[p for p in parent.glob(prefix+'_??') if (p/'verified.json').is_file()]
    require(len(found)==1 and not found[0].is_symlink() and
            re.fullmatch(re.escape(prefix)+r'_[0-9]{2}',found[0].name),('verified takes',prefix))
    return found[0]


def inspect_blocks(root,idx,ch,layout,cameras):
    source=settings(root)
    base=root/'film-blocks'
    key=f"{idx:02}_{ch['key']}"
    require(re.fullmatch(r'[0-9]{2}_[a-z_]+',key),'shot name')
    out=numbered(base,key)
    first,last=ch['first'],ch['last']
    require(1<=first<=last<=len(cameras) and last-first+1>24,key)
    n=last-first+1
    merged=out/'shot.mp4'
    receipt=read(out/'verified.json')
    require(not merged.is_symlink() and receipt==verify(merged,n,1920,1080),key)
    parts=read(out/'parts.json')
    proof=[]
    clips=[]
    for start,row in zip(range(first,last+1,24),parts,strict=True):
        end=min(last,start+23)
        work=numbered(base/'parts'/key,f'{start:05}_{end:05}')
        clip=work/'shot.mp4'
        clips.append(clip)
        confirmed=read(work/'verified.json')
        require(not clip.is_symlink() and confirmed==verify(clip,end-start+1,1920,1080)
                and row==dict(first=start,last=end,file=str(clip.relative_to(base)),**confirmed),
                ('source range',key,start))
        run=read(work/'run.json')
        audit_run(run,source,start,end)
        require((work/'layout.txt').read_text()==layout and
                (work/'camera.txt').read_text()==''.join(cameras[start-1:end]),('rays',key,start))
        files=['layout.txt','camera.txt','run.json','verified.json',
               *(k+'.jpg' for k in run['rgb24_sha256'])]
        require(all((work/name).is_file() and not (work/name).is_symlink() for name in files),work)
        proof.append(dict(**row,records={name:digest(work/name) for name in files}))
    require((out/'ranges.txt').read_text()==''.join("file '../"+r['file']+"'\n" for r in parts),key)
    stamp=dict(base=digest(root/'film/source.json'),source=digest(base/'source.json'),
               division=24,chapter=idx,name=ch['key'],first=first,last=last,
               directory=out.name,files=proof,video=receipt,
               ranges=digest(out/'parts.json'),listing=digest(out/'ranges.txt'),
               decoded_sha256=same_frames(clips,merged,n))
    return stamp,merged


def check_take(root,idx,ch,layout,cameras,folder):
    stamp,src=inspect_blocks(root,idx,ch,layout,cameras)
    require(not any((folder/name).exists() for name in ('run.json','camera.txt','layout.txt'))
            and read(folder/'blocks.json')==stamp and
            read(folder/'verified.json')==stamp['video'] and
            digest(folder/'shot.mp4')==stamp['video']['sha256'],('merged take',idx))
    return dict(blocks=digest(folder/'blocks.json'),verified=digest(folder/'verified.json'),
                decoded=stamp['decoded_sha256'],source=stamp['source'],division=stamp['division'],
                ranges=len(stamp['files']))


def publish(root,idx,ch,layout,cameras,write):
    prefix=f"{idx:02}_{ch['key']}"
    parent=root/'film'
    if write:
        # Refuse to touch any verified original or an earlier incomplete take.
        require(not list(parent.glob(prefix+'_*/verified.json')),('already verified',idx))
        stamp,source=inspect_blocks(root,idx,ch,layout,cameras)
        for trial in range(1,100):
            folder=parent/f'{prefix}_{trial:02}'
            if not folder.exists():break
        else:raise RuntimeError('no new slot')
        folder.mkdir()
        os.link(source,folder/'shot.mp4')
        jsonfile(folder/'blocks.json',stamp)
        require(digest(folder/'shot.mp4')==stamp['video']['sha256'] and
                read(folder/'blocks.json')==stamp,folder)
        # A reader will only consider the take once this receipt is complete.
        jsonfile(folder/'check.json',stamp['video'])
        os.link(folder/'check.json',folder/'verified.json')
    result=check_take(root,idx,ch,layout,cameras,numbered(parent,prefix))
    print(prefix,result,flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('renderer',type=Path)
    parser.add_argument('chapters',nargs='+',type=int)
    parser.add_argument('--install',action='store_true',help='Add new takes after verification')
    args=parser.parse_args()
    sys.path.insert(0,str(HERE.parent/'atlas'))
    from sight import rows
    scene=read(args.root/'site/campus.json')
    src=settings(args.root)
    require(src['renderer']==digest(args.renderer) and
            src['scene']==digest(args.root/'site/campus.json') and
            src['mesh']==digest(args.root/'site/mesh.bin') and
            src['samples']==(4 if 'horizon' in scene['meta'] else 9),'different inputs')
    chapters=scene['meta']['chapters']
    require(len(set(args.chapters))==len(args.chapters) and
            all(1<=i<=len(chapters) for i in args.chapters),'chapter indices')
    layout,cameras=rows(scene)
    for i in args.chapters:publish(args.root,i,chapters[i-1],layout,cameras,args.install)
