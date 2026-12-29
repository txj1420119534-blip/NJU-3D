"""Check the four lab roofs against a fixed library camera solution."""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from libraryfit import solve,camera_pose,GATES
from library_frame import CENTER
from platform_frame import SCREENS
from forumfit import project
from photogates import assess,command


def targets():
    # Mark the louvre enclosure, NOT the wider wall immediately below.
    a={}
    for n,l in {17:[[59,208],[485,226],[496,184],[78,165],[59,237]],
                18:[[87,124],[496,144],[501,99],[103,84],[87,153]],
                19:[[370,229],[32,215],[67,165],[396,177],[370,261]],
                20:[[454,85],[131,74],[163,27],[480,39],[454,118]]}.items():
        xy0,scale=([1090,910],1.) if n>18 else ([2214,934],600/516.)
        a[n]=np.round((np.array(l)*scale+xy0)*.5,3)
    b={19:[[251,67],[353,111],[250,123]],20:[[497,174],[546,196],[497,215]],
       17:[[303,64],[204,107],[303,119]],18:[[120,143],[58,171],[120,188]]}
    for n,vs in b.items():
        crop,scale=([0,1170],1158/568) if n>18 else ([3156,1192],2.)
        b[n]=np.round((np.array(vs)*scale+crop)*922/4288,3)
    # Independent, different exposure and position behind the same lawn.
    # The fourth enclosure has no distinct inner corner in this view.
    c={19:[[225,175],[319,223],[216,232]],17:[[199,178],[109,225],[210,236]],
       18:[[32,264]]}
    for n,vs in c.items():
        xy0=[1670,2430] if n>18 else [3440,2430]
        c[n]=np.round((np.array(vs)/.9+xy0)*912/5568,3)
    return a,b,c


def corners(p):
    x,w,y,d,h,b=p
    return [(u,v,h) for u,v in [(x,y),(x+w,y),(x+w,y+d),(x,y+d)]]+[(x,y,h-b)]


def estimate(cameras,marks):
    init={17:(59.,68.,-36.),18:(59.,68.,11.),
          19:(-59.,-50.,-36.),20:(-62.78,-50.,37.)}
    out={}
    for n,box in init.items():
        start=np.array([*box,23.,27.739,4.814])
        def error(p):
            vs=corners(p)
            return np.r_[(p-start)/[2.56,2.9,6.33,3.9,1.83,.72],
                 np.ravel(project(cameras[0],vs)-marks[0][n])/2.12,
                 np.ravel(project(cameras[1],[vs[j] for j in (0,3,4)])-marks[1][n])/2.15]
        fit=least_squares(error,start,loss='soft_l1',f_scale=1.65)
        assert fit.success
        out[n]=fit.x
    return out


def run(model,**kw):
    poses=camera_pose(solve())[:24]
    marks=targets()
    sizes=estimate(poses.reshape(-1,8),marks)
    for n,p in sizes.items():
        assert np.allclose(SCREENS[n],p,rtol=0,atol=.00055),(n,p)
    controls,independent=[],[]
    keys=['inner_s','outer_s','outer_n','inner_n','lower']
    for i,items in enumerate(marks):
        rows=[]
        for n,obs in items.items():
            for j,q in zip(range(5) if i==0 else (0,3,4),obs):
                rows.append((str(n)+'_'+keys[j],'public_'+str(n),corners(sizes[n])[j],q.tolist()))
        controls.append(rows if i<2 else [])
        independent.append(rows if i==2 else [])
    views=assess(model,GATES[:3],poses,controls,independent,CENTER,.467,**kw)
    return dict(enclosures={n:p.round(5).tolist() for n,p in sizes.items()},views=views)


if __name__=='__main__':
    command(run)
