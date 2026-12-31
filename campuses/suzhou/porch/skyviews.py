"""Render exact G08 crop and A09 occlusion checks in the intact campus."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ridgeline import fit,request,Audit,digest
from frame import run


def crop(camera,window):
    *_,lens,dx,dy,roll=[float(x) for x in request(camera,(5472,3648),window).split()]
    if camera.get('roll',0) or roll:raise ValueError('roll')
    return dict(camera,lens=lens,offset=[dx,dy])


def gates(site):
    study=fit(site)
    link=site.meta['cameras']['LinkG08']
    return dict(LinkG08=link,SightA09=study['air'],AboveA09=study['raised'],
                LeftG08=crop(link,(0,1460,1320,880)),RightG08=crop(link,(3000,1320,1800,1200)),
                EastBank=dict(eye=[197.,-935.,245.],target=[564.,-329.,2.],lens=49.41),
                CanalRows=dict(eye=[884.,-2005.,537.],target=[1603.,-1327.,31.],lens=48.55),
                RidgeToday=dict(eye=[-409.,-55.,102.],target=[494.,-88.,20.],lens=26.7),
                SouthBend=dict(eye=[-702.,-18.,566.],target=[50.,-220.,6.],lens=26.64))


def render(site,target,tool,only,width,height,samples,threads):
    src=Audit(site)
    shots=gates(src)
    index=json.loads((site/'splice.json').read_text())
    if (index['mesh']!=digest(site/'mesh.bin') or index['preview'] or
            index['catalogue']!=digest(site/'campus.json')):
        raise ValueError('wrong source')
    target.mkdir()
    out=target/'site'
    out.mkdir()
    (out/'mesh.bin').hardlink_to((site/'mesh.bin').resolve())
    with (out/'campus.json').open('x') as f:
        f.write(json.dumps(dict(src.meta,cameras=shots),ensure_ascii=False)+'\n')
    with (target/'source.json').open('x') as f:
        f.write(json.dumps(dict(mesh=index['mesh'],catalogue=index['catalogue'],
                                gates=shots),indent=1)+'\n')
    run(argparse.Namespace(out=target/'images',model=out,tool=tool,cameras=only,
        width=width,height=height,samples=samples,threads=threads,
        sun=1.,ambient=1.,exposure=1.,motion=False,movie=False))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('site','target','tool'):p.add_argument(name,type=Path)
    p.add_argument('only',nargs='+')
    p.add_argument('-w','--width',type=int,default=1080)
    p.add_argument('--height',type=int,default=720)
    p.add_argument('-s','--samples',type=int,default=4)
    p.add_argument('-j','--threads',type=int,default=1)
    render(**vars(p.parse_args()))
