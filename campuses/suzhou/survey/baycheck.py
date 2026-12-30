"""Read the exported bay surface and compare its projection with V195.

The opposite shore itself is obscured by haze. Its reference interval is
an approximate transition from open water to sky or town, not a marked
survey point. It is never used to fit the calibrated building camera.
"""
import argparse
import json
import sys
from math import cos,sin
from pathlib import Path

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model
from check import tri,apply
from lake_bay import LEVEL,coast


def project_sections(camera,p):
    o=np.array(camera['eye'])
    f=np.array(camera['target'])-o
    f/=np.linalg.norm(f)
    a=np.cross(f,[0.,0.,1.])
    a/=np.linalg.norm(a)
    b=np.cross(a,f)
    theta=camera['roll']
    r,u=a*cos(theta)+b*sin(theta),b*cos(theta)-a*sin(theta)
    scale=camera['lens']*3840/36
    def point(col,depth):
        v=f+r*((col-1920.)/scale)
        return (o+depth*v+u*((LEVEL-o[2]-depth*v[2])/u[2]))[:2]
    rows=[]
    for col in (118.,471.,1007.,1528.,1920.,2357.,2826.,3294.,3775.):
        segment=sh.LineString([point(col,d) for d in (100.,24500.)])
        pieces=sh.get_parts(segment.intersection(p))
        pieces=[q for q in pieces if q.length>100.]
        pts=np.array([(*v,LEVEL) for q in pieces for v in (q.coords[0],q.coords[-1])])
        delta=pts-o
        dist=np.linalg.norm(delta,axis=1)
        dh=delta@f
        px=1920+scale*(delta@r)/dh
        py=1080-scale*(delta@u)/dh
        assert np.max(np.abs(px-col))<.01
        i,j=np.argmin(dist),np.argmax(dist)
        rows.append(dict(col=col,near_m=float(dist[i]),far_m=float(dist[j]),
                         near_v=float(py[i]),far_v=float(py[j]),segments=len(pieces),
                         far_xy=pts[j,:2].tolist()))
    return rows


def sensitivity(tile,sections):
    """Perturb the established camera. No camera or building is moved on disk."""
    from scipy.optimize import least_squares
    from civic import station
    from tech_frame import CENTER
    import longview as lv
    import conferencefit as cf
    from geometry import Scene
    p0,_=lv.fit()
    near,wide,checks=lv.marks()
    data=near+wide
    weights=np.asarray([np.broadcast_to(q[4],2) for q in data])
    refs=[lv.to_local(q['far_xy'],LEVEL) for q in sections]
    def fit(weight):
        def cost(p):
            shore=lv.project(lv.camera(p),refs,trial=True,roll=p[6])[:,1]
            return np.r_[(p-lv.START)/lv.DEV,(lv.residual(p,data)/weights).ravel(),
                         (shore.mean()-483.)/weight]
        return least_squares(cost,p0).x
    rows=[]
    for w in (None,33.,8.,1.):
        p=p0 if w is None else fit(w)
        c=lv.camera(p)
        trial=Scene()
        station(trial,CENTER,'Sample','试验',(3840,2160),c,roll=p[6])
        adjusted=project_sections(trial.cameras['Sample'],tile)
        refs2=cf.err(cf.SHAPE,cf.CHECK,c,p[6])
        rows.append(dict(shore_weight_px=w,eye_z=float(c[2]),lens_px=float(c[5]),
                         near_rms_px=lv.rms(p,near),all_fit_px=lv.rms(p,data),
                         reserve_rms_px=lv.rms(p,checks),
                         forum_reserve_px=float(np.linalg.norm(refs2)/np.sqrt(len(refs2))),
                         far_v=float(np.mean([x['far_v'] for x in adjusted]))))
    return rows


def run(model):
    data,read=read_model(model)
    materials=[m[0]for m in data['materials']]
    parts={p['key']:p for p in data['parts']}
    def surface(key,mat):
        v,f,m,t=read(parts[key])
        assert len(t)==1
        q=apply(v,t[0])[tri(f[m==materials.index(mat)])]
        return sh.union_all(sh.polygons(q[:,:,:2]),grid_size=.001),q
    tile,xyz=surface('taihu_water','taihu')
    field,_=surface('ground','moss')
    canal,_=surface('river','water')
    sections=project_sections(data['cameras']['TechV195'],tile)
    height=xyz[:,:,2]-LEVEL
    return dict(columns=sections,area_m2=tile.area,
                shore_delta_m2=tile.symmetric_difference(coast()).area,
                overlap_ground_m2=tile.intersection(field).area,
                overlap_canal_m2=tile.intersection(canal).area,
                plane_max_m=float(np.abs(height).max()),
                shore_transition_v=[450.,516.],
                trial=sensitivity(tile,sections),
                data=data['meta']['taihu'])


def validate(d):
    assert d['plane_max_m']<1.e-5
    assert d['shore_delta_m2']/d['area_m2']<1.e-6
    assert d['overlap_ground_m2']<25. and d['overlap_canal_m2']<1.
    for row in d['columns']:
        assert 2950.<row['near_m']<3900. and 12700.<row['far_m']<15600.


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--strict',action='store_true')
    opt=ap.parse_args()
    result=run(opt.model)
    with opt.out.open('x')as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    if opt.strict:validate(result)
