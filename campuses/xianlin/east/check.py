"""Measure two 2021 obliques and resect two university panoramas.

Aerial coordinates © 西安兵马俑 (2021), CC BY-SA 4.0, raw pixel positions
in frames 05 and 10. The underlying bundle, map registration and rights
are documented in ../registration/README.md. For VR crops see README.md.
The camera fits do not consume any proposed mesh geometry.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus'),str(HERE.parent/'registration')]
from bundle import solve
from lake import rms, rotation, write
from jingwen_survey import CORNERS, FAN, LAND

MARKS = {
 'nw': ((1570,1783),(3208,396)), 'sw': ((1761,1859),(3219,440)), 'se':((2114,1788),(3421,503)), 'ne':((2017,1701),(3455,475)),
 'stairs': ((1846,2368),(3093,799)), 'flight': ((1876,2312),(3129,791)), 'foot_se': ((2128,2176),(3330,836)),
 'foot_sw_rejected': ((1787,2248),(3169,766)), 'foot_nw': ((1611,2167),(3136,700)),
 'wing_e': ((1540,2300),(3016,703)), 'wing_w': ((1006,2018),(2992,516)), 'wing_at':((1595,2041),(3155,603)),
 'first_landing': ((1767,1906),(3203,467)), 'last_landing': ((2147,1942),(3397,638)),
 'first_soffit': ((1768,1974),(3184,512)), 'last_soffit': ((2145,2014),(3376,699)),
 'hall_se': ((2811,1925),(3737,816)), 'hall_ne': ((2746,1705),(3960,793)), 'hall_back': ((2576,1606),(3984,739)),
 'hall_se_foot': ((2763,2168),(3647,1041)), 'hall_head_rejected': ((2778,2104),(3673,963)), 'hall_ladder': ((2240,2111),(3435,865)),
}

# xi, yi, crop width, crop height, cube width, width used to read landmarks.
VIEWS = ('JingwenAtrium','JingwenTheatre','JingwenRise')
CROPS = [(1200,1580,3000,2420,4224,1370),
         (0,1540,2048,2050,4224,1050),
         (640,952,1340,765,2624,1340)]
CONTROL = [
    dict(nw=[555,105],sw=[765,62],se=[1325,46],wing_e=[406,751],wing_w=[128,474],wing_at=[554,483]),
    dict(hall_se=[815,340],hall_back=[381,355],hall_ne=[593,344]),
    dict(sw=[195,142],se=[435,118],ne=[488,145],hall_se=[1039,240],hall_ne=[1278,279]),
]
HOLD = [
    dict(stairs=[854,1003],flight=[915,908],foot_nw=[554,670],
         first_landing=[755,113],first_soffit=[755,228]),
    dict(hall_se_foot=[814,644],hall_ladder=[188,848]),
    dict(first_landing=[174,173],first_soffit=[174,243],last_landing=[446,295],
         last_soffit=[446,389],hall_se_foot=[1042,746],hall_ladder=[593,619],foot_se=[445,613]),
]
# The first camera is seeded on the adjacent face of the same panoramic cube,
# using ../registration/gym.py and a 90-degree turn to the right.
PRIOR=np.array([-253.9715,-94.3249,30.31475,2112.,-.22508,.006733,-.006689])
SOUTH=np.array([-149.,-119.,19.,1312.,-.53,.01,.00])


def frame(q, v):
    r=rotation(q)
    return np.stack([-r[2],r[1],r[0]]) if v==1 else r


def project(q,v,xyz):
    x,y,w,_,n,read=CROPS[v]
    p=(np.array(xyz)-q[:3]) @ frame(q,v).T
    if np.min(p[...,2])<=0.:
        raise ValueError('Point behind lens')
    return (p[...,:2]/p[...,2:]*q[3]+n/2-[x,y])*read/w


def resect(points, seed, views):
    def pose(z):
        return np.r_[z[:3],seed[3],z[3:]]

    def residual(z):
        q=pose(z)
        dst=np.array([project(q,v,points[n])-uv for v in views for n,uv in CONTROL[v].items()])
        if 0 in views:
            return np.r_[dst.ravel(),(q-seed)/[1,1,1,1,.01,.01,.01]]
        return dst.ravel()

    fit=least_squares(residual,np.r_[seed[:3],seed[4:]],x_scale='jac',loss='soft_l1',f_scale=2.)
    if not fit.success:
        raise RuntimeError('Unable to recover cube orientation')
    return pose(fit.x)


def camera(q,v):
    r=frame(q,v)
    x,y,w,h,n,_=CROPS[v]
    return dict(eye=q[:3],aim=q[:3]+100*r[2],lens=36*q[3]/w,
                shift=[.5-(n/2-x)/w,(n/2-y-h/2)/w],aspect=w/h,
                roll_rad=np.arctan2(-r[0,2],-r[1,2]),mood='day',ev=.24)


def triangulate(q,s,v,uv,uv2):
    def ray(cam,i,xy):
        x,y,w,_,n,read=CROPS[i]
        return np.r_[(np.asarray(xy)*w/read+[x,y]-n/2)/cam[3],1.]@frame(cam,i)
    a,b=ray(q,v,uv),ray(s,2,uv2)
    t,u=np.linalg.lstsq(np.stack([a,-b]).T,s[:3]-q[:3],rcond=None)[0]
    if min(t,u)<=0:
        raise ValueError('Intersection behind camera')
    p,r=q[:3]+a*t,s[:3]+b*u
    return dict(xyz_m=(p+r)/2,ray_gap_m=np.linalg.norm(p-r))


def traces(q,points):
    """Ray/plane readings along two facades, independent of the mesh."""
    def section(v,a,b,uv):
        direction=b[:2]-a[:2]
        orient=np.array([direction[1],-direction[0]])
        x,y,w,_,n,read=CROPS[v]
        normal=np.r_[orient,0.]
        rays=np.column_stack([((np.asarray(uv)*w/read+[x,y]-n/2)/q[3]),np.ones(len(uv))]) @ frame(q,v)
        t=(a-q[:3])@normal/(rays@normal)
        if np.min(t)<=0:
            raise ValueError('Intersection behind lens')
        xyz=q[:3]+t[:,None]*rays
        u=(xyz[:,:2]-a[:2])@direction/np.linalg.norm(direction)
        return np.column_stack([u,xyz[:,2]])

    a,b=points['sw'],points['se']
    normal=(b-a)[:2]
    normal=np.r_[normal[1],-normal[0],0.]/np.linalg.norm(normal)
    offset=2.15*normal
    crown=[[755,113],[790,112],[864,155],[897,155],[954,190],[979,190],[1038,225],
           [1071,226],[1129,261],[1156,261],[1221,298],[1255,300],[1324,338],[1360,339]]
    c,d=points['ne'],points['hall_se']
    x=[50,150,250,350,450,550,650,750,815]
    head=[704,683,663,646,629,607,591,576,564]
    sill=[750,734,717,700,685,674,663,650,645]
    return dict(top_u_z_m=section(0,a+offset,b+offset,crown),
                hall_head_u_z_m=section(1,c,d,list(zip(x,head))),
                hall_sill_u_z_m=section(1,c,d,list(zip(x,sill))))


def footprints(vectors,points):
    if vectors is None:
        return
    import json
    from types import SimpleNamespace
    from resection import fit_plan
    item=next(p for p in json.loads(vectors.read_text(encoding='utf8'))['items']
              if p['id']=='w99814435')
    ring,_=fit_plan(SimpleNamespace(geo={item['id']:sh.geometry.shape(item['geometry'])}))
    out={}
    for group,marks,ids in [('Tower',['nw','sw','se','ne'],[5,6,7,8]),
                            ('West',['wing_w','wing_e'],[2,3]),
                            ('Hall',['hall_se','hall_ne','hall_back'],[11,13,14])]:
        delta=np.array([CORNERS[k] for k in ids])-ring[ids]
        diff=np.array([points[name][:2] for name in marks])-ring[ids]
        out[group]=dict(marks=marks,adjustment_xy_m=delta,original_rms_xy_m=rms(diff))
    return out


def meshes(path,points):
    if path is None:
        return
    out={}
    for obj,marks in [('Tower',['nw','sw','se','ne']),
                      ('West',['wing_w','wing_at','wing_e']),
                      ('Hall',['hall_se','hall_ne','hall_back'])]:
        with np.load(path/f'Jingwen_{obj}.npz',allow_pickle=False) as data:
            v,f=data['v'],data['f']
        if not np.isfinite(v).all() or f.max()>=len(v) or f.min()<0:
            raise ValueError(obj+' array corruption')
        idx=cKDTree(v).query([points[k] for k in marks])[1]
        diff=v[idx]-[points[k] for k in marks]
        a,b,c=v[f.T].astype(float)
        if (np.linalg.norm(np.cross(b-a,c-a),axis=1)==0).any():
            raise ValueError(obj+' zero-area triangle')
        out[obj]=dict(vertices=len(v),triangles=len(f),marks=marks,
                      nearest_corner_delta_m=diff,corner_rms_m=rms(diff))
    return out


def clearance(file):
    if file is None:
        return
    r=CORNERS
    terrace=sh.Polygon([r[3],FAN,np.array(r[11])+[-4.12,-.8],r[11],r[8],r[7],r[6],r[5]])
    if not terrace.is_valid:
        raise ValueError('Forecourt polygon')
    tested={'bikes':[],'cars':[]}
    with np.load(file,allow_pickle=False) as data:
        for tag,rows in data.items():
            bike='bike' in tag
            if not bike and 'car' not in tag:
                continue
            u,v=(.972,.33) if bike else (2.47,1.015)
            for x,y,_,_,_,yaw,*_ in rows:
                if -275<x<-157 and -74<y<-33:
                    bounds=sh.box(x-u,y-v,x+u,y+v)
                    box=rotate(bounds,yaw,origin=(x,y),use_radians=True)
                    tested['bikes' if bike else 'cars'].append(box.distance(terrace))
    return {k:dict(n=len(rows),min_m=min(rows,default=None)) for k,rows in tested.items()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path)
    p.add_argument('--vectors',type=Path)
    p.add_argument('--before',type=Path)
    p.add_argument('--after',type=Path)
    p.add_argument('--kerbside',type=Path)
    args=p.parse_args()
    block=solve()
    points,aerial={},{}
    for name,(a,b) in MARKS.items():
        p,res=block.free_point({4:.3*np.asarray(a),9:.3*np.asarray(b)})
        points[name]=p
        aerial[name]=dict(xyz_m=p,closure_raw_rms_px=rms(res/.3))
    q=resect(points,PRIOR,[0,1])
    s=resect(points,SOUTH,[2])
    views,cams,check={},{},{}
    for j,(key,cam) in enumerate(zip(VIEWS,(q,q,s))):
        r={'crop':CROPS[j]}
        check[key]=[]
        for role,data in [('anchors',CONTROL[j]),('reserved',HOLD[j])]:
            errors={k:project(cam,j,points[k])-uv for k,uv in data.items()}
            r[role]=dict(residual_px=errors,rms_px=rms(list(errors.values())))
            check[key].extend([(points[k],project(cam,j,points[k])) for k in data])
        views[key]=r
        cams[key]=camera(cam,j)
    tests = {
        'beam_SW': (0,(755,666),(195,513)), 'beam_SE': (0,(1327,715),(444,531)),
        'post1': (0,(756,789),(198,588)), 'post5': (0,(1072,819),(331,601)),
        'terrace': (0,(915,907),(161,612)), 'stair_crown': (0,(755,113),(174,173)),
        'stair_soffit': (0,(755,228),(174,243)), 'hall_beam': (1,(815,564),(1040,607)),
        'plaque_top': (1,(787,373),(1007,296)), 'plaque_bottom': (1,(787,535),(1008,548)),
        'side_stair': (1,(188,847),(593,619)),
    }
    stereo={key:triangulate(q,s,*item) for key,item in tests.items()}
    report=dict(credit='Aerial 05,10 © 西安兵马俑 (CC BY-SA 4.0). © OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright . NJU VR 3 and 3-03.',
                caution='Measured against fitted targets. Sloped access apron meets the model ground. Not survey data.',
                aerial=aerial,views=views,intersection=stereo,
                facade=traces(q,points),footprint=footprints(args.vectors,points),
                before=meshes(args.before,points),after=meshes(args.after,points),kerbside=clearance(args.kerbside))
    args.dest.mkdir(parents=True,exist_ok=False)
    write(args.dest/'report.json',report)
    write(args.dest/'cameras.json',cams)
    write(args.dest/'projection.json',check)
    for key,row in views.items():
        print(key,*(round(float(row[k]['rms_px']),2) for k in ('anchors','reserved')))


if __name__=='__main__':
    main()
