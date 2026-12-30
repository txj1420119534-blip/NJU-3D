"""Independent readings of the street ends in 1-02 and 2-07. See notes/xingzhi.md."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plaza as p
import octagon as o
import xingzhi as x
from platform_fit import backproject,camera_matrix,project

# 1-02 front, 4864 face, crop at (1536,2376).
CORE=(896.,56.,2432.)
SILL=[(87,68),(132,65),(204,63),(252,64)]
TOE=[(87,100),(132,99),(204,101),(252,102)]
OTHER=[(1671,110),(1726,111),(1784,114),(1854,114)]
# 2-07 floor, 4224 face, 33% window with no offset.
UPPER=(696.96,)*3
RIM=[(353,181),(419,188),(478,196),(536,203),(594,211),(653,219),(711,227)]
STOP=(715,203)
# Same aerial face, (512,2560) at 53%. Two kerb returns, pole and
# a likely bay edge. Foliage conceals most of the far side of the road.
LOWER=(848.,-237.44,1119.36)
CURB=[(795,343),(786,444),(766,570)]
OUTER=[(773,8)]
LINE=[(743,442),(713,796)]


def yard():
    def sample(row,v,z):
        uv=backproject(p.YARD,"front",CORE,row,1,v)
        f=camera_matrix(p.YARD,"front",CORE)
        xy=project(f,np.column_stack((uv[:,:2],np.full(len(uv),z))))
        e=xy-np.array(row)
        return dict(mean_local_z=float(uv[:,2].mean()),rms_px=float(np.sqrt((e**2).sum(1).mean())),
                    height_difference_m=float(z-uv[:,2].mean()))
    return dict(toe=sample(TOE,p.UNDERPASS.lo,p.YARD_DECK),
                top=sample(SILL,p.UNDERPASS.hi,p.UNDERPASS.z2),
                north=sample(OTHER,p.REAR+.518,p.YARD_DECK))


def floor(points,camera,z):return backproject(o.AIR,"floor",camera,points,2,z)


def report():
    tests=[]
    for level in (-3.4,-2.7,-2.,-1.3):
        q=floor([*RIM,STOP],UPPER,level)
        diffs=np.diff(q[:,:2],axis=0)
        pitch=np.linalg.norm(diffs[:-1],axis=1)
        tests.append(dict(z=level,corners=q[:,:2].round(4).tolist(),
                          typical=float(np.median(pitch)),width=float(np.linalg.norm(diffs[-1]))))
    def solve(points):
        z=np.zeros(len(points))
        for _ in range(12):
            q=floor(points,LOWER,z[:,None])
            u,v=p.local(q[:,0],q[:,1])
            z=np.interp(u,x.STA,x.ROAD)
        return np.array([u,v,z]).T.round(4).tolist()
    return dict(yard=yard(),bays=tests,curb=solve(CURB),outer=solve(OUTER),line=solve(LINE))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    a=ap.parse_args()
    data=report()
    with a.out.open("x") as f:json.dump(data,f,indent=2)
    print(data["yard"])
    print(data["bays"][1])
    print(data["curb"],data["line"])
