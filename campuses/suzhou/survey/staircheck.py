"""Measure the Nanyong floating stair on the serialized mesh.

Colour, camera positions and nominal walking samples are not used to find
the treads. Identify risers by their vertical cedar face, use the ordered
corners of each actual oak quad, and ray-test the resulting lane interiors.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import read_model,AXIS
from check import tri,shaft


def run(model):
    data,read=read_model(model)
    lookup={v[0]:i for i,v in enumerate(data['materials'])}
    local=[]
    for p in data['parts']:
        if p['group']!='01_nanyong':continue
        v,faces,col,poses=read(p)
        assert len(poses)==1 and abs(poses[0,3]-AXIS)<.00001 and np.linalg.norm(poses[0,:3])<.0001
        local.append(v[tri(faces)].astype('f8'))
        if p['key']=='atrium_stair':
            f=faces
            ma=col
            points=v.astype('f8')
    overhead=shaft(np.concatenate(local),(4.,-111.,14.,-56.))
    # Every edge of each connected solid has exactly two opposed uses.
    triangles=tri(f)
    edges=np.vstack([triangles[:,[i,(i+1)%3]] for i in range(3)])
    key,inverse,counts=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True,return_inverse=True)
    signed=np.bincount(inverse.reshape(-1),np.where(edges[:,0]<edges[:,1],1,-1))
    quad=points[f]
    oak=(ma==lookup['oak'])&(f[:,2]!=f[:,3])&(np.ptp(quad[:,:,2],axis=1)<.0001)
    depth=np.linalg.norm(quad[:,1,:2]-quad[:,0,:2],axis=1)
    # The structural strip is over 2 m wide, advancing south then north. Only the
    # structural surface shares a full front edge with a riser, unlike trims.
    slats=np.flatnonzero(oak&(depth>2)&(np.abs(quad[:,3,1]-quad[:,0,1])>.05))
    cedar=ma==lookup['cedar']
    rise={(a,b):points[a,2]-points[c,2] for c,d,b,a in f[cedar]}
    errors=[]
    checks=[]
    widths=[]
    treads=[]
    heights=[]
    south=0
    for j in slats:
        a,b,c,d=quad[j]
        h=a[2]
        if h<.015:continue
        widths.append(np.linalg.norm(b-a))
        edge=tuple(f[j,:2])
        if edge in rise:
            south+=int(d[1]<a[1])
            heights.append(float(rise[edge]))
            treads.extend([np.linalg.norm(b-c),np.linalg.norm(a-d)])
        for i in (.19,.5,.81):
            u,v=(1-i)*a+i*b,(1-i)*d+i*c
            for q in (.21,.52,.81):
                x,y,z=(1-q)*u+q*v
                hit=overhead(x,y)
                surface=hit[np.abs(hit-z)<.007]
                if not len(surface):
                    errors.append(('missing',x,y,z))
                    continue
                top=hit[hit>surface.max()+.011]
                clear=top[0]-surface.max() if len(top) else 100.
                checks.append((clear,x,y,z))
                if clear<2.1:errors.append(('headroom',x,y,z,clear))
    # Also walk the turn in plan. Its top is triangulated and cannot be
    # identified as one of the structural oak quads above.
    turn=[]
    for x in np.linspace(5.89,9.81,18):
        for y in np.linspace(-109.46,-105.31,19):
            hit=overhead(x,y)
            top=hit[np.abs(hit-1.863)<.008]
            if not len(top):
                errors.append(('turn',x,y))
                continue
            beyond=hit[hit>top[-1]+.011]
            clear=beyond[0]-top[-1] if len(beyond) else 100.
            turn.append((clear,x,y,top[-1]))
            if clear<2.1:errors.append(('turn ceiling',x,y,clear))
    def span(v):return [round(float(f(v)),5) for f in (min,max)] if v else None
    return dict(risers=len(heights),south=south,rise_m=span(heights),side_run_m=span(treads),
                width_m=span(widths),closed_edges=len(key),
                unmatched_edges=int(np.count_nonzero((counts!=2)|(signed!=0))),
                checks=len(checks),lowest_m_xyz=np.round(min(checks),5).tolist(),
                turn_grid=len(turn),turn_clear_xyz=np.round(min(turn),5).tolist() if turn else None,
                failures=len(errors),examples=errors[:5])


def validate(r):
    assert r['risers']==60 and r['south']==12 and .14<r['rise_m'][0]<=r['rise_m'][1]<.18
    assert r['side_run_m'][0]>.265 and r['width_m'][0]>2.14
    assert r['turn_grid']==342
    assert r['checks']>=9*60 and not r['failures'] and not r['unmatched_edges']


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model)
    with args.report.open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print(report)
    if args.strict:validate(report)
