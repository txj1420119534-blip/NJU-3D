"""Apartment window outlines, fourth and fifth buildings.

The four camera crops share the two poses used to align all eleven
roofs. Points are in cropped pixels. No source photographs are needed.
"""
import argparse
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
from frame import dump
import gables as g

# Entries read left to right across the two projections in the east
# unit. Rows start at the lowest floor. Blanks are occluded.
# 2_f side 8448, crop origin 4288,6084.
sill=[
 [(225,781),(398,802),None,(645,834)],
 [(226,650),(401,672),(472,683),(648,704)],
 [(226,526),(401,548),(472,556),(649,577)],
 [(229,401),(402,420),(473,430),(650,452)],
 [(230,278),(403,297),(474,307),(650,324)]]
top=[
 [(225,710),(398,730),(471,740),(647,764)],
 [(226,585),(399,604),(471,616),(648,637)],
 [(227,461),(401,481),(472,490),(649,511)],
 [(228,336),(402,355),(473,364),(650,384)],
 [(230,196),(403,214),(474,222),(651,244)]]
# 2-08_l side 8448, crop origin 6256,6734.
side=[
 [None, (185,1540),None,None],
 [(91,949),(185,1280),None,None],
 [(92,721),(185,1014),(234,1144),(352,1496)],
 [(91,488),(185,746),(234,860),(352,1190)],
 [(92,256),(188,483),(233,582),(353,896)]]
# 2-08_f side 8448, crop 376,6364 at 74%, and 2_f side 8448,
# crop 4485,5632 at 125%.
a5=[
 [None,None,None,None],
 [(199,922),(383,960),None,None],
 [(200,747),(384,788),(467,805),(668,848)],
 [(199,574),(385,610),(468,629),(666,666)],
 [(194,402),(382,433),(467,451),(662,488)],
 [(195,225),(381,251),(465,264),(660,304)]]
b5=[
 [None,None,None,None],[None,None,None,None],[None,None,None,None],
 [(202,469),(372,483),(442,493),(611,505)],
 [(204,342),(373,357),(442,366),(614,380)],
 [(204,223),(374,235),(446,244),(612,256)]]

def camera(pose,face,x,y,scale=1.):
    return camera_matrix(pose,face,((4224-x)*scale,(4224-y)*scale,4224*scale))


H=camera(g.HILLTOP,"front",4288,6084)
L=camera(g.LANE,"left",6256,6734)
A=camera(g.LANE,"front",376,6364,.74)
B=camera(g.HILLTOP,"front",4485,5632,1.25)
READS={4:[(H,sill,False,2.2),(H,top,True,2.2),(L,side,False,5.0)],
       5:[(A,a5,False,5.1),(B,b5,False,2.8)]}
INITIAL=[4.143,8.549,10.309,14.715,1.338,1.166]
FIRST={4:np.array([*INITIAL,3.174,1.666,0.]),5:np.array([*INITIAL,3.284])}
SIGMA={4:[.105,.15,.16,.207,.27,.488,.11,.12,.256],
       5:[.128,.121,.132,.153,.143,.354,.153]}


def readings(a,i,held=False,raw=False):
    x0,x1,x2,x3,depth,rise,pitch=a[:7]
    rows=[]
    for cam,pts,high,sd in READS[i]:
        def vertical(j):
            z=rise+pitch*j-g.height(i)
            if high:z+=a[7]+(a[8] if j==4 else 0.)
            return z
        world=[g.place(i,1,u,-depth,vertical(j)) for j in range(len(pts))
               for u in (x0,x1,x2,x3)]
        crop=project(cam,world).reshape(-1,4,2)
        err=np.array([crop[j,k]-b for j,row in enumerate(pts) for k,b in enumerate(row)
                      if b and ((k+j)%4==1)==held])
        rows.append(err if raw else err/sd)
    return np.concatenate(rows)


def solve(i,seed):
    def loss(a):
        return np.r_[readings(a,i).ravel(),(a-seed)/SIGMA[i]]
    fit=least_squares(loss,seed,loss="soft_l1")
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def stats(i,a):
    ans={}
    for key,held in [("fit",False),("other",True)]:
        r=np.linalg.norm(readings(a,i,held,True),axis=1)
        ans[key]=dict(n=len(r),rms_px=float(np.mean(r*r)**.5),max_px=float(np.max(r)))
    return ans


def audit():
    observed={}
    seed=FIRST[4]
    for i in (4,5):
        a=solve(i,seed)
        print("estimate",i,a.round(6).tolist())
        observed[i]=dict(values=a.tolist(),old=stats(i,FIRST[i]),seed=stats(i,seed),new=stats(i,a))
        seed=np.r_[np.round(a[:6],4),3.284]
        if np.max(abs(a-np.array(g.WINDOWS[i])))>.00012:raise ValueError(("Stale dimensions",i))
    return observed


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    results=audit()
    dump(args.output,results)
    for i,record in results.items():print(i,record["new"])
