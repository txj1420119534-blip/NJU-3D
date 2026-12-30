"""Raised approaches behind 8. The rear of each slab retains the hill."""
from math import atan2

import numpy as np
import shapely as sh

import bays as b
import eight_lane as a
import student_entries as e
import student_paths
from bay_walk import paving
from ribbons import ground,triangulate,lane,cover
from entry_walk import step,grade
from palm_walk import record


def long_sections(s,area,at):
    x,y,u,v=area.bounds
    pieces=[]
    for left,right in zip([x-1.,*at],[*at,u+1.]):
        zone=area.intersection(sh.box(left,y-1.,right,v+1.))
        if zone.area<1.e-6:continue
        xy,ids=triangulate(s,zone)
        pieces.append(xy[ids])
    xy,ix=np.unique(np.round(np.concatenate(pieces).reshape(-1,2),8),axis=0,return_inverse=True)
    return xy,ix.reshape(-1,3)


def street(c,s):
    lane(s,"八舍北路",a.path(),a.LANE)
    shape,west,east=a.pavement()
    xy,f=long_sections(s,shape.segmentize(1.41),[-375.,-359.,-344.,-337.38,-327.002,-316.,-304.])
    z=ground(s,xy)
    x,y=xy.T
    h=np.maximum(a.datum(x),z+.055)
    # triangulate already rounds to binary32. Up to 15.26 micrometres
    # of rounding here must not turn an edge control into a free vertex.
    ring=sh.distance(sh.points(xy),west)<.00004
    link=sh.distance(sh.points(xy),east)<.00004
    h[ring]=z[ring]+.083
    h[link]=z[link]+student_paths.LEVEL
    # The forecourt is level with the single shared edge.
    h=grade(xy,f,z,h,ring|link|((x>=-337.38)&(x<=-327.002)),.126)
    xyz=np.c_[xy,h]
    paving(c,s,"lane8",xyz,f,z,ring|link,"service")
    # The partial north layout omits the southern student network. Retain
    # the receiving street between both junctions in this preview only.
    if student_paths.KEY not in c.groups:
        end=east.intersection(sh.box(-380.601,49.,-282.,104.141))
        cover(s,c.part(b.KEY,"east8"),end,"asphalt",student_paths.LEVEL)
    return xyz[f]


def route(c,s):
    for i,(q,h) in enumerate(zip(a.platforms(),(*a.Z,a.PORCH))):
        s.reserve.append(q.buffer(.775))
        xy,faces=triangulate(s,q.segmentize(.967))
        z=ground(s,xy)
        pts=np.c_[xy,np.full(len(xy),h)]
        edge=sh.distance(sh.points(xy),a.outline())<1.e-6 if i==3 else np.zeros(len(xy),bool)
        paving(c,s,"porch8_"+str(i),pts,faces,z,edge,"walk" if i<3 else "asphalt")
    for j,k,u in e.ports(8):step(c,8,j,k,u,s.student_walk)


def flights(c,s):
    # Local +X descends the hill. The rest between sections is a separate
    # tread, so both the handrail and the camera go level for its full run.
    p=c.part(b.KEY,"flight8")
    q=c.part(b.KEY,"rail8",1)
    w=a.WIDE*.5
    for x,y,dx,dy,first,last,span in a.stairs():
        angle=atan2(dy,dx)
        stations=np.r_[0.,np.cumsum(span)]
        d=stations[-1]
        height=np.linspace(first,last,len(stations)+1)
        step_h=height[0]-height[1]
        s.student_walk.setdefault("hill",[]).append([x,y,dx,dy,first,step_h,w,stations.tolist()])
        s.free(x+dx*d*.5,y+dy*d*.5,d,w*2,angle)
        with p.at(x,y,0.,angle),q.at(x,y,0.,angle):
            for j,(lo,hi) in enumerate(zip(stations,stations[1:])):
                h=height[j+1]
                # Face the lower end of each step, and cast the retaining
                # wall down to the underlying terrain at the outer edge.
                p.block(lo,hi,-w,w,last-3.14,h-.054,"cap_cold")
                p.block(lo,hi,-w,w,h-.054,h,"stair")
                for r in (.049,.084):
                    q.top(hi-r,0.,h+.002,.013,w*2-.224,"joint")
                q.box(hi+.004,0.,h-.031,.019,2*w-.011,.049,"stone")
                corners=np.array([p.pos(u,v,h) for u,v in [(lo,-w),(hi,-w),(hi,w),(lo,w)]])
                record(s,corners,np.array([[0,1,2],[0,2,3]]))
            for side in (-1,1):
                wall=side*(w-.026)
                q.block(-.136,0.,wall-.061,wall+.061,first-.348,first+.087,"stone")
                for j,(lo,hi) in enumerate(zip(stations,stations[1:])):
                    h=height[j+1]
                    q.block(lo,hi,wall-.061,wall+.061,h-.307,h+.087,"stone")
                segments=[]
                for j,v in enumerate(stations):
                    if j and v-stations[j-1]>.75:
                        segments.append((v-.327,height[j]))
                    segments.append((v,height[j]))
                segments=[(-.339,first),*segments,(d+.324,last)]
                for u0,u1 in zip(segments,segments[1:]):
                    for h in (.463,.894):
                        q.tube((u0[0],wall,u0[1]+h),(u1[0],wall,u1[1]+h),
                               .031 if h>.5 else .019,"rail",8)
                for j,(u,h) in enumerate(segments):
                    if j%3 and j!=len(segments)-1 and not (j and u-segments[j-1][0]>.65):continue
                    q.tube((u,wall,h-.223),(u,wall,h+.894),.027,"rail",8)
                c.obstacle(b.KEY,*p.pos(d*.5,wall,last-.216)[:2],d+.622,.118,last-.216,first-last+1.14,angle)


def build(c,s):
    deck=street(c,s)
    route(c,s)
    flights(c,s)
    import eight_yard,eight_street,eight_wood
    key=eight_yard.gateway(c,s)
    eight_yard.wall(c,s,key)
    eight_street.build(c,s,deck)
    eight_wood.build(c,s)
    import eight_fieldwalk
    eight_fieldwalk.build(c,s)
    c.camera("BankEightNorth","八舍 · 北路与三级台地",(-334.149,101.246,23.639),
             (-341.216,54.641,3.253),24)
    c.camera("BankEightDoor","八舍 · 由北路望主梯",(-334.772,63.511,2.439),
             (-335.389,54.766,3.288),21)
    c.camera("BankEightStair","八舍 · 半层平台与高区",
             (-348.271,55.179,4.297),(-356.715,55.233,6.575),21.)
    c.camera("BankEightDrop","八舍 · 高低翼间接续",
             (-359.775,55.279,7.471),(-352.385,55.061,4.672),23.)
    c.camera("BankEightLink","八舍 · 北路望思源弯道",
             (-367.114,64.473,3.479),(-342.797,62.876,2.223),26.)
    c.camera("BankEightRise","八舍 · 从东端回望",
             (-318.063,52.431,1.396),(-331.366,54.643,1.996),23.)
