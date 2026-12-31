"""First support below the knee, using the complete scene without people.

The existing foot test intentionally looks only near the expected storey.
Here a nearer piece of bench or a seat riser must not hide the planned foot.
"""
import argparse
import json
from math import cos, sin
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from people import probes,read_model
sys.path.insert(0,str(HERE.parent/'film'))
from frame import prepare
from levelreport import digest


def masks(tests):
    pts=[]
    for i,k in enumerate(tests,1):
        a,g=k['a'],k['scale']
        c,s=cos(a)*g,sin(a)*g
        for side,foot in enumerate(k['soles']):
            for j,(u,v) in enumerate(foot):
                pts.append([i,side,j,k['x']+c*u-s*v,k['y']+s*u+c*v,k['z']+.588*g])
        if k['seat']:
            pts.append([i,2,0,k['x'],k['y'],k['z']+(k['seat']+.066)*g])
    return np.array(pts)


def start(model,out,tests):
    out.mkdir()
    data,read=read_model(model)
    people={k['key'] for k in tests}
    layout={**data,'parts':[p for p in data['parts'] if p['key'] not in people]}
    prepare(model,out/'bare.txt',layout)
    pts=masks(tests)
    with (out/'soles.txt').open('x') as f:np.savetxt(f,pts,fmt=['%d']*3+['%.15g']*3)
    print(len(tests),'figures',len(people),'prototypes',len(pts),'rays')


def audit(model,out,tests):
    data=json.loads((model/'campus.json').read_text())
    rows=np.loadtxt(out/'hits.csv',skiprows=1,delimiter=',')
    pts=masks(tests)
    if (len(pts)!=len(rows) or not np.isfinite(rows).all()
            or np.max(abs(rows[:,:6]-pts))>.00035):raise ValueError('ray sample mismatch')
    result=[]
    for i,test in enumerate(tests,1):
        a=rows[rows[:,0]==i]
        soles=a[:,1]<2
        delta=np.where(soles,.588,.066)*test['scale']-a[:,9]
        limit=np.where(soles,np.where(a[:,2]==0,.012,.025),.017)
        j=np.argmax(abs(delta)/limit)
        body=dict(key=test['key'],index=test['index'],position=[test[q] for q in 'xyz'],
                  kind='walk' if not test['seat'] else 'seated',ok=bool((abs(delta)<limit).all()),
                  min_m=float(delta.min()),max_m=float(delta.max()),
                  centre_m=float(max(abs(delta[soles&(a[:,2]==0)]))),
                  edge_m=float(max(abs(delta[soles&(a[:,2]!=0)]))),
                  seat_m=None if not test['seat'] else float(delta[-1]),
                  worst_ray=a[j,:3].astype(int).tolist(),material=int(a[j,-1]))
        result.append(body)
    failures=[q for q in result if not q['ok']]
    doc=dict(mesh=digest(model/'mesh.bin'),catalogue=digest(model/'campus.json'),
             figures=len(tests),seated=sum(bool(t['seat']) for t in tests),samples=len(rows),
             failed=len(failures),summary=failures,
             peaks={k:max(abs(q[k] or 0.) for q in result) for k in ('centre_m','edge_m','seat_m')},
             sources={f:digest(out/f) for f in ('soles.txt','bare.txt','hits.csv')})
    print(doc['figures'],doc['seated'],doc['samples'],doc['failed'],doc['peaks'])
    for q in failures[:30]:
        print(q['key'],q['index'],q['worst_ray'],q['material'],round(q['min_m'],4),round(q['max_m'],4))
    with (out/'support.json').open('x') as f:
        json.dump({**doc,'checks':result},f,ensure_ascii=False,indent=1,allow_nan=False)
        f.write('\n')
    return doc


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('step',choices=['prepare','audit','strict'])
    args=p.parse_args()
    ts=probes(args.model)
    if args.step=='prepare':start(args.model,args.out,ts)
    else:
        doc=audit(args.model,args.out,ts)
        if args.step=='strict' and doc['failed']:raise ValueError('read support report')
