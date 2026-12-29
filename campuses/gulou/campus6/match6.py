"""Paired 05 and 06 exposures with a single executable, sky and nodal point.

Use the last approved camera sheet. This is a static photographic check and
does not include the film's cyclist, floating leaves, projected light or
camera effects. Do not reuse caches or mix files from multiple revisions.
"""
from pathlib import Path
import argparse
import json
import sys
import time
import subprocess as sp
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest


DEFAULT='aerial north sprig star gate avenue lineage museum lintel history meng library librarydoor rabe eight stadium observatory bronze dorm bottle steps east lecture west math memorial hall balcony date corridor reading'.split()


def samples(cut,shots):
    seq=json.loads((cut/'edit.json').read_text(encoding='utf8'))
    if digest(cut/'camera.txt')!=seq['hash']:raise ValueError('Edit changed')
    rows=(cut/'camera.txt').read_text().splitlines()
    lookup={s['name']:s for s in seq['shots']}
    if not shots or len(set(shots))!=len(shots):raise ValueError('Shot selection')
    lines=[]
    picks=[]
    for s in shots:
        take=lookup[s]
        n=take['first']+take['frames']//2
        fields=rows[n].split()
        if seq['shots'][int(fields[-1])]['name']!=s:raise ValueError('Shot')
        lines.append(' '.join(fields[:6]))
        picks.append(dict(name=s,title=take['title'],frame=n,view=list(map(float,fields[:6]))))
    return '\n'.join(lines)+'\n',picks,seq['hash']


def expose(src,opt,folder,cameras,proofs):
    folder.mkdir()
    field=folder/'field.bin'
    cmd=[opt.sight.resolve(),src,opt.atlas,cameras,str(opt.width),str(opt.height),
         str(opt.samples),field]
    start=time.monotonic()
    with (folder/'lens.log').open('xb') as out:
        with sp.Popen(cmd,stdout=sp.PIPE,stderr=out) as process:
            for idx,t in enumerate(proofs):
                block=process.stdout.read(opt.width*opt.height*3)
                if len(block)!=opt.width*opt.height*3:
                    raise RuntimeError(('Film transport',t['name'],len(block),folder))
                im=Image.frombytes('RGB',(opt.width,opt.height),block)
                path=folder/f"{idx+1:02d}-{t['name']}.jpg"
                with path.open('xb') as handle:
                    im.save(handle,'JPEG',quality=95,subsampling=0)
                with Image.open(path) as photo:
                    if photo.size!=im.size:raise ValueError('Size')
                    photo.load()
                t[folder.name]=dict(sha256=digest(path),file=path.name)
                print(folder.name,path.name,round(time.monotonic()-start,2),flush=True)
            if process.stdout.read(1) or process.wait():raise RuntimeError('Excess exposures')
    return dict(scene=digest(src),light=digest(field),seconds=round(time.monotonic()-start,3))


def make(o):
    if not 1<=o.samples<=64 or o.width<320 or o.width%64:raise ValueError('64:27 format, 1–64 samples')
    o.height=o.width*27//64
    positions,proofs,key=samples(o.cut,o.shots)
    o.dest.mkdir(parents=True,exist_ok=False)
    cameras=o.dest/'view.txt'
    cameras.write_text(positions,encoding='ascii')
    report=dict(camera=digest(cameras),cut=key,lens=digest(o.sight),maps=digest(o.atlas),
                width=o.width,height=o.height,passes=o.samples,plates=proofs)
    for v,src in [('V',o.five),('VI',o.six)]:
        if digest(o.sight)!=report['lens'] or digest(o.atlas)!=report['maps'] or digest(cameras)!=report['camera']:
            raise ValueError('Control changed between batches')
        report[v]=expose(src,o,o.dest/v,cameras,proofs)
    if report['V']['scene']==report['VI']['scene']:raise ValueError('Identical stage')
    with (o.dest/'pairs.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('sight','atlas','cut','five','six','dest'):p.add_argument(arg,type=Path)
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--shots',nargs='+',default=DEFAULT)
    make(p.parse_args())
