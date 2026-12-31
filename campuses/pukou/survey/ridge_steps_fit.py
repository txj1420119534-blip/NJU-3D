"""Repeat the single-view stair estimate without the source panorama.

The section locations interpolate the dark band at the observed pixel x.
No claim of independent depth recovery from the width of that band.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gables
import platform_fit as pf
import ridge_steps as r


# Source crop (648,5669), size 1486x1947, scale 0.61 on the 8704 face.
# X read by eye, Y refined on 54-pixel median cross sections.
MARKS=np.array([
    [769,299.320],[762,323.742],[758,345.371],[750,368.073],
    [741,391.265],[737,414.703],[731,437.681],[722,464.312],
    [708,490.891],[697,519.837],[678,551.329],[664,582.049],
    [645,614.146],[625,645.409],[600,678.499],[579,713.797],
    [554,752.964],[519,792.094],[483,835.592],[449,876.308],
    [404,922.741],[360,969.300],[306,1018.137]])
# Reliable portions only. Brightness was fitted to a dark strip with
# two softened edges. The lower, obscured strips reach the 14 px limit.
BANDS=np.array([8.699,9.198,9.117,9.454,8.870,10.093,11.467,10.676,
                13.540,10.965,12.680,11.937,13.644,11.632,12.345])
WIDTHS=np.array([[1,73],[2,70],[3,71],[10,79],[11,82],[12,82],[13,82],[14,82]])
KEEP=np.arange(r.VISIBLE)%4!=2
CAMERA=pf.camera_matrix(gables.COURTS,"left",np.array([4352.-648.,4352.-5669.,4352.])*.61)


def differences(v,n):
    rows=np.array(r.flight(v,n,0)[:r.VISIBLE])
    q=rows[:,:3].copy()
    a=rows[:,3]
    slope=np.c_[np.cos(a),np.sin(a),np.zeros_like(a)]
    side=slope[:,[1,0,2]]*[-1.,1.,1.]
    rise,width,shadow=v[7:]
    q[:,2]-=rise*.5

    def span(c):
        edge=pf.project(CAMERA,c+side*width*.5)-pf.project(CAMERA,c-side*width*.5)
        uv=pf.project(CAMERA,c)
        h=uv[:,1]+(MARKS[:,0]-uv[:,0])*(edge[:,1]/edge[:,0])
        return uv[:,0],h,abs(edge[:,0])

    _,top,_=span(q-slope*shadow+[0.,0.,.5*rise])
    _,bottom,_=span(q-[0.,0.,.5*rise])
    centre,_,apparent=span(q-slope*shadow*.5)
    return (centre-MARKS[:,0],(top+bottom)*.5-MARKS[:,1],
            (bottom-top)[1:16]-BANDS,apparent[WIDTHS[:,0]]-WIDTHS[:,1])


def fit(n,include=KEEP,prior=.170):
    def residual(v):
        _,_,j,k,a,_,d,h,w,t=v
        x,y,strip,width=differences(v,n)
        # Soft priors on dimensions and directions where the ends are hidden.
        return np.r_[x[include]/5.5,y[include]/2.,strip[include[1:16]]/1.08,
                     width[include[WIDTHS[:,0]]]/4.,(h-prior)/.014,(t-.135)/.055,
                     (j-k)/.095,(w-1.6)/.14,(a-30.)/7.,d/5.]
    q=least_squares(residual,[-515.28,125.4,.93,1.04,30.,18.,0.,.17,1.58,.13],
                    loss="soft_l1",f_scale=1.65)
    if not q.success:raise ValueError(q.message)
    return q.x


def stats(v,n):
    diff=differences(v,n)
    masks=KEEP,KEEP,KEEP[1:16],KEEP[WIDTHS[:,0]]
    def rms(a):
        return round(float(np.mean(a*a)**.5),4)
    start, *_, end=r.flight(v,n)
    return dict(below=n,fit=np.round(v,7).tolist(),
                upper_edge=np.round(start[:3],4).tolist(),
                lower_edge=np.round([*end[:2],end[2]-v[7]],4).tolist(),
                rms_train_px=[rms(d[m]) for d,m in zip(diff,masks)],
                rms_hold_px=[rms(d[~m]) for d,m in zip(diff,masks)],
                rms_all_px=[rms(d) for d in diff])


def solve():
    take=fit(r.LOWER)
    if np.max(abs(np.array(r.SOLUTION)-take))>.001:raise ValueError(take)
    return dict(pixel_order=["lateral","vertical","dark_band","apparent_width"],
                held_out=np.where(~KEEP)[0].tolist(),
                used=stats(r.SOLUTION,r.LOWER),
                all_in=stats(fit(r.LOWER,include=np.ones_like(KEEP)),r.LOWER),
                endpoints=[stats(fit(n),n) for n in range(2,7)],
                height_prior=[stats(fit(r.LOWER,prior=h),r.LOWER) for h in (.15,.19)])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=solve()
    with args.output.open("x") as f:json.dump(result,f,indent=2)
    print(result["used"])
