"""Register the P21 gym against the fixed P32 and P33 panorama poses.

The canopy, three spans of the clerestory and two south wings give
correspondences above and below the forecourt. Parking T ends also
give a ground estimate independent of the modelled roof height.
Only manual observations are used. No images are redistributed.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from frame import dump
from platform_fit import camera_matrix,project
from upper_fit import triangulate
import gables
import upper
import vault as v

# VR 3 front, 3-11 right, 3-05 down and 3-05 front. The first three
# rows specify face size, corner of the crop and final uniform scale.
VIEWS={
    "F":crop(gables.GYM,"front",4224,1024,2560,.77),
    "R":crop(gables.COURTS,"right",4352,0,2560,1.),
    "D":crop(upper.WEST,"floor",4224,0,0,1.),
    "U":crop(upper.WEST,"front",1024,0,0,1.),
    "T":crop(gables.GYM,"right",1024,0,0,1.),
    "P":crop(upper.WEST,"floor",1024,0,0,1.)}
M={k:camera_matrix(*rig) for k,rig in VIEWS.items()}
# Inner edges of both wings at parapet and deck. Both canopy column
# feet, two canopy corners. A shallow ramp hides part of the inner wall.
FRONT=[(763,607),(1141,624),(1141,726),(762,715),
       (874,691),(1025,696),(847,614),(1060,625)]
OVER=[(417,130),(735,194),(790,270),(479,205),
      (575,197),(700,225),(475,151),(653,187)]
# Centre frame, upper and lower endpoints of the high window groups.
# Two left points are obscured by the overhang in R.
UPPER=[(882,363),(1017,365),(657,404),(758,405),(770,406),(871,408),
       (1028,411),(1131,414),(1143,414),(1246,417),(657,461),(758,464),
       (770,464),(871,467),(1028,472),(1131,474),(1143,474),(1246,477)]
SIDE=[(748,246),(894,196),None,(564,396),(581,391),(729,331),
      (923,253),(1024,212),(1038,207),(1124,171),None,(560,511),
      (581,500),(729,435),(923,342),(1024,297),(1038,291),(1124,251)]
# Thirteen stripes visible from overhead. The first three are hidden
# in F. The drain at the fourth and the corner at the east resolve order.
ROW_F=[(918,794),(976,795),(1034,798),(1094,801),(1153,803),
       (1212,806),(1273,807),(1331,809),(1389,811),(1448,812)]
ROW_D=[(464,293),(506,301),(550,313),(594,321),(637,331),(681,340),(725,350),
       (770,359),(814,368),(857,378),(901,386),(946,396),(990,405)]

# P21 installation. Preserve the historical centre and coefficient
# when evaluating the earlier survey, even if the current site changes.
PRIOR=np.array([v.X,v.Y+(1.-.953)*v.BACK*.5,v.Z,.953])


def controls():
    pts=[(-v.INSIDE,-v.DEPTH,v.HEIGHT),(v.INSIDE,-v.DEPTH,v.HEIGHT),
         (v.INSIDE,-v.DEPTH,0),(-v.INSIDE,-v.DEPTH,0),
         (-v.PILLAR,-v.PORCH+v.PILLAR_OFFSET,v.FLOOR),
         (v.PILLAR,-v.PORCH+v.PILLAR_OFFSET,v.FLOOR),
         (-v.CANOPY,-v.PORCH,v.LEVEL),(v.CANOPY,-v.PORCH,v.LEVEL)]
    a,b=v.CORE+.64,v.EDGE
    c=(a+b)/2.
    spans=[-b,-c-.269,-c+.269,-a,a,c-.269,c+.269,b]
    frame=[(-v.CORE,-.195,v.TOP),(v.CORE,-.195,v.TOP)]
    frame+=[(x,-.14,h) for h in (v.LINTEL,v.SILL) for x in spans]
    east=(v.OUTSIDE,-v.DEPTH,v.HEIGHT)
    ends=[(-v.OUTSIDE,-v.DEPTH,v.HEIGHT),east]
    eaves=[(-v.SPAN,-v.EAVE,v.SPRING),(v.SPAN,-v.EAVE,v.SPRING)]
    # F and D constrain the foot, the facade and the parking pitch.
    # Check R separately. Trunks hide the ground plane from this side.
    yield "porch","F",pts,FRONT,6.,False
    yield "porch","D",pts,OVER,9.,False
    yield "windows","F",frame,UPPER,6.,False
    yield "wing","R",[pts[1],east],[(1123,450),(1374,292)],10.,True
    yield "windows","R",frame,SIDE,9.,True
    yield "roof","F",[*eaves,v.corner(0)],[(462,485),(1454,513),(947,282)],9.,True
    yield "roof","R",eaves[1:],[(1325,192)],11.,True
    yield "corners","D",ends,[(119,76),(1052,254)],13.,True
    yield "corner","F",[east],[(1504,633)],13.,True
    yield "roof","U",[eaves[0],(v.SPAN,v.BACK+v.EAVE,v.SPRING)],[(26,1015),(364,834)],4.,True


def lane(t,ids):
    x,y,pitch=t[4:7]
    return np.asarray([(x+i*pitch,y,t[2]) for i in ids])


def errors(t):
    for name,k,xyz,img,weight,aside in controls():
        use=np.array([a is not None for a in img])
        uv=np.array([a for a in img if a is not None])
        d=project(M[k],np.asarray(xyz)[use]*t[3]+t[:3])-uv
        yield name,k,d,weight,aside
    if len(t)>4:
        for k,read,sigma in (("F",ROW_F,6.),("D",ROW_D[3:],8.)):
            yield "stripe",k,project(M[k],lane(t,range(10)))-read,sigma,False
        yield "west","D",project(M["D"],lane(t,range(-3,0)))-ROW_D[:3],8.,True


def solve(fixed=False,also_right=False):
    def state(x):
        return np.insert(x,3,PRIOR[3]) if fixed else x
    def cost(x):
        t=state(x)
        residuals=np.concatenate([(d/w).ravel() for _,k,d,w,hold in errors(t)
                                  if not hold or (also_right and k=="R" and len(d)>1)])
        return np.r_[residuals,(t[:4]-PRIOR)/[2.,2.,5.,.13],(t[6]-2.5)/.18]
    initial=np.r_[PRIOR,-396.,210.,2.507]
    if fixed:initial=np.delete(initial,3)
    fit=least_squares(cost,initial,loss="soft_l1")
    if not fit.success:raise ValueError(fit.message)
    return state(fit.x)


def stats(data):
    s=np.ravel(data)
    return dict(n=len(s),rms_px=float(np.sqrt(np.mean(s*s))),maximum_px=float(abs(s).max()))


def examine(t):
    series={"facade":[],"review":[],"stripe":[],"west":[]}
    native={}
    for name,k,d,_,hold in errors(t):
        native[k+"-"+name]=dict(stats=stats(d),deltas=d.tolist())
        key=name if name in ("stripe","west") else "review" if hold else "facade"
        series[key].extend((d*512./VIEWS[k][2][2]).ravel())
    eq={key:stats(vals) for key,vals in series.items() if vals}
    return dict(measures=np.asarray(t).tolist(),equivalent_1024=eq,native=native)


def rays(a,f,b,g):
    q=np.array([triangulate(M,{a:x,b:y}) for x,y in zip(f,g)])
    residuals=np.c_[project(M[a],q)-f,project(M[b],q)-g]
    return dict(points=q.tolist(),median_z=float(np.median(q[:,2])),native=residuals.tolist())


def audit():
    lot=rays("F",ROW_F,"D",ROW_D[3:])
    # Independent check using P21 pitch lines. Do not automatically
    # transfer any gym elevation adjustment across to the running track.
    track_g=np.array([(1198,160),(1908,172),(338,806),(1618,247),(1364,614),
                      (1756,326),(1675,490),(578,229),(889,381),(1648,844)])
    track_w=[(750,213),(707,420),(468,154),(665,340),(497,306),
             (608,375),(532,360),(722,61),(610,183),(426,362)]
    oval=rays("T",(track_g+[0.,2713.])/4.125,"P",track_w)
    return dict(sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                lot=lot,pitch=oval,prior=examine(PRIOR),translation=examine(solve(True)),
                fitted=examine(solve()),sensitivity=examine(solve(also_right=True)))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("report",type=Path)
    opts=cli.parse_args()
    result=audit()
    for k in ("prior","translation","fitted","sensitivity"):
        print(k,np.round(result[k]["measures"],6),result[k]["equivalent_1024"])
    print("Parking and pitch medians",result["lot"]["median_z"],result["pitch"]["median_z"])
    dump(opts.report,result)
