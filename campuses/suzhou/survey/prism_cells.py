"""Raked glass and its transverse glazing bars in the local metre frame.

The long seams join different stations on the toe and the upper fold.
Transverse seams are contours in each strip. Keep them in 3D so they
occlude the glass and the short recessed fins can be seen from inside.
"""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_section as profile
from eave_mesh import inset,translated
from revision import require

# (frequency, slope, skew, quadratic in depth and in width, phase).
# Only 5 through 10 use high-frequency readings from the moving camera.
# All other bays, especially the tapered southern return, are estimates.
BANDS=np.array([
    [7,.24,0,0,0,.5],[8,.54,.72,.05,0,.49],[10,.69,.67,.26,0,.48],
    [12,.98,.57,.48,-.1,.37],[13.4,1.22,.28,.68,-.28,.21],
    [14.6,1.578,.139,.777,-.436,.134],
    [15.312,1.363,1.914,1.740,.252,-.408],
    [17.497,1.619,2.182,2.502,.687,.270],
    [15.050,1.799,-4.298,.147,-.208,-.300],
    [11.232,1.365,-2.573,-.886,-.003,.148],
    [10.35,1.921,-.332,2.057,-.288,-.417],
    [10,1.62,-.53,1.18,-.16,-.22],[9,1.31,-.54,.44,-.17,-.25],
    [8,1.04,-.75,.21,-.04,.32],[7,.93,-.72,.21,-.02,.21],
    [6,.71,-.92,.13,0,.19],[4,.54,-1.,.09,0,.37],[3,.29,-.7,0,0,.24]])
LEVELS=np.arange(-14.,15.)


def phase(j,c,v):
    a,b,d,e,f,p=BANDS[j]
    return (a+d*c)*(v-.5)+b*c+e*v*(1.-v)+f*c*c-p


def seam(j,c):
    """Invert the monotone phase with a stable quadratic root."""
    a,b,d,e,f,p=BANDS[j]
    den=a+d*c+e
    require(np.min(den)>0 and np.min(den-2.*e)>0,'stripe direction')
    start=phase(j,c,0.)
    gap=np.clip(LEVELS-start,0.,phase(j,c,1.)-start)
    t=2.*gap/(den+np.sqrt(np.maximum(0.,den**2-4.*e*gap)))
    return np.where(t<.00041,0.,np.where(t>.99959,1.,t))


def coordinates(j,stations):
    """Cut every rebate bend and every full seam meeting the boundary."""
    z=stations[(j<=stations)&(stations<=j+1)]
    xs=list(z)
    for u,v in zip(z,z[1:]):
        xs.extend(np.linspace(u,v,int(np.ceil((v-u)*4.))+1)[1:-1])
    for h in (0.,1.):
        a,b,d,e,f,p=BANDS[j]
        for k in LEVELS:
            for q in np.roots([f,b+d*(h-.5),phase(j,0.,h)-k]):
                if abs(q.imag)>1.e-11 or abs(q.real)>=.5:continue
                x=j+.5+q.real
                if min(abs(x-y) for y in xs)>.006:xs.append(x)
    s=np.array(sorted(xs))
    hi,lo=profile.ruling(s)
    v=seam(j,s[:,None]-j-.5)
    require((np.diff(v,axis=1)>=0.).all() and (v[:,0]==0.).all() and
            (v[:,-1]==1.).all() and min(np.diff(s))>.00001,'closed strip')
    grid=hi[:,None]+(lo-hi)[:,None]*v[:,:,None]
    return s,grid,v


def fins(frame,j,a,b,h,i):
    # A continuous short rail behind each seam. Keep the outside aluminium
    # facing independent of the internal purlin.
    x,y=inset(a,.191),inset(b,.191)
    frame.beam('iron',x,y,.05,.094)
    if 2<=j<=10 and h>.091 and h<.86:
        ledge=np.array([.042,-.061,-.167 if (i+j)%2 else -.243])
        t,u=x+ledge,y+ledge
        frame.poly('alum',[x,y,u,t])
        frame.beam('steel',t,u,.037,.044)


def build(glass,frame):
    s,hi,lo=profile.slices()
    heads,toes=profile.ruling(profile.BAYS)
    require(len(BANDS)==len(heads)-1,'bar table')
    for head,toe in zip(heads,toes,strict=True):
        frame.beam('alum',head,toe,.071,.092)
        frame.beam('anodized',inset(head,.192),inset(toe,.192),.112,.203)
    for x,y in zip(hi,hi[1:]):
        frame.beam('steel',x,y,.083,.109)
    for x,y in zip(lo,lo[1:]):
        frame.beam('steel',x,y,.031,.036)
    rows=[]
    lengths=[]
    counts=[0,0]
    strips=[]
    for j in range(len(BANDS)):
        u,grid,v=coordinates(j,s)
        first=len(rows)
        for idx,(g,G,l,r) in enumerate(zip(grid,grid[1:],v,v[1:])):
            for k in np.flatnonzero((np.diff(l)>0.)|(np.diff(r)>0.)):
                x,y=g[k:k+2]
                w,z=G[k:k+2]
                points=[x]
                if l[k+1]>l[k]:points.append(y)
                if r[k+1]>r[k]:points.append(z)
                points.append(w)
                require(len(points) in (3,4),'clipped pane')
                rows.append((len(glass.mat),j,0,int(LEVELS[k])))
                counts[len(points)-3]+=1
                glass.poly('veilglass',points)
                if max(l[k],r[k])==0.:continue
                centre=(l[k]+r[k])*.5
                lengths.append(float(np.linalg.norm(x-w)))
                frame.beam('steel',x,w,.019,.026)
                fins(frame,j,x,w,centre,k)
        strips.append(dict(number=j,columns=u.tolist(),panes=len(rows)-first))
    require(min(lengths)>.002 and min(counts)>0,'short bar')
    return rows,dict(strips=strips,majors=len(heads),clipped=counts[0],
                     quads=counts[1],runs=len(lengths),length_m=sum(lengths),
                     shortest_m=min(lengths),coefficients=BANDS.tolist())
