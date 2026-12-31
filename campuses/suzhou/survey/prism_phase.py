"""Measure secondary joints on the inclined curtain from licensed/local F frames.

Fit ridge frequency and phase, without exporting reference images. A weak
harmonic is not evidence that a glazing joint exists at every inferred level.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import minimize

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_section as profile
from prism_cells import BANDS
from hill_solve import samples,proj,FRAMES
from revision import read,write,digest,require,checked

USE=[20,22,23,25,27,29,30,33,35,39,42,48,53,58,64]
WIDTH=np.arange(5,11,1./32.)
HEIGHT=np.arange(201)*.005


def gather(folder):
    cv.setNumThreads(1)
    cams=samples()
    high,low=profile.ruling(WIDTH)
    points=high[:,None]+HEIGHT[None,:,None]*(low-high)[:,None]
    src=[]
    h=sha256()
    for i in range(76):
        path=folder/f'F{i:02}.jpg'
        h.update(path.read_bytes())
        if i not in USE:continue
        uv=proj(cams[[i]],points.reshape(-1,3))[0].reshape(len(WIDTH),len(HEIGHT),2)
        gray=cv.imread(str(path),0)
        r=cv.remap(gray,uv.astype('f')-.5,None,cv.INTER_CUBIC).astype(float)
        # Local dark ridges, avoiding primary seams, large dark objects,
        # strong edges and the two boundaries of each sloped glass strip.
        band=gaussian_filter1d(r,2.3,axis=1)-gaussian_filter1d(r,.54,axis=1)
        gate=(r>68)&(r<244)&(r>gaussian_filter1d(r,2.73,axis=1)-24.)
        k=np.arange(len(r))%32
        gate&=((k>2)&(k<30))[:,None]
        gate&=(HEIGHT<.862)&(HEIGHT>.062)
        src.append(np.where(gate,band.clip(-4.,7.),0))
    require(h.hexdigest()==FRAMES,'observation frames')
    return np.stack(src)


def fit(g):
    results=[]
    test=np.arange(len(g))%3==1
    pitch=[14.75,16.,18.,14.12,11.12,10.75]
    incline=[1.5,1.05,1.27,2.82,2.32,1.80]
    for j,r,d in zip(range(5,11),pitch,incline,strict=True):
        sel=(WIDTH>j+.09)&(WIDTH<j+.91)
        a=g[~test][:,sel].mean(0)
        b=g[test][:,sel].mean(0)
        t=HEIGHT[None,:]-.5
        c=WIDTH[sel,None]-j-.5
        A=np.stack(np.broadcast_arrays(t,c,c*t,.25-t*t,c*c),axis=-1).reshape(-1,5)
        def signal(x,values):
            y=np.exp(2j*np.pi*(A@x))
            return (y*values.ravel()).sum()/np.abs(values).sum()
        def score(x):
            delta=(x-[r,d,1.,1.,0])/np.array([2.5,1.1,3.,2.5,2.5])
            return -abs(signal(x,a))+.007*np.sum(delta**2)
        options=[minimize(score,[r,d,v,u,0.],method='BFGS')
                 for v in (0.,2.,-2.) for u in (0.,2.)]
        sol=min(options,key=lambda q:q.fun)
        y=signal(sol.x,a)
        z=signal(sol.x,b)
        values=np.r_[sol.x,np.angle(y)/(2*np.pi)]
        require(np.max(abs(values-BANDS[j]))<.001,'profile coefficients')
        other=np.angle(z)/(2*np.pi)
        drift=abs((other-values[-1]+.5)%1.-.5)
        print('strip',j,'test phase',round(float(drift),4),'strength',round(float(abs(z)),4),
              flush=True)
        results.append(dict(strip=j,model=values.tolist(),strength=abs(y),
                            test_phase=other,test_strength=abs(z),test_gap=drift,
                            success=bool(sol.success),iterations=int(sol.nit)))
    return checked(dict(images=FRAMES,frames=USE,held=np.array(USE)[test].tolist(),
                        script=digest(Path(__file__)),results=results))


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('images','out'):cmd.add_argument(k,type=Path)
    args=cmd.parse_args()
    doc=fit(gather(args.images))
    write(args.out,doc)
    require(read(args.out)==doc,'phase evidence')
    print('transverse',digest(args.out),flush=True)
