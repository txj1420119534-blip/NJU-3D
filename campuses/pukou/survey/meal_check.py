"""Actual mesh support under the five staircases of the service court.

Use 14 mm offsets on either side of each nosing. A millimetre checks
numerical construction and is not the precision of the estimates.
"""
import json
import numpy as np

import refectory_east as g
import dining as d
from monument_check import profile
from plaza_check import sample

FLIGHTS=("delivery","corner_step","north_step","cafe_steps","gallery_step")
CLOSED=FLIGHTS+("service_ramp","east_wings","gallery_header","galleries",
                "side_returns","lower_bend","service_court")


def crop(t):
    lo,hi=t.min(1),t.max(1)
    return t[(lo[:,0]<62)&(hi[:,0]>-11.)&(lo[:,1]<51.)&(hi[:,1]>-40.)]


def grid(x,y):
    return np.stack(np.meshgrid(x,y),axis=-1).reshape(-1,2)


def test(meta,parts,roads):
    if meta.get("supply")!=json.loads(json.dumps(g.PROFILES)):
        raise ValueError("Missing or stale service flight data")
    road=np.concatenate(roads)
    report={}
    total=0
    for name,row in zip(FLIGHTS,g.FLIGHTS):
        axis,centre,width,toe,run,count,end,foot,top=row
        u=centre+np.linspace(-width*.5+.235,width*.5-.235,51)
        steps=toe+np.arange(count)*run
        t=np.concatenate([road,parts[name]])
        gap=.014*np.sign(run)
        err=0.
        for k,dv in enumerate((-gap,gap)):
            xy=grid(u,steps+dv)
            if not axis:xy=xy[:,::-1]
            expected=np.repeat(foot+(np.arange(count)+k)*(top-foot)/count,len(u))
            actual=sample(t,xy,expected,name,.001)
            err=max(err,np.max(abs(expected-actual)))
            total+=len(xy)
        xy=grid(u,np.linspace(steps[-1]+gap,end-gap,9))
        if not axis:xy=xy[:,::-1]
        sample(t,xy,top,name+" landing",.001)
        report[name]=dict(steps=count,rise_m=(top-foot)/count,going_m=abs(run),
                          nosing_samples=2*len(u)*count,landing_samples=len(xy),
                          max_error_m=round(float(err),7))
    # Test the two seams 15 mm inside and outside. Include the soffit
    # and its lights in the clear headroom.
    xs=np.linspace(d.DEPTH+.269,g.CLEAR-.241,43)
    gy=np.linspace(-g.SPAN+.015,g.SPAN-.015,333)
    ys=np.r_[gy,np.linspace(g.SPAN+.015,g.RAMP_TOE-.015,235),g.RAMP_TOE+.015]
    xy=grid(xs,ys)
    want=np.interp(xy[:,1],[g.SPAN,g.RAMP_TOE],[g.LEVEL,g.ROAD])
    actual=sample(np.concatenate([road,parts["service_ramp"]]),xy,want,"gallery",.001)
    report["deck"]=dict(samples=len(xy),max_error_m=round(float(abs(actual-want).max()),7))
    xy=grid(xs,gy)
    t=np.concatenate(list(parts.values()))
    ceiling=profile(t[t[:,:,2].min(1)>g.LEVEL+.019],xy,True)
    clearance=ceiling-g.LEVEL
    if not np.isfinite(clearance).all() or min(clearance)<3.78:
        raise ValueError(("Under gallery",xy[clearance.argmin()],min(clearance)))
    report["head"]=dict(samples=len(xy),minimum_m=round(float(min(clearance)),6))
    # Test the independent road fill and both new western connections.
    def path(label,x,y):
        xy=grid(x,y)
        a=profile(road,xy,False).reshape(len(y),len(x))
        dz=max(abs(np.diff(a,axis=i)).max() for i in (0,1))
        if not np.isfinite(a).all() or dz>.025:raise ValueError((label,dz))
        report[label]=dict(samples=len(xy),largest_change_m=round(float(dz),6))
    path("lane",np.linspace(57.045,59.247,46),np.linspace(-37.963,45.749,1676))
    path("south",np.linspace(-10.48,57.42,1360),np.linspace(-38.513,-36.065,51))
    path("north",np.linspace(-10.48,20.768,627),np.linspace(36.31,39.95,74))
    return total,report
