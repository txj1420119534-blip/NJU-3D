"""Second compositions for the north side of Wenzheng. Never remove the foreground."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'campus'),str(BASE/'film')]
from geometry import wing
from frame import prepare


# Local X unchanged. Move along wing Y, not along the original line of sight.
MOVES={
    'WenzhengGap':('WenzhengNorth',(21.53,154.51,5.68),(21.53,147.4,5.68),'文正楼 · 从元和楼东侧看两层窗带'),
    'WenzhengRear':('WenzhengCorner',(32.62,146.72,5.63),(32.62,142.,6.33),'文正楼 · 错开树冠看北翼'),
}
KEEP=('PorchAbove','PorchReturn')
W,H,S=1280,720,16


def need(ok,k):
    if not ok:raise ValueError(k)


def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(file):
    return json.loads(file.read_text())


def point(x,y,z):
    return [*wing(x,y),z]


def poses(data):
    """Catalogued wide and reverse shots plus two displaced cameras."""
    need('horizon' in data['meta'] and 'workset' not in data['meta'],'full assembly required')
    out={}
    for new,(old,previous,location,label) in MOVES.items():
        src=data['cameras'][old]
        need(new not in data['cameras'] and math.dist(src['eye'],point(*previous))<1.e-6 and
             not any(src.get(k) for k in ('roll','offset','ortho')),old)
        out[new]=dict(src,eye=point(*location),label=label)
    for name in KEEP:out[name]=data['cameras'][name]
    return out


def param(camera):
    return [*camera['eye'],*camera['target'],camera['lens'],camera.get('ortho',0)]


def lines(views):
    return ''.join(' '.join(map(str,param(view)))+'\n' for view in views.values())


def tests(data,views):
    return {**{old:data['cameras'][old] for old,*_ in MOVES.values()},**views}


def probes(path,names):
    with path.open() as f:
        rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    result={}
    for i,(name,hit) in enumerate(zip(names,rows,strict=True),1):
        need(hit.pop('frame')==i and all(math.isfinite(v) for v in hit.values()),name)
        result[name]=hit
    a=result['WenzhengCorner']
    need(a['leaves']>.6 and a['front']<.56 and a['front_min']<.27,'different tree or camera')
    for name in MOVES:
        row=result[name]
        need(row['front']>12 and row['near']>1.5 and row['front_min']>5. and
             row['focus_leaves']==0 and row['leaves']<.03,('foreground',name))
    return result


def shoot(root,out,renderer,threads):
    site=root/'site'
    data=read(site/'campus.json')
    views=poses(data)
    trial=tests(data,views)
    source=read(root/'film/source.json')
    need(digest(site/'mesh.bin')==source['mesh'] and digest(site/'campus.json')==source['scene']
         and digest(renderer)==source['renderer'],'different render inputs')
    out.mkdir()
    prepare(site,out/'layout.txt',data)
    for name,table in [('checks',trial),('camera',views)]:
        with (out/(name+'.txt')).open('x') as f:f.write(lines(table))
    args=[site/'mesh.bin',out/'layout.txt']
    with (out/'probe.csv').open('x') as outcsv:
        subprocess.run([renderer,'--inspect',*args,out/'checks.txt'],stdout=outcsv,check=True)
    measured=probes(out/'probe.csv',trial)
    print('preflight',measured,flush=True)
    saved={}
    with (out/'renderer.log').open('x') as log:
        command=[renderer,*args,out/'camera.txt',str(W),str(H),str(S),str(threads),'1','1','1']
        with subprocess.Popen(command,stdout=subprocess.PIPE,stderr=log) as proc:
            try:
                for k in views:
                    raw=proc.stdout.read(W*H*3)
                    need(len(raw)==W*H*3,k)
                    image=Image.frombytes('RGB',(W,H),raw)
                    saved[k]=hashlib.sha256(raw).hexdigest()
                    with (out/(k+'.png')).open('xb') as file:image.save(file,format='PNG',compress_level=3)
                    print(k,W,H,S,flush=True)
                need(not proc.stdout.read(1) and proc.wait()==0,'rendering')
            finally:
                if proc.poll() is None:proc.kill()
    meta=dict(width=W,height=H,spp=S,frames=list(views),motion=False,stills='png',
              sun=1.,ambient=1.,exposure=1.,source_sha256=source['scene'],mesh=source['mesh'],
              renderer=source['renderer'],rgb24_sha256=saved,cameras=views,measurements=measured,
              inputs={k:digest(out/k) for k in ['layout.txt','camera.txt','checks.txt','probe.csv']})
    with (out/'run.json').open('x') as f:
        json.dump(meta,f,ensure_ascii=False,indent=1,allow_nan=False)
    audit(root,out)


def audit(root,out):
    """Verify canonical and supplementary poses, raw pixels and the unmodified scene."""
    site=root/'site'
    data=read(site/'campus.json')
    extra=poses(data)
    trial=tests(data,extra)
    meta=read(out/'run.json')
    source=read(root/'film/source.json')
    need(meta['source_sha256']==source['scene']==digest(site/'campus.json') and
         meta['mesh']==source['mesh']==digest(site/'mesh.bin') and
         meta['renderer']==source['renderer'],'different scene')
    need(meta['cameras']==extra and meta['frames']==list(extra) and
         (out/'camera.txt').read_text()==lines(extra) and (out/'checks.txt').read_text()==lines(trial)
         and meta['measurements']==probes(out/'probe.csv',trial),'different composition')
    with TemporaryDirectory() as d:
        file=Path(d)/'layout.txt'
        prepare(site,file,data)
        need(digest(file)==digest(out/'layout.txt'),'reduced model')
    expect={k:digest(out/k) for k in ['layout.txt','camera.txt','checks.txt','probe.csv']}
    need(meta['inputs']==expect and not meta['motion'] and meta['stills']=='png' and
         [meta[k] for k in ('width','height','spp','sun','ambient','exposure')]==
         [W,H,S,1.,1.,1.] and meta['rgb24_sha256'].keys()==extra.keys(),'render settings')
    result={}
    for name,camera in extra.items():
        path=out/(name+'.png')
        need(path.is_file() and not path.is_symlink(),path)
        with Image.open(path) as im:
            need(im.mode=='RGB' and im.size==(W,H) and im.format=='PNG' and
                 hashlib.sha256(im.tobytes()).hexdigest()==meta['rgb24_sha256'][name],path)
        result[name]=path
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--shoot',type=Path)
    cli.add_argument('-j',type=int,choices=[1,2,3,4],default=1)
    args=cli.parse_args()
    if args.shoot:shoot(args.root,args.out,args.shoot,args.j)
    else:print('verified',*audit(args.root,args.out))
