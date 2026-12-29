"""Two independent camera estimates in the northern housing grid.

Positions were picked by hand on the 970 and 1010 px gates of F at 51 s and
53 s. No source media or calibrated camera intrinsics are required. The FPV
lens near the edge is approximated by a pinhole. Check against actual vertices.
"""
import argparse
import json
from math import cos, sin, radians, tan
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from forumfit import project, render
from geometry import read_model, rotate
from ren import REN, YONG, THETA
from ren_frame import site
from visibility import hits

# An independent 3-height fit, before selecting parapet and vent heights.
def pairs(h):
    a,b,d=h
    return [
        ('a_se','23_a',(25.2,-5.54,a),(366,189),5),
        ('a_base','23_a',(25.2,-5.54,4.58),(355,532),5),
        ('a_ne','23_a',(25.2,9.6,a),(431,212),8),
        ('b_sw','23_b',(46.55,-5.54,b),(688,45),7),
        ('b_glass','23_b',(49.89,-5.54,b),(763,39),9),
        ('b_sign_axis','23_b',(56.96,-5.54,b),(915,14),17),
        ('d_sw','23_d',(20.96,36.5,d),(490,194),8),
        ('d_se','23_d',(35.10,36.5,d),(582,191),6),
        ('d_base_w','23_d',(20.96,36.5,4.58),(485,375),10),
        ('d_base_e','23_d',(35.1,36.5,4.58),(575,388),10),
        ('d_ne','23_d',(35.1,77.,d),(611,235),14)]


def aerial():
    # The foreground is the *second* pair of wings. The three almost parallel
    # fronts in the distance are independently rotated on the river bend.
    out=[]
    for i,key,marks in [
            (2,'23_c',[(76,306),(351,356),(416,332),None]),
            (3,'23_d',[(543,306),(730,330),(718,262),(631,255)]),
            (4,'23_e',[(236,262),(402,265),(428,258),None]),
            (5,'23_f',[(482,246),(553,252),(608,238),None]),
            (6,'24_a',[(81,189),(250,194),None,None]),
            (7,'24_b',[(281,194),(412,196),None,None]),
            (8,'24_c',[(435,196),(562,197),None,None])]:
        mark,x,y,w,d,a,rows,bays,h=(REN+YONG)[i]
        if a==90:w,d,a=d,w,0
        for name,uv,(s,t) in zip(('sw','se','ne','nw'),marks,
                                   [(-1,-1),(1,-1),(1,1),(-1,1)]):
            if uv is None:continue
            u,v=rotate(s*w/2,t*d/2,radians(a))
            out.append((key+'_'+name,key,(x+u,y+v,h),uv,6 if i in (2,3) else 9))
    return out


VIEWS=[('F51','RenPhoto',970,546),('F53','RenBend',1010,568)]


def solve(index):
    _,_,w,h=VIEWS[index]
    if index==0:
        start=np.array([38.,-32,16,94,-5,534,26.7,33.9,33.9])
        scales=np.array([8.,8,6,11,18,72,1.4,1.6,2.1])
    else:
        start=np.array([21.,-8.,36.,114.,-9.,512.])
        scales=np.array([12.,9,6.,13.,11.,66.])
    def residual(p):
        _,_,world,uv,err=zip(*(pairs(p[6:]) if index==0 else aerial()))
        diff=project([*p[:6],w/2,h/2],world,trial=True)-uv
        return np.r_[(diff/np.array(err)[:,None]).ravel(),(p-start)/scales]
    result=least_squares(residual,start,loss='soft_l1')
    assert result.success
    pos=result.x
    return [*pos[:6].round(3).tolist(),w/2,h/2],pos[6:].round(3).tolist()


def report(model,out,tool=None,spp=6):
    meta,read=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    x0,y0=site(0,0)
    data={}
    for index,(name,key,w,h) in enumerate(VIEWS):
        pos,est=solve(index)
        x,y,z,az,el,fx,u,v=pos
        cam=meta['cameras'][key]
        assert np.allclose([*site(x,y),z],cam['eye'],atol=.008)
        assert abs(fx-cam['lens']*w/36)<.03
        direction=np.subtract(cam['target'],cam['eye'])
        assert np.allclose(direction/np.linalg.norm(direction[:2]),
            [*rotate(cos(radians(az)),sin(radians(az)),THETA),tan(radians(el))],atol=.00011)
        samples=pairs([REN[j][-1] for j in (0,1,3)]) if index==0 else aerial()
        rows=[]
        targets=[]
        for feature,k,q,uv,_ in samples:
            block='dorm_'+k
            # The relief centre at the upper edge is not itself a corner.
            # For that observation, intersect the top coping at its axis.
            v0,_,_,tr=read(parts[block])
            pts=apply(v0,tr[0])
            xyz=(*site(*q[:2]),q[2])
            actual=pts[np.argmin(np.linalg.norm(pts-xyz,axis=1))]
            if feature=='b_sign_axis':
                top=pts[pts[:,2]>REN[1][-1]-.04]
                edge=top[top[:,1]<top[:,1].min()+.30]
                left,right=edge[np.argmin(edge[:,0])],edge[np.argmax(edge[:,0])]
                f=(xyz[0]-left[0])/(right[0]-left[0])
                assert 0<=f<=1
                actual=left+(right-left)*f
            p=np.array([*rotate(actual[0]-x0,actual[1]-y0,-THETA),actual[2]])
            px=project(pos,[p])[0]
            targets.append(actual)
            rows.append(dict(feature=feature,part=block,local=p.round(3).tolist(),mark=uv,
                             px=px.round(2).tolist(),error_px=round(float(np.linalg.norm(px-uv)),3)))
        for row,hit in zip(rows,hits(meta,read,cam['eye'],targets,pad=.45)):
            row['sight']=hit
        err=np.array([r['error_px'] for r in rows])
        clear=np.array([r['error_px'] for r in rows if not r['sight']['blocked']])
        data[name]=dict(width=w,height=h,camera=key,fit=pos,
                 count=len(rows),rms_px=round(float(np.sqrt(np.mean(err**2))),3),
                 visible_rms_px=round(float(np.sqrt(np.mean(clear**2))),3),
                 max_px=float(err.max()),blocked=sum(r['sight']['blocked'] for r in rows),rows=rows)
        if est:data[name]['initial_height_fit_m']=est
        print(name,data[name]['rms_px'],data[name]['max_px'],
              [r['feature'] for r in rows if r['sight']['blocked']])
        if tool:render(tool,model,meta,out,name,dict(cam,offset=(0.,0.)),w,h,spp)
    with (out/'ren.json').open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write('\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--tool',type=Path)
    ap.add_argument('--spp',type=int,default=6)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report(**vars(args))
