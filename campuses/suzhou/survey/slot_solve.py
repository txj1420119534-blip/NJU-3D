"""Recover the oblique edge of the planted roof and the wall setback.

No source pixels are needed. The comparison with the old run concerns
the upper edge at the same image columns, not post-for-post alignment.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slot_gates as gates
from hill_views import samples,require,write,digest,SHA
from hill_plan import ridge
from hill_solve import rays
from stair_measure import proj
from eave_solve import Strips

SEED=[-9.49,111.09,6.467,.464,2.094,.316,.25]
SCALE=[.125,.14,.05,.07,.12,.023,.175]
PARAM=[-9.382123,111.193183,6.464791,.489415,2.063207,.310009,.277074]


def metrics(e):
    a=np.abs(e)
    return dict(count=len(e),mae=float(a.mean()),worst=float(a.max()),
                p90=float(np.percentile(a,90.)),bias=float(e.mean()))


def corner(c,rows):
    t=np.asarray(rows)
    i=t[:,0].astype(int)
    uv=t[:,1:]
    v=rays(c,i,uv)
    m=np.eye(3)-v[:,:,None]*v[:,None,:]
    seed=np.linalg.solve(m.sum(0),np.einsum('nij,nj->i',m,c[i,:3]))
    def diff(p):return (proj(c[i],p[None])[:,0]-uv).ravel()
    r=least_squares(diff,seed,loss='soft_l1',f_scale=1.4)
    require(r.success,'intersection')
    err=np.linalg.norm(r.fun.reshape(-1,2),axis=1)
    return dict(position=r.x.tolist(),radial_px=metrics(err))


def design(a,idx):
    x,d,z,u,v,w,r=a
    s=np.where(idx<0,0.,idx+r)
    return np.column_stack((x+u*s,-d+s*v,z+w*s))


def marks(group):
    return np.array([(i,n+j,x,round(gates.LINE[i][0]-x*gates.LINE[i][1]))
                     for i,(n,*row) in group.items() for j,x in enumerate(row)])


def horizontal(c,a,posts):
    i,j,x,y=posts.T
    p=proj(c[i],design(a,j))
    h=np.arange(len(posts))
    return p[h,h,0]-x


def old():
    d=np.arange(126,61,-2)
    return np.c_[[ridge.west(u)+.22 for u in d],-d,[ridge.height(u)+1.2065 for u in d]]


def solve(out):
    c=samples()
    first=marks(gates.PRIMARY)
    second=marks(gates.ADDITIONAL)
    require(len(first)==34 and len(second)==30 and
            not gates.PRIMARY.keys()&gates.ADDITIONAL.keys(),'post counts')
    strips=Strips(c,first[:,[0,2,3]])
    lead=np.array(gates.TIP)
    idx=lead[:,0].astype(int)
    def joint(a):
        p=design(a,np.arange(-1,16))
        h=proj(c[idx],p[:1])[:,0]-lead[:,1:]
        e,d,ok=strips.cut(p)
        require(ok.all(),'ascending rail')
        return np.r_[1.45*h.ravel(),horizontal(c,a,first),e,(a-SEED)/SCALE]
    fit=least_squares(joint,SEED,loss='soft_l1',f_scale=2.)
    require(fit.success and np.allclose(fit.x,PARAM,atol=.00001,rtol=0.),'calibration')
    trial=design(PARAM,np.arange(-1,16))
    position=corner(c,gates.TIP)
    edge=corner(c,gates.EDGE)
    gap=float(np.linalg.norm(np.subtract(position['position'],edge['position'])))
    header=corner(c,gates.FLAP)
    require(abs(gap-4.46)<.02 and abs(edge['position'][0]-header['position'][0])<.12,
            'corner cross-check')
    rows={}
    for k,r in [('fit',first),('post_review',second)]:
        h=horizontal(c,PARAM,r)
        g=Strips(c,r[:,[0,2,3]])
        a,u,before=g.cut(old())
        b,v,after=g.cut(trial)
        # Beyond d=90 we have a transverse return. Confine the line
        # score to columns crossing the finite sloping part of the model.
        mask=before&after&(v>=90.)&(v<=PARAM[1])
        require(mask.sum()>=17,'outside verification range')
        j=int(np.argmax(abs(h)))
        rows[k]=dict(horizontal=metrics(h),worst=r[j].tolist(),previous=metrics(a[mask]),
                     revised=metrics(b[mask]),excluded=r[~mask].tolist())
        print(k,rows[k],flush=True)
    delta=proj(c[idx],trial[:1])[:,0]-lead[:,1:]
    receipt=dict(poses=SHA,solution=fit.x.tolist(),built=PARAM,estimated_span=gap,
                 independent=dict(tip=position,wall=edge,hinge=header),post_origin=trial[1].tolist(),
                 fitted_corner_px=[metrics(e) for e in delta.T],posts=rows,
                 code={p.name:digest(p) for p in (Path(__file__),Path(gates.__file__))})
    write(out,receipt)
    print('west',receipt['independent'],digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    solve(**vars(cli.parse_args()))
