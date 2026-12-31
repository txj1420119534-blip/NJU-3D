"""Reversible F69-72 pilot. All renders use the full N8 mesh and camera axes.

Run from the repository root. A private temporary mesh is regenerated inside
the requested new output directory. The input meshes are always read-only.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
from math import cos,sin,tan,radians
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus'),str(HERE.parent/'film')]
from geometry import read_model,AXIS
from link_frame import point
from frame import run
from stair_frame import KEYS,MODEL,SCENE,CAMERAS,TIMES,PATCH,require,A15


def digest(filename):
    with filename.open('rb') as source:
        return hashlib.file_digest(source,'sha256').hexdigest()


def write(p,payload):
    with p.open('x',encoding='utf-8') as f:
        json.dump(payload,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write('\n')


def identity(site):
    require(digest(site/'campus.json')==SCENE and digest(site/'mesh.bin')==MODEL,'N8 scene')


def patch(site,file):
    scene,block=read_model(site)
    report={}
    require(not file.exists(),'patch outputs must be new')
    with file.open('xb') as dst,(site/'mesh.bin').open('rb') as src:
        shutil.copyfileobj(src,dst,length=2**20)
        for part in scene['parts']:
            key=part['key']
            if key not in KEYS:
                continue
            v,f,mi,poses=block(part)
            require(key not in report and len(poses)==1 and
                    np.allclose(poses[0],[0.,0.,0.,AXIS,1.],rtol=0.,atol=1e-6),'instance')
            u=PATCH[key](v)
            require(u.shape==v.shape and np.isfinite(u).all(),'vertices')
            change=(u!=v).any(axis=1)
            material=[scene['materials'][k][0] for k in np.unique(mi[change[f].any(axis=1)])]
            if key=='stand_tiles':
                require(set(material)=={'steel','light'},'changed stone')
            dst.seek(part['offset'])
            dst.write(u.tobytes())
            report[key]=dict(vertices=len(v),changed=int(change.sum()),materials=material,
                             sha256=hashlib.sha256(u.tobytes()).hexdigest())
    require(set(report)==set(KEYS),'assets')
    return report


def shot(sample):
    x,y,z,a,e,f,r=map(float,sample)
    a,e=radians(a),radians(e)
    return dict(eye=point(x,y,z),target=point(x+20*cos(a),y+20*sin(a),z+20*tan(e)),
                lens=36*f/960,roll=radians(r))


def cameras(oblique=False):
    if oblique:
        x,y,z,a,e,f,u,v,r=A15
        src=shot([x,y,z,a,e,f*960/1080,0])
        src.update(roll=r,offset=[u/1080-.5,(v-769/2)/1080])
        return {'Angle15':src}
    shots={'F'+str(round(t*100)):shot(s) for t,s in zip(TIMES,CAMERAS)}
    shots.update(Eye=shot([.28,-165.02,1.63,90.2,6.,416.,0.]),
                 Over=shot([.46,-165.18,5.17,90.6,-12.,387.,0.]))
    return shots


@contextmanager
def variant(site,output,shots):
    identity(site)
    info=json.loads((site/'campus.json').read_bytes())
    with TemporaryDirectory(prefix='field-',dir=output) as t:
        root=Path(t)
        report=patch(site,root/'mesh.bin')
        before=info['cameras'].keys() & shots.keys()
        require(not before,'repeated camera')
        info['cameras'].update(shots)
        write(root/'campus.json',info)
        yield root,dict(scene=SCENE,mesh=MODEL,study=digest(root/'mesh.bin'),
                        parts=report,cameras=shots)
    identity(site)


def render(site,tool,out,shots,width,height,spp,light):
    run(SimpleNamespace(model=site,out=out,tool=tool,cameras=list(shots),width=width,
                        height=height,samples=spp,motion=False,threads=1,
                        movie=False,preview_jpeg=True,sun=light[0],ambient=light[1],
                        exposure=light[2]))


def main(args):
    site,out=args.site,args.out
    available=cameras(args.oblique)
    shots={k:available[k] for k in args.shots} if args.shots else available
    width,height=(1080,769) if args.oblique else (args.width,args.width*9//16)
    require(1<=args.spp<=64 and args.width>0 and args.width%16==0,'image settings')
    light=(.32,1.62,1.18) if args.diffuse else (1.,1.,1.)
    out.mkdir()
    with variant(site,out,shots) as (new,report):
        old=out/'control'
        old.mkdir()
        (old/'mesh.bin').symlink_to((site/'mesh.bin').resolve())
        write(old/'campus.json',json.loads((new/'campus.json').read_bytes()))
        write(out/'design.json',dict(report,light=light,width=width,height=height))
        for k,model in [('before',old),('after',new)]:
            render(model,args.tool,out/k,shots,width,height,args.spp,light)
        for label in ('camera.txt','layout.txt'):
            require(digest(out/'before'/label)==digest(out/'after'/label),'mismatched render')
        write(out/'paired.json',dict(design=digest(out/'design.json'),width=width,height=height,
            samples=args.spp,files={str(p.relative_to(out)):digest(p) for k in ('before','after')
                                    for p in sorted((out/k).iterdir()) if p.is_file()}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('site','tool','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--spp',default=4,type=int)
    p.add_argument('--width',default=960,type=int)
    p.add_argument('--shots',nargs='+')
    p.add_argument('--diffuse',action='store_true')
    p.add_argument('--oblique',action='store_true')
    main(p.parse_args())
