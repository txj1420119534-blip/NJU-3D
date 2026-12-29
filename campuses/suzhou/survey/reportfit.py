"""Independent A32 read-back: two tiers, cross-aisle, apron and gallery.

Coordinates in source pixels. The small black seat silhouettes overlap sight
lines. A row station is the projected centre of its symbol. Metric residuals
describe this drawing and are not a field accuracy statement.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
sys.path.insert(0,str(BASE.parent/'campus'))
from sections import NS_MPP,NS_ORIGIN
from check import tri,shaft
from geometry import read_model,AXIS
import report as hall

SEATS=[(818,223.5),(824.5,225),(830.5,227),(837,228.5),(843.5,230.5),(849.5,232.5),
       (869,236),(875.5,238),(881.5,240),(888,241.5),(894,243.5),(900.5,245),(906.5,246.5)]
MARKS=[('cross',859.5,234.5),('front',923,247.5),('stage',937,242.1),
       ('rear_ceiling',826,185),('mid_ceiling',912,194.5),('stage_ceiling',979,204.5)]


def metric(uv):
    return (np.array(uv)-NS_ORIGIN)*[NS_MPP,-NS_MPP]


def solve(index=None):
    n=np.arange(len(SEATS))
    A=np.column_stack((np.ones(len(n)),n,n>=6))
    keep=n!=index if index is not None else np.ones(len(n),bool)
    fitted=np.linalg.lstsq(A[keep],metric(SEATS)[keep],rcond=None)[0]
    return A@fitted,fitted


def rms(delta):
    return np.round(np.sqrt(np.mean(np.square(delta),axis=0)),5).tolist()


def run(model=None):
    expected,fit=solve()
    xy=metric(SEATS)
    hold=np.array([solve(i)[0][i] for i in range(len(xy))])
    model_rows=np.array([hall.row(i) for i in range(13)])
    assert np.max(abs(expected-model_rows))<.00001
    report=dict(readings_dz_m=np.round(xy,3).tolist(),fit=fit.round(6).tolist(),
                rms_dz_m=rms(expected-xy),leave_row_out_rms_dz_m=rms(hold-xy))
    if model is None:return report
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts']}
    _,_,_,T=read(parts[hall.CHAIR])
    c,s=np.cos(AXIS),np.sin(AXIS)
    dz=T[:,:3].astype(float)@np.array([[s,0.],[-c,0.],[0.,1.]])
    assert np.max(abs(T[:,3]-(AXIS-np.pi*.5)))<.00001
    measured=[]
    counts=[]
    for h in sorted(set(dz[:,1]),reverse=True):
        row=dz[dz[:,1]==h]
        assert np.ptp(row[:,0])<.001
        measured.append(row.mean(axis=0))
        counts.append(len(row))
    assert len(counts)==13 and sum(counts)==500
    assert np.max(abs(np.asarray(measured)-model_rows))<.0001
    report.update(mesh_dz_m=np.round(measured,4).tolist(),chairs=counts,
                  mesh_rms_dz_m=rms(np.array(measured)-xy))
    # These marks are not used in the least-squares solve. Compare panels
    # and floor levels in a clear vertical slice near the centreline.
    meshes=[]
    for key in ('sunken_theatre','report_entry','report_doors','report_envelope',
                'report_linings','hall_floor','ridge_stand'):
        v,f,m,T=read(parts[key])
        assert len(T)==1 and abs(T[0][3]-AXIS)<.000001
        meshes.append(v[tri(f)].astype(float))
    main=meshes[0]
    q=main[(np.ptp(main[:,:,2],axis=1)<.001)&(abs(main[:,0,2]-hall.STAGE)<.0001)&
           (main[:,:,0].min(axis=1)<0)&(main[:,:,0].max(axis=1)>0)]
    first=-float(q[:,:,1].max())
    probe=shaft(np.concatenate(meshes),(-2.,-156.,2.,-124.))
    confidence=[]
    for name,u,v in MARKS:
        d,z=metric([u,v])
        h=probe(-.47,-d if name!="stage" else -first-.12)
        # The reflected ceiling includes the acoustic lining in the model.
        if name.endswith('ceiling'):
            found=h[h>z-3.28][0]
        elif name=='stage':
            found=h[np.abs(h-z).argmin()]
        else:
            found=h[h<z+1.3][-1]
        confidence.append(dict(guide=name,d_m=round(float(d),4),section_z_m=round(float(z),4),
                               model_z_m=round(float(found),4),dz_m=round(float(found-z),4)))
    report.update(checks=confidence,stage_edge_m=round(first,4),
                  stage_offset_m=round(first-(937-NS_ORIGIN[0])*NS_MPP,4))
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path,nargs='?')
    ap.add_argument('--output',type=Path)
    a=ap.parse_args()
    result=run(a.model)
    if a.output:
        with a.output.open('x') as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write('\n')
    print(result)
