"""East court bridge, grade and gallery. Re-read the model in wing coordinates."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import tri,shaft
from geometry import read_model,AXIS


def survey():
    # M1 is the oriented school plan at 4 px/m. On M2 measure westward
    # from the east end of the break in the main outline (see east-mid-01).
    m1=np.mean([455,465])/4-66
    strokes=np.array([(61,78),(60,79),(61,79),(61,79),(60,78)])
    stops=np.array([305,304,304,305,304])
    scale_a=(59.7-18.2)/stops.mean()
    scale_b=18/np.hypot(859-805,239-154)
    return {'M1':float(m1),'M2_along':float(59.7-strokes.mean()*scale_a),
            'M2_across':float(59.7-strokes.mean()*scale_b)}


def run(model):
    data,read=read_model(model)
    lookup={v[0]:i for i,v in enumerate(data['materials'])}
    local=[]
    for p in data['parts']:
        if p['group']!='01_nanyong':continue
        v,f,c,t=read(p)
        assert len(t)==1 and abs(t[0,3]-AXIS)<.00001 and np.linalg.norm(t[0,:3])<.0001
        local.append(v[tri(f)].astype('f8'))
        if p['key']=='nanyong_bridges':
            deck=v[f[c==lookup['walk']]].astype('f8')
            deck=deck[(deck[:,:,0].min(1)>24)&(deck[:,:,2].min(1)>9.53)]
            assert len(deck)
            low,high=deck.min(axis=(0,1)),deck.max(axis=(0,1))
    mesh=np.concatenate(local)
    results={}
    failures=[]
    def measure(key,xy,z,bounds):
        ray=shaft(mesh,bounds)
        hits=[]
        for x,y in xy:
            levels=ray(x,y)
            floor=levels[np.abs(levels-z)<.04]
            if not len(floor):
                failures.append((key,'gap',x,y))
                continue
            overhead=levels[levels>floor[-1]+.011]
            clear=overhead[0]-floor[-1] if len(overhead) else 100.
            hits.append((clear,x,y,floor[-1]))
            if clear<2.1:
                failures.append((key,'blocked',x,y,floor[-1],clear))
        if hits:
            results[key]=dict(rays=len(hits),lowest_clearance_xyz=np.round(min(hits),5).tolist(),
                              floor_m=np.round([min(a[-1] for a in hits),max(a[-1] for a in hits)],5).tolist())
    x0=(low[0]+high[0])/2
    measure('path',((x,y) for x in np.linspace(18.4,64.73,310) for y in (-85.79,-85.,-84.14)),
            .015,(18.,-86.,65.,-84.))
    measure('overpass',((x0+d,y) for y in np.linspace(-93.988,-76.013,148) for d in (-.92,0.,.92)),
            high[2],(x0-1,-94.,x0+1,-76.))
    for j,z in enumerate((5.25,9.52)):
        measure('gallery'+str(j+2),((x,-d) for d in np.linspace(59.,97.45,322) for x in (15.23,16.04,17.15)),
                z,(15.,-98.,17.3,-58.))
    est=survey()
    return dict(axes_m=est,offsets_m={k:round(float(x0-v),3) for k,v in est.items()},
                axis_m=round(float(x0),4),deck_m=np.round(high-low,4).tolist(),z_m=round(float(high[2]),4),
                probes=results,failures=len(failures),examples=failures[:6])


def validate(r):
    assert r['failures']==0 and len(r['probes'])==4
    assert abs(r['deck_m'][1]-18)<.005 and r['deck_m'][0]>3.25
    assert max(abs(x) for x in r['offsets_m'].values())<3.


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
