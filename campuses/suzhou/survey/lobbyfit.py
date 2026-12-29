"""G10 teaching lobby. An internal camera estimate, not a campus position.

Measurements on the 950 × 515 view. The TS-E24 metadata gives a nominal
field of view. Crop, shift and focal distance cannot be separated here.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project

WALL=-43.319
FLOOR=.057
# Uprights and crossings re-read at 2× in the crop beginning x=1166
# on the original 3692 px image. Use the front edges of the deep fins.
U=[343.5,385.,426.,468.,510.,551.5,593.,634.,675.5,716.5,758.,799.5,840.,882.,923.5]
# Intersection of the two chevron axes in the upper part of each bay.
BRACE=[(364.,71.),(406.,71.5),(447.5,72.),(489.,72.5),(529.5,72.5),
       (571.5,72.),(612.5,72.5),(654.,72.5),(695.5,72.),(737.,72.),
       (778.5,72.),(819.5,72.),(860.,72.),(902.,72.5)]
P=dict(
    x=(-72.67,3.36),y=(.77,1.95),z=(1.661,.125),
    az=(-2.4,4.1),el=(0.,.81),f=(950*24/36,46.77),cx=(483.,27.),cy=(333.,23.),
    head=(10.74,1.21),bay=(1.91,.163),origin=(8.551,1.44),cross=(14.97,1.42),
    awning=(3.39,.26))
START=np.array([x for x,y in P.values()])
SIGMA=np.array([y for x,y in P.values()])
# Two complete front posts give the underside-to-floor ratio. The rear two
# stop behind a counter and the bottom ends cannot be observed reliably.
LEGS=[(331,249,420),(685,204,464),(559,263,None),(366,276,None)]


def back(cam,pixel,z):
    from math import radians,cos,sin
    x,y,h,a,b,f,u,v=cam
    a,b=radians(a),radians(b)
    look=np.array([cos(a)*cos(b),sin(a)*cos(b),sin(b)])
    right=np.array([sin(a),-cos(a),0.])
    ray=look*f+right*(pixel[0]-u)+np.cross(right,look)*(v-pixel[1])
    return np.array((x,y,h))+ray*((z-h)/ray[2])


def loss(q):
    z,bay,y,cross,h=q[8:]
    priors=(q-START)/SIGMA
    # Compare centre-lines, not left/right edges of the deep fins.
    points=[(WALL,y-i*bay,z) for i in range(len(U))]
    tests=project(q[:8],points,trial=True)
    x=tests[:,0]-np.array(U)
    dx=project(q[:8],[(WALL,y-i*bay,FLOOR) for i in (1,9,14)],trial=True)
    tips=project(q[:8],[(WALL,y-i*bay,cross-2.54) for i in (1,6,10,14)],trial=True)
    vs=np.array([126,127,126,126])
    median=project(q[:8],[(WALL,y-(i+.5)*bay,cross)
                          for i in range(14)],trial=True)
    marks=np.array([BRACE[i] for i in range(14) if i%3])
    br=np.array([row for i,row in enumerate(median) if i%3])
    errs=[]
    for u,v,b in LEGS[:2]:
        ground=back(q[:8],(u,b),FLOOR)
        head=project(q[:8],[(*ground[:2],h)],trial=True)[0]
        errs.extend((head-[u,v])/2.84)
    return np.r_[priors,x/1.43,(dx[:,1]-[372,375,375])/5.,
                 (tips[:,1]-vs)/4.621,((br-marks)/3.1).ravel(),errs]


def solve():
    p=least_squares(loss,START,loss='soft_l1')
    assert p.success
    q=p.x
    posts=[back(q[:8],(u,b),FLOOR)[:2] if b else back(q[:8],(u,v),q[-1])[:2]
           for u,v,b in LEGS]
    return q,np.array(posts)


def centres(v,faces,ma):
    """Locate the axes of each pair of actual diagonal members by section.

    The first two quads of each beam are its actual end caps.
    """
    from geometry import COLOR
    indices=np.where((ma==COLOR['oak'])|(ma==COLOR['teak']))[0]
    ends=v[faces[indices]].astype(float).mean(axis=1)
    delta=np.diff(ends,axis=0)
    i=np.where((delta[:,2]>4.8)&(delta[:,2]<5.29)&
               (abs(abs(delta[:,1])-2.)<.18)&(np.diff(indices)==1))[0]
    assert len(i)==32
    points=(ends[i]+ends[i+1])*.5
    assert np.allclose(points[::2],points[1::2],atol=1.e-5)
    return points[::2]


def check(model,**kwargs):
    from civic import SCHOOL
    from photogates import assess
    pose,legs=solve()
    used=[]
    other=[]
    for j,p in enumerate(BRACE):
        samples=used if j%3 else other
        samples.append(('brace_'+str(j),'teaching_lobby',
                       (WALL-.059,pose[10]-(j+.5)*pose[9],pose[11]),p))
    views=[('G10','TeachingLobby',(950,515))]
    data=assess(model,views,pose[:8],[used],[other],SCHOOL,
                features={'teaching_lobby':centres},**kwargs)
    assert max(t['snap_m'] for t in data['G10']['rows'])<.003
    assert data['G10']['other']['rms_px']<4.
    return dict(G10=data['G10'],estimated_legs_m=legs.round(4).tolist(),
                local_fit=dict(zip(P,pose.round(4).tolist())))


if __name__=='__main__':
    from photogates import command
    command(check)
