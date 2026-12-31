"""Measure the former refectory in four aerial panoramas and 2-18.

Coordinates are manual observations in downsampled, cropped VR cubes.
A station may have more than one view. Pose adjustments apply locally
to diagnostics alone. Original campus poses remain unmodified.
"""
from pathlib import Path
from math import radians
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
import upper
import gables
from frame import dump
import seven as s


# Direction, unscaled cube edge, crop start and linear reduction.
CROPS=((gables.BAMBOO,"floor",8704,0,5120,.36),
       (gables.LANE,"left",8448,3072,4608,.408),
       (gables.WINTER,"left",8704,1536,5405,.63),
       (gables.WINTER,"left",8704,2048,5360,.48),
       (upper.AIR,"back",8704,5155,6332,.39),
       (upper.AIR,"left",8704,0,6189,.42),
       (None,"front",2816,0,512,.43),
       (None,"left",2816,2048,1024,.59))
# 3-12 left is split between crops 2 and 3. Put each corner in just one.
DATA=(
 dict(se=(363,296),se2=(622,174),es=(535,626),
      eastSE=(439,782),eastNE=(496,898),en=(579,927),n0=(674,881),n1=(692,931),
      boxSE=(713,641),boxSW=(841,583),boxNE=(735,686),boxNW=(862,625),
      roofse=(748,683),roofne=(826,841),roofnw=(940,791),
      a00=(762,694),a04=(828,830),a20=(831,662),a24=(899,797),arc=(547,623)),
 dict(se=(241,356),sFin=(241,441),es=(614,381),c0=(251,487),c1=(338,494),c2=(427,501),
      eastSE=(696,345),eastNE=(837,355),topSE=(746,153),topNE=(849,159),
      roofse=(772,326),roofne=(963,340),boxSE=(723,310),boxNE=(773,313),boxSW=(736,278),boxNW=(779,281),arc=(620,334)),
 dict(se=(253,424),sFin=(254,540),es=(682,483),c0=(269,599),c2=(475,631),
      eastSE=(704,454),eastSW=(721,440),eastNE=(867,473),eastNW=(884,468),
      boxSE=(945,361),boxNE=(1005,367),boxSW=(1045,297),boxNW=(1101,304),
      n0=(1066,533),n1=(1136,542),roofse=(1005,388),roofne=(1232,416)),
 dict(topSE=(655,95),topNE=(754,104),roofnw=(750,305)),
 dict(se=(640,224),sFin=(637,329),c0=(650,395),eastSE=(686,550),eastNE=(762,744),eastSW=(727,557),
      eastNW=(810,757)),
 dict(topSE=(625,278),topNE=(782,309),topSW=(638,267),topNW=(795,299)),
 dict(se=(581,90),sFin=(584,289),f0=(565,394),f1=(359,395),f2=(146,393),
      nose0=(576.5,396.3),nose1=(586.3,401.2),nose3=(607.6,411.4),nose4=(608.2,416.9)),
 dict(far=(351,105)))
HELD=(
 dict(a01=(779,726),a02=(795,761),a03=(813,795)),
 dict(c3=(518,511),a20=(794,288),a24=(938,297),a00=(790,307),a04=(940,317)),
 dict(c1=(371,614),en=(988,592),arc=(729,413)),
 {},dict(es=(816,576),arc=(912,545)),{},
 dict(nose2=(596.4,406.6)),dict(f3=(395,233)))
# Centre of the red coping, between the two straight runs.
CURVE=np.array([[493,502],[485,420],[501,348],[535,291],[581,239],[635,214],[704,199],[774,199],[842,220],[904,266],[945,322]],float)

SEED=np.array([-418.25,-178.93,.15,7.,.5,3.52,7.11,13.65,7.1,.335,.148,.1,
               -7.17,35.2,-5.31,44.8,18.78,42.,35.75,42.9,45.5,23.55,
               14.,35.63,24.67,39.3,16.13,15.37,40.89,3.02,2.926,15.68,14.49,
               22.16,22.26,18.85,16.43,28.84,.81,51.7,55.81,
               -417.35,199.,4.54,-.29,-1.63,.49])
SIGMA=np.array([.97,.9,1.,.36,.19,.59,.65,.78,.39,.045,.024,.11,
                .86,.82,.82,.82,.78,.98,.81,.97,.89,1.1,
                .97,.92,.94,.89,.67,.86,.87,.21,.22,.77,.71,
                .89,.91,.76,.7,.87,.66,.86,.8,
                1.69,2.17,.72,2.,2.1,1.45])
N=len(SEED)


def rig(q,i):
    pose,face,l,x,y,scale=CROPS[i]
    if pose is None:
        pose=q[N-6:N]
    elif len(q)>N:
        start=N+3*(0,1,2,2,3,3)[i]
        pose=(*pose[:3],*(np.asarray(pose[3:])+q[start:start+3]))
    return pose,face,((l/2-x)*scale,(l/2-y)*scale,l/2*scale)


def residuals(q,data=DATA,xyz=None):
    pts=xyz if xyz is not None else s.points(q)
    for i,obs in enumerate(data):
        if obs:
            d=project(camera_matrix(*rig(q,i)),[pts[k] for k in obs])-list(obs.values())
            yield i,d


def local(q,p):
    x,y,a=q[:3]
    c,t=np.cos(radians(a)),np.sin(radians(a))
    return (np.asarray(p)-[x,y,0.])@np.array([[-c,-t,0.],[-t,c,0.],[0.,0.,1.]])


def curve(q):
    u,v,r,h=q[33:37]
    xy=local(q,backproject(*rig(q,0),CURVE,2,h))[:,:2]
    return np.linalg.norm(xy-(u,v),axis=1)-r


def terms(q):
    costs=[(q[:N]-SEED)/SIGMA,curve(q)/.18]
    for i,d in residuals(q):
        costs.append(d.ravel()/(3.82,4.23,4.17,4.24,4.8,3.4,1.91,2.4)[i])
    costs.append(np.array([(q[3]-q[8])/.147,(q[N-4]-q[5]+q[10]*4-1.577)/.163,
                           (q[13]+q[15]-q[18]-q[20])/.98,(q[30]-q[29])/.19]))
    if len(q)>N:
        costs.append(q[N:]/np.repeat([.096,.196,.149,.187],3))
    return np.concatenate(costs)


def solve(free=True):
    start=np.r_[SEED,np.zeros(12)] if free else SEED
    ans=least_squares(terms,start,loss="soft_l1",f_scale=2.)
    if not ans.success:raise ValueError(ans.message)
    return ans.x


def review(q,xyz=None):
    def stats(data):
        d=np.vstack([p for i,p in residuals(q,data,xyz)])
        return dict(n=len(d),rms_px=round(float(np.mean(d*d)**.5),4),
                    max_px=round(float(np.linalg.norm(d,axis=1).max()),4))
    return dict(fit=stats(DATA),held=stats(HELD),curve_readings=len(CURVE),
                curve_rms_m=round(float(np.mean(curve(q)**2)**.5),5))


def check():
    q=solve()
    fixed=solve(False)
    origin=s.solution()
    error=float(np.max(abs(q-origin)))
    if error>.0007:raise ValueError(("Dimensions differ from committed values",error))
    out=review(origin)
    if out["fit"]["rms_px"]>2.25 or out["held"]["rms_px"]>4.65:
        raise ValueError(("Control",out))
    return dict(solution=origin.round(7).tolist(),solved=out,
                same_geometry_original_angles=review(origin[:N]),
                original_pose_solution=fixed.round(7).tolist(),fixed=review(fixed),
                solver_deviation=error)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    record=check()
    dump(opt.out,record)
    for name in ("solved","same_geometry_original_angles","fixed"):print(name,record[name])
