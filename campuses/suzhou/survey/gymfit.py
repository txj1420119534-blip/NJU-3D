"""Gym G05 + G06. Joint fit, vertex read-back and view obstruction test.

Indices 0,4,... in each repeated array are not in the final continuous fit.
The correspondence, the curve family and the measured uncertainty remain
interpretations of the same two views. See notes/gym-01.md.
"""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from gym_frame import BOX,RED,ORIGIN,FRONT,OBLIQUE,GATES,FLUTE,radial
from photogates import assess,command
from scipy.optimize import least_squares
from forumfit import project
# Gym local (253,452) metres. Canonical G05 and G06 gates.
TF=np.array([[49,132],[741,132]])
CW=np.array([(2461,337),(2349,402),(2247,459)]+[(1303+x,493+y) for x,y in
    [(853,18),(776,62),(706,102),(641,139),(581,173),(525,205),(474,234),(426,261),
     (381,286),(340,310),(300,332),(264,353),(230,373),(197,391),(167,408),(139,425)]])*1240/3950
CS=(np.array([(42,19),(111,58),(175,92),(232,126),(286,155),(334,184),(380,207),(423,230),(462,252),
              (497,273),(531,292),(563,310),(593,327),(621,341),(648,356),(672,371),(696,383),
              (718,394),(739,406),(759,417),(780,426)])*1110/835+[2460,309])*1240/3950
# Priors stabilise scale, roll and the unknown crop. They are not observations.
A0=np.array([-95.,0,1.634,.0,0.,329.,396.,263.,0.])
A1=np.array([-68.,-86.,1.624,52.,0.,646.,620.,456.,0.])
D=np.array([-36.,22.21,59.63,24.32])
ROOT=np.r_[A0,A1,D]
PR=np.array([14.,2.,.24,1.6,.34,65.,14.,10.,.003,4.,5.,.24,3.,.34,74.,42.,18.,.0018,1.94,2.15,1.86,1.45])


def px(c,P):
    return project(c[:8],P,roll=c[8])


def top(Q,n=20):
    a,b,Q=Q[:9],Q[9:18],Q[18:]
    x,X,Y,h=Q[:4]
    fr=np.array([[x-FLUTE,-Y,h],[x-FLUTE,Y,h]])
    w=np.array([[x-FLUTE,-Y+2*Y*j/40,h] for j in range(len(CW))])
    s=np.array([[x+(X-x)*j/n,-Y-FLUTE,h] for j in range(len(CS))])
    return px(a,fr)[::-1]-TF[:2],px(b,w)-CW,px(b,s)-CS


b_x=np.array([271,275,279,284,289,294,300,306,313,320,328,336,344,353,363,373,384,396,408,421,435,
              449,463,479,494,512,528,545,565,585,603,623,645,667,689,712,738,765,790,812,836,860,
              881,902,921,938,951,962,971])
a_x=np.array([400,415,430,445,460,474,489,503,517,531,544,557,570,582,594,606,617,627,638,648,657,
              666,675,683,690,697,704,711,717,723,729,734,739,744,749])

b_y=np.array([370,368,367,365,363,361,359,357,355,353,351,349,347,345,343,341,338,336,334,332,330,
              327,325,322,320,317,315,313,310,308,306,303,301,299,296,294,291,290,289,288,288,289,
              290,292,294,298,301,305,309])
a_y=np.array([158,158,158,158,159,159,160,160,161,161,162,163,164,165,166,167,168,170,170,172,175,
              174,175,177,177,179,180,181,182,183,185,186,187,189,191])
A=np.c_[a_x,a_y];B=np.c_[b_x,b_y]


BP=np.array([(399,105),(418,117),(436,129),(449,141),(464,151),(479,161),(493,171),(508,181),
             (522,191),(535,199),(547,207),(559,215),(570,223),(580,230),(590,237),(599,243),(608,249),(616,255),(624,260)])
B=np.r_[B,(BP+[2699,873])*1240/3950]
AL=np.array([(383,158),(368,158),(353,158),(338,158),(323,159),(309,159),
             (294,160),(280,160),(266,161),(253,162),(240,165),(226,163),
             (213,164),(201,165),(189,166),(178,169),(167,168)])
BT=(np.array([(498,245),(530,251),(560,259),(588,267),(616,274),(643,281),
              (670,288),(695,294),(719,299)])*.5+[3141,1033])*1240/3950


P0=np.array([-58.,104.,1.545,11.83,37.7,14.,1.746,293.,.0])
PH=np.array([2.1,14.,.061,.733,3.4,4.,.078,64.,.39])
R=np.r_[ROOT,P0]


def lip(P,j):
    x,r,d,z,s,r2,v,r3,dz=P
    n=j+.5
    u=s*d/r
    t=np.minimum(n,s)*d/r
    q=np.clip(u+(n-s)*d/r2,u,v)
    o=v-np.maximum(0.,(n-s)*d-r2*(v-u))/r3
    X=x+r*(1-np.cos(t))+r2*(np.cos(u)-np.cos(q))-r3*(np.cos(v)-np.cos(o))
    Y=-r*np.sin(t)-r2*(np.sin(q)-np.sin(u))+r3*(np.sin(o)-np.sin(v))
    return np.c_[X,Y,z+dz*(t/u)**2]


def resid(Q,k):
    aa,b=Q[:9],Q[9:18]
    H=Q[22:]
    j=np.arange(len(A));l=np.arange(len(B))-k
    L=lip(H,np.arange(len(AL)))*[1,-1,1]
    return (px(aa,lip(H,j))-A[j],px(aa,L)-AL,px(b,lip(H,l))-B,
            px(b,lip(H,np.arange(len(BT))+len(B)-k+4))-BT)


def redres(Q,k,skip=0):
    u,v,w=top(Q[:22])
    c=[(px(Q[:9],[(-51.,0,.029)])[0][1]-274)/2.2,
     (px(Q[9:18],[(-33.,-61.,.024)])[0][1]-481)/2.1]
    F=Q[22:];E=lip(F,np.array([len(B)-k+13-.5]))[0];x,X,Y,h=Q[18:22]
    a,l,b,t=resid(Q,k)
    def take(g):
        return g[np.arange(len(g))%4!=skip].ravel()
    return np.r_[(Q[:22]-ROOT)/PR,c,(F-P0)/PH,u.ravel()/1.9,take(v)/1.64,take(w)/1.59,
      take(a)/1.75,take(l)/1.75,take(b)/2.05,take(t)/3.4,
      (E[0]-X)/1.72,(E[1]+Y+1)/1.6]


def score(values):
    return round(float(np.sqrt((values*values).sum(1).mean())),3)


def compare(camera):
    sets=[*top(camera[:22]),*resid(camera,-6)]
    return dict(by_group=[score(t) for t in sets],all_px=score(np.vstack(sets)),
                reserved_px=score(np.vstack([t[::4] for t in sets[1:]])))


def solve():
    est=least_squares(redres,R,args=(-6,),x_scale='jac')
    # Nominal 24 mm / 36 mm sensor width, deliberately omitting any crop.
    fixed=R.copy()
    fixed[14]=1240*24/36
    active=np.arange(len(R))!=14
    def loss(v):
        fixed[active]=v
        return redres(fixed,-6)
    test=least_squares(loss,fixed[active],x_scale='jac')
    fixed[active]=test.x
    used=np.r_[FRONT,OBLIQUE,BOX,RED]
    assert np.max(abs(est.x-used))<.002
    phases={}
    for k in range(-8,1):
        a=est if k==-6 else least_squares(redres,R,args=(k,),x_scale='jac')
        phases[k]=round(float(a.cost),3)
    return dict(parameters=est.x.round(8).tolist(),cost=round(float(est.cost),3),
                correspondence_costs=phases,
                parameters_at_nominal=fixed.round(8).tolist(),
                fitted=compare(used),nominal=compare(fixed))


def run(model,out=None,tool=None,spp=6):
    fit=solve()
    gates=[(ref,key,(w,h)) for ref,key,w,h,c in GATES]
    train=[[],[]]
    test=[[],[]]
    x,X,Y,h=BOX
    def add(cam,label,part,marks,points,hold=True):
        assert len(marks)==len(points)
        for i,(p,m) in enumerate(zip(points,marks)):
            rows=test if hold and i%4==0 else train
            rows[cam].append((label+str(i),part,p,m.tolist()))
    add(0,'corners','gym_silver',TF,[(x-FLUTE,Y,h),(x-FLUTE,-Y,h)],False)
    add(1,'west','gym_silver',CW,[(x-FLUTE,-Y+j*Y/20,h) for j in range(len(CW))])
    add(1,'south','gym_silver',CS,[(x+j*(X-x)/20,-Y-FLUTE,h) for j in range(len(CS))])
    for cam,marks,key,first in [(0,A,'west-s',0),(0,AL,'west-n',0),
                                (1,B,'sweep',6),(1,BT,'end',len(B)+10)]:
        pts=[]
        for j in range(len(marks)):
            u,v,z,_=radial(first+j+.5)
            pts.append((u,-v if key=='west-n' else v,z))
        add(cam,key,'gym_ribs',marks,pts)
    data=assess(model,gates,np.r_[FRONT[:8],OBLIQUE[:8]],train,test,ORIGIN,.17,
                out=out,tool=tool,spp=spp,rolls=[FRONT[8],OBLIQUE[8]])
    rows=[r for gate in data.values() for r in gate['rows']]
    dist=max(r['snap_m'] for r in rows)
    assert dist<.003 and max(g['other']['rms_px'] for g in data.values())<2.5
    return dict(estimate=fit,gates=data,count=len(rows),max_snap_m=dist)


if __name__=='__main__':
    command(run)
