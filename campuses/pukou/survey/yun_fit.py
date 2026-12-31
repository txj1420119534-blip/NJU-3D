"""Photogrammetric estimates for the four roofs north of Yun Lake.

Fit roof ends and selected attic piers in six cameras. Keep 3-11 out of
the entire solution. Two local transfers accommodate the eastern series
and the dining series, without moving those landmarks elsewhere. The 3-04
camera has a weak extra longitudinal correction because its unknown range
controls the front elevation scale. Offsets, including raw errors, remain
visible in the report. The roof-location prior comes from yun_bands.py.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import project,camera_matrix
import yun
from yun import VIEWS,place

POSES=yun.stations()
# Roof ridge (E/W), lower front fascia (e/w).
_=None
PICKS={
    "26E":((258,396),(894,227),(1101,386),(845,287),(900,44),(1047,81),_),
    "26W":((222,236),(483,199),(615,241),(514,275),(514,40),_,_),
    "26e":((183,436),(825,282),(1075,425),(842,314),(895,75),(1044,156),_),
    "26w":((148,272),(414,245),(590,271),(510,301),(498,69),_,_),
    "27E":((214,222),(420,195),(548,221),(461,266),(450,38),_,_),
    "27W":((185,101),(30,171),(203,112),(160,260),(48,42),_,_),
    "27e":((150,254),(351,244),(522,251),(456,294),(442,65),_,_),
    "27w":((117,136),_,(173,141),(153,285),(31,71),_,_),
    "28E":((800,426),(1258,166),(1272,325),(848,266),(903,27),(1062,120),(930,172)),
    "28W":((688,262),(884,141),(785,194),(534,254),(557,24),_,(857,135)),
    "28e":((710,468),(1206,211),(1243,362),_,_,_,(822,225)),
    "28w":((608,300),(822,183),(762,225),_,_,_,_),
    "29E":((671,240),(822,138),(718,176),(488,249),(505,23),_,(831,135)),
    "29W":((588,108),(471,119),(367,84),(201,239),(145,26),_,(798,108)),
    "29e":((606,274),(768,178),(697,207),(486,273),_,_,_),
    "29w":((536,145),(408,154),(341,109),_,_,_,_),
}


# The bottom line is obscured by trees.
def rig(i,rotation=None,offset=None):
    pose=np.array(POSES[i])
    if rotation is not None:pose[3:]+=rotation
    if offset is not None:pose[:2]+=offset*[1.,-1.]
    _,face,w,x,y,s,*rest=VIEWS[i]
    return pose,face,np.array([w*.5-x,w*.5-y,w*.5])*s


def point(q,name):
    i=int(name[:2])
    k=name[2:]
    l=q[3]
    ridge,south,drop=q[7:10]
    t=0. if k in "Ee" else -l
    v=0. if k.isupper() else -south
    return (*place(q,i,t,v),ridge if k.isupper() else ridge-drop)


# GRID, two station-pair transfers in local metres, longitudinal
# correction, first pier, repeat, setback. Camera angles in degrees.
PRIOR=[-659.8,157.77,-.4,50.,58.6,39.,.2,25.12,6.356,3.615,.0,.0,.0,.0,.0,8.45,15.34,.1]
SCALE=[2.55,2.88,1.5,3.,3.,3.,1.6,1.52,1.18,1.02,5.27,5.27,5.27,5.27,11.4,.78,.83,.43]
DELTA=np.array([[.126,.107,.14],[.116,.103,.106],[.124,.128,.092],
                [.391,.439,.338],[.515,1.128,.317],[.436,.759,.438]])
HOLD=((0,"27W"),(0,"28w"),(1,"26e"),(1,"29E"),(2,"26W"),(2,"29w"),
      (3,"28W"),(3,"27w"),(4,"26W"),(4,"28E"),(5,"28E"))
SIGMA=(4.9,3.52,2.45,4.45,4.61,4.31,8.98)


# Middle pier on the lower edge of a pair of attic windows. Columns
# ordered east to west. The eastern and western buildings are mirrored.
MULLIONS={
 (1,26):((752,274),(626,265),(506,254)),
 (1,27):((265,237),(145,226),(31,220)),
 (1,28):((1145,208),(1023,201),(910,194)),
 (1,29):((688,173),(576,166),(466,159)),
 (2,26):((983,398),(827,344),(685,301)),
 (2,27):((435,224),(323,190),(216,159)),
 (2,29):((608,183),(500,151),(394,123)),
 (3,26):((788,312),(683,309),(582,304)),
 (3,27):((385,291),(282,288),(204,285)),
 (4,26):((829,75),(709,74),(588,73)),
 (4,27):((340,69),(204,71),(86,74)),
 (5,26):((856,156),(515,159),(184,162)),
}
SKIP=((1,26,0),(1,27,1),(1,28,2),(2,26,2),(2,27,0),(2,29,1),
      (3,26,0),(3,27,2),(4,26,1),(4,27,2),(5,26,2))


def front(q,i,j):
    u=q[15]+j*q[16] if i%2==0 else q[3]-q[15]-(2-j)*q[16]
    return (*place(q,i,-u,-q[8]+q[17]),q[7]-q[9])

def correction(i,q):
    offset=q[10:12] if i<3 else q[12:14] if i<6 else None
    if i==5:offset=offset+[0.,q[14]]
    return rig(i,q[18:].reshape(-1,3)[i] if i<6 else None,offset)


def build(q,details=False,adjust=True):
    rest=np.array(q[18:]).reshape(-1,3)
    diff=list((q[:18]-np.array(PRIOR))/SCALE)
    diff.extend((rest/DELTA).ravel())
    batches=[]
    for i in range(len(POSES)):
        m=camera_matrix(*(correction(i,q) if adjust else rig(i)))
        keys=[n for n,p in PICKS.items() if p[i]]
        data=np.array([PICKS[k][i] for k in keys])
        pts=np.array([point(q,k) for k in keys])
        error=project(m,pts)-data
        take=np.array([i<6 and (i,k) not in HOLD for k in keys])
        for (view,num),data in MULLIONS.items():
            if view!=i:continue
            extra=project(m,[front(q,num,j) for j in range(3)])-data
            error=np.vstack([error,extra])
            take=np.r_[take,[(view,num,j) not in SKIP for j in range(3)]]
            keys+=["c"+str(num)+str(j) for j in range(3)]
        diff.extend((error[take]/SIGMA[i]).ravel())
        batches.append((keys,error,take))
    return batches if details else np.array(diff)


def fit():
    result=least_squares(build,np.r_[PRIOR,np.zeros(18)],loss="soft_l1",f_scale=1.24,x_scale="jac")
    if not result.success:raise ValueError(result.message)
    return result.x


def stats(d):
    if not len(d):return dict(n=0)
    return dict(n=len(d),rms_px=round(float(np.mean(d*d)**.5),4),
                peak_px=round(float(abs(d).max()),4))


def verify(q):
    frozen=np.r_[yun.GRID,yun.DELTA,yun.DORMERS,np.ravel(yun.ROTATIONS)]
    np.testing.assert_allclose(q,frozen,rtol=0.,atol=.00015)
    for i,pose in enumerate(POSES):
        np.testing.assert_allclose(correction(i,q)[0],yun.corrected(i,pose),rtol=0.,atol=.00015)
    for num in yun.NUMBERS:
        for j in range(3):
            ref=(*yun.world(num,yun.window(num,j),-yun.SOUTH+yun.RECESS),yun.EAVE)
            np.testing.assert_allclose(front(q,num,j),ref,rtol=0.,atol=.0004)


def solve():
    q=fit()
    verify(q)
    raw=build(q,True,False)
    fitted=build(q,True)
    columns=[]
    for i,(keys,error,keep) in enumerate(fitted):
        columns.append(dict(view=VIEWS[i][0],name=yun.NAMES[i],
                            raw=stats(raw[i][1]),fit=stats(error[keep]),hold=stats(error[~keep]),
                            residuals={k:[bool(a),*y.round(4).tolist()] for k,a,y in zip(keys,keep,error)}))
    return dict(working_m=q[:18].round(7).tolist(),corrections_deg=q[18:].reshape(6,3).round(7).tolist(),
                columns=columns,fit=stats(np.vstack([e[keep] for _,e,keep in fitted])),
                hold=stats(np.vstack([e[~keep] for _,e,keep in fitted])))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument("--bands",type=Path,help="Check the location prior against 25 satellite windows")
    opt=ap.parse_args()
    result=solve()
    if opt.bands:
        b=json.loads(opt.bands.read_bytes())
        if len(b["scenes"])!=25 or b["cells"]!=104:raise ValueError("Band series")
        np.testing.assert_allclose(PRIOR[:2],b["stack"][:2],rtol=0.,atol=.005)
        result["spacing_minus_spectral_m"]=round(yun.SPACING-b["stack"][5],5)
    print(result["fit"],result["hold"])
    for row in result["columns"]:print(row["view"],row["raw"],row["fit"],row["hold"])
    dump(opt.output,result)
