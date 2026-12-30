"""Lower residential loggias, approaches and holding walls.

The two gaps in each north eave are observable from the upper court.
Numbers of steps and the internal arrangement are provisional. Only
model the exterior route up to the closed door.
"""
from functools import lru_cache

import numpy as np
import shapely as sh
import gables as g
import student_paths as p

MIDS=((g.ENDS[1]+g.ENDS[2])*.5,(g.ENDS[3]+g.ENDS[4])*.5)
FOOT=11.453
WIDTH=1.784
STAIR=.349
BEGIN=8.681
HIGH=12.536
# Connector centres, in the frame of each wing. They can move within
# the north pavement without relocating the surveyed building axes.
EXIT={1:("n1",(4.25,4.219)), 2:("n2",(6.417,4.271)),
      3:("n3",(15.984,12.173)),4:("n4",(9.262,9.414)),
      5:("w5",(9.38,9.513)),6:("n6",(9.42,9.384,7.864)),
      7:("n7",(9.863,8.562,8.574))}
FALL=.314


def ports(i):
    for j in range(g.count(i)):
        for k,mid in enumerate(MIDS):
            yield j,k,mid


def routes(i):
    name,values=EXIT[i]
    primary=p.network()[name]
    for j,u in enumerate(values):
        xy=g.place(i,j,u,HIGH)
        station=primary.project(sh.Point(xy))
        end=primary.interpolate(station)
        yield j,u,sh.LineString([xy,end.coords[0]])


@lru_cache(maxsize=8)
def forecourt(i):
    spans=[]
    for j in range(g.count(i)):
        spans.append([g.place(i,j,u,HIGH) for u in (MIDS[0]-1.31,MIDS[1]+1.31)])
    long=sh.LineString([p for span in spans for p in span])
    shapes=[long.buffer(HIGH-FOOT+.082,cap_style="flat")]
    for _,_,route in routes(i):
        shapes.append(route.buffer(1.094 if i!=3 else 1.046,cap_style="flat"))
    area=sh.union_all(shapes).buffer(.247).buffer(-.247)
    return area.simplify(.004)


@lru_cache(maxsize=1)
def entries():
    return sh.union_all([forecourt(i) for i in EXIT])


def tread(data,x,y):
    """Return height on the deck or an interpolated step at eye pace."""
    for _,_,_,a,b,level,n,rise in data["ports"]:
        dx,dy=x-a,y-b
        if abs(dy)>6.03 or abs(dx)>1.05:continue
        u=g.C*dx+g.S*dy
        back=g.S*dx-g.C*dy
        # Begin the first eye-height transition on the apron. Clipping it
        # at the riser plane would jump half the step in one sample.
        if abs(u)>.5*WIDTH or back<-.072 or back>FOOT-5.752:continue
        return level-rise*sum(min(1.,max(0.,.5+(k*STAIR-back)/.144)) for k in range(n))
    return None


def height(data,x,y):
    h=tread(data,x,y)
    if h is not None:return h
    for a,b,dx,dy,top,rise,width,stations in data.get("hill",()):
        u=(x-a)*dx+(y-b)*dy
        side=(y-b)*dx-(x-a)*dy
        if abs(side)>width or u<-.072 or u>stations[-1]+.072:continue
        return top-rise*sum(min(1.,max(0.,.5+(u-t)/.144)) for t in stations)
    for x1,y1,x2,y2,triangles in data["aprons"]:
        if not (x1-.006<x<x2+.006 and y1-.006<y<y2+.006):continue
        for (a,b,z),(c,d,w),(e,f,r) in triangles:
            det=(c-a)*(f-b)-(e-a)*(d-b)
            u=((x-a)*(f-b)-(y-b)*(e-a))/det
            v=((y-b)*(c-a)-(x-a)*(d-b))/det
            if u>=-1.e-6 and v>=-1.e-6 and u+v<=1.000001:return z+u*(w-z)+v*(r-z)
    return None

def entry(i,j,k,stop):
    """Walk from the public way, turn into the loggia and stop at the sill."""
    _,u,r=list(routes(i))[j]
    at=lambda x,y:g.place(i,j,x,y)
    mid=MIDS[k]
    d=mid-u
    part=[r.interpolate(r.length*q).coords[0] for q in (1.,.66,.374)]
    part.append(at(u,HIGH+.68))
    if abs(d)>1.18:
        direction=1. if d>0 else -1.
        part.extend([at(u+.293*direction,HIGH+.133),at(u+.95*direction,HIGH),
                     at(mid-.923*direction,HIGH),at(mid-.254*direction,HIGH-.144)])
    part.extend([at(mid,HIGH-.578),at(mid,FOOT+.082),at(mid,FOOT-.95)])
    if stop<8.47:part.append(at(mid,8.711))
    part.append(at(mid,stop))
    return part


ENTRANCES={"GableDoor":("六舍 · 从弯道入北廊",6,1,0),
           "GableStoop":("一舍 · 从路边入东段凹廊",1,1,1),
           "GableCourt":("二舍 · 朝北院回望",2,1,0)}


def walks():
    answer=[]
    for key,(title,i,j,k) in ENTRANCES.items():
        route=entry(i,j,k,8.026 if key=="GableCourt" else 9.476)
        if key=="GableCourt":route.reverse()
        answer.append((key,title,.829,route))
    return answer
