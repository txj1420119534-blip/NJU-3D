"""Check actual clearance between the assembled hillside mesh and stairs.
Use the saved triangles, including the stair returns. This is a model check,
not a measurement of the heights or grade of the existing hill.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'campus'))
from check import shaft,tri,apply
from geometry import read_model,rotate


def inspect(site):
    scene,read=read_model(site)
    parts={p['key']:p for p in scene['parts']}
    def mesh(name):
        v,f,ma,ins=read(parts[name])
        if len(ins)!=1:raise ValueError(name)
        return v[tri(f)].astype(float),ins[0]
    ground,terrain=mesh('zhuangli')
    stairs,frame=mesh('lookout')
    x,y,z,a,k=map(float,frame)
    assert abs(k-1.)<1e-6
    terrain=apply(ground.reshape(-1,3),terrain).reshape(-1,3,3)
    hillside=shaft(terrain,(x-23,y-6,x+8,y+6))
    tread=shaft(stairs,(-21,-2,6,2))
    flight=scene['meta']['lookout_flight']
    b,c=scene['meta']['lookout_walk'][2:4]
    diag=[]
    for i in range(flight['treads']):
        samples=[]
        for factor in (.05,.5,.95):
            f=(i+factor)/flight['treads']
            u=b[0]+(c[0]-b[0])*f
            expected=b[2]-i*flight['rise']
            for v in (-1.48,-.74,0,.74,1.48):
                X,Y=rotate(u,v,a)
                bank=hillside(x+X,y+Y)
                h=tread(u,v)
                if not len(bank) or not len(h):raise ValueError((i,u,v))
                top=float(h[-1]+z)
                if abs(top-expected)>.009:raise ValueError(('height',i,u,v,expected,top))
                samples.append((top-float(bank[-1]),u,v))
        diag.append(dict(tread=i+1,deck=expected,min_gap_uv=min(samples),samples=len(samples)))
    lowest=min(d['min_gap_uv'] for d in diag)
    if lowest[0]<0:raise ValueError(('buried step',lowest))
    old=rotate(-12.,0,a)
    former=float(hillside(x+old[0],y+old[1])[-1]-(z-.18))
    return dict(treads=diag,count=sum(d['samples'] for d in diag),min_gap_uv=lowest,
                old_west_excess_m=former,flight=flight)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--report',type=Path)
    args=ap.parse_args()
    result=inspect(args.model)
    if args.report:
        with args.report.open('x') as f:json.dump(result,f,indent=2)
    print({k:v for k,v in result.items() if k!='treads'})
