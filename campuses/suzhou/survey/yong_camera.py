"""Local control of the three south walls on the river bend.

Use the previous map centres, widths, heights and angles. The first six
controls are coping corners. The last is near foliage at the foot of C.
Both cameras are estimates from F. Do not replace the published Ren poses.
"""
from math import radians
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from ren import YONG,rotate
from revision import require

DATA={
    52:([(161,364),(449,385),(520,390),(741,401),(796,403),(1001,406),(791,621)],
        [39.,-22.,31.,113.,-5.,969.,0.]),
    53:([(154,359),(457,367),(533,368),(771,373),(828,373),(1056,374),(823,609)],
        [33.357,3.138,42.536,114.806,-10.301,848.3,0.])}
MID=(960.,540.)


def xyz(k,u,v):
    """u east along facade from west edge, v down from roof, in metres."""
    _,x,y,w,d,ang,_,_,h=YONG[k]
    a,b=rotate(u-w/2,-d/2,radians(ang))
    return x+a,y+b,h-v


def controls():
    return [xyz(k,u,0.) for k in range(3) for u in (0.,YONG[k][3])]+[xyz(2,0.,45.34-4.58)]


def screen(q,pts):
    return project([*q[:6],*MID],pts,roll=radians(q[6]))


def solve(i):
    pixels,prior=DATA[i]
    src=controls()
    def residual(q):
        return np.r_[((screen(q,src)-pixels)/5).ravel(),(q-prior)/[8.,10.,5.,7.,3.,80.,2.]]
    fit=least_squares(residual,prior,loss='soft_l1')
    require(fit.success,'camera fit')
    q=fit.x
    diff=screen(q,src)-pixels
    return q,dict(marks=pixels,pose=q.round(6).tolist(),delta_px=diff.round(4).tolist(),
                  rms_px=round(float(np.sqrt((diff*diff).sum(1).mean())),4))


def plane(q,i,k):
    """Pin both ends of the parapet. Retain the fitted variation of depth."""
    # Compose the homography explicitly. The last column contains the ray
    # from camera to west corner. The first two follow the wall axes.
    az,el,roll=map(radians,(q[3],q[4],q[6]))
    f,u,v=q[5],*MID
    c,s=np.cos,np.sin
    look=np.array([c(az)*c(el),s(az)*c(el),s(el)])
    right=np.array([s(az),-c(az),0.])
    up=np.cross(right,look)
    a,b=right*c(roll)+up*s(roll),up*c(roll)-right*s(roll)
    basis=np.array([a*f+look*u,-b*f+look*v,look])
    p=np.array(xyz(k,0.,0.))
    H=basis@np.array([xyz(k,1.,0.)-p,xyz(k,0.,1.)-p,p-q[:3]]).T
    w=YONG[k][3]
    west,east=np.array(DATA[i][0][k*2:k*2+2])
    ends=np.array([[0.,0.],[w,0.]])
    require(np.allclose(transform(H,ends),screen(q,[p,xyz(k,w,0.)])),'projection')
    H[:2,2]=west*H[2,2]
    H[:2,0]=(east*(H[2,2]+H[2,0]*w)-H[:2,2])/w
    require(np.allclose(transform(H,ends),[west,east]),'wall controls')
    return H


def transform(H,uv):
    pts=np.atleast_2d(uv)
    img=np.c_[pts,np.ones(len(pts))]@H.T
    require((img[:,2]>0).all(),'wall depth')
    return img[:,:2]/img[:,2,None]
