"""Fit a tilted white cap at the long bed. Evaluate the installed polygon after clipping."""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_plan import BEDS,SLOPES,grade,arcs
from hill_solve import axes,samples
from revision import read,digest,require

TABLE=HERE/'basin_readings.json'
STAMP='aa1be23ebdc66096fe2eb2f1adc49d9bb1f78446b4cdcaee128c81f5dd8ddfec'
TRAIN=(29,35,43,51,55,59,65,69,73)
U,D=BEDS[3][-3:-1]
OLD=np.r_[np.array(BEDS[3][:3]).ravel(),BEDS[3][-1],SLOPES[3]]
# Three centres and radii, height on the centre line and rise per metre north.
SHAPE=np.array([.010,98.560,1.092,1.028,101.440,.545,.188,99.505,1.310,.216,.064])
ANGLES=np.deg2rad(np.arange(360))
RAYS=np.array([np.cos(ANGLES),np.sin(ANGLES)])
DS=np.arange(94,108,2)
GS=np.array([grade(d) for d in DS])


def vertices(p):
    xy=arcs(p,count=14)
    return np.c_[xy,grade(D)+p[9]+p[10]*(xy[:,1]+D)]


def crop(r,camera):
    """Fully clip the plane polygon. Its south tip can pass very near the camera."""
    h=r*[[camera[5],camera[5],1.]]
    for a,b,c,cut in ((0,0,1,.05),(1,0,480,0),(-1,0,480,0),(0,1,270,0),(0,-1,270,0)):
        d=h@[a,b,c]-cut
        if d.min()>=0.:continue
        out=[]
        for j in range(len(d)):
            if (d[j-1]>=0)!=(d[j]>=0):
                t=d[j-1]/(d[j-1]-d[j])
                out.append(h[j-1]+t*(h[j]-h[j-1]))
            if d[j]>=0:out.append(h[j])
        require(len(out)>=3,'invisible crest')
        h=np.array(out)
    return [480.,270.]+h[:,:2]/h[:,2:]


class Survey:
    def __init__(self):
        require(digest(TABLE)==STAMP,'white crest table')
        obs=read(TABLE)['samples']
        self.C=samples()
        self.R=axes(self.C)
        frame,angle,self.w=np.array([(i,a,w) for i,row in obs for a,w in row]).T
        self.i=frame.astype(int)
        self.fit=np.isin(frame,TRAIN)
        self.n=np.stack((np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))),axis=1)
        require(len(obs)==18 and len(self.w)==607 and self.fit.sum()==350,'directions')
        # The fitted views have positive depth over all three circles. Use
        # exact conic supports here. Read back the real clipped mesh below.
        i=self.i[self.fit]
        self.a=np.einsum('ijk,ij->ik',self.R[i,:2],self.n[self.fit])
        self.b=self.R[i,2]
        self.c=self.C[i]
        self.aim=self.w[self.fit]-self.n[self.fit]@[480.,270.]

    def error(self,p,trial=False):
        h=p[:9].reshape(3,3)
        pos=np.c_[h[:,0],-h[:,1],grade(D)+p[9]+p[10]*(D-h[:,1])]
        delta=pos[None]-self.c[:,None,:3]
        u=np.einsum('ijk,ik->ij',delta,self.a)
        v=np.einsum('ijk,ik->ij',delta,self.b)
        base=np.array([[1.,0.],[0.,1.],[0.,p[10]]])
        e,f=self.a@base,self.b@base
        r=h[:,2]**2
        a=v*v-(f*f).sum(1)[:,None]*r
        b=u*v-(e*f).sum(1)[:,None]*r
        c=u*u-(e*e).sum(1)[:,None]*r
        if a.min()<=.01 or v.min()<=0.:
            # Reject out-of-view trial steps without fitting a clipped radius.
            require(trial,'cap crosses eye')
            return np.full_like(self.aim,1.e4)
        t=(b+np.sqrt(np.maximum(b*b-a*c,0)))/a
        return t.max(1)*self.c[:,5]-self.aim

    def evaluate(self,pts):
        diff=np.zeros(len(self.i))
        counts=[]
        for i in np.unique(self.i):
            k=self.i==i
            r=(pts-self.C[i,:3])@self.R[i].T
            uv=crop(r,self.C[i])
            diff[k]=(uv@self.n[k].T).max(0)-self.w[k]
            counts.append([int(i),int(k.sum()),float(np.median(np.abs(diff[k])))])
        def stats(a):
            e=abs(diff[a])
            return dict(count=len(e),median=float(np.median(e)),p90=float(np.percentile(e,90)),
                        max=float(e.max()))
        return dict(train=stats(self.fit),other=stats(~self.fit),gates=counts)


def limits(p):
    c=p[:9].reshape(3,3)
    end=c[:,1]+c[:,2]
    d=np.r_[end,c[:,1]-c[:,2]]
    z=grade(D)+p[9]+(D-d)*p[10]-np.interp(d,DS,GS)
    margin=((c[:,:2]-[U,D])@RAYS+c[:,2:]).max(0).min()
    return np.array([z.min(),z.max(),margin,end.max(),c[:,2].min(),c[:,2].max(),p[9],p[10]])


def guards(p):
    x=p[:9].reshape(3,3)
    d=np.roll(x,-1,axis=0)-x
    length=np.linalg.norm(d[:,:2],axis=1)
    phi=np.arctan2(d[:,1],d[:,0])-np.arccos(np.clip(-d[:,2]/length,-.999,.999))
    sweep=(phi-np.roll(phi,1))%(2*np.pi)
    lim=limits(p)
    low=[.129,.3,.61,100.9,.545,.8,.177,.026]
    high=[.35,.645,1.35,101.98,1.1,1.31,.31,.14]
    return np.r_[3.*(lim-np.clip(lim,low,high))/[.002,.002,.003,.006,.005,.01,.004,.003],
                 5.*np.maximum(.14-sweep,0)/.08,5.*np.maximum(sweep-3.103,0)/.05,
                 5.*np.maximum(.441-x[:,2],0)/.06]


def solve():
    s=Survey()
    def fun(x):
        t=s.error(x,trial=True)/1.16
        loss=1.16*t*np.sqrt(2./(1.+np.sqrt(1.+t*t)))
        prior=(x-OLD)/[.28,.46,.15,.42,.55,.18,.38,.38,.26,.067,.065]
        return np.r_[loss,prior,guards(x)]
    starts=[[.08,98.46,1.16,.95,101.3,.70,.04,99.7,1.2,.22,.063],
            [-.016,98.45,1.10,1.,101.27,.68,-.12,99.3,1.02,.232,.076]]
    opts=[least_squares(fun,v,max_nfev=98,x_scale='jac',ftol=.0000013) for v in starts]
    require(all(x.success and abs(x.x-SHAPE).max()<.003 for x in opts),'cap solution')
    require(all(np.isfinite(s.error(x)).all() for x in [SHAPE,*(k.x for k in opts)]),
            'final conic')
    return dict(solutions=[x.x.tolist() for x in opts],frozen=SHAPE.tolist(),
                guards=limits(SHAPE).tolist(),before=s.evaluate(vertices(OLD)),
                after=s.evaluate(vertices(SHAPE)))


if __name__=='__main__':
    print(solve())
