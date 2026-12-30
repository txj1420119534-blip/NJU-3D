"""Intersect paired planter-edge observations, then verify the built deck."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,rotate,mapxy,GRID
from check import apply,tri
from zhi_frame import VIEWS,ROLLS,CENTER,LATE,PLAN
from zhi_garden import WALK,LEVEL,CROWN,outline,deck,WEST
from forumfit import project

PAIRS=[
 ('p1',(211,691),(249,896)),('p2',(393,751),(524,922)),('p3',(299,809),(499,1041)),('p4',(507,856),(748,1024)),
 ('p5',(578,878),(812,1026)),('p6',(756,968),(1023,1052)),('p7',(875,944),(1085,1001)),
 ('p8',(935,954),(1129,994))]
ROOF=[
 ('c1',(145,678),(214,916)),('c2',(201,687),(291,917)),('c3',(181,719),(314,973))]


def western(verts):
    from scipy.optimize import least_squares
    from zhifit import features
    # Short baseline. Fit only the camera to the three fixed towers.
    targets=[('a','roof5',799,434),('b','roof1',825,454),('b','roof2',1144,518),
             ('b','roof4',1325,573),('c','roof2',1552,635),('c','roof4',1623,660),
             ('a','band0',317,291),('a','band1',292,406),('a','band2',273,489),
             ('a','band3',251,574),('a','band4',230,658),('a','band5',209,741),
             ('a','band6',188,822),('a','band7',170,882)]
    pts={(c,k):p for _,c,k,p,m in features(PLAN,1)}
    q=np.array([pts[c,k] for c,k,x,y in targets])
    marks=np.array([(x,y)for c,k,x,y in targets])
    prev,near=(np.r_[c[-1],r]for c,r in zip(VIEWS,ROLLS,strict=True))
    initial=near+.5*(near-prev)
    initial[5:8]=near[5:8]

    def error(c):
        delta=project(c[:8],q,roll=c[-1],trial=True)-marks
        return np.r_[delta.ravel(),2.*(c-initial)/[1.,2.,1.,2.,2.,4.,4.,4.,.063]]
    c=least_squares(error,initial,x_scale='jac',loss='soft_l1',f_scale=2.).x
    assert np.allclose(c,LATE,atol=1.e-5,rtol=0.)
    picks=np.array([(*WEST[i],CROWN) for i in (0,1,8)])
    obs=np.array([[(1524,993),(1590,985),(1752,1060)],[(1520,923),(1562,910),(1695,960)]])
    actual=verts[np.argmin(np.linalg.norm(verts[None]-picks[:,None],axis=2),axis=1)]
    delta=np.array([project(k[:8],actual,roll=k[-1]) for k in (near,c)])-obs
    return dict(camera_rms_px=float(np.linalg.norm(error(c)[:28])/np.sqrt(len(q))),
                top_assumed_m=CROWN,snap_m=np.linalg.norm(actual-picks,axis=1).tolist(),
                mesh_rms_px=np.sqrt(np.mean(np.sum(delta**2,axis=2),axis=1)).tolist(),
                held_corner_px=(project(c[:8],[(*WEST[9],CROWN)],roll=c[-1])[0]-[1652,990]).tolist())


def terrace(pairs=PAIRS):
    from zhi_frame import DECK
    from scipy.optimize import least_squares
    roof=pairs==ROOF
    q0=np.array([[-30,166.2],[-31.3,166.94],[-31.43,169.89]] if roof else
                [[-31.37,162.19],[-38.08,167.8],[-35.52,172.95],[-41.95,177.12],
                 [-44.60,178.04],[-50.37,184.55],[-55.89,185.19],[-58.64,186.56]])
    def xyz(x):
        return np.c_[x[:-1].reshape(-1,2),np.full(len(pairs),x[-1])]
    def err(x):
        return np.array([(project(view[-1],xyz(x),roll=ROLLS[j])-
                          np.array([p[j+1] for p in pairs])) for j,view in enumerate(VIEWS)]).ravel()
    v=np.r_[q0.ravel(),(6.088 if roof else DECK-.33)]
    fit=least_squares(err,v,loss='linear' if roof else 'soft_l1',f_scale=3.2)
    free=[]
    for (_,a,b),Q in zip(pairs,xyz(fit.x),strict=True):
        def resid(p):
            return np.r_[project(VIEWS[0][-1],[p],roll=ROLLS[0])[0]-a,
                         project(VIEWS[1][-1],[p],roll=ROLLS[1])[0]-b]
        free.append(least_squares(resid,Q).x)
    samples=err(fit.x).reshape(2,len(pairs),2)
    return dict(xyz=xyz(fit.x).round(5).tolist(),triangulated=np.round(free,5).tolist(),
                rms_px=np.sqrt(np.mean(np.sum(samples**2,axis=2),axis=1)).tolist(),
                max_px=float(np.linalg.norm(samples,axis=2).max()))


def run(model):
    result=terrace()
    result['roof']=terrace(ROOF)
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts']}
    materials=[m[0]for m in data['materials']]
    def mesh(key):
        v,f,m,t=read(parts[key])
        assert len(t)==1
        q=apply(v,t[0])
        u,r=mapxy(*CENTER)
        local=np.array([[*rotate(x-u,y-r,-GRID),z] for x,y,z in q])
        return local,f,m
    for key,pairs,part in [('zhi_beds',PAIRS,result),('zhi_cap',ROOF,result['roof'])]:
        v,_,_=mesh(key)
        grid=np.array(part['xyz'])
        chosen=v[np.argmin(np.linalg.norm(v[None]-grid[:,None],axis=2),axis=1)]
        part['snap_m']=np.linalg.norm(chosen-grid,axis=1).round(5).tolist()
        part['mesh_rms_px']=[]
        for i,view in enumerate(VIEWS):
            marks=np.array([p[i+1]for p in pairs])
            r=project(view[-1],chosen,roll=ROLLS[i])-marks
            part['mesh_rms_px'].append(float(np.mean(np.sum(r*r,axis=1))**.5))
    result['west']=western(mesh('zhi_west_cap')[0])
    v,f,m=mesh('zhi_deck')
    stairs=v[tri(f[m==materials.index('step')])]
    n=np.cross(stairs[:,1]-stairs[:,0],stairs[:,2]-stairs[:,0])
    top=n[:,2]>1.e-7
    ramp=np.linalg.norm(n[top,:2],axis=1)/n[top,2]
    result['gradients']=np.round(ramp[ramp>.001],7).tolist()
    slab=v[tri(f[m==materials.index('walk')])]
    slab=slab[np.isclose(slab[:,:,2],WALK,atol=1.e-5).all(1)]
    polygon=sh.union_all(sh.polygons(slab[:,:,:2]))
    result['top_error_m2']=polygon.symmetric_difference(deck()).area
    result['occlusion_m2']=[]
    for loop in outline().interiors:
        opening=sh.Polygon(loop).buffer(-.204)
        result['occlusion_m2'].append(opening.intersection(polygon).area)
    return result


def validate(d):
    west=d['west']
    assert west['camera_rms_px']<3. and max(west['snap_m'])<.05
    assert max(west['mesh_rms_px'])<8. and np.linalg.norm(west['held_corner_px'])<15.
    for q,level in ((d,LEVEL),(d['roof'],CROWN)):
        assert max(q['snap_m'])<.05 and max(q['mesh_rms_px'])<6.1
        assert abs(q['xyz'][0][2]-level)<.0002
    assert d['top_error_m2']<.02 and max(d['occlusion_m2'])<.0001
    assert len(d['gradients'])==4 and max(d['gradients'])<1/12


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    d=run(args.model)
    with args.out.open('x') as f:
        json.dump(d,f,indent=2)
        f.write('\n')
    if args.strict:validate(d)
