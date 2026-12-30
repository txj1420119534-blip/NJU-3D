"""Fit the west folded roof and four seating steps from optical readings.

The 3-05 underside sets plan registration. For the other two local crops
two small translation parameters per view absorb registration differences.
Measurements share photos and control poses. Use only at the west stand.
"""
import argparse
from math import cos,sin,radians
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq,least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import backproject,camera_matrix,project
from backcourt_fit import crop
from banks_fit import stats
from oval_fit import rotation
import fields as f
import gables
import upper
import inlet
import press as p

T=crop(upper.WEST,"floor",8448,2048+349,321,.87)
B=crop(gables.COURTS,"right",8704,2048+490/.76,5120+206/.76,.76*1.04)
S=crop(gables.WINTER,"front",8704,4096+261,5120+30,1.05)
STEPS=crop(upper.WEST,"floor",8448,1536+375/.60,1195/.60,.60*1.55)
# 0..3 outside NW NE SW SE. 4..7 internal opening in the same order.
# 8..9 ends of the valley gutter. 10..11 bases of the west wall.
READINGS=[
    {1:(504,94),2:(94,829),3:(339,875),4:(229,241),5:(399,279),7:(317,665),
     8:(183,855),9:(354,78)},
    {0:(54,111),1:(175,43),3:(904,72),4:(239,121),6:(626,132),10:(237,240),11:(634,261)},
    {1:(402,257),2:(181,350),3:(314,356),8:(226,362)}]
WITHHELD=[{0:(282,54),6:(143,632)},{2:(857,144)},{}]
EYES=[camera_matrix(*c) for c in [T,B,S]]
SEED=(-349.65,208.61,-.82,8.23,3.79,12.19,.29,-.91,.61,6.18,2.07,0.,0.,0.,0.)
LOW=(-352,205,-2.,6.7,3.51,11.68,0.,-2.,.08,5.89,1.5,-90,-90,-90,-90)
HIGH=(-348,211,1.,9.9,4.15,13.,1.1,.5,.694,6.57,2.5,90,90,90,90)


def geometry(v):
    x,y,a,h,w,l,d,k,g,r,t=v[:11]
    a=radians(a)
    def xyz(u,b,z):
        return [x+u*cos(a)-b*sin(a),y+u*sin(a)+b*cos(a),z]
    return np.array([xyz(u,b,z) for u,b,z in [
        (-w,l,h),(w,l,h),(-w,-l,h),(w,-l,h),
        (-w+g,r,h-.08),(w-t,r,h-.10),(-w+g,-r,h-.08),(w-t,-r,h-.10),
        (k,-l,h-d),(k,l,h-d),(-w+g,r,3.43886),(-w+g,-r,3.43886)]])


def errors(v,obs):
    a=geometry(v)
    rows=[]
    for i,(mat,points) in enumerate(zip(EYES,obs)):
        if not points:continue
        ix,uv=zip(*points.items())
        delta=project(mat,a[list(ix)])-uv
        if i:delta-=v[9+2*i:11+2*i]
        rows.append(delta)
    return np.vstack(rows)


def residual(v):
    return np.r_[errors(v,READINGS).ravel(),(v[2]+.66)*2.,(v[8]-.195)*14.,
                 (v[6]-.44)*8.,v[-4:]/7.]


def tiers():
    # Hold the projected column direction dX/dY=-.201 on rows 113..379,
    # average luminance, differentiate a sigma .7 blur and read the
    # four almost equal intervals between the five strong edges.
    def hit(x,z):
        v=backproject(*STEPS,[(x,320.)],2,z)[0]
        return ((v[:2]-[f.X,f.Y])@rotation(f.AZ))[0],v[1]
    dx=brentq(lambda k:hit(511.+k,f.Z)[0]-f.WEST,-63.,63.)
    def edge(x):
        return brentq(lambda z:hit(x+dx,z)[0]-f.WEST,f.Z,5.)
    low=edge(481.)
    def recover(j,x):
        t=j*.25
        z=brentq(lambda z:z-(t*inlet.top(hit(x+dx,z)[1])+(1.-t)*low),.1,4.5)
        return [*hit(x+dx,z),z]
    v=np.array([recover(j,x) for j,x in enumerate([443.,412.,380.,348.,316.])])
    depth=f.WEST-v[:,0]
    run,toe=np.polyfit(np.arange(5),depth,1)
    if np.max(abs(np.array([run,toe,low])-[p.RUN,p.VERGE,p.DECK]))>.00001:
        raise ValueError(("Step fit changed",run,toe,low))
    return dict(correction_px=dx,deck_m=low,uncertain_two_pixels_m=[edge(483.),edge(479.)],
                corners=v.tolist(),run_m=run,verge_m=toe,residual_m=stats(
                    depth-(toe+np.arange(5)*run)))


def report():
    sol=least_squares(residual,SEED,bounds=(LOW,HIGH),loss="soft_l1",f_scale=5.)
    v=np.array([*p.LOCAL,*p.BIAS])
    if not sol.success or np.max(abs(sol.x-v))>.0001:
        raise ValueError(("Fit changed",sol.x))
    def metrics(obs):
        a=errors(v,obs)
        return dict(points=a.tolist(),norm_px=stats(np.linalg.norm(a,axis=1)))
    # Farther to the north in the winter frame. Neither control is
    # used to determine the roof dimensions or translation.
    lamp=np.array([(*f.oval(*f.MASTS[1]),z) for z in (f.Z,f.Z+11.468)])
    check=project(EYES[-1],lamp)-v[-2:]-[(592.,166.),(592.,11.)]
    return dict(fit=v.tolist(),xyz=geometry(v).tolist(),training=metrics(READINGS),
                held=metrics(WITHHELD),mast_delta_px=check.tolist(),
                active_constraints=sol.active_mask.tolist(),steps=tiers())


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("report",type=Path)
    args=cli.parse_args()
    result=report()
    dump(args.report,result)
    print(result["training"]["norm_px"],result["held"]["norm_px"],result["steps"])
