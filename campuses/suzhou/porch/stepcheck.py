"""Vertical probes on installed entrance meshes, in metres.

These checks measure headroom above samples on both paired flights and
at the deck exits. The web tests additionally exercise a finite footprint
and the rails. Neither check is a code compliance assessment.
"""
from collections import defaultdict
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import digest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import tri,wing_mesh,shaft
from geometry import read_model
from entrance import stair_points,DECK,IX,Y,LOW


def treads(side):
    for level,(z,h) in enumerate(((.031,LOW),(LOW,DECK))):
        path=stair_points(side,level)
        for i,(a,b) in enumerate(zip(path,path[1:])):
            height=z+(h-z)*(i+1)/(len(path)-1)
            for j in (.16,.5,.84):
                x,y,ux,uy=(1.-j)*np.array(a)+j*np.array(b)
                for k in (-.52,0.,.52):
                    yield level,i,x+ux*k,y+uy*k,height
        for j in np.arange(.08,1.27,.21):
            for k in (-.52,0.,.52):
                yield level,-1,IX-1.87+k,Y+side*(28.38-j),h


def audit(model):
    d,read=read_model(model)
    keys=[p['key'] for p in d['parts'] if
          p['key'].startswith('tianshu') or p['key'] in ('gate_garden','east_arcade')]
    polys=[]
    for p in d['parts']:
        if p['key'] in keys:
            v,f,_=wing_mesh(read(p))
            polys.append(v[tri(f)].astype(float))
    if 'tianshu_return' not in keys or 'tianshu_fins' not in keys:
        raise ValueError(keys)
    cast=shaft(np.vstack(polys),(-34.,22.,-26.,92.))
    rows=defaultdict(list)
    unsupported=[]
    for side in [-1,1]:
        for level,i,x,y,z in treads(side):
            heights=cast(x,y)
            if len(heights)==0 or np.min(abs(heights-z))>2.e-5:
                unsupported.append((side,level,i,x,y,z))
                continue
            above=heights[heights>z+.0001]
            if not len(above):
                raise ValueError(('open stair hood',level,i,x,y,z))
            key=('N' if side>0 else 'S')+str(level+1)
            rows[key].append((above[0]-z,i,(x,y,z),np.min(abs(heights-z))))
    if unsupported:
        raise ValueError(('tread gaps',len(unsupported),unsupported[:3]))
    summary={}
    for k,values in rows.items():
        dz,i,foot,_=min(values)
        summary[k]=dict(probes=len(values),steps=len(set(v[1] for v in values if v[1]>=0)),
                        minimum_m=round(float(dz),6),at_tread=i+1 if i>=0 else 'exit',
                        foot_m=np.round(foot,5).tolist(),
                        max_floor_error_mm=round(1000.*max(v[3] for v in values),6))
    print(summary,flush=True)
    if any(v['minimum_m']<2.06 for v in summary.values()):
        raise ValueError('recheck headroom')
    return dict(mesh=digest(model/'mesh.bin'),tested=keys,results=summary)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    data=audit(args.model)
    with args.out.open('x') as dst:
        json.dump(data,dst,indent=1)
        dst.write('\n')
