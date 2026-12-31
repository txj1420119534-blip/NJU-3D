"""Reconcile the support and first-hit checks with the actual seated models."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'guide'))
from figures_check import people
from levelreport import digest
from people import probes


def spacing(model):
    ids,hulls,H=people(model)
    # A convex plan envelope and the full height interval of an instance
    # bound all its parts, including hand-held and carried objects.
    i,j=np.triu_indices(len(ids),1)
    same=(H[i,1]>H[j,0])&(H[j,1]>H[i,0])
    a,b=i[same],j[same]
    d=sh.distance(hulls[a],hulls[b])
    if not np.isfinite(d).all() or min(d)<.12:
        raise ValueError('inspect person spacing')
    near=d.argmin()
    return dict(pairs=len(i),vertical_overlap=len(a),minimum_m=float(d[near]),
                closest=[ids[a[near]],ids[b[near]]])


def audit(model,work):
    check=json.loads((work/'support.json').read_text())
    if (digest(model/'mesh.bin')!=check['mesh'] or
            digest(model/'campus.json')!=check['catalogue'] or check['failed']):
        raise ValueError('bad or stale support check')
    for name,expected in check['sources'].items():
        if digest(work/name)!=expected:raise ValueError('changed '+name)
    tests=probes(model)
    seated={(t['key'],t['index']) for t in tests if t['seat']}
    diners={k for k in seated if k[0].startswith('canteen_17_guest_')}
    if ([(t['key'],t['index']) for t in tests]!=[(t['key'],t['index']) for t in check['checks']]
            or len(tests)!=559 or len(seated)!=81 or len(diners)!=26):
        raise ValueError('inventory')
    count,rejected=0,[]
    seat,trays={},{}
    with (work/'edges.csv').open() as f:
        for r in csv.DictReader(f):
            who=r['figure'],int(r['id'])
            lo,hi=np.asarray([[float(r[bound+'_'+c]) for c in 'xyz'] for bound in ('min','max')])
            n=int(r['count'])
            if (not np.isfinite([lo,hi]).all() or n<=0 or (lo>hi).any()):
                raise ValueError(r)
            count+=n
            table=r['object']=='canteen_17_table'
            # All allowed contacts are specified in the unscaled local
            # frame. Do not exempt any hand, cuff, book, shoe or face.
            if (who in diners and table and r['body']=='green17' and r['surface']=='oak'
                    and max(abs(lo[2]-.8255),abs(hi[2]-.8255))<.0001
                    and lo[0]>.346 and hi[0]<.721):
                trays[who]=trays.get(who,0)+n
            elif (who in seated and r['body'] in ('fig_navy','fig_graphite','fig_jeans')
                  and -.06<lo[0] and hi[0]<.315 and -.16<lo[1] and hi[1]<.16
                  and ((who in diners and table and r['surface']=='bluecoat'
                        and .44<lo[2] and hi[2]<.476)
                       or (who not in diners and .47<lo[2] and hi[2]<.516))):
                seat[who]=seat.get(who,0)+n
            else:rejected.append(r)
    if rejected or seat.keys()!=seated or trays.keys()!=diners:
        raise ValueError(('unresolved hits',rejected[:3],seated-seat.keys(),diners-trays.keys()))
    match=re.findall(r'examined (\d+) figures (\d+) edge rays',(work/'edges.log').read_text())
    if len(match)!=1 or int(match[0][0])!=len(tests):
        raise ValueError('missing edge ray count')
    return dict(mesh=check['mesh'],catalogue=check['catalogue'],figures=len(tests),
                supports=check['samples'],support_max_m=check['peaks'],
                seated=len(seat),trays=len(trays),spacing=spacing(model),
                first_hit_rays=int(match[0][1]),seat_contacts=sum(seat.values()),
                tray_contacts=sum(trays.values()),contacts=count,unexpected_hits=len(rejected),
                files={k:digest(work/k) for k in ['support.json','edges.csv','edges.log']})


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('model',type=Path)
    args.add_argument('work',type=Path)
    ns=args.parse_args()
    doc=audit(ns.model,ns.work)
    with (ns.work/'report.json').open('x') as out:
        json.dump(doc,out,indent=1,allow_nan=False)
        out.write('\n')
    print(doc)
