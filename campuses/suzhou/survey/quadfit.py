"""#12. Fit the four plant screens without refitting the V125 camera."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from geometry import GRID,read_model,rotate
from photogates import command
from quad_frame import SCREEN,CORE,LEVELS,OUTER,point
from stand_frame import ORIGIN,AIR
from civic import xyz
from forumfit import project
from visibility import hits

FACTOR=852./1124
START=np.array([518.,545.])


def forecast(q):
    return (project(AIR[:8],q,roll=AIR[8])-START)/FACTOR


# Screen top edges, four rows, then six screen bottom points.
OBS12=np.array([(287,25),(597,35),(767,44),(1073,54),
               (211,103),(470,112),(751,124),(1009,137),
               (153,169),(385,183),(685,195),(947,203),
               (61,259),(392,269),(562,279),(892,289),
               (211,143),(1009,175),(61,298),(392,312),(563,319),(893,331)])
ID12=[1,5,7,8,14,16,19]


def outline12(c):
    x,y,w,h,ix,iw,ie,o,d,z,l,angle=c
    def T(a,b,k):
        return (x+a*np.cos(angle)-b*np.sin(angle),y+b*np.cos(angle)+a*np.sin(angle),k)
    dirs=[(-w,-ix,ix,w),(-w,-iw,ie,w),(-w,-iw,ie,w),(-w,-ix,ix,w)]
    edges=[T(a,b,z) for cols,b in zip(dirs,(h,o,-d,-h)) for a in cols]
    return np.array(edges+[(*edges[i][:2],l) for i in (4,7,12,13,14,15)])


def solve12(theta=True):
    c0=np.array([4.522,-228.9,53.614,61.61,10.66,18.32,18.32,15.71,15.71,29.36,24.29,0.])
    sigma=np.array([2.1,3.1,2.34,1.654,1.44,2.3,2.3,2.11,2.11,1.65,1.34,.02 if theta else .00001])
    def cost(c):
        u=forecast(outline12(c))-OBS12
        return np.r_[(c-c0)/sigma,np.delete(u,ID12,axis=0).ravel()/4.63]
    r=least_squares(cost,c0)
    assert r.success
    return r.x


def world_read(meta,read,key):
    part=next(p for p in meta['parts'] if p['key']==key)
    v,_,_,t=read(part)
    assert len(t)==1
    return apply(v,t[0])


def transfer(meta,read):
    """Nearest corner of the actual fascia or rim, not the parameter alone."""
    corners=np.array([xyz(ORIGIN,*p) for p in outline12(SCREEN)])
    cloud=world_read(meta,read,'quad_plant')
    delta,indices=cKDTree(cloud).query(corners)
    assert delta.max()<.162,delta
    pts=cloud[indices]
    eye=xyz(ORIGIN,*AIR[:3])
    camera=meta['cameras']['QuadFlight']
    assert np.linalg.norm(np.subtract(camera['eye'],eye))<.001
    assert abs(camera['lens']-AIR[5]*36/927)<.00002
    assert np.linalg.norm(np.subtract(camera['offset'],
                 [(AIR[6]-466.-463.5)/927,(AIR[7]-535.-260.5)/927]))<.00001
    lines=hits(meta,read,eye,pts,pad=.26)
    hidden=[dict(index=i,part=t['part'],gap_m=float(t['foreground_m']))
            for i,t in enumerate(lines) if t['blocked']]
    c,s=rotate(1.,0.,-GRID)
    coords=(pts-xyz(ORIGIN,0.,0.,0.))@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    return coords,hidden,float(delta.max())


def band(meta,read):
    # Independent check on the south-west facade beside the curtain wall.
    observed=np.array([(395,334),(396,369),(397,405),(398,440)])
    want=np.array([point(-CORE+.0595,-OUTER-.841,LEVELS[k]-.873) for k in (5,4,3,2)])
    cloud=world_read(meta,read,'quad_south_w')
    delta,indices=cKDTree(cloud).query(want)
    assert delta.max()<.002,delta
    world=cloud[indices]
    c,s=rotate(1.,0.,-GRID)
    pts=(world-xyz(ORIGIN,0.,0.,0.))@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    diff=(forecast(pts)-observed)*FACTOR
    lines=hits(meta,read,xyz(ORIGIN,*AIR[:3]),world,pad=.27)
    return dict(delta_uv=diff.round(3).tolist(),rmse=float(np.mean(np.sum(diff**2,axis=1))**.5),
                occluded=[t['part'] for t in lines if t['blocked']])


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    assert np.max(np.abs(solve12()-SCREEN))<.0005
    p,hidden,diff=transfer(meta,read)
    result=dict(screen=SCREEN,occluded=hidden,delta_m=diff)
    for key,pts in [('axis',outline12(solve12(False))),('adjusted',outline12(SCREEN)),('mesh',p)]:
        err=np.linalg.norm(forecast(pts)-OBS12,axis=1)*FACTOR
        ids=np.array([i not in ID12 for i in range(len(err))])
        result[key]=dict(fit_n=int(sum(ids)),held_n=int(sum(~ids)),
                         fit=float(np.mean(err[ids]**2)**.5),held=float(np.mean(err[~ids]**2)**.5),
                         error=err.round(3).tolist())
    result['band']=band(meta,read)
    print('quadfit',result,flush=True)
    assert result['mesh']['fit']<4.2 and result['mesh']['held']<7.7
    return result


if __name__=='__main__':
    command(run)
