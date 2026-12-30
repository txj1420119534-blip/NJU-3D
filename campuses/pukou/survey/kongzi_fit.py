"""Reconcile the 2-14 Kongzi Road panoramas with the adjacent arts wings.

All station parameters are conditional on estimated dimensions. Images
are not necessary for reproducing the fit, and are not embedded here.
"""
import argparse
from pathlib import Path
import sys
from math import sin,cos,radians
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,backproject,project
from yuhui_fit import Observation,fit,station
from frame import dump
Q=320.,320.,320.
GD=(-290.,321.,.312,-90.0,0.,0.)
# Three visible wing projections. KILN here is the gable of the arts
# classrooms in front of the detached pottery studio.
AH=[[-285.43,-337.58,7.91],[-285.43,-331.58,5.488],[-285.02,-337.58,6.362],[-284.9,-332.18,-1.81]]
LH=[(226,166),(185,201),(226,208),(187,332)]
KILN=[[-311.66,-351.25,8.184],[-320.05,-351.24,5.473],[-303.31,-351.24,5.457]]
LL=[(526,225),(591,267),(463,269)]
BH=[[-272.879,-334.19,8.948],[-272.879,-328.42,5.162]]
BL=[(618,147),(518,222)]
# 2-14 f,b 2560, origin (512,1024), scale 600/1536
CROP=300.,100.,500.
FB=[(371,319),(341,200),(336,177),(331,152),(330,145),(326,136),(325,132)]
BK=[(246,339),(273,234),(295,169),(298,152),(301,136),(303,130)]
V=[*GD,1.56,.439,7.1,-1.37,-.007,.002,1.07,2.271,6.886]
N=station("road")+["eye","offset","width","angle","grade","cross","first","dash","pitch"]


def linear(v,t,left):
    ang=radians(v[9])
    x,y,z=v[:3]
    d=left+v[7]
    return [x+cos(ang)*t-sin(ang)*d,-y+sin(ang)*t+cos(ang)*d,z-v[6]+v[10]*t+v[11]*d]


def route(v,head=1.594):
    cam=v[:6]
    s=Observation()
    def face(label):
        return camera_matrix(cam,label,Q)
    s.points("flank",face("left"),AH[:2],LH[:2],10.3)
    s.points("oculus",face("left"),AH[2:3],LH[2:3],8.,True)
    s.points("foot",face("left"),AH[3:],LH[3:],21.,True)
    s.points("west",face("left"),KILN,LL,12.)
    s.points("office",face("back"),BH,BL,17.,True)
    s.add("az",v[3]+89.,1.69)
    s.add("level",v[4:6],.512)
    s.add("road_z",v[2]-.132,.719)
    s.add("eye",v[6]-head,.089)
    s.add("grade",v[10:12],.028)
    s.add("angle",v[9]+1.,2.65)
    s.add("width",v[8]-7.23,.58)
    s.add("length",v[13]-2.38,.36)
    s.add("spacing",v[14]-7.183,.923)
    w=v[8]*.5
    for k,side,bands in (("left",-w,[(3,475),(320,484),(635,492)]),
                         ("right",w,[(3,445),(320,450),(635,449)])):
        a,b=project(face(k),[linear(v,t,side) for t in (-2.,2.)])
        def residual(x,y):return y-a[1]-(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
        s.add(k,[residual(*p) for p in bands],2.72)
    first,d,pitch=v[-3:]
    marks=[linear(v,-first,0.)]
    s.points("d",face("floor"),marks,[(408,101)],2.41)
    for label,sign,indices,pix in [("front",-1,[1,2,3,4,5,6,7],FB),("back",1,range(2,8),BK)]:
        pts=[]
        for i in indices:
            end=(i%2) if sign<0 else 1-i%2
            u=sign*(i//2)*pitch-end*d-first
            pts.append(linear(v,u,0.))
        q=camera_matrix(cam,label,CROP)
        s.points(label,q,pts[:4],pix[:4],1.93)
        s.points(label+"_check",q,pts[4:],pix[4:],2.44,True)
    return s


def solve(head=1.594):
    v=np.array(V)
    delta=np.array([12.,12.,4.,9.,5.,3.,.339,.65,2.6,6.,.132,.139,.824,.926,3.01])
    return fit(lambda q:route(q,head),N,v,v-delta,v+delta)


def station_check():
    import orchard
    from orchard_fit import HILL
    cam,stats=solve()
    # Keep the other two panoramas out of the road fit. Back-project a
    # junction on the grass side of the near white line, not the stripe.
    probes=[("2-04_b",orchard.ORCHARD,"back",
               (2112.*.41,(2112.-3072)*.41,2112.*.41),(762,121)),
            ("2-17_l",HILL,"left",
               ((4352.-3072)*.71,(4352.-6144)*.71,4352.*.71),(1320,376))]
    def edge(eye,face,lens,pt):
        now=np.array(linear(cam,0.,cam[8]*.5))
        direction=np.array(linear(cam,1.,cam[8]*.5))-now
        station=0.
        for _ in range(6):
            xyz=backproject(eye,face,lens,[pt],2,now[2]+station*direction[2])[0]
            station=float((xyz[:2]-now[:2])@direction[:2])
        actual=now+direction*station
        return dict(observed=xyz.round(4).tolist(),edge=actual.round(4).tolist(),
                    discrepancy_m=round(float(np.linalg.norm(actual-xyz)),4))
    stats["curb_check"]={k:edge(e,f,l,p) for k,e,f,l,p in probes}
    stats["center_xyz_m"]=np.asarray(linear(cam,0.,0.)).round(5).tolist()
    stats["assuming_eye_m"]={}
    for h in (1.51,1.691):
        q=solve(h)[0]
        stats["assuming_eye_m"][str(h)]=dict(center=np.asarray(linear(q,0.,0.)).round(5).tolist(),
                                           width_m=round(float(q[8]),5))
    return stats


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    record=station_check()
    dump(args.output,record)
    print(record["values"],record["curb_check"])
