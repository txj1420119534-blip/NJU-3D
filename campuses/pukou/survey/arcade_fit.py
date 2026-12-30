"""Solve the short outer stair of the western shopping terrace.

The left and floor faces are *one* panorama. Read the dark bands on
both sides of the cube seam at the same scale as the observations.
The lateral profile from ground level constrains the sense of travel.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from laneway_fit import crop,CF,CL,L,pix,Observation
from century_fit import point
import laneway as l
import century as c
import orchard_fit as of

D=crop(c.COMMERCIAL,"floor",8448,0,3072,.60)
J=crop(l.JUNCTION,"left",5120,3584,2048,.82)
W=crop(of.HILL,"left",8704,512,7168,.73)
# One mean luminance profile per face. 2-08 left x=[332,373) and
# bottom y=[345,383) in the working crops. The last minimum on the
# bottom face is weak and is withheld in the 13-riser variant.
LEFT=[1116.,1136.,1163.,1183.]
BELOW=[11.,36.,63.,90.,113.,138.,163.,188.,208.]
TOP=[(703.,539.),(813.,543.)]
BASE=(607.,653.)
NAMES="west_x west_y angle width tread rise low".split()
# The two ways to order the flight are solved independently. For the
# other direction, allow a longer tread so this is not our deciding prior.
SD=np.r_[1.65,.72,8.,.253,.244,.025,.238]
SEED=np.r_[-353.12,-132.66,15.,1.406,.28,.153,5.634]


def stair(v,n,east=False):
    x,y,angle,w,p,h,z=v
    co=np.cos(np.deg2rad(angle))
    si=np.sin(np.deg2rad(angle))

    def at(k,side,a):
        # Positive k is east, positive side is the north curb.
        r=side*w*.5
        return np.array([x+co*p*k-si*r,y+si*p*k+co*r,z+h*a])

    def rank(k):return k if east else n-1-k
    bands=np.array([at(i,0,rank(i)+.5) for i in range(n)])
    top,bottom=(n-1,0) if east else (0,n-1)
    heads=np.array([at(top,s,n) for s in (1,-1)])
    toes=np.array([at(bottom,s,0) for s in (1,-1)])
    edges=np.array([at(i,s,rank(i)+.5) for i in (0,n-1) for s in (1,-1)])
    return bands,heads,toes,edges


def residual(v,n,east):
    bands,heads,toes,edges=stair(v,n,east)
    a=Observation()
    a.add("left",pix(CL,bands[:4])[:,1]-LEFT,2.52)
    a.add("floor",pix(D,bands[4:12])[:,0]-BELOW[:8],2.71)
    a.add("width",pix(CL,edges[:2])[:,0]-[384.,315.],5.07)
    a.add("width_end",pix(D,edges[2:])[:,1]-[322.,393.],6.11)
    # Avoid estimating every 3D dimension from one blended panorama.
    a.add("upper_corner",pix(J,heads[:1])-TOP[:1],9.73)
    a.add("lower_corner",pix(J,toes[:1])-BASE,13.094)
    a.add("apron",heads[0,2]-7.533,.193)
    a.add("top_check",pix(J,heads[1:])-TOP[1:],8.,True)
    if n==13:a.add("last",pix(D,bands[12:])[:,0]-BELOW[-1],4.,True)
    a.add("west_check",pix(W,toes)-[(218.,826.),(252.,811.)],19.1,True)
    a.add("prior",(v-SEED)/SD,1.)
    return a


def parapet():
    # East and west corners of the back wall, four fascia controls and
    # two intermediate short ribs. The second set is a crop of L.
    p=[(988,894),(1334,943),(921,692),(1053,717),(1158,742),(1263,756),(1112,908),(1211,926)]
    q=np.asarray([(589,155),(504,298),(756,122),(738,174),
                  (711,229),(684,282),(568,199),(534,249)])+[637,40]
    pts=np.array([point(CF,u,L,v) for u,v in zip(p,q)])
    err=np.hstack([pix(CF,pts)-p,pix(L,pts)-q])
    return dict(xyz=pts.round(5).tolist(),rmse_components_px=float(np.mean(err**2)**.5),
                max_component_px=float(abs(err).max()),median_z=float(np.median(pts[:,2])))


def solve():
    out={}
    for up in (False,True):
        for n in (12,13):
            x=SEED.copy()
            if up:x[[0,1,4]]=[-355.,-132.87,.534]
            res=least_squares(lambda p:residual(p,n,up).obj(),x,x_scale="jac",bounds=(
                [-358.,-135.,-19.,.71,.097,.042,4.25],
                [-348.,-129.,42.,2.11,.97,.264,7.12]))
            if not res.success:raise ValueError(res.message)
            v=res.x
            bands,heads,toes,_=stair(v,n,up)
            key=("east" if up else "west")+str(n)
            out[key]=dict(values=dict(zip(NAMES,v.round(6).tolist())),
                cost=round(float(res.cost),4),bounds=res.active_mask.tolist(),
                observations=residual(v,n,up).stats(),heads=heads.round(6).tolist(),
                toes=toes.round(6).tolist(),ground=pix(J,bands).round(3).tolist())
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=solve()
    for key,row in result.items():print(key,row["cost"],row["values"])
    result["south_eaves"]=parapet()
    dump(args.out,result)
