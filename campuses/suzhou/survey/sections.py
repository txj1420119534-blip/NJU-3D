"""Numerical readings from four public sheets, without copying the rasters.

Re-evaluate against the saved model, not just a profile function in source.
The pixel uncertainty and held-out checks belong to the drawings. These are
not field-survey residuals. The source and crop convention are in README.md.
"""
import argparse
import json
from pathlib import Path
import numpy as np

# Corresponding wall corners in E1 (436 x 895) and E2 (371 x 906).
# Keep training landmarks and check corners separate.
FIT=[
    ((152,387),(144,351)),((285,387),(275,351)),
    ((130,399),(120,363)),((177,399),(167,363)),
    ((130,591),(120,553)),((177,591),(167,553)),
    ((257,445),(247,407)),((365,445),(355,407)),
    ((257,591),(247,553)),((365,591),(355,553))]
TEST=[((365,777),(355,735)),((36,729),(27,692)),((130,729),(120,692))]
SCALE=20/52
L2_AV={'west':(195,480),'east':(234,480),'north':(211,452),'south':(211,506)}
# Section span and zero. Screen coordinates u right, v down. Section reads
# along +d (south), opposite to the north-pointing local +Y axis.
NS_ORIGIN=(67.,199.)
NS_MPP=20/119
NS_TRACE=[(84,140),(178,139),(226,138),(258,137),(298,135),(332,129),
          (365,126),(395,119),(412,115),(428,116),(450,120),(488,126),
          (537,134),(579,141),(623,148),(655,154),(690,160),(716,164),
          (738,168),(756,169),(780,168),(818,166),(842,166),(863,168),
          (885,172),(920,177),(938,180),(956,183),(978,186),(1004,190),(1034,195)]
NS_AV=(301,426)
EW_FLOORS=(265,223,188,154,120,84)
EW_FRONT=(194,164)
# The EW drawing lacks a legible scale. Use the repeated storey distance
# (34.5 px mean) and the existing 4.27 m assumption for internal proportions.
EW_MPP=4.27/34.5


def register():
    a,b=np.transpose(np.asarray(FIT,float),(1,0,2))
    x=a-a.mean(0);y=b-b.mean(0)
    k=float(np.sum(x*y)/np.sum(x*x))
    t=b.mean(0)-k*a.mean(0)
    def rms(controls):
        p,q=np.transpose(np.asarray(controls,float),(1,0,2))
        delta=(p*k+t-q)*SCALE
        return float(np.sqrt(np.sum(delta**2)/len(controls)))
    origin=np.array([210,387])*k+t
    points={key:list((np.array(uv)-origin)*SCALE) for key,uv in L2_AV.items()}
    return dict(scale=k,offset_px=list(t),origin_E2=list(origin),fit_rms_m=rms(FIT),
                test_rms_m=rms(TEST),av_xd_m=points)


def section(model):
    info=json.loads((model/'campus.json').read_text())
    meta=info['meta']
    grid=np.asarray(meta['section'])
    trace=[]
    for u,v in NS_TRACE:
        d=(u-NS_ORIGIN[0])*NS_MPP
        z=(NS_ORIGIN[1]-v)*NS_MPP
        saved=float(np.interp(d,grid[:,0],grid[:,1]))
        trace.append([u,v,d,z,saved,saved-z])
    differences=np.asarray(trace)[:,-1]
    room=meta.get('av_classroom',{})
    av_bounds=np.array([(i-NS_ORIGIN[0])*NS_MPP for i in NS_AV])
    align=register()
    edges=align['av_xd_m']
    l2=np.array([edges[k][1] for k in ('north','south')])
    levels=[(EW_FLOORS[0]-v)*EW_MPP for v in EW_FLOORS]
    out=dict(plan=align,section_av_d_m=list(av_bounds),av_plan_minus_section_m=list(l2-av_bounds),
             ew_assumed_mpp=EW_MPP,ew_estimate_levels_m=levels,
             ew_balcony_projection_m=(EW_FRONT[0]-EW_FRONT[1])*EW_MPP,
             roof_columns=['u','v','station_m','reading_m','profile_m','delta_m'],
             roof=trace,rms_m=float(np.sqrt(np.mean(differences**2))),
             max_abs_m=float(np.abs(differences).max()))
    if 'stations' in room:
        out['av_model_minus_section_m']=list(room['stations']-av_bounds)
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    out=section(args.model)
    with args.out.open('x') as f:
        json.dump(out,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print({k:v for k,v in out.items() if k!='roof'})
