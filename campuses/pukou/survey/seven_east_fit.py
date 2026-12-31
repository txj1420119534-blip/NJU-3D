"""Photos used for the north-eastern return of former dining hall 7.

Reduced pixel centres, read against the top of the openings. Match
the nearby two windows in two views. Independently locate the narrow
light and the occluded openings farther up the same elevation.
"""
import argparse
from math import cos,sin
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seven as b
import seven_back as r
from seven_yard_fit import AIR,cameras
from frame import dump
from platform_fit import camera_matrix,project

WINTER=b.air()[2]
CROPS={
    45:(AIR,"floor",8704,513,6997,1.30),
    46:(WINTER,"left",8704,3305,6226,2.28),
    47:(WINTER,"left",8704,3584,5854,2.15)}
TOP={
    45:((945,964),(840,856),(798,828),(696,725),(542,561),(488,514)),
    46:((205,183),(311,151),(341,135),(440,103),(577,59),(605,48))}
SILL={
    45:((1100,788),(1004,696),(974,658),(870,555),(684,423),(604,405)),
    46:(None,(309,343),None,(439,283),(574,229),(606,211))}
OCCLUDED=[(276,731),(348,719),(387,688),(459,661),(497,661),
          (582,615),(607,612),(679,584),(812,544),(891,487)]
BLUE={
    45:((419,343),(387,309),(548,186),(566,213)),
    46:((673,48),(765,64),(765,219),(675,209))}


def world(t,z,d=0.):
    u,v=b.SETBACK[0],b.SETBACK[2]
    return [*b.world(u+t*cos(r.SKEW)-d*sin(r.SKEW),v+t*sin(r.SKEW)+d*cos(r.SKEW)),z]


def solve():
    cams=cameras()
    cams.update({i:camera_matrix(p,face,((n*.5-x)*s,(n*.5-y)*s,n*.5*s))
                 for i,(p,face,n,x,y,s) in CROPS.items()})
    def shoot(i,g):return project(cams[i],g)
    def plane(i,points):
        def fit(px):
            if px is None:return None
            result=least_squares(lambda a:shoot(i,[world(*a)])[0]-px,[6.,10.])
            if not result.success or max(abs(result.fun))>.001:raise ValueError(px)
            return result.x.round(5).tolist()
        return [fit(px) for px in points]
    def corners(q):
        origin,step,width,bottom,top,light,span,short,normal=q
        centres=(origin,origin+width,origin+step,origin+step+width,light,light+span)
        return ([world(t,top,normal) for t in centres],
                [world(t,bottom if k<4 else short,normal) for k,t in enumerate(centres)])
    def offsets(q):
        top,low=corners(q)
        def diff(i):
            seen=[j for j,p in enumerate(SILL[i]) if p is not None]
            return np.vstack([shoot(i,top)-TOP[i],
                              shoot(i,low)[seen]-[SILL[i][j] for j in seen]])
        return {i:diff(i) for i in TOP}
    def fit(sigma,pair_only=False):
        # Normal is a nuisance parameter. It also absorbs pose difference
        # between stations. Do not move the roof in response to this fit.
        def selected(q):
            diff=offsets(q)
            if not pair_only:return np.vstack(list(diff.values()))
            # On the narrow light the rising stripe covers the sill in
            # one view. Keep the full fit as a sensitivity check.
            return np.vstack([np.r_[v[:4],v[6:-2]] for v in diff.values()])
        def residual(q):
            fixed=(np.array(q[5:8])-[7.827,.708,9.152])*100. if pair_only else []
            return np.r_[selected(q).ravel(),q[-1]*9./sigma,fixed]
        sol=least_squares(residual,[1.618,2.177,1.651,8.958,11.541,7.864,.662,9.411,.0],
                          loss="soft_l1",f_scale=8.)
        if not sol.success:raise ValueError(sol.message)
        error=selected(sol.x)
        return dict(parameters=sol.x.round(6).tolist(),pairs=len(error),
                    rms_px=round(float(np.mean(error**2)**.5),5),
                    peak_norm_px=round(float(np.linalg.norm(error,axis=1).max()),4))
    def blue():
        def trial(q):
            a,d,u,v,lo,hi=q
            return [world(a,hi,u),world(d,hi,v),world(d,lo,v),world(a,lo,u)]
        def residual(q):return np.vstack([shoot(i,trial(q))-BLUE[i] for i in BLUE]).ravel()
        sol=least_squares(residual,[10.,11.,0.,1.,7.8,10.6])
        if not sol.success:raise ValueError(sol.message)
        return dict(parameters=sol.x.round(5).tolist(),rms_px=round(float(np.mean(sol.fun**2)**.5),5))
    return dict(pair=fit(.331,True),on_plane=fit(.0005,True),all_three=fit(.331),blue=blue(),
                facing={i:dict(head=plane(i,TOP[i]),sill=plane(i,SILL[i])) for i in TOP},
                far=plane(47,OCCLUDED))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=solve()
    dump(args.out,result)
    print(result)
