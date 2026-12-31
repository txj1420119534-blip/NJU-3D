"""Check the creased, curved alternative using the released observation tables.

The upper edge directly joins the standing glass in the middle bays. In
the photo sequence the wavy boundary below this edge is modelled as a
reflection of the long eave. For comparison see prism_fit, which assumes
an actual return throughout. Coordinates are in the Nanyong frame.
"""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hinge_section as built
import prism_fit as prior
from eave_solve import Strips,HOLD,rows
from hill_solve import axes,rays
from prism_fit import C,si,fi,xx,mm,usable,kd,unit,describe,cauchy
from revision import read,digest,write,require,checked

# Earlier projected solution with straight chord constraints.
WARM=np.array([
    -0.054688,0.276778,0.007046,0.203955,0.153345,-0.018947,
    0.310543,-0.089618,0.454031,-0.110714,0.432711,-0.129945,
    0.216058,-0.07715,-0.016717,0.057059,-0.092877,-0.013963,
    0.001959,-0.025543,-0.380459,-0.055286,-0.269991,0.014867,
    -0.088263,0.31574,0.26281,0.69851,-0.070034,1.191326,
    0.018262,1.259355,0.001051,0.836974,-0.016807,0.473643,
    0.05529,0.994972,-0.216258,1.273813,0.745645,1.095922,
    -0.285755,0.731505,-0.07533,0.185048,0.492829,0.022146,
    0.492488,-0.056416,-0.639032,-0.168096,2.094608,-0.136326,
    -0.247577,-0.606212,-0.618821,0.202406,0.016256,-0.405396,
    0.289674,0.348846,0.490721,0.189663,0.018535,0.036914,
    0.0363,-0.001979,-0.087812,-0.222745,-0.248226,-0.214929,
    -0.26023,-0.376839,-0.431065,-0.579,-0.443385,-0.261788,
    -0.105305,-0.024351,0.056454,0.121573,0.110559,0.037993,
    0.001306,-0.005498,
])
lower=rows('LOWER')
low=Strips(C,np.r_[lower[lower[:,0]<=18],rows('UPPER')])
use=~np.isin(low.i,HOLD)
ref=lower[lower[:,0]>=23]
eyes=C[ref[:,0],:3]
directions=rays(C,ref[:,0],ref[:,1:])
train=~np.isin(ref[:,0],HOLD)


def live(u):
    q,e,b=built.controls(u)
    return *q.T,e,b


def surf(t,h,st):
    """The station t is measured along the crest. h is zero at the sill."""
    S,U,ds,du=prior.kx(t,st[:3])
    g=U-S
    x=S+g*h[:,None]
    f=ds+(du-ds)*h[:,None]
    b=st[3]
    v=np.column_stack((b,np.zeros_like(b),np.zeros_like(b)))
    offset,rate=kd(t,v)
    factor=(4.*h*(1.-h))[:,None]
    x+=factor*offset
    f+=factor*rate
    g+=4.*(1.-2.*h)[:,None]*offset
    return x,np.cross(f,g),f,g


def limits(st):
    # Bounds for drainage, crest curvature and the gallery sill. Retain
    # the same west-side projection and root constraints as the prior.
    a,b,e,sag=st
    x,z=e[:,0,0],e[:,0,2]
    y,w=e[:,1,0],e[:,1,2]
    E=prior.built.SECTIONS
    diff=e[:,:2,::2]-E[:,:2,::2]
    e0=np.diff(e[:,:2,::2],axis=0,n=2)
    normals=np.concatenate([surf(prior.grid,h,st)[1] for h in (prior.b0,prior.b1)])
    return np.r_[(diff[:,0]/[.30,.26]).ravel(),(diff[:,1]/[1.25,1.14]).ravel(),
           (e[12,1,::2]-[10.19,19.26])/[.23,.60],
           (np.diff(diff[:,0],n=2,axis=0)/[.08,.063]).ravel(),
           (e0[:,1]/[.14,.16]).ravel(),np.maximum(13.423-w[1:22],0)/.0016,
           sag/.203,np.diff(sag,n=2)/.069,(w[3:22]-E[3:22,2,2])/.83,
           np.maximum(-.01-np.diff(y[12:24]),0.)/.043,
           np.maximum(np.diff(w[12:24])+.251,0.)/.06,
           np.maximum(10.26-y[21],0)/.032,np.maximum(10.28-y[22],0)/.043,
           np.maximum(4.562-x[5:],0)/.00048,np.maximum(x[:22]-5.493,0)/.0041,
           np.maximum(prior.h0[5:23]+.189-z[5:23],0)/.001,
           np.maximum(y-11.84,0)/.15,np.maximum(7.65-y[:19],0.)/.464,
           np.maximum(normals[:,0]+.91,0)/.092,np.maximum(.119-unit(normals)[:,2],0)/.028]


def reflected(st,head=(10.208,24.72)):
    """Displacement from a proposed long straight edge in the x,z plane.

    Use the earlier approximate edge while solving. Check the final fascia
    independently. The jagged appearance is smoothed over a half width of
    0.99 m here. The separate installed test uses the actual triangles.
    """
    e,d=eyes,directions
    lm=(5.61-e[:,0])/d[:,0]
    Q=e+d*lm[:,None]
    high=Q[:,2]-prior.profile.sill(prior.profile.BASE,-Q[:,1])[:,2]
    t=np.clip(-Q[:,1]-high*1.54,67.,128.)
    h=np.clip(high/10.6,0.,1.)
    for _ in range(6):
        x,norm,f,g=surf(t,h,st)
        a=np.stack((f,g,-d),axis=2)
        step=np.linalg.solve(a,(e+d*lm[:,None]-x)[:,:,None])[:,:,0]
        t=np.clip(t+step[:,0],66,129)
        h=np.clip(h+step[:,1],-.2,1.2)
        lm+=step[:,2]
    Q,norm,f,g=surf(t,h,st)
    delta=surf(t+.99,h,st)[0]-surf(t-.99,h,st)[0]
    nd=unit(np.cross(delta,g)/1.98)
    ray=d-2.*nd*np.sum(d*nd,axis=1)[:,None]
    miss=head-Q[:,::2]
    dx=(miss[:,0]*ray[:,2]-miss[:,1]*ray[:,0])/np.hypot(ray[:,2],ray[:,0])
    return dx,h,e+lm[:,None]*d-Q,ray[:,2]


def bars(st):
    """Project the actual sloped curve at three image rows."""
    a,b,e,sag=st
    B=kd(b[si],e[:,0])[0]
    H=kd(a[si],e[:,1])[0]
    r=axes(C[fi])
    off=kd(a[si],sag[:,None])[0][:,0]
    base=(r@(B-C[fi,:3])[:,:,None])[:,:,0]
    step=(r@(H-B)[:,:,None])[:,:,0]
    bow=off[:,None]*4*r[:,:,0]
    def where(y):
        v=(y-270.)/C[fi,5]
        def fn(A):return A[:,1]-v*A[:,2]
        c,s,f=map(fn,(base,step,bow))
        t=np.clip(-c/s,-.12,1.12)
        for _ in range(6):
            t-=(c+s*t+f*t*(1.-t))/(s+f*(1.-2.*t))
        P=base+step*t[:,None]+bow*(t*(1.-t))[:,None]
        return 480.+P[:,0]*C[fi,5]/np.maximum(.05,P[:,2])
    dev=np.stack([where(y)-xx-mm*(y-262.) for y in (230.,262.,308.)],axis=-1)
    return dev/np.hypot(1.,mm[:,None])


def scatter(st):
    w=prior.old.copy()
    w[3:]=st[2]
    lower,d,ok=low.cut(w[:,1])
    se,ds,visible=prior.sill.cut(w[:,0])
    return np.where(ok,lower,61.),np.where(visible,se,61.)


def residual(u):
    st=live(u)
    dx,t,h=prior.project(st)
    q,r,n,w,G,s,y,e=prior.reflect(st)
    lo,b=scatter(st)
    wx,wh,we,wr=reflected(st)
    return np.r_[limits(st),1.67*cauchy(wx[train]/1.17),wx[train]/1.63,
         (we[train]/.17).ravel(),np.maximum(0.,wh[train]-1.)/.026,
         np.maximum(0.,.136-wr[train])/.009,1.52*cauchy(dx[prior.T0]/.152),
         lo[use]/3.25,3.83*cauchy(lo[use]/2.35),
         b[prior.take]/3.82,2.21*cauchy(b[prior.take]/3.05),
         (bars(st)[usable]/2.36).ravel(),u[50:57]/.72,u[57:64]/.54,u[:50]/4.85,
         np.maximum(.88-np.diff(st[0]),0)/.14,np.maximum(.81-np.diff(st[1]),0)/.14,
         (1.1*G[prior.training]/[.39,.38,.34]).ravel(),(e/.11).ravel()]


def check(out):
    with patch.object(prior,'surf',surf):
        sol=least_squares(residual,WARM,diff_step=.000043,x_scale='jac',ftol=.000005,max_nfev=75)
        q,e,b=built.controls(sol.x)
        delta=[np.max(abs(a-p)) for a,p in ((q,built.PAIRS),(e[:,:2],built.SECTIONS[:,:2]),
                                           (b,built.BEND))]
        print('convergence',sol.message,sol.cost,sol.nfev,delta,flush=True)
        require(sol.success and max(delta)<.005,'crest controls')
        st=live(built.CONTROL)
        x,y=scatter(st)
        dx=prior.project(st)[0]
        v,gap,j,up=reflected(st,(built.CAP_X,built.CAP_Z))
        require(np.max(abs(j))<.00001 and np.min(up)>0. and
                np.min(gap)>0. and np.max(gap)<1.,'intersection')
        measures=dict(combined_px=describe(x,use),sill_px=describe(y,prior.take),
                      upper_px=describe(x[low.i>18],use[low.i>18]),
                      direct_px=describe(x[low.i<=18],use[low.i<=18]),
                      bar_px=describe(bars(st),usable),cross_m=describe(dx,prior.T0),
                      cap_m=describe(v,train))
        for k,item in measures.items():print('estimate',k,item,flush=True)
        doc=checked(dict(source=digest(prior.TABLE),solver=digest(Path(__file__)),
                         profile=digest(Path(built.__file__)),maximum_change_m=delta,
                         cost=sol.cost,iterations=sol.nfev,statistics=measures))
        write(out,doc)
        require(read(out)==doc,'fit readback')
        print('fit',digest(out),flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    check(**vars(parser.parse_args()))
