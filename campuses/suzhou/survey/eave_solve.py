"""Project the folded glass at fixed image abscissae in the roof flight.

All interpolations are perspective-correct. Intersections outside a
panel's span are reported missing, never clamped to the last panel.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eave_gates as obs
import eave_section as profile
from eave_section import require,original_edge,ridge
from hill_views import samples,SHA,write,digest
from hill_solve import axes,proj

HOLD=(7,18,24,32,55,72)
PRIOR=np.array([4.56,6.092,.085,.15,10.47,6.12])
SCALE=np.array([.23,.097,.035,.011,.535,.055])
BOUNDS=([4.56,6.02,.015,.14,9.65,6.024],[4.84,6.249,.13,.171,11.7,6.167])


def rows(name):
    take=getattr(obs,name)
    u=getattr(obs,name+'_X')
    ids,x,y=np.asarray(obs.APEX).T
    return np.array([(i,a,b) for i,line in take.items() for a,b in zip(u,line,strict=True)
                     if name=='SILL' or i<=18 or a>np.interp(i,ids,x)+11])


class Strips:
    """Follow a single polyline through successive vertical planes."""
    def __init__(self,cam,measure):
        self.i,self.u,self.v=measure.T
        self.p=cam[self.i]
        self.r=axes(self.p)
        self.k=(self.p[:,5,None]*self.r[:,0]-
                (self.u-480)[:,None]*self.r[:,2])

    def cut(self,points):
        delta=(points[None]-self.p[:,None,:3])
        s=np.einsum('ijk,ik->ij',delta,self.k)
        valid=(s[:,:-1]<=0.)&(s[:,1:]>=0.)
        id=np.arange(len(s))
        j=np.argmax(valid,axis=1)
        b=s[id,j]
        t=b/(b-s[id,j+1]+1.e-14)
        q=points[j]+t[:,None]*(points[j+1]-points[j])
        direction=q-self.p[:,:3]
        dep=np.einsum('ik,ik->i',direction,self.r[:,2])
        along=np.einsum('ik,ik->i',direction,self.r[:,1])
        err=270+self.p[:,5]*along/np.maximum(.5,dep)-self.v
        return err,-q[:,1],(np.any(valid,axis=1)&(dep>.5))

    def calibrate(self):
        stations=np.arange(56,134,2)
        use=~np.isin(self.i,HOLD)
        north=stations[stations>=72]
        deck=np.array([ridge.height(float(d)) for d in north])
        def loss(params):
            over=profile.sill(params,north)[:,2]-deck
            gap,_,valid=self.cut(profile.sill(params,stations))
            require(valid[use].all(),'missing sill')
            return np.r_[gap[use],3.1*(params-PRIOR)/SCALE,
                         np.minimum(over-.186,0.)/.009]
        fit=least_squares(loss,PRIOR,bounds=BOUNDS,loss='soft_l1',f_scale=3.)
        require(fit.success,'sill solve')
        return fit.x


def triangulate(cam,marks,start,scale=1.5):
    i,x,y=np.array(marks).T
    uv=np.c_[x,y]
    def miss(p):return (proj(cam[i],p[None])[:,0]-uv).ravel()
    sol=least_squares(miss,start,loss='soft_l1',f_scale=scale)
    require(sol.success,'triangulation')
    dist=np.linalg.norm(sol.fun.reshape(-1,2),axis=1)
    return dict(first=int(i[0]),last=int(i[-1]),count=len(i),
                estimate=sol.x.tolist(),errors=dist.tolist(),
                median=float(np.median(dist)),worst_frame=int(i[dist.argmax()]))


def separation(cam):
    cap=triangulate(cam,obs.APEX,[10.,-96.,17.],2.)
    low=triangulate(cam,[(i,x,y) for i,_,_,x,y in obs.BOX if x is not None],[4.,-104.,7.])
    top=triangulate(cam,[(i,x,y) for i,x,y,_,_ in obs.BOX],[4.,-104.,7.])
    return dict(apex=cap,box_top=top,box_base=low)


def measure(cam,name,prior,new):
    data=Strips(cam,rows(name))
    x,_,a=data.cut(prior)
    y,d,b=data.cut(new)
    hold=np.isin(data.i,HOLD)
    if name=='SILL':
        use=dict(fit=~hold,review=hold)
    elif name=='LOWER':
        use=dict(south=data.i<=18,reflection=data.i>18)
    else:
        use=dict(all=np.ones(len(data.i),bool))
    result={}
    for key,s in use.items():
        k=s&a&b
        def pair(v):return np.percentile(abs(v[k]),[50,90]).tolist()
        require(k.any(),'not comparable')
        row=dict(count=int(s.sum()),original=int((s&a).sum()),now=int((s&b).sum()),
                 common=int(k.sum()),before=pair(x),after=pair(y),
                 nearer=int((abs(x[k])>abs(y[k])).sum()))
        result[key]=row
        print(name,key,row,flush=True)
    return result


def run(out):
    cam=samples()
    toe=Strips(cam,rows('SILL')).calibrate()
    print('lower boundary',toe,flush=True)
    features=separation(cam)
    for k,r in features.items():
        print(k,r['estimate'],r['median'],r['worst_frame'],flush=True)
    old=profile.trace(original_edge)
    new=profile.trace()
    result={name:measure(cam,name,old[:,k],new[:,k])
            for k,name in enumerate(('SILL','LOWER','UPPER'))}
    doc=dict(results=result,triangulations=features,fit=toe.tolist(),
             parameters=profile.BASE,folds=profile.FOLDS,cameras=SHA,
             code={p.name:digest(p) for p in map(Path,(__file__,obs.__file__,profile.__file__))})
    if out:
        write(out,doc)
        print('elevation',digest(out),flush=True)
    return doc


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    cmd.add_argument('out',nargs='?',type=Path)
    run(cmd.parse_args().out)
