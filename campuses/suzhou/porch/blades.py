"""Three offset groups of brick blades either side of the Tianshu entrance.

The three shots are from a single stabilised flight at 81.0, 81.4 and
81.8 seconds. All manual image observations below refer to scaling 1920
x 1080 down to 1440 x 810. These are correlated views, not three surveys.
Only the northern return is documented here. The southern one is mirrored.
"""
import numpy as np
from scipy.optimize import least_squares

from fit import DEPTH, PIER, add_camera, project, station

# Frame number at 5 Hz, near pier crown and foot (two corners each), front
# of each inner wall (east upper, plinth and west upper), far corner, eave
# elbow, drip and the visible legs behind the front pier. Missing denotes
# a hidden front edge, never a substituted point.
DOCS=[
    (405,[(-1,-1,774,232),(1,-1,833,228),(-1,1,762,601),(1,1,820,609)],
     [(277,224,281,608,242,223),(436,246,437,576,406,245),(563,242,561,553,535,242)],
     (632,265,629,517),(626,233),(834,225),[(1,831,559),(2,838,527),(4,847,490),(6,851,464)]),
    (407,[(-1,-1,799,173),(1,-1,876,167),(-1,1,796,662),(1,1,872,669)],
     [(78,154,107,721,27,153),(337,197,352,649,296,197),(518,193,527,602,481,193)],
     (607,233,611,544),(600,180),(880,159),[]),
    (409,[(-1,-1,843,63),(1,-1,961,54),(-1,1,851,779),(1,1,966,790)],
     [None,(116,90,174,807,51,91),(427,110,461,700,376,113)],
     (568,188,585,590),(550,85),(968,39),[(1,845,641),(2,841,569),(3,838,529),(5,834,480),(6,832,466)])]
CAMERAS=['PorchF81','PorchF814','PorchF818']


def marks(col,doc,d):
    rows=[]
    def add(key,xyz,uv,sig,isfit=True):
        rows.append((key,xyz,uv,sig,isfit))
    n,face,inner,rear,corner,lip,legs=doc
    for ix,iz,x,y in face:
        add('pier%d%d'%(ix,iz),(PIER+ix*col[13],station(col)[0]-DEPTH,
            col[9]-.044 if iz==-1 else -.01),(x,y),1.9)
    for idx,x,y in legs:
        add('leg%d'%idx,(PIER+(1 if n==405 else -1)*col[13],
            station(col)[idx]-DEPTH,-.01),(x,y),2.3,idx!=2)
    add('corner',(-22.345,69.23,col[9]+.032),corner,2.75)
    add('lip',(-16.827,69.23,col[9]+.032),lip,3.75,False)
    w,stone,end,sill=d[6:]
    for j,v in enumerate(inner):
        if v is None:continue
        x,y=d[j*2:j*2+2]
        top=col[9]+.032 if j==2 else sill
        add('cap%d'%j,(x,y,top),v[:2],3.1,n!=407 or j!=1)
        add('foot%d'%j,(x,y,stone),v[2:4],2.9 if n!=409 or j!=1 else 5.,n!=407 or j!=2)
        add('west%d'%j,(x-w,y,top),v[4:],4.4,n!=409 or j!=1)
    add('rear',(d[4]+.176,end,col[9]+.032),rear[:2],2.75)
    add('base',(d[4]+.176,end,stone),rear[2:],6.,False)
    return rows


def solve(col):
    start=np.array([[-20.22,53.41,5.56,99.,-4.,640.,720.,405.,.023],
                    [-19.56,57.47,5.66,99.,-4.,640.,720.,405.,0.],
                    [-18.645,60.72,5.673,99.52,-2.29,646.,718.,389.,-.022]])
    sigma=np.array([2.5,2.,1.,7.,5.,37.,15.,17.,.061])
    # East-south corners, common blade width, stone rise, rear Y, low ceiling.
    prior=np.array([-28.84,64.12,-26.55,67.15,-24.21,69.44,.804,.531,74.148,9.075])
    err=np.array([.97,1.28,.85,.87,.115,.103,.18,.088,.195,.47])
    def loss(p):
        pose=p[:27].reshape(-1,9)
        d=p[27:]
        out=[((pose-start)/sigma).ravel(),(d-prior)/err]
        for t,doc in zip(pose,DOCS,strict=True):
            _,xyz,uv,e,k=zip(*marks(col,doc,d))
            resid=(project(t[:8],xyz,trial=True,roll=t[8])-uv)/np.array(e)[:,None]
            out.append(resid[np.array(k)].ravel())
        return np.concatenate(out)

    result=least_squares(loss,np.r_[start.ravel(),prior],loss='soft_l1')
    d=result.x[27:]
    if not result.success or not (d[0]<d[2]<d[4] and d[1]<d[3]<d[5]<d[8] and
                                  .72<d[6]<1.05 and .38<d[7]<.81 and 8.6<d[9]<9.34):
        raise ValueError(d)
    return result.x[:27].reshape(-1,9),d


def cameras(scene,col):
    poses,d=solve(col)
    for cam,doc,pose in zip(CAMERAS,DOCS,poses,strict=True):
        add_camera(scene,cam,f'F{doc[0]/5:.1f} · 天枢楼三组砖墙',(1440,810),pose)
    return d
