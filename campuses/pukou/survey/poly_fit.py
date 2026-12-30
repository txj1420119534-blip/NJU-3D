"""Image constraints for the two roofs east of the net games.

Face and window conventions agree with film/detail.py. Internally the
pixel readings are in the survey crops (not in the rendered windows).
Keep all four exterior camera poses fixed, including the large residual
of the older 3-11 fit at the far end of the field.
"""
import argparse
from math import cos,sin,radians
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from backcourt_fit import crop
from platform_fit import project,camera_matrix
import gables as g
import upper

CROPS={
    "Z":crop(upper.WEST,"front",8448,2560+144/.82,5120+576/.82,.82),
    "G":crop(g.GYM,"front",8448,3584+174/.84,4608+189/.84,.84),
    "W":crop(g.WINTER,"front",8704,3584+643/.92,4608+222/.92,.92*1.12),
    "S":crop(g.COURTS,"front",8704,5120+195/.8,4608+100/.8,.8*.92)}
MAT={k:camera_matrix(*v) for k,v in CROPS.items()}
# Sequence from west to east at the lower eave, south and north lips of
# the raised parapet, west/east ends of the short transverse hips, gable
# eaves at the four corners of the northern shop. Hidden corners omitted.
Z=[(111,439),(270,427),(270,419),(362,412),(363,438),(606,420),
   (607,396),(694,390),(697,397),(859,385),
   (200,334),(438,318),(436,338),(544,331),(544,308),(775,292),
   (772,267),(212,305),(219,280),(769,241),
   (199,214),(809,172),(800,40),(232,76)]
G={5:(889,231),6:(870,218),7:(952,214),8:(962,221),9:(1136,210),
   10:(398,171),11:(650,155),12:(671,168),13:(784,161),14:(771,153),
   15:(999,135),16:(972,124),17:(377,158),18:(355,146),
   21:(838,120),22:(686,59)}
W={4:(234,190),5:(405,189),9:(582,186),11:(268,137),12:(273,143),
   13:(349,143),14:(344,137),15:(514,136),22:(457,96),23:(60,99)}
S={0:(728,237),1:(892,229),10:(736,138),11:(999,130),12:(1034,140),
   13:(1144,137),14:(1121,129),17:(690,131),21:(969,116),22:(703,78)}

# Origin at the front line of the two outlying wings. Shared azimuth
# prior from the avenue. The northern roof turns independently.
INIT=np.array([-382.7,337.1,18.6,10.98,14.12,23.55,13.4,7.65,
               .96,-2.17,18.5,6.64,3.38,3.55,10.69,14.74,
               -1.64,35.26,44.8,26.13,10.02,1.])
SD=np.array([1.2,1.2,2.,.6,.66,.73,.62,.52,.58,.61,.57,.65,.49,
             .62,.79,1.1,1.,1.,1.5,1.4,.68,2.])


def turn(x,y,a,u,v):
    t=radians(a)
    return x+u*cos(t)-v*sin(t),y+u*sin(t)+v*cos(t)


def points(v):
    x,y,a,h,r,w,i,c,d,f,t,l,j,b,k,e,s,m,n,depth,top,da=v
    eave=[(-w,0.),(-i,0.),(-i,d),(-c,d),(-c,f),
          (c,f),(c,d),(i,d),(i,0.),(w,0.)]
    lip=[(-t,l),(-j,l),(-j,b),(j,b),(j,l),(t,l),
         (t,k),(-t,k),(-t,e),(t,e)]
    result=[(*turn(x,y,a,u,v),z) for row,z in [(eave,h),(lip,r)] for u,v in row]
    cx,cy=turn(x,y,a,s,m)
    for dx,dy in [(-n*.5,0.),(n*.5,0.),(n*.5,depth),(-n*.5,depth)]:
        result.append((*turn(cx,cy,a+da,dx,dy),top))
    return np.array(result)


def residual(v,cam,target):
    idx=list(target)
    return project(MAT[cam],points(v)[idx])-np.array(list(target.values()))


def solve(scale=1.):
    fit={"Z":dict(enumerate(Z)),"G":G}
    def loss(v):
        return np.concatenate([(v-INIT)/(SD*scale),
            *(residual(v,k,t).ravel()/sig for (k,t),sig in zip(fit.items(),(2.3,3.6)))])
    q=least_squares(loss,INIT,loss="soft_l1",f_scale=1.8)
    if not q.success:raise ValueError(q.message)
    return q.x


def errors(a):
    d=np.linalg.norm(a,axis=1)
    return dict(n=len(d),rms=float(np.mean(d*d)**.5),maximum=float(d.max()),
                mean_xy=a.mean(axis=0).tolist(),vectors=a.tolist())


def inspect():
    from poly_site import SURVEY
    v=solve()
    used=np.array(SURVEY)
    if np.max(abs(used-v))>.002:raise ValueError(("Roof changed",v))
    result=dict(pose=used.tolist(),points=points(used).tolist())
    for k,t in zip("ZGWS",[dict(enumerate(Z)),G,W,S]):
        result[k]=errors(residual(used,k,t))
    result["prior_displacement_m"]={
        factor:float(np.linalg.norm(points(solve(factor))-points(used),axis=1).max())
        for factor in (.5,2.)}
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    doc=inspect()
    for k in "ZGWS":print(k,doc[k]["n"],doc[k]["rms"],doc[k]["maximum"])
    dump(ap.parse_args().out,doc)
