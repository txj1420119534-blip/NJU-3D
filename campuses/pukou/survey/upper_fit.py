"""Register VR 3-13 and the west aspect of 3-05 on the dormitory grid.

All entries are manual image readings. For each station retain the crop
origin, scale and additional top/left trim. Hints or readings that are
fully within the panoramic stitching error need not agree exactly.
No pixels or camera identifiers of people are used.
"""
from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from platform_fit import camera_matrix,project
from frame import dump
import gables as g
import lixing as l
import fields
import upper

# Sources at https://vr.nju.edu.cn/static/krpano/pukou.xml
# Station 3-13. Left and top offsets after resampling are in pixels.
STATIONS={
    "C":("front",8704,512,5120,.42,423,34),
    "D":("floor",2176,0,0,.70,653,412),
    "F":("front",4352,512,3072,.44,0,0),
    "M":("front",8704,2048,6144,.40,0,0),
    "P":("floor",2176,0,0,.70,0,0)}
# 0 means occluded. Keep the southwest tiles of 6 for checking.
SOUTH={
 "C":{9:[(251,424),(514,462),(305,374),(558,410),(559,470),(846,512),(598,417),(880,455)],
      10:[(575,252),(789,274),(602,219),(814,238),(823,278),(1052,302),(847,242),(1074,265)],
      11:[(799,143),(978,158),(822,116),(997,131),(1005,160),(1194,177),(1028,134),(1210,149)]},
 "D":{6:[(294,214),(560,285),(318,142),(592,214),(621,299),0,(653,229)],
      5:[(167,728),(436,801),(186,671),(462,747),(476,812),(742,887),(501,764),(781,839)]},
 "F":{8:[(1144,98),(1358,127),(1138,65),(1344,91),(1393,167),(1639,200),(1375,127),(1603,158)]}
}

# 3-05. Six pairs on the north roof in the order used by g.profile.
NORTH={
 9:[(682,67),(651,102),(665,113),(614,165),(571,184),0,0,(505,255),(514,273),(450,343),(401,360),(358,403)],
 10:[(1107,114),(1089,145),(1110,161),(1076,219),(1035,234),0,0,(987,314),(1010,335),(969,413),(919,432),(895,477)],
 11:[(1604,184),(1595,221),(1624,233),(1614,302),(1576,321),0,0,(1558,395),(1591,432),(1576,510),0,0]
}

# Alternate corners in 9 to 11 test extrapolation along the ridge.
HOLD_C={9:(1,6),10:(2,5),11:(3,6)}
HOLD_G={9:(1,3),10:(0,7),11:(3,7)}

# Capped roof corners in the oblique views from 3-12, 2-17, 3-13 and
# 3-05. For 3-13 F take the belt of the parapet, visible above the palm.
TIES={
 'blue_sw':dict(W=(178,369),T=(1547,824),P=(365,553)),
 'blue_nw':dict(W=(373,313),T=(1298,755),P=(250,354)),
 'blue_ne':dict(W=(601,417),T=(1346,604),P=(443,250)),
 'blue_se':dict(W=(389,490),T=(1574,664),P=(543,455)),
 'hall_s':dict(W=(523,489),T=(1489,622),P=(537,355),J=(153,741)),
 'hall_n':dict(W=(981,552),T=(1331,453),P=(617,76),J=(342,777)),
 'side_e':dict(W=(1168,597),T=(1313,402),P=(677,1),J=(387,807),F=(617,558)),
 'side_n':dict(W=(1313,519),T=(1153,371),J=(588,740),F=(544,384)),
 'side_w':dict(W=(959,379),T=(1089,485),J=(582,645)),
 'north_n':dict(W=(1188,286),T=(796,419),J=(851,566),F=(261,245)),
 'north_w':dict(W=(943,198),T=(707,520)),
 'back_n':dict(W=(863,202),T=(749,555)),
 'back_w':dict(W=(699,260),T=(983,617)),
 'south_s':dict(W=(141,190),T=(1202,1025)),
 'south_w':dict(W=(311,148),T=(941,925)),
 'tower1':dict(W=(585,181),P=(118,62),T=(1095,575)),
 'tower2':dict(W=(597,218),P=(207,89),T=(1174,550)),
 'tower3':dict(W=(698,227),P=(233,17),T=(1140,514)),
 'tower4':dict(W=(670,190),T=(1064,533)),
}

HELD={"side_e":"F","side_n":"F","north_n":"J","blue_nw":"W",
      "tower2":"T","blue_se":"T","hall_n":"J","hall_s":"W"}


def station(t,k):
    side,w,x,y,ratio,left,top=STATIONS[k]
    return t,side,((w*.5-x)*ratio-left,(w*.5-y)*ratio-top,w*.5*ratio)


def rigs(air,west):
    out={k:station(air,k) for k in STATIONS}
    out.update(
        W=crop(g.WINTER,"left",8704,5120,5632,.43),
        T=crop(g.BAMBOO,"back",8704,2048,6144,.48),
        J=crop(west,"left",8448,0,5120,.35),
        G=crop(west,"left",8448,2048,6144,.61),
        Z=(g.GYM,"back",(823.68,24.96,823.68)),
        B=crop(l.EYE,"back",2560,0,0,.38))
    return out


def north(i):
    points=[]
    for j in range(2):
        for n in range(3):
            left,right,_,_,y,z=g.profile(i,j,n)
            points.extend(g.place(i,j,x,y,z) for x in (left,right))
    return points


def observations(group,t):
    for k,part in (SOUTH if group=="air" else {"G":NORTH}).items():
        rig=station(t,k) if group=="air" else crop(t,"left",8448,2048,6144,.61)
        for i,pixels in part.items():
            xyz=g.planes(i) if group=="air" else north(i)
            xy=project(camera_matrix(*rig),xyz)
            for j,(p,q) in enumerate(zip(pixels,xy)):
                if not p:continue
                held=(i==6 or (k=="C" and j in HOLD_C[i]) or
                      (k=="G" and j in HOLD_G[i]) or (k=="F" and j in (3,5)))
                yield k,i,j,q-p,held


def solve(group):
    def error(t):
        values=[d for k,i,j,d,held in observations(group,t) if not held]
        if group=="air":return np.ravel(values)
        # Only the west face is used here. Retain P21 as a weak prior.
        return np.r_[np.ravel(values),(t-fields.MUSIC)/(6,7,4,1.4,.65,.61)*3.]
    first=(-391.,63.,76.,-15.,0.,0.) if group=="air" else fields.MUSIC
    return least_squares(error,first,loss="soft_l1",f_scale=2.,x_scale="jac").x


def triangulate(matrices,views):
    a=[]
    for k,p in views.items():
        m=matrices[k]
        a.extend(m[:2]-np.array(p)[:,None]*m[2])
    u=np.asarray(a)
    q=np.linalg.lstsq(u[:,:3],-u[:,3],rcond=None)[0]
    def error(x):
        return np.ravel([project(matrices[k],x)-p for k,p in views.items()])
    return least_squares(error,q,f_scale=2.,loss="soft_l1").x


def stats(d):
    v=np.asarray(d)
    return dict(pairs=len(v),rms_px=float(np.sqrt(np.mean(v*v))),
                max_px=float(abs(v).max()))


def drive(markers):
    """3-06. A ground estimate with weak vertical control on sloping land."""
    # Lower resolution, larger residuals than for the elevated stations.
    # Hold out one corner, a door jamb and a dormitory return.
    front=[("blue_se",68,112),("hall_s",347,154),("hall_n",1041,170),("side_e",1299,147)]
    hall=[(l.BAY,l.SIGN,495,376),(2*l.BAY+l.PIER,l.SIGN,558,377),
          (l.CENTRE,l.DOOR,527,458),(l.BAY,l.DOOR,495,458),
          (2*l.BAY+l.PIER,l.DOOR,557,458),(l.WIDTH,l.UPPER,716,468)]
    roof=[(9,40,5.5,.84,94,109),(9,42.099,5.493,.84,128,132),(9,42.099,8.95,-.208,163,165),
          (10,40.72,0.,0.,307,254),(10,40.72,4.476,1.366,336,253),
          (10,42.099,5.493,.84,355,262),(10,42.099,8.95,-.208,370,277)]
    obs=[(0,markers[k]["xyz"],(u,v)) for k,u,v in front]
    obs.extend((1,l.world(x,0.,h),(u,v)) for x,h,u,v in hall)
    obs.extend((1,g.world(i,x,y,z),(u,v)) for i,x,y,z,u,v in roof)
    sigma=np.array([12.5]*4+[4.83]*6+[6.22]*7)
    held=np.isin(np.arange(len(obs)),[1,7,16])
    def errors(t):
        mats=[camera_matrix(*crop(t,side,2688,0,512,s))
              for side,s in (("front",.54),("right",.62))]
        return np.array([project(mats[i],xyz)-uv for i,xyz,uv in obs])
    # Ground + camera height is a prior. No surveyed curb height is available.
    seed=np.array([-390.,24.,4.06,-84.01,-3.35,-.91])
    def objective(t):
        prior=(t-seed)/(1.8,2.2,.22,2.66,2.2,1.)
        return np.r_[(errors(t)/sigma[:,None])[~held].ravel(),prior]
    t=least_squares(objective,seed,loss="soft_l1",f_scale=1.7,x_scale="jac").x
    d=errors(t)
    return dict(pose=t.tolist(),fit=stats(d[~held]),held=stats(d[held]),errors=d.tolist())


def report():
    results={}
    for label in ("air","music"):
        pose=solve(label)
        data=list(observations(label,pose))
        fit=stats([d for k,i,j,d,h in data if not h])
        held=stats([d for k,i,j,d,h in data if h])
        results[label]=dict(pose=pose.tolist(),fit=fit,held=held,
                            errors=[[k,i,j,d.tolist(),h] for k,i,j,d,h in data])
    cameras=rigs(results["air"]["pose"],results["music"]["pose"])
    m={k:camera_matrix(*c) for k,c in cameras.items()}
    markers={}
    fit=[]
    held=[]
    for tag,views in TIES.items():
        pt=triangulate(m,{k:p for k,p in views.items() if k!=HELD.get(tag)})
        delta={k:project(m[k],pt)-p for k,p in views.items()}
        for k,d in delta.items():
            (held if k==HELD.get(tag) else fit).append(d)
        markers[tag]=dict(xyz=pt.tolist(),residuals={k:d.tolist() for k,d in delta.items()})
    # Check the top of the north-east wing, as seen from the Lixing landing
    # and the training ground. These four observations are unused by the fit.
    independent=[]
    for tag,b,z in (("side_e",(483,424),(943,256)),("side_n",(612,409),(1031,276))):
        for k,p in (("B",b),("Z",z)):
            independent.append(project(m[k],markers[tag]["xyz"])-p)
    results["corners"]=dict(markers=markers,fit=stats(fit),held=stats(held),
                             opposite=stats(independent),errors=np.asarray(independent).tolist())
    results["drive"]=drive(markers)
    return results


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    result=report()
    dump(args.report,result)
    for k,v in result.items():
        print(k,v.get("pose",v.get("opposite")),v["fit"],v["held"])
    for k,p in (("air",upper.AIR),("music",upper.WEST),("drive",upper.DRIVE)):
        np.testing.assert_allclose(result[k]["pose"],p,rtol=0,atol=5e-6)
    for k,fit,test in (("air",1.7,4.6),("music",2.2,4.4),("drive",7.4,16.6),("corners",2.1,6.)):
        if result[k]["fit"]["rms_px"]>fit or result[k]["held"]["rms_px"]>test:
            raise ValueError(k+" calibration drift")
    if result["corners"]["opposite"]["rms_px"]>2.7:raise ValueError("opposite views")
