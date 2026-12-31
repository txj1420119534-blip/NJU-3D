"""Fold between the standing curtain and the folded roof next to the garden.

Use local metres. Interpolate between real rebate stations. The 22 extra
east-west offsets at mid-span are provisional controls of a continuous
envelope, not panel fabrication data or elastic deflections.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicSpline

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_section as before
from prism_section import STATIONS,BAYS,SOURCE,original,require

X,Z=10.19,13.343
HEAD=24.062
LEAN=.012
CAP_X,CAP_Z=10.228,24.883
# Direction, repetition interval, intercept on the line z=Z.
LONG=(1.142523,2.711344,1.194557)
SHORT=(-1.162412,2.530832,-.745611)
TOE=(66,74,78,82,86,90,94,98,102,106,110,114,120,130)
KNEE=(66,72,76,80,84,88,90,94,98,102,106,110,114,120,130)
ANCHORS=np.array([
    (66,66),(70,75),(74,84),(77,90),(80,94),(82,98),
    (84.4,102),(87.64,106),(90.,110),(94,112),(98,114),(102,116),(106,118),
    (110,120),(114,122),(118,124),(122,126),(126,128),(130,130.)])

# (dx,dz) at the internal knots of TOE, then KNEE. Last two groups are
# seven station increments per side and 22 offsets at d=70..112.
CONTROL=np.array([
    -0.050823,0.279744,0.020298,0.199629,0.179825,-0.028916,
    0.33171,-0.089602,0.453998,-0.112367,0.405097,-0.125426,
    0.198853,-0.065866,-0.02026,0.052427,-0.043768,-0.055098,
    0.001961,-0.052354,-0.354835,-0.062285,-0.253197,0.013545,
    -0.087518,0.382832,0.263724,0.820092,-0.07085,1.329115,
    0.018822,1.301271,0.017067,0.704402,-0.016649,0.403876,
    0.054249,1.000698,-0.199395,1.272564,0.739828,1.096687,
    -0.290248,0.729586,-0.075709,0.187331,0.493481,0.022005,
    0.485835,-0.055099,
    -0.914707,0.281166,1.829454,0.411652,-0.179299,-0.639143,-0.841178,
    0.620671,0.379014,0.280598,0.472877,0.427251,0.46859,0.177317,
    0.013201,0.027156,0.027915,-0.001555,-0.074279,-0.199837,
    -0.240133,-0.235742,-0.327159,-0.455476,-0.464535,-0.58994,
    -0.453488,-0.271474,-0.117726,-0.039686,0.039188,0.103334,
    0.09338,0.026093,-0.004401,-0.007143,
])


def plane(h):
    return X+LEAN*(h-Z)


def controls(a):
    """Return both directrices, the sections and curvature amplitudes."""
    e=SOURCE.copy()
    curves=a[:50].reshape((-1,2))
    for j,k,offset in ((0,TOE,curves[:12]),(1,KNEE,curves[12:])):
        w=CubicSpline(k,np.eye(len(k)),bc_type='natural')(STATIONS)[:,1:-1]
        e[:,j,::2]+=w@offset
    # The fold meets the plane directly in the centre. It tapers to a
    # crank at the southern bridge and to the existing northern facade.
    gain=np.interp(STATIONS,[66,68,70,72,104,106,108,110],
                   [0.,.18,.60,1.,1.,.61,.14,0.])
    e[:,1,0]+=gain*(plane(e[:,1,2])-e[:,1,0])
    e[[0,-1]]=SOURCE[[0,-1]]
    q=ANCHORS.copy()
    q[6:13]+=a[50:64].reshape(2,7).T
    return q,e,np.r_[0.,0.,a[64:],np.zeros(9)]


def make():
    q,e,bend=controls(CONTROL)
    e[3:20,2]=e[3:20,1]
    for j,rise in [(1,.45),(2,.22),(20,.21),(21,.28)]:
        z=e[j,1,2]+rise
        e[j,2,::2]=[plane(z),z]
    e[:,3,::2]=[plane(HEAD),HEAD]
    gap=e[:,2,2]-e[:,1,2]
    require(np.all((gap==0.)|(gap>.17)) and np.count_nonzero(gap)==16 and
            np.all(e[:,2,2]>=Z) and np.all(e[:,1,2]-e[:,0,2]>.06) and
            (np.diff(q,axis=0)>.6).all() and np.isfinite(e).all(),'fold')
    return q,e,bend


PAIRS,SECTIONS,BEND=make()


def section(d,h):
    if d<66 or (d>=110 and d%2!=0):
        return original.section(d,h)
    require(66<=d<=130 and d%2==0,'fold extent')
    return [tuple(p) for p in SECTIONS[int((d-66)/2)]]


def ruling(s):
    return before.ruling(s,SECTIONS,PAIRS)


def slices():
    values=[BAYS]
    for p in PAIRS.T:
        values.append(np.interp(STATIONS,p,BAYS))
    s=np.unique(np.round(np.concatenate(values),12))
    hi,lo=ruling(s)
    for j,v in enumerate((lo,hi)):
        miss=np.linalg.norm(v[:,None]-SECTIONS[None,:,j],axis=2)
        require(miss.min(0).max()<1.e-7,'lost section')
    return s,hi,lo


def surface(s,v):
    """Rows across an inclined strip. v=0 at the head, v=1 at the toe."""
    hi,lo=ruling(s)
    result=hi[:,None,:]+v[:,:,None]*(lo-hi)[:,None,:]
    b=np.interp(-hi[:,1],STATIONS,BEND)
    result[:,:,0]+=4.*v*(1.-v)*b[:,None]
    return result
