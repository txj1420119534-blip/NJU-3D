"""Remeasure three approaches to Bamboo Hill in the registered street frame.

Only handwritten landmarks as numeric coordinates are kept.
The landmark sets are local constraints. Their residuals do not measure
the accuracy of the initial camera survey or the metre scale.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rear
import ridge_steps
from platform_fit import project,camera_matrix,backproject


def sensor(station,left,top,scale):
    return camera_matrix(rear.EYE[station],"front",dims(left,top,scale))


def dims(left,top,scale):
    # 5120 pixel square faces in each of these three stations.
    return (2560-left)*scale,(2560-top)*scale,2560*scale


# x0, x1 at the outer limits of each clear tread. y at centre.
# First row is the foot of the first rise. Then the visible top edges.
S_SIGHT=sensor("2-11",1848,2181,.79)
N_SIGHT=sensor("3-10",2191,1854,1.08)
SOUTH=np.array([
    (345,569,356),(347,567,342),(350,563,326),(354,561,311),(357,558,298),
    (360,555,284),(363,553,271),(366,550,260),(368,547,250),(371,545,239),
    (373,543,228),(376,541,219),(378,540,209),(381,537,200),(382,536,191),
    (384,533,184),(386,532,176),(389,530,168),(391,528,161),(393,526,152)])

NORTH=np.array([
    (171,722,1156),(172,714,1073),(183,694,991),(191,667,914),(202,645,849),
    (211,632,796),(215,610,739),(216,598,691),(225,592,651),(233,586,611),
    (232,576,575),(244,563,538),(243,552,509),(253,547,483),(251,536,455)])

# Luminance edges above the first 14. Some may be shadow or mortar.
UPPER=np.array([440.,424.,407.,390.,370.,354.,338.,321.,303.,284.,265.,247.,232.])


def stair(q,n,sight):
    x,y,z,yaw,width,p1,p2,p3,r1,r2,r3,turn=q
    k=np.arange(n+1)
    a=k/n
    pitch=np.interp(a,[0.,.52,1.],[p1,p2,p3])
    rise=np.interp(a,[0.,.52,1.],[r1,r2,r3])
    head=np.radians(yaw+turn*a**2)
    advance=np.where(k<2,0.,pitch)
    ox=x+np.cumsum(advance*np.cos(head))
    oy=y+np.cumsum(advance*np.sin(head))
    oz=z+np.cumsum(np.where(k>0,rise,0.))
    sides=[np.stack([ox-sig*width/2*np.sin(head),oy+sig*width/2*np.cos(head),oz],axis=1)
           for sig in (1.,-1.)]
    px=project(sight,np.stack(sides))
    return np.c_[px[0,:,0],px[1,:,0],px[:,:,1].mean(0)],np.c_[ox,oy,oz]


def rms(values,axis=None):
    result=np.sqrt(np.mean(values**2,axis=axis))
    return np.round(result,4).tolist()


def summary(q,n,sight,marks):
    pred,path=stair(q,n,sight)
    delta=pred[:len(marks)]-marks
    result=dict(q=q.round(7).tolist(),count=n,top=path[-1].round(4).tolist(),
                rms_lry_px=rms(delta,0),edge_peak_px=round(float(abs(delta).max()),4))
    if n+1>len(marks):
        result["upper_y_rms_px"]=rms(pred[len(marks):,2]-UPPER)
    return result


def uniform(north=False,width=1.684):
    if north:
        rows,sight=NORTH,N_SIGHT
        x0=np.array([74.49,164.66,rear.GRADE[21],-2.5,1.976,.45,.17])
        std=np.array([1.65,1.1,.114,6.,.325,.125,.023])
        weight=[8.,8.,4.7]
    else:
        rows,sight=SOUTH,S_SIGHT
        x0=np.array([89.,-62.28,1.77,0.,width,.528,.157])
        std=np.array([2.61,.92,.26,6.,.161,.118,.021])
        weight=[5.,5.,3.1]
    def expand(v):
        return np.r_[v[:5],[v[5]]*3,[v[6]]*3,0.]
    def error(v):
        pred,_=stair(expand(v),len(rows)-1,sight)
        return np.r_[((pred-rows)/weight).ravel(),(v-x0)/std]
    fit=least_squares(error,x0,loss="soft_l1",f_scale=2.)
    return summary(expand(fit.x),len(rows)-1,sight,rows)


def north_fit(width=ridge_steps.WIDTH):
    # Compare with the independently registered flight to the east.
    # Use its width/rise only as weak priors. The upper grade near x=88
    # is a landscape estimate inherited from the previous surface.
    x0=np.array([73.76,164.66,1.111,-2.,width,.6,.578,.56,
                 ridge_steps.RISE,ridge_steps.RISE,ridge_steps.RISE,1.])
    std=np.array([1.43,1.1,.219,6.,.114,.177,.155,.184,.018,.018,.018,4.])
    n=len(NORTH)-1+len(UPPER)
    def error(q):
        pred,steps=stair(q,n,N_SIGHT)
        x,_,z=steps[-1]
        delta=pred[:len(NORTH)]-NORTH
        y=pred[len(NORTH):,2]-UPPER
        return np.r_[(delta/[7.,7.,4.6]).ravel(),(q-x0)/std,y/9.,
                     (z-7.382)/.496,(x-88.34)/2.94,
                     (q[2]-(rear.GRADE[21]+(q[0]-68.67)*.083))/.187,
                     np.diff(q[5:8])/.172,np.diff(q[8:11])/.0045]
    fit=least_squares(error,x0,loss="soft_l1",f_scale=2.61)
    return summary(fit.x,n,N_SIGHT,NORTH)

# Independent points along inner and outer curves. Left and right refer
# to the 2-12 front image. Two rows of the path need not share a pixel y.
SM=sensor("2-12",0,2367,.67)
L=np.array([
    (62,511),(171,486),(302,454),(420,424),(555,388),(691,349),
    (793,306),(852,279),(899,252),(925,201),(918,157),(897,117),(900,96),(924,81),(945,74)])
R=np.array([
    (711,632),(733,551),(758,486),(804,454),(899,387),
    (972,350),(1048,306),(1080,279),(1101,252),(1111,213),(1100,174),(1069,140),(1044,122),(1033,102),(1067,76),(1105,58)])


def points(x,y,z):
    return project(SM,np.stack(np.broadcast_arrays(x,y,z),axis=-1))


xnodes=np.array([67.53,69.95,72.54,75.67,78.11,81.04,84.14,87.01,90.89,94.4,98.01])
ynodes=np.array([46.327,46.448,46.581,46.89,47.28,48.51,49.13,48.98,49.6,51.13,51.76])
znodes=np.array([.33949,.33949,.36,.44,.56,.823,1.20,1.605,2.14,2.69,3.17])
wnodes=np.array([3.75,2.62,2.07,1.97,1.91,1.953,1.972,1.91,1.899,1.88,1.81])
sigy=np.array([.11,.24,.285,.377,.456,.57,.705,.754,.731,.886,1.118])
sigz=np.array([.016,.018,.028,.049,.117,.176,.216,.32,.364,.476,.64])
sigw=np.array([.273,.25,.18,.17,.17,.178,.178,.179,.18,.198,.203])
xl=np.linspace(xnodes[0],xnodes[-1],601)


def transform(y,z,w):
    curve=CubicSpline(xnodes,np.stack((y,z,w),axis=1))
    Y,Z,W=curve(xl).T
    dy,dz,dw=curve(xl,1).T
    u=W*.5/np.sqrt(1+dy**2)
    uv=[points(xl-a*u*dy,Y+a*u,Z) for a in (1.,-1.)]
    return uv,curve


def dcurve(coords,uv):
    # Minimize point to polyline distance independent of selected rows.
    a,b=uv[:-1],np.diff(uv,axis=0)
    q=coords[:,None,:]-a
    t=np.clip((b*q).sum(-1)/(b**2).sum(1),0.,1.)
    offset=q-t[:,:,None]*b
    return offset[np.arange(len(coords)),(offset**2).sum(-1).argmin(1)]


def residual(params,output=False,scale=1.):
    y,z,w=params.reshape(3,-1)
    (left,right),curve=transform(y,z,w)
    e=dcurve(L,left)
    f=dcurve(R,right)
    slope=curve(np.arange(69.,98.,.37),1)
    # Two figures side by side measure approximately 110 pixels from top of head
    # to path. Apply only a weak depth prior (~1.65 m under perspective).
    x=87.01
    uv=points(x,y[7],z[7])
    if output:return e,f,curve,uv,slope
    return np.r_[e.ravel()/5.,f.ravel()/5.,(y-ynodes)/sigy,(z-znodes)/sigz,
                 (w-wnodes*scale)/sigw,np.diff(y,n=2)/.395,np.diff(z,n=2)/.113,np.diff(w[2:])/.116,
                 np.maximum(0.,slope[:,1]-.165)/.026,np.minimum(0.,slope[:,1])/.009,
                 (uv-[1002,145])/[46.,32.]]

def curve_fit(scale=1.):
    fit=least_squares(lambda q:residual(q,scale=scale),np.r_[ynodes,znodes,wnodes],loss="soft_l1",f_scale=2.4)
    e,f,cv,uv,slope=residual(fit.x,True)
    return dict(knots=np.c_[xnodes,cv(xnodes)].round(6).tolist(),left_px=rms(e),
                right_px=rms(f),slope_range=np.ptp(slope[:,1]).round(5).item(),
                slope=slope[:,1].max().round(5).item(),centre=uv.round(3).tolist())


def apron():
    import dining as d
    import yun
    def ground(station,side,focal,uv,z):
        return backproject(rear.EYE[station],side,(focal,)*3,uv,2,z)[:,:2]
    def air(station,u,v,uv,z):
        from_above=yun.stations()[station]
        pts=backproject(from_above,"floor",(.33*(4352-u),.33*(4352-v),.33*4352),uv,2,z+d.Z)
        return np.stack(d.local(*pts[:,:2].T),axis=1)
    low=rear.GRADE[18]
    # Both borders of the pebble fork at 2-11, in the plane of the apron.
    side=ground("2-11","left",448.,[(120,523),(329,552),(666,601),(895,635),
                                   (0,581),(250,652),(489,717),(729,788),(894,840)],low)
    # Common slope, separate intercepts at x=71.
    which=np.arange(len(side))>=4
    matrix=np.stack((side[:,0]-71.,~which,which),axis=1)
    a,b,c=np.linalg.lstsq(matrix,side[:,1],rcond=None)[0]
    slope=dict(at_x71=[round(float(b),5),round(float(c),5)],dy_dx=round(float(a),6),
               width=float(np.round((b-c)/np.hypot(1.,a),5)),
               residual=rms(matrix@[a,b,c]-side[:,1]))
    middle=rear.GRADE[19]
    balls=np.vstack([ground("2-12","front",460.8,[(115,586)],middle),
                     ground("2-12","left",460.8,[(910,581)],middle)])
    up=air(2,4096,5632,[(726,186),(734,202)],middle)
    near=ground("2-11","back",486.4,[(341,599),(526,608),(273,696),(567,691),
                                    (172,795),(621,795),(1,968),(690,968)],low)
    return dict(road=near.round(4).tolist(),fork=slope,
                balls=balls.round(4).tolist(),top_view=up.round(4).tolist(),
                differences=np.linalg.norm(balls-up,axis=1).round(4).tolist())


def report():
    return dict(south=uniform(),north=north_fit(),lower_only=uniform(True),
                court=apron(),bend=curve_fit(),
                sensitivity=dict(southern=[uniform(width=w) for w in (1.5745,1.8945,2.2145)],
                                 northern=[north_fit(w) for w in (1.489,1.696)],
                                 middle=[curve_fit(s) for s in (.915,1.085)]))


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
