"""Tie the eastern meadow to three oblique photos of Nanyong.

The screen, building corners, ground and both carriageways stay fixed.
Alternate camera solutions are retained separately for direct comparison.
"""
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from scipy.optimize import least_squares
from terrain import Terrain
from geometry import wing
from slope_frame import FILM
from forumfit import project
from southwest import SCREEN,FASCIA
from road_frame import WING
import slopefit,huqiufit
from glen_frame import STONES,BEDS,VIEWS,FILM as REVISED
from geometry import read_model
from check import wing_mesh,shaft,tri
from visibility import hits
from photogates import command

z0=Terrain()
# Samples in three detail crops, returned to the original camera gate.
a=np.array([(329,544),(361,471),(382,450),(411,453),(326,376),(317,397),
            (482,423),(489,390),(529,338),(560,324),(567,346),(546,293)])
b=np.array([(119,448),(171,378),(198,357),(222,363),(164,289),(151,305),
            (298,336),(314,308),(361,264),(394,252),(392,273),(386,224)])
OBS=(a*824/807+[0,317],b*774/596+[0,315],np.array([(85,322),(38,362),(166,261)])*751/702+[0,331])
HOLD=([2,4,6],[1,3,7,10],[2])
BASE=[SCREEN[0],SCREEN[1],SCREEN[4],SCREEN[7],-WING[1],FASCIA]
CAM_SIGMA=np.array([1.36,2.1,1.62,2.6,2.6,11.,12.,12.,.026])
# radius x, y, z, orientation rad
DIM=np.array(STONES)[:,2:]
SEED=np.array([[-116.9,122.4],[-117.6,118.0],[-117.4,116.5],[-116.1,117.1],[-122.4,110.],
               [-122.,111.8],[-113.6,115.2],[-114.1,112.3],[-113.4,106.9],[-111.9,105.3],
               [-111.,108.5],[-113.9,100.3]])


def centers(xy):
    return np.array([(x,-d,z0.ground(*wing(x,-d))+h*.42) for (x,d),(_,_,h,_) in zip(xy,DIM)])


def marks(c,i,p):
    return project(c[:8],p[-len(OBS[i]):],roll=c[8])-OBS[i]


def control(c,i,hold=False):
    a=slopefit.rows(i,BASE)
    a=[q for q in a if q[-1]!=hold]
    b=project(c[:8],[q[2] for q in a],roll=c[8])-[q[3] for q in a]
    d=slopefit.edge_errors(c,i)
    f=huqiufit.axis(huqiufit.PARAM)
    e=[huqiufit.dist(m,project(c[:8],q[q[:,1]>c[1]+1.],roll=c[8])) for m,q in zip(huqiufit.P[i],f)]
    return b,np.array([q[4] for q in a])[:,None],np.concatenate([v[int(hold)::2] for v in d]),np.concatenate([v[int(hold)::2] for v in e])


def solve(fixed=False,sigma=5.6):
    def E(q):
        cams=np.array(FILM) if fixed else q[:27].reshape(3,9)
        xy=q[-24:].reshape(12,2)
        p=centers(xy)
        out=[]
        for i,c in enumerate(cams):
            if not fixed:
                xy1,std,road,walk=control(c,i)
                out.extend([(c-FILM[i])/CAM_SIGMA,(xy1/std).ravel(),road/3.62,walk/3.4])
            e=np.delete(marks(c,i,p),HOLD[i],axis=0)
            out.append(e.ravel()/sigma)
        return np.concatenate(out)
    param=SEED.ravel() if fixed else np.r_[np.ravel(FILM),SEED.ravel()]
    sol=least_squares(E,param,ftol=1.e-7,xtol=1.e-7)
    assert sol.success
    xy=sol.x[-24:].reshape(12,2)
    return (np.array(FILM) if fixed else sol.x[:27].reshape(3,9)),xy


def stats(cams,xy):
    p=centers(xy)
    res=[]
    for i,c in enumerate(cams):
        e=marks(c,i,p)
        fit=[j for j in range(len(e)) if j not in HOLD[i]]
        data=[e[fit],e[HOLD[i]]]
        for hold in (False,True):
            b,_,d,l=control(c,i,hold)
            data.extend([b,d,l])
        res.append([slopefit.rms(v) for v in data])
    return res


S1=np.array([(115,584),(179,544),(282,480),(386,401),(486,321),(542,281),
              (618,228),(645,199),(664,164),(662,149),(647,130)])*824/807+[0,317]
W1=np.array([(526,600),(547,567),(573,510),(615,405),(650,317),(679,225),(717,135)])*824/807+[0,317]
S2=np.array([(10,434),(78,395),(180,339),(264,298),(320,262),(379,220),(453,181),
             (494,160),(512,122),(505,103)])*774/596+[0,315]
W2=np.array([(305,523),(361,449),(394,394),(438,312),(467,244),(502,190),(533,128)])*774/596+[0,315]
S3=np.array([(12,289),(104,270),(210,251),(340,227),(412,215),(520,191),
             (603,169),(620,143),(614,119)])*751/702+[0,331]
SECTIONS=(
    (np.array([47.,58.,69.,80.,91.,102.,113.,124.]),
     np.array([-112.,-109.,-108.,-109.,-113.,-116.,-119.,-123.]),
     [S1,S2,S3],.047),
    (np.array([51.,65.,80.,94.,108.,120.,128.]),
     np.array([-102.,-103.,-105.,-106.,-107.,-108.,-109.]),
     [W1,W2],.23))


def curve(cams,index):
    from scipy.interpolate import CubicSpline
    d,seed,obs,h=SECTIONS[index]
    t=np.linspace(d.min(),d.max(),166)
    def distances(x):
        X=CubicSpline(d,x,bc_type='natural')(t)
        Q=np.array([(e,-f,z0.ground(*wing(e,-f))+h) for e,f in zip(X,t)])
        return [huqiufit.dist(P,project(c[:8],Q,roll=c[8])) for c,P in zip(cams,obs)]
    def penalty(x):
        return np.r_[(x-seed)/1.48,np.diff(x,2)/2.15,
                     np.concatenate([g[::2] for g in distances(x)[:2]])/5.5]
    fit=least_squares(penalty,seed,loss='soft_l1')
    assert fit.success
    return fit.x,distances(fit.x)


def run(model,out=None,tool=None,spp=4):
    cams,xy=solve()
    assert np.allclose(cams,REVISED,rtol=0.,atol=.0003)
    assert np.allclose(xy,np.array(STONES)[:,:2],rtol=0.,atol=.0003)
    meta,get=read_model(model)
    bykey={p['key']:p for p in meta['parts']}
    v,f,_=wing_mesh(get(bykey['glen_stones']))
    v=v.reshape(12,91,3).astype(float)
    # Recover each surveyed point from a symmetric ring and its crest.
    ring=v[:,:18].mean(axis=1)
    H=(v[:,-1,2]-ring[:,2])/1.75
    p=ring.copy()
    p[:,2]+=1.17*H
    delta=np.linalg.norm(p-centers(xy),axis=1)
    assert delta.max()<.0003
    ground=[]
    for name in ['ground','zhuangli']:
        w,g,_=wing_mesh(get(bykey[name]))
        ground.append(w[tri(g)])
    at=shaft(np.vstack(ground),(-130,-129,-98,-43))
    for bottom,top in zip(ring,v[:,-1]):
        assert bottom[2]<at(*bottom[:2])[-1]<top[2]
    # Keep only the two sides of the central strip for the swale, whose
    # centre is between two vertices. The central gravel edge is explicit.
    pts,faces,_=wing_mesh(get(bykey['glen_beds']))
    lines=[]
    base=0
    for i,(_,xs) in enumerate(BEDS):
        fitted,errors=curve(cams,i)
        assert np.max(abs(fitted-xs))<.0003
        width=(2,7)[i]
        ids=faces[base:base+161*width].reshape(161,width,4)
        base+=161*width
        L=pts[ids[:,(1,3)[i]]]
        stripe=np.concatenate((L[:,:1],L[-1:,1:2])).reshape(-1,3)
        if i:
            stripe=(stripe+np.concatenate((L[:,3],L[-1:,2])))*.5
        from scipy.interpolate import CubicSpline
        spline=CubicSpline(BEDS[i][0],fitted,bc_type='natural')
        shift=np.max(abs(spline(-stripe[:,1])-stripe[:,0]))
        assert shift<.0003
        fit=np.concatenate([v[::2] for v in errors[:2]])
        extra=np.concatenate([v[1::2] for v in errors[:2]]+errors[2:])
        lines.append(dict(fit=len(fit),rms_fit=slopefit.rms(fit),hold=len(extra),
                          rms_hold=slopefit.rms(extra),max_hold=float(max(extra)),
                          mesh_stations=len(stripe),max_x_error_m=float(shift)))
    rows={}
    for i,(c,(label,key,_,_)) in enumerate(zip(cams,VIEWS)):
        cam=meta['cameras'][key]
        assert np.max(abs(np.array(cam['eye'])-[*wing(*c[:2]),c[2]]))<.0003
        assert abs(cam['roll']-c[-1])<.00001
        assert abs(cam['lens']*1920/36-c[5])<.001
        data=p[-len(OBS[i]):]
        rays=hits(meta,get,cam['eye'],[(*wing(x,y),z) for x,y,z in data],pad=.01)
        records=[]
        for j,(d,sight) in enumerate(zip(marks(c,i,p),rays)):
            records.append(dict(stone=13-len(data)+j,fit=j not in HOLD[i],delta_px=d.tolist(),
                                first=sight['part'],depth_m=sight['foreground_m'],
                                seen=bool(sight['part']=='glen_stones' and sight['foreground_m']<2.25)))
        rows[label]=records
        print(label,'visible',sum(q['seen'] for q in records),len(records))
    return dict(stones=len(p),max_snap_m=float(delta.max()),beds=lines,frames=rows,
                rms_px=dict(columns=['stone','extra_stone','structure','east','west',
                                     'extra_structure','extra_east','extra_west'],
                            fixed=stats(*solve(True)),joint=stats(cams,p[:,:2]*[1,-1])))


if __name__=='__main__':command(run)
