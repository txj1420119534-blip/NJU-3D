"""Seven arc edges on A29 and A30. Extracted numbers only, no photo pixels.

Inputs are estimates on low-resolution architectural drawings. A fit within
the same raster is distinct from placing the fans against the working grid.
"""
from pathlib import Path
from math import sin,cos
import sys
import json
import argparse

import numpy as np
from scipy.optimize import least_squares
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'campus'),str(Path(__file__).resolve().parent)]
import tier_frame as t
from geometry import read_model,wing,AXIS
from check import wing_mesh,tri,shaft
from visibility import hits

# At u=292 (A29) or 283 (A30) plus DU, v of the last dark edge before the
# window. Luma threshold 141, linear interpolation between adjacent samples.
# Omit points where wall hatching joins the row, not outliers of the fit.
DU=(-19,-16,-13,-10,-7,-4,4,7,10,13,16,19)
N=None
V=[(454.62,452.55,451.17,449.76,449.24,448.20,448.49,449.24,449.85,451.17,452.55,454.62),
   (580.53,582.56,584.04,585.24,N,586.59,586.77,N,585.45,584.43,582.76,580.81),
   (638.90,636.76,635.38,634.34,N,632.85,632.85,N,634.34,635.38,636.76,638.90),
   (765.81,767.83,769.45,770.53,N,771.76,771.76,N,770.53,769.45,767.83,765.81),
   (417.98,415.83,414.43,413.06,412.28,411.49,411.78,411.97,412.69,413.76,415.18,417.02),
   (542.84,544.94,546.46,547.68,N,N,N,N,N,547.08,545.53,543.69),
   (601.72,599.76,598.06,596.66,N,N,N,N,N,597.64,599.02,600.80)]


def rms(v):
    return round(float(np.mean(np.square(v))**.5),5)


def trace():
    pts=[]
    for group,marks in enumerate(V):
        form=(292,210.,387.,.385) if group<4 else (283,200.310,350.339,1/2.6)
        u,U,D,k=form
        for delta,v in zip(DU,marks,strict=True):
            if v is not None:pts.append((group,(u+delta-U)*k,(v-D)*k))
    return np.asarray(pts)


def solve(pts):
    g,x,d=pts.T
    idx=g.astype(int)
    sign=np.where(idx%2==0,-1.,1.)
    def residual(v):
        radius,x0,x1,*rears=v
        return np.hypot(x-np.where(idx<4,x0,x1),
                        radius+sign*(d-np.asarray(rears)[idx]))-radius
    start=[12.,31.8,31.8,23.9,76.8,94.9,148.,23.8,76.6,94.8]
    fit=least_squares(residual,start)
    if not fit.success:raise ValueError(fit.message)
    errors=[]
    for omit in range(7):
        def other(v):return residual(v)[idx!=omit]
        errors.append(float(least_squares(other,fit.x).x[0]))
    built=[t.RADIUS,t.CENTRE,t.CENTRE]+[rear for _,_,_,_,rear,_,_ in t.bays()]
    e=residual(built)
    return dict(points=len(pts),radius_m=float(fit.x[0]),axis_x_m=fit.x[1:3].tolist(),
                outer_d_m=fit.x[3:].tolist(),within_plan_rms_m=rms(fit.fun),
                leave_one_room_out_radius_m=errors,
                intended_rms_m=rms(e),per_room_m=[rms(e[idx==i]) for i in range(7)])


def sample(j,i,z,front,rear,sign,rows):
    start=t.RADIUS-rows*t.PITCH
    for side in (-1,1):
        for offset in (-.298,0.,.298):
            for row in range(rows):
                for r in start+t.PITCH*(row+np.linspace(.104,.921,7)):
                    yield t.at(i,r,side*t.LINE+offset/r,z+t.BASE+row*t.RISE)
            for deep in np.linspace(-.581,1.324,14):
                yield t.CENTRE+side*t.DOOR+offset,-front-sign*deep,z+.012


def run(model=None):
    pts=trace()
    fit=solve(pts)
    if model is None:return fit
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts'] if p['key'].startswith('tier_') or
           p['key'] in ('lab_console','nanyong_slabs','nanyong_glass','nanyong_windows','stair_en','stair_es')}
    c,s=cos(AXIS),sin(AXIS)
    poses=read(parts['tier_seats'])[-1].astype(float)
    loc=poses[:,:3]@np.array([[c,-s,0],[s,c,0],[0,0,1.]])
    room=dict(data,parts=[v for k,v in parts.items() if k.startswith('tier_') or k=='lab_console'])
    meshes=[]
    outer=[]
    for key,p in parts.items():
        if key=='tier_seats':continue
        v,f,ma=wing_mesh(read(p))
        q=v[tri(f)].astype(float)
        q=q[np.all((q.min(1)<[40.68,-21.84,9.52])&(q.max(1)>[22.97,-148.2,-.061]),axis=1)]
        meshes.append(q)
        if key.startswith('tier_fan_'):
            grey=next(i for i,m in enumerate(data['materials']) if m[0]=='grey_tile')
            outer.append(v[f[ma==grey]].reshape(-1,3))
    tris=np.vstack(meshes)
    step=np.vstack(outer)
    audits=[]
    all_delta=[]
    for n,params in enumerate(t.bays()):
        j,i,z,front,rear,sign,rows=params
        near=(abs(loc[:,0]-t.CENTRE)<8.)&(abs(loc[:,1]+rear)<6.9)&(abs(loc[:,2]-z)<.86)
        chairs=loc[near]
        eyes=poses[near,:3]+[0.,0.,1.175]
        # Mesh fan anchor recovered from the outer grey aisle tread, independent
        # of reference readings. Two radial aisles give four end corners.
        top=z+t.BASE+(rows-1)*t.RISE
        q=step[(abs(step[:,2]-top)<.001)&(abs(step[:,1]+rear)<4.)]
        r=np.linalg.norm(q[:,:2]-[t.CENTRE,-rear+sign*t.RADIUS],axis=1)
        q=np.unique(np.round(q[np.abs(r-r.max())<.0003,:2],4),axis=0)
        if len(q)<6:raise ValueError(('tread',n,q))
        x,y=q.T
        a,b,e=np.linalg.lstsq(np.c_[2*x,2*y,np.ones_like(x)],x*x+y*y,rcond=None)[0]
        radius=float(np.sqrt(e+a*a+b*b))
        xy=pts[pts[:,0]==n,1:3]
        delta=np.linalg.norm(xy-[a,-b],axis=1)-radius
        all_delta.extend(delta.tolist())
        probe=shaft(tris,(22.89,-max(front,rear)-1.6,40.7,-min(front,rear)+1.6))
        support=[float(np.min(abs(probe(x,y)-Z))) for x,y,Z in chairs]
        scope=[(t.CENTRE,2.051)]+[(t.CENTRE+side*1.778,h) for side in (-1,1) for h in (1.133,3.019)]
        blocked=[]
        for col,(x,h) in enumerate(scope):
            ray=hits(room,read,(*wing(x,-front-sign*.351),z+h),eyes,pad=.021)
            blocked.extend((i,col,q['part']) for i,q in enumerate(ray) if q['blocked'])
        heights=[]
        faults=[]
        for x,y,Z in sample(*params):
            column=probe(x,y)
            floor=column[abs(column-Z)<.027]
            high=column[column>Z+.043]
            if not len(floor) or not len(high) or high[0]-floor[-1]<2.1:
                faults.append([x,y,Z,column[:7].tolist()])
            else:heights.append(float(high[0]-floor[-1]))
        audits.append(dict(room=n+1,rows=rows,seats=len(chairs),max_base_gap_m=max(support),
            radius_m=radius,mesh_minus_plan_rms_m=rms(delta),rays=5*len(chairs),
            blocked=len(blocked),examples=blocked[:6],samples=len(heights)+len(faults),
            min_clear_m=min(heights),errors=len(faults),bad_clear=faults[:4]))
    fit.update(seats=len(poses),rooms=audits,mesh_rms_m=rms(all_delta))
    return fit


def validate(r):
    assert abs(r['radius_m']-t.RADIUS)<1e-6 and r['points']==68
    assert abs(r['intended_rms_m']-r['mesh_rms_m'])<.004 and len(r['rooms'])==7
    assert sum(q['seats'] for q in r['rooms'])==r['seats']
    for q in r['rooms']:
        assert q['seats']>=35 and q['max_base_gap_m']<.001 and abs(q['radius_m']-t.RADIUS)<.004
        assert not q['blocked'] and not q['errors'] and q['min_clear_m']>=2.1


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path,nargs='?')
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    opt=ap.parse_args()
    report=run(opt.model)
    doc=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
    if opt.output:
        with opt.output.open('x') as f:f.write(doc+'\n')
    print(doc)
    if opt.strict:validate(report)
