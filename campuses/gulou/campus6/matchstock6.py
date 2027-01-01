"""Expose the cabinet cut to anonymous, unmodified PNG buffers and conform
two editions. Linux only. Keeps the Blender source, both finished movies,
camera receipts and optional selected stills on disk. No working-directory
cleanup. The memory images are released when the consumer closes.
"""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from types import SimpleNamespace

from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from matchprint6 import release
from edit6 import digest


def targets(o,plan):
    for stem,width,rate in [(o.master,o.width,o.crf),(o.proxy,o.small,o.preview_crf)]:
        if not stem:continue
        if stem.suffix!='.mp4' or any(stem.with_suffix(e).exists() for e in ['.mp4','.work','.json']):
            raise FileExistsError(stem)
        yield SimpleNamespace(cut=o.cut,roll=o.roll,north=o.north,score=o.score,out=stem,
            width=width,parts=[plan],threads=o.threads,crf=rate,preset=o.preset)


def take(o,work,frames,descriptors):
    cmd=[o.blender,'-I','-u',HERE/'matchcase6.py',o.cabinet,o.cue,work,'--load',o.match,
         '--threads',str(o.threads),'--spp',str(o.samples),'--width',str(o.width),
         '--frames',*[str(k) for k in frames]]
    if descriptors:cmd+=['--buffers',*[str(k) for k in descriptors]]
    subprocess.run(cmd,pass_fds=descriptors,check=True)
    return json.loads((work/'take.json').read_bytes())


def expose(o):
    if not hasattr(os,'memfd_create') or not Path('/proc/self/fd').is_dir():
        raise ValueError('Use the standard PNG sequence workflow on this platform')
    if not (o.width%16==0 and o.width>=320 and o.threads>0 and o.samples>=2):
        raise ValueError('Exposure settings')
    if o.test:
        frames=o.test
        prints=[]
        if o.master or o.proxy:raise ValueError('Proof frames only')
    else:
        if not all([o.master,o.cut,o.roll,o.north,o.score]) or (o.proxy and
                    (o.small%16 or not 320<=o.small<=o.width or o.proxy==o.master)):
            raise ValueError('Specify complete print paths and a valid size')
        frames=list(range(229,385))
        prints=list(targets(o,o.plan))
    if o.plan.exists() or not set(o.keep).issubset(frames) or len(set(frames))!=len(frames):
        raise ValueError('Check frame lists and choose a new plan')
    if len(frames)+64>resource.getrlimit(resource.RLIMIT_NOFILE)[0]:
        raise ValueError('Insufficient descriptors')
    with ExitStack() as handles:
        indices=[]
        paths={}
        for n in frames:
            fd=os.memfd_create(f'Gulou-frame-{n}')
            handles.callback(os.close,fd)
            indices.append(fd)
            paths[n]=Path('/proc/self/fd')/str(fd)
        record=take(o,o.plan,frames,indices)
        if [v['frame'] for v in record['records']]!=frames:raise ValueError('Incomplete exposure')
        control=o.plan/'control'
        if o.test:take(o,control,frames,[])
        pictures={}
        for rec in record['records']:
            k=rec['frame']
            file=paths[k]
            if rec['sha256']!=digest(file):raise ValueError(('Frame checksum',k))
            label='F%04d.png'%k
            with Image.open(file) as pic:
                if (pic.mode!='RGB' or pic.format!='PNG' or int(pic.info['Frame'])!=k or
                    int(pic.info['cycles.ViewLayer.samples'])!=o.samples or
                    pic.size!=(o.width,o.width*3//4)):
                    raise ValueError(('Unexpected image',k))
                stamp=sha256(pic.tobytes()).hexdigest()
            if o.test:
                with Image.open(control/label) as baseline:
                    if sha256(baseline.tobytes()).hexdigest()!=stamp:raise ValueError(('Image differs',k))
            if k in o.keep:
                with (o.plan/label).open('xb') as out:out.write(file.read_bytes())
                if digest(o.plan/label)!=rec['sha256']:raise ValueError(('Witness frame',k))
            pictures[k]=dict(rgb_sha256=stamp,bytes=file.stat().st_size)
        total=sum(p['bytes'] for p in pictures.values())
        note=dict(frames=len(pictures),width=o.width,bytes=total,images=pictures,
                  disk_match=bool(o.test),retained=o.keep)
        with (o.plan/'memory.json').open('x') as f:json.dump(note,f,indent=2,allow_nan=False)
        print('Verified',len(frames),'native PNG exposures,',total,'bytes',flush=True)
        for edition in prints:release(edition,paths)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['blender','cabinet','match','cue','plan']:
        # Keep the virtual-environment interpreter symlink, including its directory.
        p.add_argument(key,type=lambda k:Path(k).absolute())
    for key in ['cut','roll','north','score','master','proxy']:
        p.add_argument('--'+key,type=lambda k:Path(k).absolute())
    p.add_argument('--test',nargs='+',type=int,help='Check PNG buffer vs direct PNG for each selected frame')
    p.add_argument('--keep',nargs='+',type=int,default=[])
    p.add_argument('--width',type=int,default=1152)
    p.add_argument('--small',type=int,default=768)
    p.add_argument('--samples',type=int,default=10)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--preset',default='slow')
    p.add_argument('--crf',type=float,default=15.5)
    p.add_argument('--preview-crf',type=float,default=19.)
    expose(p.parse_args())
