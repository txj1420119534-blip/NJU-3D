"""Four matched exterior views for the bridge starts around the library.

All cameras use the full N8 model. Only the crop and camera bank change.
Inspect the real model gate and first occluders before publishing a view.
"""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
import json
import math
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from platform_frame import CENTER,SCREENS,envelope,xyz
from geometry import read_model
from stair_frame import MODEL,SCENE,require
from stair_replay import identity,digest,write,render
from visibility import hits


def world(row):
    return xyz(CENTER,*row)


def station(number,view=(.41,.98,31.5)):
    # A to the south, B to the north. Keep the library side in frame.
    x,w,y,d,h,screen=SCREENS[number]
    side=1 if w>0 else -1
    end=1 if number%2==0 else -1
    u,U,v,V,slab,_=envelope(number)
    label=('东' if w>0 else '西')+('B' if end==1 else 'A')
    centre=np.array([x+w/2,y+d/2,0.])
    width=max(61.,abs(w))
    eye=centre+[-view[0]*width*side,view[1]*width*end,view[2]]
    # Fit a gate around both the screen and the wider footprint. Focal
    # length controls apparent size. Shift, not pitch, recentres the image.
    corners=list(product((u,U),(v,V),(0.,slab)))+list(product((x,x+w),(y,y+d),(h,)))
    target=centre.copy()
    target[2]=eye[2]
    a=target-eye
    a/=np.linalg.norm(a)
    b=np.cross(a,[0,0,1])
    q=np.array(corners)-eye
    depth=q@a
    require(depth.min()>10.,'gate distance')
    gate=np.column_stack([q@b,-q[:,2]])/depth[:,None]
    lo,hi=gate.min(0),gate.max(0)
    scale=min(np.array([.86,.45])/(hi-lo))
    offset=-(lo+hi)*scale/2
    photo=dict(eye=world(eye),target=world(target),label='公共科研平台'+label+' · 外侧',
               lens=float(scale*36),offset=offset.tolist())
    placements=gate*scale+offset+[.5,.28125]
    uv=placements/[1,.5625]
    require((uv>.04).all() and (uv<.96).all(),'clipped silhouette')
    # Three heights on the outward face and one row across the plant screen.
    samples=[]
    for j in range(7):
        t=(j+.5)/7
        samples.append([x+w*t,y+(d if end>0 else 0),h-.69])
        for z in [18.85,10.42,2.61]:
            samples.append([u+(U-u)*t,V if end>0 else v,z])
    return photo,dict(eye=eye.tolist(),gate=uv.tolist(),corners=corners,
                      origin=world(centre),targets=[world(r) for r in samples],number=number)


def inspect(data,blocks,photo,survey):
    result=hits(data,blocks,photo['eye'],survey['targets'],pad=.65)
    count=Counter(r['part'] for r in result if r['blocked'])
    near=min(r['distance_m']-r['foreground_m'] for r in result)
    require(near>.5,'blocked camera')
    return dict(survey,rays=result,near_m=near,blocked=dict(count),clear=28-sum(count.values()))


def trial(site,out,tool,width,spp,views):
    identity(site)
    data,blocks=read_model(site)
    out.mkdir()
    bank={}
    studies={}
    for n in range(17,21):
        name=f'Outer{n}'
        pose,subjects=station(n,views[n]) if n in views else station(n)
        fields=inspect(data,blocks,pose,subjects)
        require(name not in data['cameras'],name)
        print(name,'visible',fields['clear'],'of 28',fields['blocked'],round(pose['lens'],2),
              [round(u,3) for u in pose['offset']],flush=True)
        bank[name]=pose
        studies[name]=fields
    d=out/'model'
    d.mkdir()
    (d/'mesh.bin').symlink_to((site/'mesh.bin').resolve())
    data['cameras'].update(bank)
    write(d/'campus.json',data)
    report=dict(mesh=MODEL,scene=SCENE,prepared=digest(d/'campus.json'),
                cameras=bank,subjects=studies,code=digest(Path(__file__)))
    write(out/'geometry.json',report)
    if tool:
        require(480<=width<=1920 and width%16==0 and 1<=spp<=32,'render settings')
        render(d,tool,out/'views',bank,width,width*9//16,spp,(.82,1.26,1.073))
        write(out/'render.json',dict(source=digest(out/'geometry.json'),tool=digest(tool),
              images={a.name:digest(a) for a in sorted((out/'views').iterdir())
                      if a.suffix in ('.jpg','.json','.txt')}))
    identity(site)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--tool',type=Path)
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--spp',type=int,default=3)
    p.add_argument('--stations',type=Path)
    a=p.parse_args()
    v=json.loads(a.stations.read_bytes()) if a.stations else {}
    trial(a.site,a.out,a.tool,a.width,a.spp,{int(k):a for k,a in v.items()})
