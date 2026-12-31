"""Estimate a ruled screen from F. Do not use image colour as a building texture.

The old camera solution stays fixed. Features on reflective glazing may come
from the image behind it. Treat the triangulated x values as a robust, weak
constraint. Fit the two halves of the expansion fold in separate steps.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_section as built
from eave_solve import HOLD,profile,samples,proj,Strips,rows,measure
from hill_solve import axes,rays
from revision import read,digest,write,require,checked

TABLE=HERE/'prism_readings.json'
require(digest(TABLE)=='f33c492eff09a340c90cdf42288cb3260984f4badf181355829d719240755d90',
           'glass measurements')
C=samples()
# Centroids of the modelled crowns in wing coordinates. The first index is
# not used, to retain the garden bed numbers. Pixel positions are estimated
# centres of the corresponding reflected foliage, not surveyed ground points.
tree=np.array([[.31899,-63.59989,17.08869],[3.06298,-71.50295,17.23427],[.08235,-82.22857,16.16825],[.63959,-98.59443,12.62980]])
marks=[[],
       [(15,607,278),(20,615,278),(25,622,277),(30,635,272),(35,640,272),
        (40,644,272),(45,647,270),(50,653,274),(55,658,275),(60,661,275)],
       [(22,665,291),(25,674,290),(30,692,295),(35,707,294),(40,719,297),
        (45,727,298),(50,735,297),(55,749,298),(60,764,300),(65,779,301),
        (70,797,303),(75,815,306)],
       [(28,790,322),(29,810,322),(30,832,323),(31,851,325),(32,864,324),
        (34,885,324),(35,902,322)]]
P=np.array([[u,v,w,j] for j,collection in enumerate(marks) for u,v,w in collection])
F,U,V,J=P.T
eyes=C[F,:3]
dirn=rays(C,F,P[:,1:3])
Y=tree[J]
D=np.array(read(TABLE)['observations'])
sel=(D[:,6]>4.12)&(D[:,6]<11.6)&(-D[:,7]>81)&(-D[:,7]<112.9)
T=D[sel,:]
M=T[:,6:9]
T0=~np.isin(T[:,0],[20,47])
MD=-M[:,1]
S=profile.sill(profile.BASE,MD)
training=~np.isin(F,[25,35,45,55,65,75,29,31])
old=profile.trace()
require(D.shape==(199,14) and len(T)==179 and len(F)==29,'control counts')

# Initial values, at each prominent seam. Positive d is south.
topv=np.array([66,70,74,77,80,82,84.4,87.64,90.,94,98,102,106,110,114,118,122,126,130])
botv=np.array([66,75,84,90,94,98,102,106,110,112,114,116,118,120,122,124,126,128,130])
# Cover the fixed folds by subdividing the ruled spans per row.
E=old[3:].copy()
require(np.all(-E[:,0,1]==np.arange(66,131,2)),'station data')


def kd(d,a):
    idx=np.maximum(0,np.minimum(len(a)-2,((d-66.)*.5).astype(int)))
    t=(d-66)*.5-idx
    x=a[idx]
    y=a[idx+1]
    return x+(y-x)*t[:,None],(y-x)*.5


def kx(t,st):
    a,b,A=st
    xx=np.minimum(np.maximum(0,np.searchsorted(a,t)-1),len(b)-2)
    k=(b[xx+1]-b[xx])/(a[xx+1]-a[xx])
    low=b[xx]+k*(t-a[xx])
    S,dS=kd(low,A[:,0]);U,dU=kd(t,A[:,1])
    return S,U,dS*k[:,None],dU


def surf(t,h,st):
    S,U,ds,du=kx(t,st)
    g=U-S
    x=S+g*h[:,None]
    f=ds+(du-ds)*h[:,None]
    norm=np.cross(f,g)
    return x,norm,f,g


def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)


def project(st):
    """Invert the y,z projection in the local tangent frame."""
    t=np.clip(MD-(M[:,2]-S[:,2])*1.64,67,128)
    h=np.clip((M[:,2]-S[:,2])/11.2,0,1)
    for _ in range(6):
        x,norm,f,g=surf(t,h,st)
        gap=M-x
        t=np.clip(t+(g[:,2]*gap[:,1]-g[:,1]*gap[:,2])/np.minimum(norm[:,0],-1.),66,129)
        h=np.clip(h+(f[:,1]*gap[:,2]-f[:,2]*gap[:,1])/np.minimum(norm[:,0],-1.),-.25,1.14)
    x,norm,f,g=surf(t,h,st)
    return (M-x)[:,0],t,h


def reflect(st):
    """Refine the first intersection with the ruled surface, then reflect."""
    lm=(5.61-eyes[:,0])/dirn[:,0]
    Q=eyes+dirn*lm[:,None]
    t=np.clip(-Q[:,1]-(Q[:,2]-profile.sill(profile.BASE,-Q[:,1])[:,2])*1.54,67.,128.)
    h=np.clip((Q[:,2]-profile.sill(profile.BASE,-Q[:,1])[:,2])/10.6,0.,1.)
    for _ in range(6):
        x,norm,f,g=surf(t,h,st)
        a=np.stack((f,g,-dirn),axis=2)
        step=np.linalg.solve(a,(eyes+dirn*lm[:,None]-x)[:,:,None])[:,:,0]
        t=np.clip(t+step[:,0],66,129)
        h=np.clip(h+step[:,1],-.2,1.2)
        lm+=step[:,2]
    Q,norm,f,g=surf(t,h,st)
    nd=unit(norm)
    ray=dirn-2.*nd*np.sum(dirn*nd,axis=1)[:,None]
    wish=unit(Y-Q)
    gap=(Y-Q)-np.sum((Y-Q)*ray,axis=1)[:,None]*ray
    return Q,ray,nd,wish,gap,t,h,(eyes+dirn*lm[:,None]-Q)

# Line ID, frame, x at y=262 and dx/dy. The virtual intercept may be
# outside the frame. Use two samples of each line's normal distance.
obs=np.array([
        [7,22,633,.26],[9,22,709,.78],[10,22,770,1.19],[11,22,875,1.90],[12,22,1080,3.3],
        [8,25,696,.706],[9,25,762,1.16],[10,25,868,1.92],[11,25,1085,3.37],
        [7,29,694,.76],[8,29,787,1.37],[9,29,935,2.345],
        [6,35,687,.65],[7,35,768,1.14],[8,35,962,2.56],
        [7,40,801,1.45],[7,47,875,1.94],[6,55,782,1.32],[7,55,1007,2.85],[6,65,870,1.95]])
si,fi=obs[:,:2].astype(int).T
xx,mm=obs[:,2:].T


def linear(st):
    a,b,e=st
    B=kd(b[si],e[:,0])[0];H=kd(a[si],e[:,1])[0]
    r=axes(C[fi])
    u=np.stack((B-C[fi,:3],H-C[fi,:3]),axis=1)@r.swapaxes(1,2)
    peak=u[:,:,:2]*C[fi,None,5:6]/np.maximum(.05,u[:,:,2:])+[480.,270.]
    delta=peak[:,1]-peak[:,0]
    az=delta[:,0]/np.where(np.abs(delta[:,1])>.0001,delta[:,1],-.0001)
    start=peak[:,1,0]+az*(262.-peak[:,1,1])
    # Point-to-line distances at y=230 and 308.
    dev=(start-xx)[:,None]+(az-mm)[:,None]*[-32.,46.]
    return dev/np.hypot(1.,az[:,None]),start,az
usable=~np.isin(fi,[25,35,47,65])


def cauchy(a):return np.sqrt(np.log1p(a*a)+1e-15)*np.sign(a)
# Variables in the 2m section frames.
low=Strips(C,rows('LOWER'));sill=Strips(C,rows('SILL'))
use=~np.isin(low.i,HOLD);take=~np.isin(sill.i,HOLD)
k0=np.array([66,74,78,82,86,90,94,98,102,106,110,114,120,130])
k1=np.array([66,72,76,80,84,88,90,94,98,102,106,110,114,120,130])
stations=-E[:,0,1]


def weights(k):return CubicSpline(k,np.eye(len(k)),bc_type='natural')(stations)[:,1:-1]
W0=weights(k0)
W1=weights(k1)


def live(u):
    """Move the knots, keeping the north end and southern landing fixed."""
    v=u[:-14].reshape(-1,2)
    e=E.copy()
    e[:,0,::2]+=W0@v[:W0.shape[1]]
    e[:,1,::2]+=W1@v[W0.shape[1]:]
    a=topv.copy();b=botv.astype(float)
    a[6:13]+=u[-14:-7]
    b[6:13]+=u[-7:]
    return a,b,e


def scatter(st):
    a,b,e=st
    w=old.copy()
    w[3:]=e
    lowerr,d,ok=low.cut(w[:,1])
    se,ds,visible=sill.cut(w[:,0])
    return np.where(ok,lowerr,61.),np.where(visible,se,61.)
grid=np.arange(74.05,119.99,.5)
b0=np.full_like(grid,.003)
b1=np.full_like(grid,.997)
h0=np.array([profile.ridge.height(d) for d in stations])
shape=2*(W0.shape[1]+W1.shape[1])+14



def penalty(st):
    a,b,e=st
    x,z=e[:,0,0],e[:,0,2]
    y,w=e[:,1,0],e[:,1,2]
    diff=e[:,:2,::2]-E[:,:2,::2]
    e0=np.diff(e[:,:2,::2],axis=0,n=2)
    q=surf(grid,b0,st)[1]
    r=surf(grid,b1,st)[1]
    normals=np.concatenate((q,r))
    return np.r_[(diff[:,0]/[.38,.29]).ravel(),(diff[:,1]/[1.25,.66]).ravel(),
          (diff[12,1]/[.215,.103]),(np.diff(diff[:,0],n=2,axis=0)/[.066,.05]).ravel(),
          (e0[:,1]/[.264,.41]).ravel(),
          np.maximum(e[:,1,2]-e[:,2,2]+.184,0)/.0016,
          np.maximum(4.562-x[5:],0)/.00048,np.maximum(x[:22]-5.493,0)/.0041,np.maximum(h0[5:23]+.189-z[5:23],0)/.001,
          np.maximum(y-11.45,0)/.15,np.maximum(7.65-y[:19],0.)/.464,
          np.maximum(normals[:,0]+.91,0)/.092,np.maximum(.119-unit(normals)[:,2],0)/.028]


def residual(u):
    st=live(u)
    dx,t,h=project(st)
    q,r,n,w,G,s,y,e=reflect(st)
    lo,b=scatter(st)
    return np.r_[penalty(st),1.52*cauchy(dx[T0]/.152),
        lo[use]/2.95,2.14*cauchy(lo[use]/2.73),b[take]/3.82,2.21*cauchy(b[take]/3.05),
        (linear(st)[0][usable]/3.12).ravel(),u[-14:-7]/.72,u[-7:]/.54,
        np.maximum(.88-np.diff(st[0]),0)/.14,np.maximum(.81-np.diff(st[1]),0)/.14,(G[training]/[.51,.52,.47]).ravel(),(e/.11).ravel()]

# Earlier constrained estimate used as the warm start. A new solve must
# reproduce the released controls, not overwrite a previous mesh packet.
START=np.array([
    -0.011898,0.247844,0.042778,0.215637,0.182485,0.039204,0.407022,-0.067577,
    0.570859,-0.12703,0.505578,-0.140909,0.29125,-0.097162,0.083944,-0.024183,
    -0.005455,-0.034067,-0.026629,-0.015185,-0.345404,-0.009778,-0.345357,0.036025,
    -0.338161,-0.036533,-0.762282,-0.068703,-1.268195,0.113993,-1.047204,0.168569,
    -0.77545,0.137958,-0.58662,0.064347,-0.175498,-0.035984,0.518959,-0.07674,
    0.304099,-0.206479,-0.315241,-0.158713,0.013016,-0.138808,0.145013,0.022418,
    0.149959,-0.014123,0.25988,0.515552,0.083577,0.265341,-0.192255,0.360389,
    0.315527,0.285457,0.123983,0.244592,0.230913,0.136748,0.200392,0.123767,
])

UP=Strips(C,rows('UPPER'))
SUPPORT=~np.isin(UP.i,HOLD)


def higher(e):
    w=old.copy()
    # Keep the old upper profile as the prior, regardless of which packet
    # holds the rounded first solution. Solve only after installing its toe and head.
    w[3:,:2]=e[:,:2]
    def vary(x):
        v=w.copy()
        v[4:25,2,0]+=x[:21]
        v[4:25,2,2]+=x[21:]
        return v
    def loss(x):
        v=vary(x)
        xx=v[:,2,0]
        zz=v[:,2,2]
        gap,_,valid=UP.cut(v[:,2])
        require(valid[SUPPORT].all(),'upper visibility')
        dz=zz-v[:,1,2]
        dx=v[:,1,0]-xx
        return np.r_[x[:21]/.41,x[21:]/.288,
             np.diff(xx,n=2)/.086,np.diff(zz-old[:,2,2],n=2)/.118,
             np.maximum(.078-dx[3:],0)/.00044,np.maximum(.212-dz[3:],0)/.00023,
             np.maximum(.06+13.343-zz[:22],0)/.0018,np.maximum(zz-19.50,0)/.002,
             (gap[SUPPORT]/3.87),cauchy(gap[SUPPORT]/2.42)*2]
    initial=np.r_[np.minimum(w[4:25,1,0]-.078-w[4:25,2,0],0),
                  np.maximum(w[4:25,1,2]+.212-w[4:25,2,2],0)]
    opt=least_squares(loss,initial,x_scale='jac',max_nfev=95,ftol=.000001)
    return opt,vary(opt.x)


def describe(x,mask):
    def pair(k):
        w=abs(x[k].ravel())
        return dict(count=len(w),median=float(np.median(w)),p90=float(np.percentile(w,90)))
    return dict(fit=pair(mask),other=pair(~mask))


def solve():
    require(START.shape==(shape,),'start')
    out=least_squares(residual,START,x_scale='jac',ftol=.000017,max_nfev=65)
    installed=(*built.PAIRS.T,built.SECTIONS)
    first,second,e=live(out.x)
    require(out.success and np.max(abs(built.PAIRS-np.c_[first,second]))<.005 and
            np.max(abs(e[:,:2]-built.SECTIONS[:,:2]))<.005,'ruling solve')
    # Follow the actual rounded stations for the successive upper return.
    opt,sol=higher(built.SECTIONS)
    now=old.copy()
    now[3:]=built.SECTIONS
    require(opt.success and np.max(abs(sol-now))<.001,'upper solve')
    up=[]
    for tab in (old,now):
        x,_,valid=UP.cut(tab[:,2])
        require(valid.all(),'upper gates')
        up.append(describe(x,SUPPORT))
    gap,t,h=project(installed)
    q,r,n,w,g,s,y,err=reflect(installed)
    require(np.linalg.norm(err,axis=1).max()<.001 and y.min()>0. and y.max()<1.,'reflections')
    ends=linear(installed)[0]
    print('lower and upper costs',out.cost,opt.cost,flush=True)
    print('control errors',describe(ends,usable),up,flush=True)
    return dict(seed=START.tolist(),final=out.x.tolist(),upper=opt.x.tolist(),
                cost=[float(out.cost),float(opt.cost)],
                crown_m=describe(np.linalg.norm(g,axis=1),training),
                x_m=describe(gap,T0),interior_x_samples=int(((h>=0.)&(h<=1.)).sum()),
                seams_px=describe(ends,usable),upper_px=up,
                lower_px=measure(C,'LOWER',old[:,1],now[:,1]),
                sill_px=measure(C,'SILL',old[:,0],now[:,0]))


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    cmd.add_argument('out',type=Path)
    path=cmd.parse_args().out
    doc=checked(dict(table=digest(TABLE),fit=solve(),code=digest(Path(__file__)),
                     profile=digest(Path(built.__file__))))
    write(path,doc)
    require(read(path)==doc,'fit readback')
    print('fit',digest(path),flush=True)
