"""V274. Independent samples of the south goal's sagging rear upper hem."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from geometry import GRID,read_model,rotate
from photogates import command
from stand_frame import ORIGIN
from civic import xyz
from goal_frame import HEM
from goal import ACROSS
from twofit import GROUND,pitch,DX
from scipy.optimize import least_squares
# 1808 x 632 crop, view at width 850.
A=np.array([(111.,88.),(149.,98.),(183.,105.),(224.,112.),(273.,117.),
          (332.,121.),(385.,123.),(440.,123.),(488.,119.),(531.,116.),
          (576.,111.),(621.,105.),(667.,97.),(701.,92.)])
TEST=[1,4,7,9,12]
def crop(pts):
    return (pitch(GROUND,pts)*3840./1177-[712.,840.])*850./1808
def curve(c,x):
    d,a,b,k=c
    z=b+a*np.cosh((x-k)/a)-a
    return np.column_stack([DX+x,x*0.-52.42-d,z])
def resid(c):
    screen=crop(curve(c,np.linspace(3.645,-3.645,129)))
    return np.interp(A[:,0],screen[:,0],screen[:,1])-A[:,1]
def adjust():
    base=np.array([1.85,16.41,1.62,0.])
    scale=np.array([.28,4.7,.13,.46])
    def cost(c):
        return np.r_[(c-base)/scale,np.delete(resid(c),TEST)/1.45]
    return least_squares(cost,base).x


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    c=adjust()
    assert max(abs(c-HEM))<1.e-5
    part=next(p for p in meta['parts'] if p['key']=='west_net_s')
    v,f,m,t=read(part)
    mask=m==next(i for i,color in enumerate(meta['materials']) if color[0]=='net_hem')
    idx=np.unique(f[mask])
    assert len(idx)==ACROSS*8
    mids=apply(v[idx],t[0]).reshape(-1,2,4,3).mean(2)
    assert abs(mids[:-1,1]-mids[1:,0]).max()<.0002
    pts=np.vstack([mids[:,0],mids[-1,1]])
    C,S=rotate(1.,0.,-GRID)
    local=(pts-xyz(ORIGIN,0.,0.,0.))@np.array([[C,S,0.],[-S,C,0.],[0.,0.,1.]])
    pix=crop(local[::-1])
    assert np.all(np.diff(pix[:,0])>0) and pix[0,0]<A[0,0] and pix[-1,0]>A[-1,0]
    v=np.interp(A[:,0],pix[:,0],pix[:,1])-A[:,1]
    fit=np.delete(v,TEST)
    report=dict(cord=HEM,raw_n=len(A),fit_n=len(fit),held_n=len(TEST),
                fit=float(np.mean(fit**2)**.5),held=float(np.mean(v[TEST]**2)**.5),
                min_m=float(pts[:,2].min()),max_m=float(pts[:,2].max()),
                residual_v=v.round(3).tolist())
    print('football',report)
    assert report['fit']<1.36 and report['held']<.91
    return report


if __name__=='__main__':
    command(run)
