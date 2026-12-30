"""Two rows of tips against V125, near the D-wing courtyard."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from scipy.optimize import least_squares
from geometry import read_model
from threefit import rot
from courtfit import image
from stand_frame import AIR,ORIGIN
from clubfit import stats
from photogates import command
from pufit import hidden

from three_frame import PARAM
from math import pi
# V125 x=3334, y=1234, native width 354 -> 576.
SHAPE=np.array([[233.,205.],[234.,216.],[184.,249.],[275.,247.],[195.,231.],[268.,230.]])
START=np.array([150.47,131.7,9.31,8.61,4.559,5.054,3.264,7.144])
def eaves(q):
 x,y,h,peak,r,z,b,k=q
 angle=np.arctan2(y-116.85,x-130.)
 target=[(x,y,h),(x,y,peak)]
 for radius,top in [(r,z),(b,k)]:
  p=[(x+radius*np.cos(angle+(i+.5)*pi/3),y+radius*np.sin(angle+(i+.5)*pi/3),top) for i in range(6)]
  u=image(AIR,rot(p,PARAM))[:,0]
  target.extend([p[u.argmin()],p[u.argmax()]])
 return target
def water(q):return (image(AIR,rot(eaves(q),PARAM))-[3334.,1234.])*576/354
def fit_lake():
 def cost(q):
  return np.r_[(water(q)-SHAPE).ravel()/3.46,
               (q-START)/[2.011,5.34,.54,.51,.38,.4,.46,.39],(q[2]-q[3]-.721)/.151]
 return least_squares(cost,START).x.round(6)


def run(model,out=None,tool=None,spp=4):
    from lize_pavilion import PAVILION,ANGLE
    q=fit_lake()
    assert np.allclose(PAVILION,q,atol=.000002,rtol=0)
    meta,read=read_model(model)
    p=next(p for p in meta['parts'] if p['key']=='lakeside')
    v,f,m,t=read(p)
    a,b=np.cos(ANGLE),np.sin(ANGLE)
    world=np.c_[v[:,:2]@np.array([[a,b],[-b,a]])+q[:2],v[:,2]]
    targets=eaves(q)
    matched=[]
    for j,pt in enumerate(targets):
        if not j:
            ring=v[np.abs(v[:,2]-q[2])<.001]
            assert len(ring)>=14
            matched.append([*(ring.mean(axis=0)[:2]+q[:2]),float(ring[:,2].mean())])
        elif j==1:
            ring=v[np.abs(v[:,2]-q[3])<.001]
            assert len(ring)>=6
            ring=np.unique(ring,axis=0)
            matched.append([*q[:2],float(ring[:,2].mean())])
        else:matched.append(world[np.argmin(np.linalg.norm(world-pt,axis=1))])
    err=np.linalg.norm(np.subtract(matched,targets),axis=1)
    original=rot(matched,PARAM)
    pix=image(AIR,original)-[3334.,1234.]-SHAPE*354./576.
    blocked=hidden(meta,read,'ThirdFlightD',AIR,ORIGIN,(2861.,1255.,931.,523.6875),original)
    out=dict(shape=q.tolist(),nearest=err.tolist(),frame=stats(pix),occlusion=blocked)
    print('V125 double eaves',out['frame'],err.max(),blocked,flush=True)
    assert max(err)<.0001 and out['frame']['rms']<1.8
    return out


if __name__=='__main__':
    command(run)
