"""Nanyong, west end of the south elevation.

The four plan footprints are for the enclosed rooms. Estimate the separate
screen from two views, with the portico camera solutions frozen. Manual
measurements only. Coordinates are in the local architectural frame.
"""
import sys
import numpy as np
from scipy.optimize import least_squares
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from field_frame import VIEWS
from photogates import assess,command
from geometry import read_model,wing
from visibility import hits

# Western lip on plan, in x and d. The last two rows use known alignments
# from the link study. Edges facing the field are visibly oblique on M2.
PLAN={'A29':[(-67.4,110.76),(-67.4,131.13)],
      'A30':[(-66.6,110.63),(-66.6,130.67)],
      'A28':[(-67.1,110.3),(-67.4,133.0)],
      'M2':[(-66.4,112.4),(-66.4,133.75)]}
# West and east ends, top, outer edge of short return, two visible seams.
PRIOR=np.array([-68.1,133.25,-51.46,130.26,23.94,128.37,14.53,7.46])
WEIGHT=np.array([3.14,1.98,.63,.98,.457,1.32,.947,.94])


def marks(p,i):
    x,d,X,D,h,r,a,b=p
    def add(k,point,u,v,weight,used):
        if i:
            # (430,642)..(1749,1446) at 888 by 541, then half-frame scale
            u=215+u*1319/1776
            v=321+v*804/1082
        return (k,'mountain_screen',point,[round(u,3),round(v,3)],weight,used)
    def at(k,q,front,other,s=3.5,fit=True):
        return add(k,q,*(other if i else front),s,fit)
    return [at('outer',(x,-d,h),(98.4,398.1),(137.4,194.1)),
            at('inner',(X,-D,h),(252.1,405.3),(368.9,178.5)),
            at('return',(X,-r,h),(260.1,409.2),(389.6,183.4),3.91,bool(i)),
            at('upper',(x,-d,a),(98.4,447.3),(137.7,289.4),3.61,not i),
            at('lower',(x,-d,b),(98.4,485.8),(137.7,390.4),4.33,not i)]


def solve():
    def err(p):
        out=[(p-PRIOR)/WEIGHT]
        for i,(_,_,_,camera) in enumerate(VIEWS):
            for row in marks(p,i):
                if row[-1]:out.append((project(camera,[row[2]])[0]-row[3])/row[4])
        return np.concatenate(out)
    res=least_squares(err,PRIOR)
    assert res.success
    return res.x.round(5)


def profile(model):
    """Use the first visible edge in a horizontal section of the projection.

    Targets on the beam centre line can be hidden by its own flange. Check
    the outside silhouette at other image rows, retaining the original
    occlusion result. These readings test the same corner repeatedly.
    """
    data,read=read_model(model)
    mesh=next(p for p in data['parts'] if p['key']=='mountain_screen')
    v,f,c,t=read(mesh)
    v=v.astype(float)
    opaque=np.array([m[-1]!='clear' for m in data['materials']])
    edges=f[opaque[c]]
    e=np.vstack([edges[:,[k,(k+1)%4]] for k in range(4)])
    samples=[[(424.,98.2),(437.,98.4),(459.,98.3),(473.,98.5)],
             [(321+y*804/1082,215+u*1319/1776) for y,u in
              [(215.,137.3),(248.,137.6),(265.,137.9),(309.,138.1)]]]
    report={}
    for (name,key,_,pose),rows in zip(VIEWS,samples,strict=True):
        uv=project(pose,v)
        pts=[]
        probes=[]
        for y,x in rows:
            A,B=uv[e[:,0]],uv[e[:,1]]
            idx=np.flatnonzero((np.minimum(A[:,1],B[:,1])<y)&(np.maximum(A[:,1],B[:,1])>=y))
            a,b=A[idx],B[idx]
            u=a[:,0]+(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1])
            L,R=v[e[idx[u.argmin()]]]
            from scipy.optimize import brentq
            p=brentq(lambda h:project(pose,[L+h*(R-L)])[0,1]-y,0.,1.)
            X,Y,Z=L+p*(R-L)
            pts.append((*wing(X,Y),Z))
            probes.append(dict(y=round(y,2),marked=round(x,2),
                               u=round(u.min(),3),dx_px=round(u.min()-x,3)))
        for probe,hit in zip(probes,hits(data,read,data['cameras'][key]['eye'],pts,pad=.012)):
            probe['sight']=hit
        dx=[item['dx_px'] for item in probes if not item['sight']['blocked']]
        report[name]=dict(rows=probes,visible=len(dx),horizontal_rms_px=round(
            float(np.sqrt(np.mean(np.square(dx)))),3) if dx else None)
    return report


def run(model,out=None,tool=None,spp=4):
    from southwest import SCREEN
    import slopefit
    first=solve()
    p=slopefit.geometry(slopefit.solve()[1])
    assert np.max(np.abs(p-SCREEN))<.00001
    def choose(fitted):
        return [[q for q in marks(p,i) if q[-1]==fitted] for i in (0,1)]
    cams=np.ravel([v[-1] for v in VIEWS])
    views=assess(model,VIEWS,cams,choose(True),choose(False),None,
                 pad=.21,out=out,tool=tool,spp=spp)
    # Preserve the original grouping to compare like-for-like. The second
    # stage also uses both V127 seams, so 'other' there is no longer blind.
    return dict(plan=PLAN,original=first.tolist(),geometry=p.tolist(),views=views,
                profiles=profile(model),reused_by_slopefit={'V127':['upper','lower']})


if __name__=='__main__':command(run)
