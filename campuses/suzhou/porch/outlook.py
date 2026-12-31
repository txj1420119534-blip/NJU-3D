"""East-bank low roofs and relief for all views, in UTM grid metres.

Sources and limitations in ../notes/horizon.md and ../survey/NOTICE.txt.
OSM w896835035 © OpenStreetMap contributors (ODbL 1.0). Plot only.
"""
import json
from math import atan2
from pathlib import Path
import sys

import numpy as np
import shapely as sh

ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT/'campus'),str(ROOT/'survey')]
from geometry import FACES,rect,rotate
from lake_bay import LAND,SECTOR,coast
from terrain import fill
from eastbank import ID,frame

CONTEXT='12_context'
CITY='housing_skyline'
ISLAND='island_houses'
RIDGE='taihu_east_hills'
DATA=ROOT/'survey'


def hills(s):
    """Continuous surface through shared vertices. Hide the outer edge."""
    data=json.loads((DATA/'foothills.json').read_text())
    step,unit=data['step_m'],data['unit_m']
    m=s.part(CONTEXT,RIDGE,'东南远山 | 相对地表与远处平原',level=3)
    points={}
    for j,i,*values in data['runs']:
        for col,height in enumerate(values,i):
            points[col,j]=height*unit
    if len(points)!=data['nodes']:raise ValueError('overlapping samples')
    # The SW skirt reaches the Taihu margin. Each retained sample has
    # up to a full grid diagonal of triangles around it, including its
    # border triangles. Keep even those triangles off the water.
    lake=coast()
    ids0=list(points)
    xy=np.array(ids0)*step
    take=sh.contains_xy(lake.buffer(195),*xy.T)
    fringe=sh.distance(lake,sh.points(xy[take]))
    for i,d in zip(np.flatnonzero(take),fringe):
        if d<=70.:del points[ids0[i]]
        else:points[ids0[i]]*=min(1.,(d-70.)/99.)
    deck={(i+x,j+y) for i,j in points for x in (-1,0) for y in (-1,0)}
    keys=sorted({(i+x,j+y) for i,j in deck for x in (0,1) for y in (0,1)})
    ids={k:n for n,k in enumerate(keys)}
    coords=np.array([(i*step,j*step,points.get((i,j),LAND-.22)) for i,j in keys])
    planar=np.linalg.norm(coords[:,:2],axis=1)
    if planar.min()<4500 or np.any(sh.contains_xy(lake,*coords[:,:2].T)):
        raise ValueError('overlapping surveyed surfaces')
    start=m.verts(coords)
    for i,j in sorted(deck):
        a,b,c,d=(ids[i+x,j+y] for x,y in ((0,0),(1,0),(1,1),(0,1)))
        # Use the shorter 3-D diagonal. Use both triangles at the skirt.
        diag=abs(coords[a,2]-coords[c,2])<=abs(coords[b,2]-coords[d,2])
        faces=[(a,b,c),(a,c,d)] if diag else [(a,b,d),(b,c,d)]
        m.index(start,faces,'far_land')
    # Limited plain meets the previously meshed bay along its east and
    # south edges. No second water surface or replacement of the bay.
    outer=sh.box(-11400,-23200,22400,9980).intersection(
        sh.Point(0.,0.).buffer(23650.,quad_segs=24))
    if not sh.contains_xy(outer,*coords[:,:2].T).all():
        raise ValueError('incomplete plain')
    fill(m,'far_land',outer.difference(SECTOR),LAND)
    return dict(cores=data['cores'],step_m=step,nodes=len(points),skirt=len(keys)-len(points),
                removed_near_water=data['nodes']-len(points),
                cells=len(deck),min_range_m=round(float(planar.min()),3),
                max_range_m=round(float(planar.max()),3),peak_m=round(float(coords[:,2].max()),2))


def district(s,audit,site,outer):
    """Splice out only boxes of the original twenty inferred towers."""
    v,f,materials,t=audit.data(CITY)
    if not np.array_equal(t,[[0,0,0,0,1]]):raise ValueError('frame')
    boxes=v.reshape(-1,8,3).astype(float)
    mid=boxes.mean(1)
    size=np.ptp(boxes,axis=1)
    if not np.array_equal((f.reshape(-1,6,4).astype(int)-
            8*np.arange(len(boxes))[:,None,None]),np.tile(FACES,(len(boxes),1,1))):
        raise ValueError('non-box component')
    hit=sh.contains_xy(site,mid[:,0],mid[:,1])
    base=np.flatnonzero(hit&(boxes[:,:,2].min(1)<0)&(size[:,2]>4)&(size[:,0]>20))
    levels=np.rint((size[base,2]-.041)/3.15).astype(int)
    # body, parapet, cap, two bands every other floor, two returns
    remove=np.concatenate([np.arange(i,i+5+2*((n+1)//2)) for i,n in zip(base,levels)])
    if (len(base)!=20 or not np.array_equal(remove,np.arange(9170,9564)) or
            not hit[remove].all()):
        raise ValueError('review urban mask')
    keep=np.delete(np.arange(len(boxes)),remove)
    if np.any(sh.intersects(sh.polygons(boxes[keep,:4,:2]),site)):
        raise ValueError('other mapped buildings')
    if outer:
        from towers import old_rows
        keep=np.delete(keep,old_rows(boxes[keep]))
    old=audit.parts[CITY]
    m=s.part(CONTEXT,CITY,'校外居住街区 | 部分实测轮廓与估算体量',level=old['lod'])
    m.verts(boxes[keep].reshape(-1,3))
    m.faces.extend(f[:len(keep)*6].ravel())
    m.mat.extend(materials.reshape(-1,6)[keep].ravel())
    return dict(prior_floor_counts=levels.tolist(),boxes_removed=len(remove),
                boxes_kept=len(keep),old_peak_m=round(float(boxes[remove,:,2].max()),3))


def yard(audit,site):
    v,f,_,t=audit.data('yards')
    if not np.array_equal(t,[[0,0,0,0,1]]):raise ValueError('city frame')
    q=sh.polygons(v[f,:2])
    return sh.union_all(q[sh.intersects(q,site)]).intersection(site)


# Centreline, street edges, number of masses. Each band can be edited
# independently. Broken groups and end rows are hypotheses. See eastbank.py.
WEST=[(-170,-100,-8,3),(-151,-102,-8,3),(-125,-103,-8,3),
      (-99,-105,-8,3),(-75,-105,-8,3),(-51,-103,-8,3),
      (-25,-92,-8,3),(6,-85,-8,3),(39,-76,-8,2),(66,-73,-8,2),
      (90,-78,-8,2),(113,-95,-8,3),(139,-106,-10,3),(169,-104,-17,3)]
EAST=[(-110,1,48,1),(-77,1,88,2),(-43,1,94,2),
      (-9,1,94,2),(25,1,94,2),(61,1,94,2),(93,1,88,2),(127,1,74,2)]


def make_house(m,x,y,a,width,depth,levels,number):
    wall=('cloud','shell','cloud','white','shell')[number%5]
    tile=('tile','slate','grey_tile','tile')[number%4]
    eave=3.08*levels+.24
    d=depth*.5
    w=width*.5
    rise=2.31 if levels<=3 else 2.72
    high=eave+rise
    def pt(u,v,z):
        dx,dy=rotate(u,v,a)
        return x+dx,y+dy,z
    def box(c,u,v,z,w,d,h):
        X,Y,Z=pt(u,v,z)
        m.box(c,X,Y,Z,w,d,h,a)
    box(wall,0,0,eave*.5-.082,width,depth,eave+.164)
    # Closed gable ends and two independently sloping ceramic leaves.
    for side in (-1,1):
        end=[pt(side*w,-d,eave),pt(side*w,d,eave),pt(side*w,0,high)]
        m.poly(wall,end if side==1 else end[::-1])
        ya, yb=sorted((0.,side*(d+.39)))
        z=lambda v:high+.19-rise*abs(v)/d
        m.inclined(tile,[(X,Y) for X,Y,_ in (pt(u,v,0.) for u,v in
            [(-w-.3,ya),(w+.3,ya),(w+.3,yb),(-w-.3,yb)])],
            [z(ya),z(ya),z(yb),z(yb)],.207)
        # Simplified window groups, recessed stair stripe, end openings.
        for i in range(levels):
            for j in (-1,1):
                box('distant_window',j*w*.517,side*(d+.026),i*3.08+1.726,
                    w*.657,.138,1.354)
            box('distant_window',side*(w+.024),d*.32,i*3.08+1.731,.14,1.221,1.39)
        box('mist',0,side*d,eave*.5,1.71,.452,eave-.08)
        box('slate',0,side*(d+.235),eave*.51,.943,.104,eave*.865)
    box('tile',0.,0.,high+.19,width+.82,.22,.21)
    return high+.295


def homes(s,audit,outer=False):
    site,ctr,basis=frame()
    strips=json.loads((DATA/'eastbank.json').read_text())
    if (strips['way']!=ID or np.linalg.norm(ctr-strips['centre_m'])>.001 or
            not np.allclose(basis,strips['axes'],atol=1e-5)):
        raise ValueError('registration')
    old=district(s,audit,site,outer)
    usable=yard(audit,site)
    roofs=[]
    areas=[]
    angle=atan2(basis[0,1],basis[0,0])
    m=s.part(CONTEXT,ISLAND,'隔河街区 | 白墙灰顶组团推定',level=3)
    for rows,west in [(WEST,True),(EAST,False)]:
        for row,(v,lo,hi,num) in enumerate(rows):
            span=(hi-lo)/num
            for j in range(num):
                n=len(roofs)
                u=lo+(j+.5)*span
                slope=.064 if west and 1<=row<=5 else .0
                adj=slope*(u+54.)+(.65 if (row+j)%2 else -.65)
                x,y=ctr+np.array([u,v+adj])@basis
                w=span-(5.6 if west else 6.9)
                d=(10.56 if west else 12.46)+.28*(n%3)
                count=(2 if n%9==2 else 3) if west else (4 if n%4==0 else 5)
                a=angle+atan2(slope,1.)
                area=sh.Polygon(rect(x,y,w+.88,d+.81,a))
                if not usable.contains(area) or any(b.intersects(area) for b in areas):
                    raise ValueError(('roof over boundary',row,west,u,v,area.difference(usable).area))
                areas.append(area)
                top=make_house(m,x,y,a,w,d,count,n)
                roofs.append([float(x),float(y),a,w,d,count,top])
    return old|dict(osm_way=ID,estimated=True,roofs=roofs,new_peak_m=max(q[-1] for q in roofs),
                     min_edge_m=round(usable.boundary.distance(sh.union_all(areas)),4))
