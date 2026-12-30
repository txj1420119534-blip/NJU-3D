"""Read back the real bottoms of tyres, shoes, lamp sockets and seat plates.

All coordinates in metres. Read SJ01, not the intended placement data. A post
below its supporting ground is normal. A wheel hanging above it is not.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from shapely import MultiPoint, STRtree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import read_model
from check import apply
from footing import surfaces

FIXED={'light','mountain_lamp','mountain_ties','huqiu_parking'}
SAMPLES=FIXED|{'bench','bike','garage_stop_block'}


def centres(key,v,f,m,materials):
    def bottom(pts,detail=False):
        z=pts[:,2].min()
        contacts=np.unique(pts[pts[:,2]<z+.00001],axis=0).astype(float)
        mean=contacts.mean(0)
        yield mean
        if detail:
            for sign in (-1,1):
                yield mean+np.array([0,sign*np.ptp(contacts[:,1])*.351,0])

    if key=='huqiu_parking':
        for mat,cut in [('redwood',-105),('steel',-81)]:
            idx=next(i for i,q in enumerate(materials) if q[0]==mat)
            pts=v[np.unique(f[m==idx])]
            for side in (-1,1):
                yield from bottom(pts[(pts[:,0]-cut)*side>0])
    elif key=='mountain_ties':
        feet=v[v[:,2]<-.085]
        # Each of the three props has a separate ring of contact points.
        sector=np.rint(np.arctan2(feet[:,1],feet[:,0])*1.5/np.pi).astype(int)
        for k in range(-1,2):yield from bottom(feet[sector==k])
    elif key in ('light','mountain_lamp'):
        yield from bottom(v)
    elif key=='garage_stop_block':
        z=v[:,2].min()
        for i in (-1,1):yield (.73*i,0.,z)
    elif key in ('bike','bench'):
        for sign in (-1,1):
            yield from bottom(v[v[:,0]*sign>.425],key=='bench')
        if key=='bike':
            # The original version ended the kickstand in mid-air.
            leg=v[(abs(v[:,0])<.145)&(v[:,1]>.106)&(v[:,2]<.078)]
            if not len(leg):raise ValueError('kickstand missing')
            yield from bottom(leg)
    else:
        for i in (-1,1):
            for j in (-1,1):
                yield from bottom(v[(v[:,0]*i>0)&(v[:,1]*j>0)])


def spacing(envelopes):
    """Conservative plan check. Ignore the projecting heads of tall lights."""
    ids,items,low,high=zip(*envelopes)
    tree=STRtree(items)
    conflicts=[]
    for i,j in tree.query(items,predicate='dwithin',distance=.05).T:
        if i>=j or max(low[i],low[j])>=min(high[i],high[j]):continue
        conflicts.append(dict(pair=sorted([ids[i],ids[j]]),
                              gap_m=items[i].distance(items[j]),
                              overlap_m2=items[i].intersection(items[j]).area))
    return sorted(conflicts,key=lambda c:c['pair'])


def probe(folder):
    data,read=read_model(folder)
    parts=[];checks=[];all_points=[];envelopes=[]
    for p in data['parts']:
        v,f,m,t=read(p)
        key=p['key']
        if key in SAMPLES or key.startswith(('garage_vehicle_','yanxi_car_')):
            local=np.array(list(centres(key,v,f,m,data['materials'])),float)
            for j,pose in enumerate(t):
                if key in ('bench','bike','light'):
                    world=apply(v[v[:,2]<1.31] if key=='light' else v,pose)
                    plan=MultiPoint(world[:,:2]).convex_hull
                    envelopes.append((f'{key}-{j}',plan,world[:,2].min(),world[:,2].max()))
                xyz=apply(local,pose)
                all_points.extend(xyz)
                checks.append(dict(key=key,index=j,xyz=xyz.round(6).tolist()))
        elif not p['group'].startswith(('07_','12_')):
            parts.append(SimpleNamespace(xyz=v,faces=f,transforms=t,group=p['group'],key=key))
    n=len(all_points)
    if n%2:all_points.append(all_points[-1])
    rise,keys=surfaces(SimpleNamespace(parts=parts),np.array(all_points),below=.61,above=.38)
    cursor=0;issues=[];by_kind={}
    offsets=rise.ravel()
    for row in checks:
        key=row['key']
        k=len(row['xyz'])
        delta=offsets[cursor:cursor+k]
        row['supports']=keys[cursor:cursor+k]
        row['gap_mm']=[round(-1000*v,3) if np.isfinite(v) else None for v in delta]
        cursor+=k
        fixed=key in FIXED
        within=np.isfinite(delta)&(delta>=-.002)&(delta<=(.257 if fixed else .002))
        row['ok']=bool(within.all())
        if not row['ok']:issues.append([key,row['index'],row['gap_mm']])
        bucket=key.rstrip('0123456789_')
        kind=by_kind.setdefault(bucket,dict(instances=0,samples=0,unsupported=0,failed_instances=0,
            max_gap_mm=0.,max_embed_mm=0.,supporting_meshes=Counter()))
        kind['instances']+=1;kind['samples']+=k
        kind['unsupported']+=int((~within).sum())
        kind['failed_instances']+=int(not row['ok'])
        kind['supporting_meshes'].update(row['supports'])
        for val in row['gap_mm']:
            if val is None:continue
            kind['max_gap_mm']=max(kind['max_gap_mm'],val)
            kind['max_embed_mm']=max(kind['max_embed_mm'],-val)
    if cursor!=n:raise ValueError('unconsumed contacts')
    return dict(samples=n,instances=len(checks),summary=by_kind,
                envelopes=len(envelopes),close_pairs=spacing(envelopes),
                failures=len(issues),first_failures=issues[:20],checks=checks)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--strict',action='store_true')
    args=parser.parse_args()
    result=probe(args.site)
    with args.output.open('x') as f:
        json.dump(result,f,ensure_ascii=False,indent=1,allow_nan=False)
        f.write('\n')
    for name,record in result['summary'].items():
        print(name,record['instances'],record['samples'],record['failed_instances'],
              record['max_gap_mm'],record['max_embed_mm'])
    print(result['instances'],'objects',result['samples'],'contacts',result['failures'],'issues')
    print(result['envelopes'],'envelopes',len(result['close_pairs']),'close pairs')
    if args.strict and (result['failures'] or result['close_pairs'] or
                        set(result['summary'])!=SAMPLES|{'garage_vehicle','yanxi_car'}):
        raise SystemExit(1)
