"""#29, hold the V125 camera fixed. See notes/swim-01.md."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import tri,apply,shaft
from geometry import GRID,read_model,rotate
from photogates import command
from aquatic_frame import VAULT,BASE,FLOOR,WATER,PIT
from stand_frame import ORIGIN,AIR
from civic import xyz
from forumfit import project
from visibility import hits


def proj(p):
    return project(AIR[:8],p,roll=AIR[8])


# Bright upper extremities (15, with the first partially obscured).
BROW=np.array([(239,33),(318,27),(397,28),(475,31),(548,34),
               (621,37),(698,40),(770,43),(843,45),(918,48),(989,50),
               (1063,53),(1139,56),(1214,58),(1286,61)])*(440/1350)+[904,530]
EAVES=np.array([(262,218),(335,222),(409,222),(482,226)])*(440/1350)+[904,530]
PICK=(1,3,4,6,7,8,10,11,12,14)


def vault(profile,c,i):
    left,step,Y,half,heel,top=c
    rise=top-heel
    r=(half**2+rise**2)/(2*rise)
    y=half*profile
    z=top-r+(r**2-y**2)**.5
    return np.column_stack((left+step*i+np.zeros_like(profile),Y+y,z))


def rim(c):
    arr=[]
    for i in range(15):
        t=vault(np.linspace(-1,1,97),c,i)
        uv=proj(t)
        n=np.argmin(uv[:,1])
        b,m,a=uv[n-1:n+2,1]
        delta=(b-a)/(a-2*m+b)/2
        arr.append(vault((n+delta)/48.-1,c,i)[0])
    return np.array(arr)


def edge(c):
    return np.vstack([vault(-1.,c,i) for i in (2,3,4,5)])


def solve():
    # South-facing lip at roughly +8 m. M2 roof and M1 centre as loose priors.
    start=np.array([-29.,4.63,-98.36,18.22,8.16,15.12])
    sigma=np.array([4.01,.17,2.95,1.41,1.34,1.85])
    def cost(c):
        a=proj(rim(c))-BROW
        b=proj(edge(c))-EAVES
        return np.r_[(c-start)/sigma,(a[list(PICK)]/[2.3,1.]).ravel(),(b[[0,2,3]]/[2.,1.61]).ravel()]
    r=least_squares(cost,start)
    assert r.success
    return r.x


def transfer(meta,read,points):
    """Use actual top-flange vertices to reconstruct a visible edge."""
    part=next(p for p in meta['parts'] if p['key']=='pool_vault')
    v,_,_,t=read(part)
    assert len(t)==1
    world=apply(v,t[0])
    origin=xyz(ORIGIN,0.,0.,0.)
    c,s=rotate(1.,0.,-GRID)
    q=(world-origin) @ np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    tops=q[np.abs(np.abs(v[:,0]/VAULT[1]-np.round(v[:,0]/VAULT[1]))*VAULT[1]-.417)<.0003]
    close=[]
    for j,(x,y,z) in enumerate(points):
        strip=tops[np.abs(tops[:,0]-x)<.42]
        a=strip[strip[:,0]<x]
        b=strip[strip[:,0]>x]
        assert len(a)==len(b)>0
        # Highest point in the image at the midline of each white cap.
        # Use the physical southern corner for the four lower observations.
        def pick(pts):
            if j<15:return pts[np.argmin(proj(pts)[:,1])]
            dist=np.linalg.norm(pts-[x,y,z],axis=1)
            return pts[np.argmin(dist)]
        close.append((pick(a)+pick(b))*.5)
    close=np.array(close)
    eye=xyz(ORIGIN,*AIR[:3])
    camera=meta['cameras']['PoolFlight']
    assert np.linalg.norm(np.subtract(camera['eye'],eye))<.001
    assert np.linalg.norm(np.subtract(camera['offset'],
              [(AIR[6]-902.-239.)/478,(AIR[7]-441.-134.5)/478]))<.00001
    assert abs(camera['lens']-AIR[5]*36/478)<.00002
    targets=[xyz(ORIGIN,*p) for p in close]
    lines=hits(meta,read,eye,targets,pad=.19)
    return close,[dict(index=i,part=t['part'],gap_m=float(t['foreground_m']))
                  for i,t in enumerate(lines) if t['blocked']]


def soundings(meta,read):
    """Expect a water surface, a real pit and no grade across the tank."""
    probes={}
    c,s=rotate(1.,0.,-GRID)
    for p in meta['parts']:
        key=p['key']
        if key not in ('ground','sample_base','pool','pool_tank','pool_water','pool_lantern'):continue
        v,f,m,t=read(p)
        assert len(t)==1
        q=apply(v,t[0])-xyz(BASE,0.,0.,0.)
        verts=q@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
        probes[key]=shaft(verts[tri(f)],(-32.,-37.,32.,19.))
        if key=='pool_lantern':
            assert verts[:,1].max()<-18.60
    base=probes['ground'] if 'ground' in probes else probes['sample_base']
    rows=[]
    for y in np.linspace(-12.423,12.449,23):
        for x in np.linspace(-24.95,24.974,49):
            assert not len(base(x,y)) and not len(probes['pool'](x,y))
            assert not len(probes['pool_lantern'](x,y))
            z=probes['pool_water'](x,y)
            assert len(z) and np.max(abs(z-WATER))<.0001
            h=probes['pool_tank'](x,y)
            assert len(h) and abs(h.max()-PIT)<.012,(x,y,h)
            rows.append(float(z.max()-h.max()))
    dry=[]
    for sign in (-1,1):
        for y in np.linspace(-15.,15.,91):
            dry.append(float(probes['pool'](sign*28.,y).max()))
        for x in np.linspace(-28.,28.,168):
            dry.append(float(probes['pool'](x,sign*15.).max()))
    assert np.max(abs(np.array(dry)-FLOOR))<.0001
    return dict(tank=len(rows),min_m=min(rows),max_m=max(rows),rim=len(dry))


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    assert np.max(np.abs(solve()-VAULT))<.0005
    p=np.vstack([rim(VAULT),edge(VAULT)])
    arr=np.vstack([BROW,EAVES])
    q,hidden=transfer(meta,read,p)
    report=dict(profile=VAULT,occluded=hidden)
    for key,samples in [('arc',p),('mesh',q)]:
        err=np.linalg.norm(proj(samples)-arr,axis=1)
        ids=np.array([i in (*PICK,15,17,18) for i in range(len(err))])
        report[key]=dict(fit_n=int(sum(ids)),held_n=int(sum(~ids)),
                         fit=float(np.mean(err[ids]**2)**.5),held=float(np.mean(err[~ids]**2)**.5),
                         error=err.round(3).tolist())
    print('vault',report,flush=True)
    assert report['mesh']['fit']<1.5 and report['mesh']['held']<2.7
    report['depth']=soundings(meta,read)
    print(report['depth'])
    return report


if __name__=='__main__':
    command(run)
