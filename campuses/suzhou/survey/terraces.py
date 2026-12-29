"""Fit three copings in two ground views. See notes/lawn-01.md.

No input photographs at runtime. The measurements are centre-lines of the
light stone caps, almost tangent to the ground at the top of the image.
"""
import sys
import json
import argparse
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import numpy as np
from river_frame import VIEWS
from river_ground import RIM,TOP,chaikin,footprint,LAMPS,SOD
from forumfit import project,radial
from math import radians,cos,tan
from scipy.optimize import least_squares
from geometry import read_model,wing,AXIS,COLOR
from terrain import Terrain

REF=[
    [[(75,482),(285,482),(444,482),(632,483),(793,486),(890,489),(1001,495),(1041,500)],
        [(12,499),(174,498),(334,498),(517,497),(630,501),(772,508),(830,517),(910,538),(994,558),(1053,570)],
        [(14,517),(200,515),(365,514),(525,513),(631,519),(690,525),(721,531),(754,560),(795,590),(855,622),(934,653),(1018,677)]],
    [[(154,461),(277,463),(406,465),(515,467),(722,468),(885,468),(1032,468),(1182,466)],
        [(154,482),(285,484),(406,487),(580,489),(738,490),(941,489),(1113,486),(1220,485)],
        [(152,529),(268,528),(416,530),(582,532),(727,534),(932,534),(1068,532),(1141,529),(1210,525),(1269,523)]]]


def delta(cam,z,segments,marks):
    x,y,h,az,el,f,u,v=cam
    look=np.array(radial(az,1.,tan(radians(el))))*cos(radians(el))
    right=np.array(radial(az-90,1.,0.))
    a,b=np.asarray(marks).T
    q=np.empty((*segments.shape[:2],3))
    q[:,:,:2]=segments-[x,y];q[:,:,2]=z-h
    # Signed image distances scaled by depth, intersect each viewing plane.
    depth=q@look
    offset=(q@right)*f
    d=offset[:,:,None]-depth[:,:,None]*(a-u)
    keep=(np.prod(d,axis=1)<=0)&(depth.min(axis=1)[:,None]>0.)
    weight=d[:,0]/np.where(keep,(d[:,0]-d[:,1]),1.)
    new=depth[:,0,None]+weight*(depth[:,1]-depth[:,0])[:,None]
    best=np.argmin(np.where(keep,new,1.e8),axis=0)
    ii=np.arange(len(a))
    assert (keep.any(0)).all()
    frac=weight[best,ii,None]
    pos=np.asarray([x,y,h])+q[best,0]+frac*(q[best,1]-q[best,0])
    pixel=project(cam,pos)
    return pixel[:,1]-b,pos,best


def edges(xy):
    q=np.asarray(chaikin(xy,4,closed=True))
    return np.stack([q,np.roll(q,-1,axis=0)],axis=1)


SEEDS=[
 [(69.941,-8.206),(66.148,-3.012),(61.175,2.278),(52.943,9.258),
  (48.304,12.578),(46.376,15.86),(46.868,18.56),(49.169,21.916)],
 [(69.591,-3.741),(65.316,.177),(60.096,5.811),(54.873,10.104),
  (52.623,12.71),(51.069,15.674),(52.391,18.214),(56.685,21.995),(58.109,25.116)],
 [(68.466,.774),(66.914,2.171),(64.467,4.342),(61.913,6.741),
  (55.571,12.738),(54.432,14.318),(54.148,16.264),(55.429,18.221),
  (58.931,20.796),(60.246,22.102),(60.924,26.424)]]
START=(-.039,-.261,-.492)


def solve(i):
    n=len(SEEDS[i]);u=np.asarray(SEEDS[i]+RIM[i][n:])
    def xyz(x):
        a=u.copy();a[:n]+=x[:-1].reshape(-1,2)
        return a,x[-1]+START[i]
    def errors(x):
        a,z=xyz(x);step=edges(a)
        dif=[]
        for v in (0,1):
            d=delta(VIEWS[v][-1],z,step,REF[v][i])[0]
            ii=np.arange(len(d));fit=ii%3!=1
            dif.extend((d[fit]/(1.77 if v==1 else 2.66 if i==2 else 1.77)).tolist())
        return np.r_[dif,x[:-1]/.568,x[-1]/.024,np.diff(x[:-1].reshape(-1,2),axis=0).ravel()/.554]
    sol=least_squares(errors,np.zeros(2*n+1)).x
    a,z=xyz(sol)
    return a.round(3),round(float(z),3)


# Each record has two feet and two matching heads (A14, G15). These marks
# are independent of the three coping traces and the facade solve.
LIGHT=[
    ((81,476),(498,453),(81,371),(498,342)),
    ((353,473),(707,450),(353,391),(707,368)),
    ((795,470),(1167,450),(795,390),(1167,365))]


def stats(errors):
    e=np.asarray(errors)
    return dict(count=len(e),rms_px=round(float(np.sqrt(np.mean(e*e))),4),
                max_px=round(float(np.abs(e).max()),4))


def lights(m,read):
    poles=m['meta']['river_lamps']
    part=next(p for p in m['parts'] if p['key']=='lawn_light')
    v,f,ma,pose=read(part)
    top=v[f[ma==COLOR['steel']]]
    out=[]
    for i,(a,g,c,h) in enumerate(LIGHT):
        def match(p,q):
            def err(x):
                return np.r_[project(VIEWS[0][-1],[x])[0]-p,
                             project(VIEWS[1][-1],[x])[0]-q]
            return least_squares(err,[55.,0.,0.]).x
        p,q=match(a,g),match(c,h)
        x,y,z,H,d=poles[i]
        roof=top[(np.abs(top[:,:,2]-H)<.0001).all(1)].mean(1)
        assert len(roof)
        near=roof[np.argmin(np.linalg.norm(roof-[x,y,H],axis=1))]
        positions=[[x,y,z],near]
        residuals=[project(VIEWS[j][-1],np.array(positions))-uv for j,uv in
                   enumerate((np.array([a,c]),np.array([g,h])))]
        out.append(dict(foot=p.round(4).tolist(),head=q.round(4).tolist(),
                        head_mesh=near.round(5).tolist(),to_road_m=round(d,5),
                        shift_m=round(float(np.linalg.norm(p[:2]-[x,y])),4),
                        installed=stats(np.linalg.norm(np.vstack(residuals),axis=1))))
    return out


def run(model):
    from scipy.spatial import cKDTree
    m,read=read_model(model)
    part=next(p for p in m['parts'] if p['key']=='lawn_terraces')
    v,f,ma,pose=read(part)
    assert np.allclose(pose[0],[0.,0.,0.,AXIS,1.])
    face=v[f]
    caps=[];drift=[];gaps=[]
    for i,z in enumerate(TOP):
        q,r=solve(i)
        assert np.allclose(q,RIM[i],atol=.0001) and z==r
        mask=np.isin(ma,[COLOR['step'],COLOR['limestone']]) & (np.abs(face[:,:,2]-z)<.0001).all(1)
        cap=face[mask]
        ends=np.stack([cap[:,[0,3],:2].mean(1),cap[:,[1,2],:2].mean(1)],1)
        expected=edges(q)
        assert len(ends)==len(expected)
        drift.append(round(float(np.linalg.norm(expected-ends,axis=2).max()),6))
        joins=cap[:,[1,2]]-np.roll(cap[:,[0,3]],-1,axis=0)
        gaps.append(float(np.linalg.norm(joins,axis=2).max()))
        caps.append(ends)
    samples={}
    for v,(name,view,size,cam) in enumerate(VIEWS[:2]):
        marks=[]
        for i,z in enumerate(TOP):
            clicks=REF[v][i]
            start=edges(SEEDS[i]+RIM[i][len(SEEDS[i]):])
            initial=delta(cam,START[i],start,clicks)[0]
            error,xyz,which=delta(cam,z,caps[i],clicks)
            for j,uv in enumerate(clicks):
                marks.append(dict(ring=i+1,pixel=uv,edge=int(which[j]),fit=j%3!=1,
                             xyz=xyz[j].round(4).tolist(),seed=round(float(initial[j]),4),
                             mesh=round(float(error[j]),4)))
        samples[name]=dict(seed=stats([r['seed'] for r in marks]),
                fit=stats([r['mesh'] for r in marks if r['fit']]),
                other=stats([r['mesh'] for r in marks if not r['fit']]),
                lens_above_grass_m=round(cam[2]-SOD[-1],4),rows=marks)
    path=next(p for p in m['parts'] if p['key']=='link_east_loop')
    v,f,ma,pose=read(path)
    assert np.allclose(pose[0],[0.,0.,0.,0.,1.])
    nodes=m['meta']['lawn_road']['nodes']
    road=np.array([[*wing(x,y),z] for x,y,z,_ in nodes])
    error=cKDTree(v).query(road)[0]
    return dict(cap_count=list(map(len,caps)),center_error_m=drift,max_gap_m=gaps,photo=samples,
                poles=lights(m,read),road=dict(stations=len(road),max_m=float(error.max())),
                to_water_m=round(footprint().distance(Terrain().all_water),4))


def validate(report):
    assert sum(report['cap_count'])==784 and max(report['center_error_m'])<.00001
    assert max(report['max_gap_m'])<.00001
    for key,n in (('A14',30),('G15',26)):
        r=report['photo'][key]
        assert r['fit']['count']+r['other']['count']==n
        assert 1.2<r['lens_above_grass_m']<1.45
        for group in ('fit','other'):
            assert r[group]['max_px']<6. and r[group]['rms_px']<3.5
    for ref,lamp in zip(LAMPS,report['poles'],strict=True):
        assert np.linalg.norm(np.subtract(ref,lamp['head_mesh']))<.6
        assert lamp['to_road_m']>3.41 and lamp['shift_m']<.62
        assert lamp['installed']['max_px']<16.
    assert report['road']['max_m']<.0001 and report['road']['stations']>150
    assert report['to_water_m']>2.99


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
    for name,r in result['photo'].items():print(name,r['fit'],r['other'])
    if args.strict:validate(result)
