"""A continuous, shared-edge apron and lane for each upper terrace."""
import numpy as np
import shapely as sh

import gables as g
import palm
import student_entries as e
import terraces as a
from ribbons import ground,lane,triangulate
from entry_walk import grade,step
from palm_walk import record


def street(c,s,i):
    axis=sh.LineString(a.LINES[i])
    lane(s,a.NAMES[i],axis,a.WIDTH[i])
    shape=a.pavement(i)
    if shape.geom_type!="Polygon":raise ValueError(("Disconnected",i,shape))
    s.reserve.append(shape.buffer(.76))
    xy,faces=triangulate(s,shape.segmentize(.844))
    x,y=xy.T
    z=ground(s,xy)
    pts=sh.points(xy)
    west=sh.distance(a.WEST,pts)<.0001
    east=sh.distance(palm.road(),pts)<.0001
    _,v=g.local(i,x,y)
    # Draw the pavement, apron and its two connecting ramps as a
    # single surface. They share every vertex even at a raised corner.
    h=g.plinth(i)-.354
    top=a.at(i,x)
    cap=np.clip((v-e.HIGH-.299)/np.maximum(.1,a.center(i,x)-y+v-e.HIGH-.299-.5*a.WIDTH[i]),0.,1.)
    target=h+cap*(top-h)
    target=np.maximum(target,z+.054)
    target[west]=z[west]+.098
    for j in np.flatnonzero(east):
        val=e.height(s.student_walk,x[j]+.0001,y[j])
        if val is None:raise ValueError(("No east tie",i,xy[j]))
        target[j]=val
    fixed=(v<e.FOOT+.391)|west|east
    top=grade(xy,faces,z,target,fixed)
    if np.min(top-z)<.009:raise ValueError(("Buried",i,xy[(top-z).argmin()],np.min(top-z)))
    xyz=np.c_[xy,top]
    record(s,xyz,faces)
    p=c.part(a.KEY,"lane"+str(i))
    p.add(xyz.tolist(),faces.tolist(),"concrete")
    pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,idx,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
    feet=np.c_[xy,z-.211]
    retaining=c.part(a.KEY,"banks")
    for b,d in pairs[idx[count==1]]:
        if (east[b] and east[d]) or (west[b] and west[d]):continue
        retaining.panel((xyz[b],feet[b],feet[d],xyz[d]),"foundation")
    for j,k,u in e.ports(i):step(c,i,j,k,u,s.student_walk)


def build(c,s):
    c.group(a.KEY,"山坡宿舍 · 支路与门前平台","road","VR 3-01 · 3-05 · 3-13",
            (-451.842,65.122),confidence="Oblique photography. Estimated grades and entrance layout.")
    for i in a.LINES:street(c,s,i)
