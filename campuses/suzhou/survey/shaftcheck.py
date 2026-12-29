"""Check swept cab boxes against placed triangles, including other storeys.

A set of vertical rays through the middle can miss material inside a moving
corner. Project onto the box axes, triangle normal and edge cross axes instead.
"""
import argparse
import json
from math import cos, sin
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import read_model
from check import tri,apply


def intersect(triangles,lo,hi):
    """Separating-axis test. Each candidate triangle has its own axes."""
    candidates=np.flatnonzero(((triangles.max(1)>lo)&(triangles.min(1)<hi)).all(1))
    if not len(candidates):return candidates
    v=triangles[candidates]-(lo+hi)*.5
    r=(hi-lo)*.5
    edges=np.roll(v,-1,axis=1)-v
    keep=np.ones(len(v),dtype=bool)
    def overlap(axes):
        d=np.einsum('ijk,ik->ij',v,axes)
        extent=np.abs(axes)@r
        return (d.max(1)>=-extent)&(d.min(1)<=extent)
    keep&=overlap(np.cross(edges[:,0],edges[:,1]))
    for i in range(3):
        for e in np.eye(3):
            keep&=overlap(np.cross(edges[:,i],e))
    return candidates[keep]


def check(model):
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts']}
    tests=[]
    for spec in data['meta']['lifts']:
        c,s=cos(spec['angle']),sin(spec['angle'])
        axes=np.array([[c,-s,0],[s,c,0],[0,0,1]])
        origin=np.array([*spec['xy'],0.])
        v,_,_,placements=read(parts[spec['car']])
        body=(apply(v,placements[0])-origin)@axes
        travel=spec['levels'][-1]-spec['levels'][0]
        lo=body.min(0)+.0005
        hi=body.max(0)+[0.,0.,travel]-.0005
        row=dict(car=spec['key'],local_bounds_m=np.round([lo,hi],4).tolist(),
                 travel_m=round(travel,4),hits=[])
        tests.append(row)
        moving={spec['car'],*spec['leaves']}
        for key,p in parts.items():
            if key in moving:continue
            low,high=np.array(p['bounds'])
            mid=(low+high)*.5
            v,f,ma,poses=read(p)
            a,k=poses[:,3],poses[:,4]
            u,w=k*np.cos(a),k*np.sin(a)
            centres=np.column_stack((poses[:,0]+u*mid[0]-w*mid[1],
                                     poses[:,1]+w*mid[0]+u*mid[1],poses[:,2]+k*mid[2]))
            centres=(centres-origin)@axes
            radius=.5*np.linalg.norm(high-low)*k[:,None]+.001
            for j in np.flatnonzero(((centres+radius>lo)&(centres-radius<hi)).all(1)):
                local=(apply(v,poses[j])-origin)@axes
                if (local.max(0)<lo).any() or (local.min(0)>hi).any():continue
                faces=tri(f)
                boxes=local[faces]
                hit=intersect(boxes,lo,hi)
                if not len(hit):continue
                names=np.r_[ma,ma[f[:,2]!=f[:,3]]][hit]
                lower=np.maximum(lo,boxes[hit].min((0,1)))
                upper=np.minimum(hi,boxes[hit].max((0,1)))
                row['hits'].append(dict(key=key,instance=int(j),triangles=len(hit),
                                        materials=[data['materials'][i][0] for i in np.unique(names)],
                                        bounds_m=np.round([lower,upper],4).tolist()))
    return tests


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    rows=check(args.model)
    with args.report.open('x') as f:
        json.dump(rows,f,ensure_ascii=False,indent=2)
        f.write('\n')
    for r in rows:print(r['car'],r['travel_m'],'m',len(r['hits']),'contacts')
    if args.strict:
        assert rows and not any(r['hits'] for r in rows)
