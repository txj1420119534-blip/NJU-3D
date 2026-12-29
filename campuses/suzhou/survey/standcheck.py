"""Read back the wide south stair, return ramp and canopy opening.

Measure the stone treads separately from the sight-line and walking tests.
Only parts placed directly in the Nanyong grid are used here. Obstacles from
trees, furniture copies and other buildings are exercised by web/inspect.py.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import tri,shaft
from geometry import read_model,AXIS
from ridge import height
from stand import DECK,NOSES,RISE,level
from portico import AXIS as MID,BACK,FRONT,TOP,HALF,arc_edge


def run(model):
    data,read=read_model(model)
    parts={}
    for part in data['parts']:
        if part['group']!='01_nanyong':continue
        v,f,c,t=read(part)
        assert len(t)==1 and abs(t[0,3]-AXIS)<.00001 and np.linalg.norm(t[0,:3])<.0001
        parts[part['key']]=v[tri(f)].astype('f8')
    mesh=np.concatenate(list(parts.values()))
    faults=[]
    stats={}

    def surface(key,bounds,points):
        ray=shaft(mesh,bounds)
        errors=[]
        overhead=[]
        for x,d,z in points:
            col=ray(x,-d)
            contact=col[np.abs(col-z)<.041]
            if not len(contact):
                faults.append([key,'unsupported',x,d,z])
                continue
            upper=col[col>contact[-1]+.022]
            errors.append(abs(contact[-1]-z))
            if len(upper):
                space=upper[0]-contact[-1]
                overhead.append([space,x,d])
                if space<2.1:faults.append([key,'low',x,d,space])
        stats[key]=dict(hits=len(errors),covered=len(overhead),
                        minimum_clearance_x_d_m=np.round(min(overhead),5).tolist() if overhead else None,
                        max_deviation_m=round(float(max(errors)),5) if errors else None)

    # Do not count the thin vertical nose or the recessed lamps as headroom
    # obstructions. The lights are repeated on alternate sides of the axis.
    offsets=(-1.13,-.811,-.259,0.,.124,.783,1.11)
    surface('centre',(-1.2,-164.1,1.2,-130.),
            ((x,d,level(d)) for d in np.linspace(130.047,164.,1141)
             if min(abs(d-n) for n in NOSES)>.05 for x in offsets))
    surface('ramp',(11.82,-133.3,18.21,-131.7),
            ((x,d,DECK-(DECK-5.26)*max(x-13.45,0.)/4.78)
             for d in (131.84,132.19,132.51,132.85,133.16)
             for x in np.linspace(11.836,18.166,157)))
    surface('landing',(0.,-133.4,11.87,-131.74),
            ((x,d,DECK) for d in (131.84,132.19,132.51,132.85,133.16)
             for x in np.linspace(.004,11.85,253)))

    steps=shaft(parts['ridge_stand'],(-.4,-164.,.4,-130.))
    z=[max(steps(.164,-d+.173)) for d in NOSES]
    rises=np.diff([0.]+z)
    residual=[level(d)-height(d) for d in np.linspace(130.001,163.941,2000)]
    # Find the rear edge in the waterproof layer by testing the mesh from
    # above. Its offset is measured from the analytic arc in local metres.
    cap=shaft(parts['field_canopy'],(-14.,-FRONT,14.,-BACK+.2))
    arc=[]
    for x in np.linspace(-HALF+.025,HALF-.025,101):
        lo,hi=BACK-.132,FRONT-.701
        for k in range(20):
            d=(lo+hi)*.5
            if np.any(np.abs(cap(x+MID,-d)-(TOP-.075))<.001):hi=d
            else:lo=d
        arc.append(hi-arc_edge(x))
    return dict(surfaces=stats,failures=len(faults),examples=faults[:8],
                rises=len(z),range_m=np.round([min(rises),max(rises)],6).tolist(),
                deck_m=round(z[-1],6),ramp_gradient=(DECK-5.26)/4.78,
                section_rms_m=round(float(np.sqrt(np.mean(np.square(residual)))),5),
                section_range_m=np.round([min(residual),max(residual)],5).tolist(),
                canopy_samples=len(arc),arc_max_m=round(float(max(map(abs,arc))),6))


def validate(report):
    assert report['failures']==0 and report['rises']==36
    assert max(abs(h-RISE) for h in report['range_m'])<.001
    assert abs(report['deck_m']-DECK)<.001 and report['ramp_gradient']<.04
    assert report['arc_max_m']<.021 and report['section_rms_m']<.21
    assert report['surfaces']['centre']['covered']>300
    assert sum(v['hits'] for v in report['surfaces'].values())>8500


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model)
    with args.report.open('x') as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(result)
    if args.strict:validate(result)
