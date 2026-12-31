"""Check mounting faces and downward clearances, in local metres."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from fixtures import digest,revision,schedule,check
from check import wing_mesh,tri,shaft


def scan(data,read,room):
    geometry=[]
    for p in data['parts']:
        if p['tags'][:1] not in ([9],[10]) or p['group']!='01_nanyong':continue
        if not p['key'].startswith(('tianshu','wenzheng','east_arcade','west_bond')):continue
        v,f,m=wing_mesh(read(p))
        geometry.append(v[tri(f)].astype(float))
    ray=shaft(np.vstack(geometry),(-58.,4.,32.,138.))
    rows=[]
    for owner,items in room.items():
        for item in items:
            x,y,z=item['point']
            w,d=item['span']
            pts=[(0.,0.)]+[(s*.49,t*.49) for s in [-1,1] for t in [-1,1]]
            above,below=[],[]
            for u,v in pts:
                r=ray(x+w*u,y+d*v)-z
                above.append(min((float(h) for h in r if h>=0.),default=1.e4))
                below.append(min((float(-h) for h in r if h<0.),default=1.e4))
            strip=item['kind']=='strip'
            mount=max(abs(d-.018) for d in above) if strip else None
            minimum=.02 if strip else .075
            ok=((strip and mount<.0001) or (not strip and min(above)>.075)) and min(below)>minimum
            row=dict(owner=owner,key=item['name'],kind=item['kind'],above_m=above,below_m=below,
                     mounting_error_m=mount,ok=ok)
            rows.append(row)
            if not ok:print(item['name'],item['point'],item['span'],np.round(above,4),np.round(below,4))
    return rows


def run(site,doc):
    data,read=revision(site)
    rooms=schedule(data,read)
    rows=scan(data,read,rooms)
    failures=sum(not row['ok'] for row in rows)
    report=dict(mesh=digest(site/'mesh.bin'),scene=digest(site/'campus.json'),
                checks=rows,failures=failures,points=5*len(rows),
                strips=sum(r['kind']=='strip' for r in rows))
    with doc.open('x') as f:json.dump(report,f,indent=1,allow_nan=False)
    print('strips',report['strips'],'points',report['points'],'failures',failures)
    check(not failures and report['strips']==104 and len(rows)==119,'light schedule')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('doc',type=Path)
    run(**vars(p.parse_args()))
