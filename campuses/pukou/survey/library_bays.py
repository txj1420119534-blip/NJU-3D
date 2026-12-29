"""Reconstruct the lower west window centres from three stations.

The last arc is occluded by vegetation in the forecourt views. Test integer
bay counts by also requiring an oblique sight line across the roof.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import siyuan as s
from library_fit import uv
from library_roof import oblique

STREET=[210,164,111,54,669,592,527,473,424,385,352,323,301,284,270]
AIR=[699,615,540,471,409,354,307,265,229,200,174,152,136]
WEST=np.array([[101,399],[144,398],[181,400],[222,401],[263,399],[307,393],[350,386],[395,379]]+
              [[438,368],[481,353],[523,337],[564,322],[603,303],[640,286],[675,266],[707,246],[736,228]]+
              [[763,208],[786,189],[808,170],[828,154],[844,137],[858,122],[871,108],[881,95],[889,82]],float)+[0,398]


def residual(v,n):
    xy=np.array([s.reading(i,shape=v) for i in range(n)])
    pts=np.c_[xy,np.full(n,8.8)]
    ground=np.r_[uv(0,s.STREET,pts[:4])[:,0],uv(0,s.STREET,pts[4:len(STREET)],True)[:,0]]
    air=uv(1,s.AIR,pts[:len(AIR)],True)[:,0]
    pts[:,2]=v[5]
    far=oblique(s.DORM,pts[::-1][:len(WEST)])
    return np.r_[ground-STREET,air-AIR],(far-WEST).ravel()


def stats(v,n):
    def measure(d):
        return [round(float(np.sqrt(np.mean(d*d))),4),round(float(np.max(abs(d))),4)]
    a,b=residual(v,n)
    return {"shape":list(np.round(v,6)),"front_rms_max":measure(a),"oblique_rms_max":measure(b)}


def solve(n):
    initial=np.array([-43.,4.,0.,1.,-.5,16.04,0.,0.])
    def cost(q):
        a,b=residual(q,n)
        return np.r_[.4*a,.3*b,(q[3]+q[4]+q[7]-.42)/.19,
                     (q[2:]-initial[2:])/[6.5,.63,3.,.26,6.5,3.],
                     (q[0]+q[1]*(n-.5)+q[2]+q[6]-87.95)/1.63]
    trial=least_squares(cost,initial)
    if not trial.success:raise RuntimeError(trial.message)
    return dict(cost=round(trial.cost,3),**stats(trial.x,n))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    opts=ap.parse_args()
    doc={str(n):solve(n) for n in range(30,35)}
    doc["as_drawn"]=stats(s.TURN,s.BAYS)
    with opts.output.open("x") as f:json.dump(doc,f,indent=2)
    print(doc["as_drawn"])
