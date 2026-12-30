"""Line measurements for a downhill staircase northeast of the green roofs.

One oblique station constrains the image pitch well. Width and height
remain coupled to lateral position, grade prior and occlusion.
"""
import argparse
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import orchard
from platform_fit import camera_matrix,project
from yuhui_fit import Observation,fit
from frame import dump

# 2 right 8448 crop at (3370,7168), rows along lines with the
# listed slopes around the reference columns. Noses under tree cover
# on the second run are not assigned observations.
M=camera_matrix(orchard.GARDEN,"right",(854.,-2944.,4224.))
NEAR=(339.,-.39,[430,420,411,403,394,385,376,369,361,354,345,336,328,321,311])
FAR=(258.,-.37,[223,216,209,202,195,188,180,172,165,158,150,143,135,None,121])
NAMES="x y heading_deg tread tread_far rise landing width".split()
START=[-276.18,-191.569,51.56,.344,.344,.142,2.46,3.142]


def segment(v,distance,steps,shift,z0):
    x,y,az,_,_,rise,_,_=v
    dx,dy=np.sin(np.deg2rad(az)),np.cos(np.deg2rad(az))
    return np.stack([x+dx*distance+dy*shift,y+dy*distance-dx*shift,z0-steps*rise],axis=-1)


def loss(v,z0=7.521,nominal=.142):
    a=Observation()
    x,y,az,going,other,rise,landing,width=v
    for j,(col,slope,observed) in enumerate((NEAR,FAR)):
        i=np.arange(15)+j*15
        d=np.minimum(i,15)*going+j*landing+np.maximum(i-15,0)*other
        e=[project(M,segment(v,d,i,side*width/2,z0)) for side in (-1,1)]
        l,r=e
        m=(r[:,1]-l[:,1])/(r[:,0]-l[:,0])
        fit_y=l[:,1]+(col-l[:,0])*m
        diff=fit_y-np.array(observed,float)
        use=i%4!=2
        a.add("noses%d"%j,diff[use],1.17)
        a.add("held%d"%j,diff[~use],1.17,True)
        a.add("slope%d"%j,np.mean(m)-slope,.023)
        edges=np.array([l[0],r[0],l[-1],r[-1]])[:,0]
        approx=[[289,480,250,406],[185,341,156,277]][j]
        a.add("first%d"%j,edges[:2]-approx[:2],13.)
        a.add("toe%d"%j,edges[2:]-approx[2:],13.,True)
    a.add("rise",rise-nominal,.013)
    a.add("going",going-.346,.032)
    a.add("difference",going-other,.013)
    a.add("width",width-3.137,.162)
    return a


def solve(h=7.521,r=.142):
    v=np.array(START)
    span=np.array([1.8,1.3,7.,.09,.09,.063,1.6,.761])
    return fit(lambda q:loss(q,h,r),NAMES,v,v-span,v+span)


def record(h,r):
    v,result=solve(h,r)
    result["z_and_rise_priors_m"]=[h,r]
    result["toe_xyz_m"]=segment(v,(v[3]+v[4])*15+v[6],30,0.,h).round(5).tolist()
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    data=[record(*case) for case in [(7.521,.142),(7.521,.124),(7.521,.15),
                                     (7.271,.142),(7.771,.142)]]
    dump(args.output,data)
    print([v["toe_xyz_m"] for v in data])
