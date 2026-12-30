"""The path behind 11 follows the hillside but matches the asphalt exactly."""
import numpy as np
import shapely as sh

import gables as g
import student_entries as e
import bays as b
from ribbons import triangulate,ground,lane
from entry_walk import grade,step
from palm_walk import record


def paving(c,s,label,xyz,faces,z,edge,material):
    if np.min(xyz[:,2]-z)<.009:
        raise ValueError(("Buried paving",label,xyz[np.argmin(xyz[:,2]-z)]))
    c.part(b.KEY,label).add(xyz.tolist(),faces.tolist(),material)
    record(s,xyz,faces)
    sides=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,idx,count=np.unique(np.sort(sides,axis=1),axis=0,return_counts=True,return_index=True)
    p=c.part(b.KEY,"sides")
    feet=np.c_[xyz[:,:2],z-.16]
    for i,j in sides[idx[count==1]]:
        if edge[i] and edge[j]:continue
        p.panel([xyz[i],feet[i],feet[j],xyz[j]],"cap_cold")


def stations(s,area,*cuts):
    """Insert grade breaks without making separate overlapping meshes."""
    lo,bottom,hi,top=area.bounds
    pieces=[]
    for a,b in zip((bottom-1.,*cuts),(*cuts,top+1.)):
        piece=area.intersection(sh.box(lo-1.,a,hi+1.,b))
        if piece.area<1.e-6:continue
        xy,triangles=triangulate(s,piece)
        pieces.append(xy[triangles])
    xy,faces=np.unique(np.concatenate(pieces).reshape(-1,2),axis=0,return_inverse=True)
    return xy,faces.reshape(-1,3)


def upper(c,s):
    shape,street=b.landing()
    s.reserve.append(shape.buffer(.949))
    lane(s,"十一舍北支路",sh.LineString([(b.MOUTH,127.633),(b.MOUTH,115.619)]),3.32)
    xy,faces=stations(s,shape.segmentize(.826),114.883,117.091,120.826)
    z=ground(s,xy)
    x,y=xy.T
    link=sh.distance(sh.points(xy),street)<.0001
    # Both preview grids use exactly the same sill levels. Keep the
    # forecourt nearly level next to the first riser in every bay.
    shelf=np.interp(x,[-474.,-467.,-462.,-457.,-449.8,-445.,-440.,-436.],
                    [5.205,5.286,5.254,5.225,5.074,5.041,4.993,4.982])
    fixed=(y<=114.8831)|link
    target=np.maximum(z+.055,shelf-.136*np.clip(y-114.883,0.,7.68))
    target[link]=z[link]+.088
    target=grade(xy,faces,z,target,fixed,.144)
    paving(c,s,"apron11",np.c_[xy,target],faces,z,link,"asphalt")
    for j,k,u in e.ports(11):step(c,11,j,k,u,s.student_walk)


def build(c,s):
    c.group(b.KEY,"山坡宿舍 · 北侧支路与门廊","road","2024 校图 · VR 3-11 · 3",
            (-416.289,88.801),confidence="Estimated oblique profiles. Entrance grades provisional.")
    upper(c,s)
    import bay_room
    bay_room.upper(c,s)
    c.camera("BankElevenLow","十一舍 · 北路望门前",
             (-458.585,126.248,5.813),(-458.504,114.317,6.284),24)
    c.camera("BankElevenGate","十一舍 · 西门台阶",
             (-467.484,116.536,6.818),(-469.773,111.089,6.512),22)
