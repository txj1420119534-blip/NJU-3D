"""Approximate tower spacing across a canal behind the east-bank houses."""
from math import atan2,hypot

import numpy as np
import shapely as sh
from shapely.affinity import translate

from geometry import FIT,rect,rotate
from surroundings import geo,polygon
from shadows import WEST,EAST,ORIGIN

ESTATE='south_east_estate'
# Same provisional district outline used by surroundings.skyline.
ZONE=polygon(geo([(490,458),(504,455),(537,466),(525,503),(487,498)]))


def old_rows(boxes):
    mid=boxes.mean(1)
    size=np.ptp(boxes,axis=1)
    hit=sh.contains_xy(ZONE,mid[:,0],mid[:,1])
    base=np.flatnonzero(hit&(boxes[:,:,2].min(1)<0)&(size[:,2]>4)&(size[:,0]>20))
    levels=np.rint((size[base,2]-.041)/3.15).astype(int)
    remove=np.concatenate([np.arange(i,i+5+2*((n+1)//2)) for i,n in zip(base,levels)])
    if len(base)!=46 or not np.array_equal(remove,np.arange(len(boxes)-938,len(boxes))):
        raise ValueError('review the far parcel')
    return remove


def place(ground):
    # Never require an OSM road or ditch to move to suit a lower-resolution
    # roof strip. Fit the estimated mass or leave the outlier out.
    flags=[]
    placed=[]
    footprints=[]
    setbacks=ground.buffer(-1.,quad_segs=2)
    for name,rows,angle in [('w',WEST,-atan2(.108,1.)),('e',EAST,-atan2(.26,1.))]:
        for j,(u,v,w,n) in enumerate(rows):
            x=ORIGIN[0]+10*u-FIT['E0']
            y=ORIGIN[1]-10*v-FIT['N0']
            width=10*w
            depth=15.+.426*(j%3)
            # At most 15 m (1.5 TCI pixels) of translational adjustment.
            a=sh.Polygon(rect(x,y,width+1.1,depth+1.82,angle))
            free=setbacks.difference(sh.union_all(footprints).buffer(3.1,quad_segs=2))
            sh.prepare(free)
            key=name+str(j)
            for dx,dy in sorted(((i,k) for i in range(-15,16) for k in range(-15,16)
                                 if i*i+k*k<=225),key=lambda q:hypot(*q)):
                b=translate(a,dx,dy)
                if free.contains(b):
                    footprints.append(b)
                    placed.append([key,x+dx,y+dy,width,depth,angle,n,dx,dy])
                    break
            else:flags.append(key)
    outer=sh.union_all(footprints)
    return dict(placements=placed,skipped=flags,estimated=True,prior_towers=46,
                prior_boxes=938,
                min_edge_m=round(float(ground.boundary.distance(outer)),4),
                max_shift_m=round(max(hypot(*p[-2:]) for p in placed),4))


def install(scene,ground):
    info=place(ground)
    m=scene.part('12_context',ESTATE,'东南远景 | 河道两侧条带估读',level=3)
    for i,(key,x,y,w,d,a,n,dx,dy) in enumerate(info['placements']):
        tint=('shell','mist','ivory','cloud','mist')[i%5]
        h=n*3.14+.74
        def build(material,u,v,z,W,D,H):
            X,Y=rotate(u,v,a)
            m.box(material,x+X,y+Y,z,W,D,H,a)
        build(tint,0,0,h*.5-.096,w,d,h+.192)
        build('alloy',0,0,h+.165,w+.527,d+.441,.533)
        build('dust',0,0,h+1.32,w*.32,d*.49,2.013)
        for side in (-1,1):
            # Narrow return windows interrupt the white flank visible
            # at G08. Small balconies are grouped into vertical bays.
            build('distant_window',side*w*.5,-d*.18,h*.5,.23,1.873,h*.86)
            build('shell',side*.316*w,0,h*.46,w*.084,d+1.22,h*.935)
            for floor in range(n):
                z=2.088+3.14*floor
                build('distant_window',0,side*(d*.5+.033),z,w*.945,.21,1.58)
    return info
