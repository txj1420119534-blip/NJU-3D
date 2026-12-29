"""Read the four radial aisles in A29 and compare the built tread edges.

All readings are estimates on a resampled raster. A coordinate in this
study is not a surveyed position. The four aisles share one scale error.
"""
import argparse
import json
from math import sin,cos
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
import oval
from mountain import ROOMS
from geometry import read_model

# A29: (210,387) at local origin, 0.385 m/source px. Reproject two
# rectangles, each 20 m wide from x=-68, top at d=10 and d=74,
# 18 display px/m. Aisles walk toward the top (+) and bottom (-).
NORTH=[[(116,144),(151,152),(203,163),(242,172),(267,178)],
       [(113,350),(170,337),(206,328),(251,316),(267,312)]]
SOUTH=[[(65,160),(124,174),(171,183),(222,198)],
       [(65,370),(124,356),(166,344),(219,329)]]
INITIAL=np.array([9.614,.248,0.,0.])


def groups():
    for i,(lines,d) in enumerate([(NORTH,10.),(SOUTH,74.)]):
        for side,marks in zip([1,-1],lines):
            yield i,side,np.asarray(marks)*[1/18,-1/18]-[68,d]


def distances(q):
    shift,angle,*offsets=q
    out=[]
    for i,side,xy in groups():
        x,y,rx,_=ROOMS[i]
        dx=x+rx+shift-xy[:,0]
        dy=xy[:,1]-y-offsets[i]
        out.extend(dx*sin(angle)-dy*side*cos(angle))
    return np.array(out)


def solve(omit=None):
    def fn(q):
        e=distances(q)
        if omit is not None:e=np.delete(e,omit)
        # Soft tie to each ellipse, roughly one source pixel for a
        # 0.51 m common offset. Radius and angle shared by both fans.
        return np.r_[e,q[2:]*1.34]
    result=least_squares(fn,INITIAL)
    assert result.success
    return result.x


def rms(v):return round(float(np.sqrt(np.mean(np.square(v)))),4)


def run(model=None):
    fit=solve()
    current=[oval.SHIFT,oval.LINE,*oval.OFFSETS]
    if not np.allclose(current,fit,rtol=0,atol=.000001):raise ValueError(fit)
    error=distances(current)
    loo=[distances(solve(i))[i] for i in range(len(error))]
    report=dict(model=current,readings=len(error),initial_rms_m=rms(distances(INITIAL)),
                adjusted_rms_m=rms(error),leave_one_reading_out_rms_m=rms(loo),
                leave_one_reading_out_max_m=round(float(np.abs(loo).max()),4))
    if model is None:return report
    data,read=read_model(model)
    joined={p['key']:p for p in data['parts']}
    tile=next(i for i,m in enumerate(data['materials']) if m[0]=='grey_tile')
    rows=[]
    for room,side,marks in groups():
        part=joined['mountain_room_'+str(room+1)]
        v,f,m,T=read(part)
        v=v.astype(float)
        top=v[f[m==tile]]
        top=top[(np.ptp(top[:,:,2],axis=1)<.0001)&(top[:,:,2].min(axis=1)>.035)]
        x0,y0,a,b=ROOMS[room]
        top=top[side*(top[:,:,1].mean(axis=1)-y0)>0]
        xy=top[:,:,:2].reshape(-1,2)
        q=xy-[x0+a+oval.SHIFT,oval.centre(ROOMS[room])]
        angle=np.arctan2(q[:,1],-q[:,0])
        r=np.linalg.norm(q,axis=1)
        points=[]
        for t in range(2*oval.ROWS+1):
            d=oval.FRONT+t*oval.PITCH/2
            ids=np.flatnonzero(abs(r-d)<.002)
            if not len(ids):raise ValueError((room,side,d))
            points.append((xy[ids[angle[ids].argmin()]]+xy[ids[angle[ids].argmax()]])/2)
        points=np.array(points)
        direction=points[-1]-points[0]
        normal=np.array([-direction[1],direction[0]])/np.linalg.norm(direction)
        e=(marks-points[0])@normal
        rows.append(dict(room=room+1,side=side,samples=len(points),
                         rms_m=rms(e),offsets_m=e.round(4).tolist(),
                         stair_straightness_m=rms((points-points[0])@normal)))
    report['as_built_in_model']=rows
    mesh_rms=rms([d for item in rows for d in item['offsets_m']])
    report['mesh_rms_m']=mesh_rms
    if abs(mesh_rms-rms(error))>.001:raise ValueError(report)
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',nargs='?',type=Path)
    ap.add_argument('--output',type=Path)
    opt=ap.parse_args()
    results=run(opt.model)
    if opt.output:
        with opt.output.open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(results)
