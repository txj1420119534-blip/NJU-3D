"""Smooth the garden reflection by fitting local relief inside the glass.

No photo is used as a texture. Heights and points at the head and sill
remain fixed. The added 30 coefficients are reconstruction parameters,
not a measured sag or a claim about the glazing system.
"""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hinge_section as profile
from revision import checked,require,digest,read,write

T=np.arange(76.,96.,2.)
H=np.array([.125,.274,.420])
DT,DH=1.68,.128
A,B=[x.ravel() for x in np.meshgrid(T,H)]
U=np.array([
    0.003590,0.018635,0.015870,0.019581,0.001399,
    0.000359,0.029456,-0.010075,0.000074,0.002767,
    0.011059,-0.001704,-0.008514,0.006402,0.000412,
    0.005427,0.017095,0.016382,0.004616,-0.005124,
    -0.009579,-0.058185,-0.039997,0.006528,0.004163,
    0.010073,-0.007629,-0.006493,0.000796,0.001281])
BASE=profile.surface


def basis(t,h):
    """Value and both analytic derivatives. h grows from the toe upwards."""
    dx=t[:,None]-A
    dy=h[:,None]-B
    w=(h*(1.-h))[:,None]
    wp=(1.-2.*h)[:,None]
    a=np.exp(-.5*((dx/DT)**2+(dy/DH)**2))/(B*(1.-B))
    return w*a,-w*dx*a/DT**2,(wp-w*dy/DH**2)*a


def surface(s,v):
    p=BASE(s,v)
    hi=profile.ruling(s)[0]
    t,h=np.broadcast_arrays(-hi[:,1,None],1.-v)
    x=basis(t.ravel(),h.ravel())[0]@U
    dx=x.reshape(t.shape)
    dx[(t<=66.)|(t>=130.)]=0.
    p[:,:,0]+=dx
    return p


def relief():
    return dict(stations=T.tolist(),fractions=H.tolist(),width=[DT,DH],
                dx_m=U.reshape(len(H),len(T)).tolist(),provisional=True)


def solve(out):
    import hinge_fit as fit
    from hinge_fit import prior
    from scipy.optimize import least_squares

    start=fit.live(profile.CONTROL)

    def surf(t,h,st):
        x,_,d,g=fit.surf(t,h,st)
        for p,a in zip((x,d,g),basis(t,h),strict=True):p[:,0]+=a@st[4]
        return x,np.cross(d,g),d,g

    def objective(u):
        state=(*start,u)
        *_,gap,s,h,e=prior.reflect(state)
        miss,m,l=prior.project(state)
        a=u.reshape(len(H),len(T))
        dx,dt,dh=basis(m[prior.T0],l[prior.T0])
        # The line-surface closure is a geometric constraint on every
        # bearing. Only 16 of the 29 crown targets contribute a distance.
        return np.r_[u/.091,np.diff(a,axis=1).ravel()/.105,np.diff(a,axis=0).ravel()/.117,
            (gap[prior.training]/.271).ravel(),(e/.05).ravel(),miss[prior.T0]/.36,
            dt@u/.047,dh@u/.31,dx@u/.091]

    with patch.object(prior,'surf',surf):
        sol=least_squares(objective,np.zeros(len(A)),x_scale='jac',ftol=.000015,max_nfev=36)
        delta=float(np.max(abs(sol.x-U)))
        require(sol.success and delta<.0002,('relief controls',delta))
        state=(*start,U)
        dx,m,l=prior.project(state)
        *_,gap,s,h,e=prior.reflect(state)
        miss=np.linalg.norm(gap,axis=1)
        require(np.max(abs(e))<.00001 and h.min()>0. and h.max()<1.,'ray-surface closure')
    g,y=np.meshgrid(np.arange(66.,130.,.2),np.arange(0.,1.001,.01))
    bound=[float(abs(b@U).max()) for b in basis(g.ravel(),y.ravel())]
    # Cross-check the analytic and sampled versions at off-grid fractions.
    b=np.linspace(0.,18.,257)
    v=np.linspace(0.,1.,37)[None,:]
    p=surface(b,v)
    require(np.array_equal(p[:,[0,-1]],BASE(b,v)[:,[0,-1]]),'ends moved')
    t,a=np.broadcast_arrays(-p[:,0,1,None],1.-v)
    x,n,d,g=surf(t.ravel(),a.ravel(),state)
    error=float(np.max(abs(p-x.reshape(p.shape))))
    require(error<1.e-7 and bound[0]<.09 and bound[1]<.04,'surface consistency')
    stats=dict(controls=relief(),maximum_m=delta,iterations=int(sol.nfev),cost=float(sol.cost),
        sampled_max_dx_dt_dh=bound,check_m=error,rays_m=float(np.max(abs(e))),
        x_m=prior.describe(dx,prior.T0),crown_m=prior.describe(miss,prior.training),
        script=digest(Path(__file__)),prior=digest(Path(prior.__file__)),
        input=digest(Path(fit.__file__)),surface=digest(Path(profile.__file__)))
    doc=checked(stats)
    write(out,doc)
    require(read(out)==doc,'relief proof')
    print('fit',digest(out),doc['crown_m'],bound,flush=True)


def phase(frames,out):
    import hinge_phase
    with patch.object(profile,'surface',surface):
        doc=hinge_phase.fit(hinge_phase.gather(frames))
    doc['focus']=digest(Path(__file__))
    write(out,doc)
    require(read(out)==doc,'phase readback')
    print('phase',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    sub.add_parser('solve').add_argument('out',type=Path)
    cmd=sub.add_parser('phase')
    for k in ('frames','out'):cmd.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    (solve if args.pop('mode')=='solve' else phase)(**args)
