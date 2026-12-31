"""Staggered bay rows and the junction at the foot of the nine steps.

The centre is an uninterrupted slab. The two pedestrian shoulders,
the west fork and the parking dividers follow separate edges. Preserve
the fitted grades at the school stairs and both Yuhui aprons.
"""
from math import cos,sin,tau
from random import Random

import numpy as np
import shapely as sh

import plaza
import yu
import avenue_bays as b
from park_turn import world
from ribbons import cover


def outline():
    # The two rows at the tee are parallel only in the far view.
    # Leave a strip beside the western hedge, not a curb through it.
    west=(*b.EXIT,*b.SOUTH_TURN[1:],*b.NORTH_TURN,plaza.world(plaza.SOUTH_FLIGHT,plaza.HATCH_END),
          plaza.world(plaza.EDGE,plaza.HATCH_END),*b.NORTHWEST)
    # Return the base 18 mm beneath the lip to cover the rounding
    # tolerance of both independently exported wedge edges.
    foot=yu.world(yu.ROAD_END+.018,b.SOUTH_LIP)
    top=yu.world(yu.ROAD_END+.018,yu.ABOVE)
    east=(*b.ENTRY,foot,top,(11.255,-198.19),(11.255,-192.))
    slab=sh.Polygon([*west,*reversed(east)])
    if not slab.is_valid:raise ValueError(sh.is_valid_reason(slab))
    return slab


def lips():
    # Infill along the street side of the two extant wedges. There is
    # no additional horizontal landing across their sloping surfaces.
    lo=sh.Polygon([(yu.ROAD_END,b.SOUTH_LIP),(100.461,b.SOUTH_LIP),
                   (101.743,-11.475),(103.061,-10.821),(104.736,-10.392),
                   (107.14,-10.364),(yu.WEST,-10.261),(yu.WEST,yu.EDGE),
                   (yu.ROAD_END,yu.EDGE)])
    # The planted return narrows next to the two palms in 1-04 f.
    hi=sh.Polygon([(yu.ROAD_END,yu.INNER),(yu.WEST,yu.INNER),
                   (112.219,11.451),(109.831,13.419),(106.113,15.278),
                   (101.934,b.NORTH_LIP),
                   (101.091,16.737),(b.ISLAND_EDGE,17.52),(b.ISLAND_EDGE,yu.BOTTOM),
                   (yu.ROAD_END,yu.BOTTOM)])
    return (lo,hi)


def grade(xy,z):
    # At the south tee the wedge merges into Kongzi Road. The centre
    # falls southward on the same grid as the lawn and parking rows.
    x,y=xy.T
    a=np.clip((-y-278.)/7.,0.,1.)
    return z+(b.LEVEL-b.HEIGHT)*a-.0011*np.clip((x-8.)/1.32,0.,1.)*(1-a)


def gradient(x,y):
    u=yu.local(x,y)[0]
    return yu.Z+yu.LANE+(yu.CARPET-yu.LANE)*(u-yu.ROAD_END)/(yu.WEST-yu.ROAD_END)


def shelf(s,p,shape,mat,dz=0.,walls=False):
    def match(xy,z):
        return np.array([gradient(x,y)+dz for x,y in xy])
    cover(s,p,world(shape),mat,b.HEIGHT+dz,walls,adjust=match)


def long_lane(s,p):
    # Retain the old road at either end, from the gate ramp to the
    # transverse lane and from the north trees to the divided avenue.
    for y,z in ((-431.,-382.51),(-191.99,-156.)):
        a,bx=-.71,23.93
        s.strip(p,(a,y),(a,z),bx,"concrete",.058,2.13)
        for side in (-1,1):
            x=a+side*(bx*.5-.12)
            s.strip(s.grades,(x,y),(x,z),.24,"edge",.087,2.)
    for y,z in ((-382.55,-382.49),(-192.01,-191.95)):
        s.strip(p,(-12.675,(y+z)/2),(11.255,(y+z)/2),z-y,"concrete",.064,2.1)


def field(s):
    p=s.p
    long_lane(s,p)
    shape=outline()
    i=len(p.faces)
    panels(s,p,shape)
    for patch in lips():
        shelf(s,p,patch,"bays_slab",walls=True)
    # Retain only the upward faces. Small joints and paint do not add
    # steps to the walking surface in the interactive model.
    xyz=np.asarray(p.vertices,dtype="f4")[np.asarray(p.faces[i:])].astype(float)
    up=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]>1.e-8
    s.c.avenue_road=xyz[up].reshape(-1,9).round(6).tolist()
    boundaries(s)
    paving(s,shape)
    hardware(s)
    marks(s)


def boundaries(s):
    # Thin stone stops on the lawn side of the arrows. Keep openings
    # at the gate and both pedestrian spurs. The western approach opens
    # as a fan instead of carrying its raised edge across the traffic.
    patches=[]
    for line in (b.EXIT,b.ENTRY,(*b.NORTH_TURN,plaza.world(plaza.SOUTH_FLIGHT,plaza.HATCH_END)),
                 b.NORTHWEST[1:-2],b.SOUTH_TURN):
        patches.append(sh.LineString(line).buffer(.083,cap_style="flat"))
    edge=sh.union_all(patches)
    crossing=sh.box(-18.77,-321.,-14.115,-315.41).union(sh.box(12.,-335.3,18.41,-330.44))
    edge=edge.difference(crossing)
    cover(s,s.grades,edge,"bays_kerb",b.HEIGHT+.06,adjust=grade)
    # Short stones at the two hedge ends stop outside the full clear
    # interval of the lower flight (Y -277.908 to -261.039).
    for x,y in ((-12.919,-278.535),(-12.609,-260.41)):
        cover(s,s.grades,sh.box(x-.081,y-.464,x+.079,y+.464),"bays_kerb",b.HEIGHT+.034,adjust=grade)


def paint(s,p,r,index):
    # Small direction arrows. Split into two convex figures before
    # intersecting the draped road triangles in markings.project.
    a=r.point(index,.16)
    b0=r.point(index,.686)
    s.strip(p,a,b0,.077,"paint")
    u=r.point(index-.073,.371)
    v=r.point(index+.073,.371)
    s.markings.append((p,sh.Polygon([r.point(index,.086),u,v]),"paint"))


def marks(s):
    p=s.c.part("land","bayLines",1)
    for row in (*b.ROWS,*b.SOUTH):
        s.strip(p,row.point(0),row.point(row.count),.102,"paint")
        for i in range(row.count+1):
            s.strip(p,row.point(i),row.point(i,row.depth),.103,"paint")
            if i<row.count and row not in b.PARALLEL:paint(s,p,row,i+.5)
    for row in b.PARALLEL:
        for i in range(row.count):
            s.strip(p,row.point(i+.126,.817),row.point(i+.24,.817),.078,"paint")
            t=row.point(i+.074,.817)
            a=row.point(i+.133,.668)
            z=row.point(i+.133,.966)
            s.markings.append((p,sh.Polygon([a,t,z]),"paint"))

def repair():
    # Irregular rectangular renewal in 1-04, not the circular stitching
    # mask on the 1_d cube face. The edges are deliberately imperfect.
    rng=Random(76764)
    a,c,u,v=b.PATCH
    boundary=[]
    for l,r in (((a,v),(a,u)),((a,u),(c,u)),((c,u),(c,v)),((c,v),(a,v))):
        for j in range(24):
            k=j/24
            boundary.append(tuple((1-k)*x+k*y+(rng.uniform(-.061,.047) if j else 0.)
                                  for x,y in zip(l,r)))
    return world(sh.Polygon(boundary))


def panels(s,p,shape):
    """Partition the upper surface. No coplanar strips over the road."""
    patch=repair()
    interval=shape.intersection(sh.box(-31.,b.JOINT[0],18.,b.JOINT[1]))
    x,y=b.HATCH
    lid=interval.intersection(sh.box(x,b.JOINT[0],y,b.JOINT[1]))
    def bed(finish,mat):
        if not finish.is_empty:cover(s,p,finish,mat,b.HEIGHT,False,adjust=grade)
    bed(patch,"bays_repair")
    bed(interval.difference(lid),"bays_field")
    bed(lid,"bays_inset")
    rest=shape.difference(interval).difference(patch)
    # Long casts. Boundaries continue south, too faint to count every
    # panel independently. Adjacent sections share the surveyed edges.
    strips=(38.,*b.TILES,133.)
    colours=("bays_slab","bays_field","bays_cloud","bays_plain","bays_dry",
             "bays_field","bays_plain","bays_cloud","bays_plain","bays_slab")
    for u,v,mat in zip(strips[:-1],strips[1:],colours,strict=True):
        bed(world(sh.box(u,-140.,v,90.)).intersection(rest),mat)
    # Along the exposed perimeter, return the slab into the ground.
    band=shape.difference(shape.buffer(-.028,join_style="mitre"))
    cover(s,s.c.part("land","bayRim",1),band,"bays_kerb",b.HEIGHT-.009,True,adjust=grade)


def paving(s,shape):
    q=s.c.part("land","bayCuts",1)
    # A joint painted at the same nominal elevation as the deck must
    # not cross the rough repair or the transverse reconstruction.
    clipped=shape.difference(repair())
    lines=[]
    def cut(start,end,w=.022):
        lines.append(sh.LineString([start,end]).buffer(w*.5,cap_style="flat"))
    for i in range(-31,19):
        v=2.137+3.669*i
        cut(yu.world(63.,v),yu.world(102.,v),.018 if i%4 else .028)
    for x in b.TILES:
        cut(yu.world(x,-117.),yu.world(x,76.),.021)
    for y in (-307.598,-310.842):
        cut((-36.369,y-.726),(-12.96,y),.019)
    for y in b.JOINT:
        cut((-31.,y),(15.2,y),.035)
    v,u=b.JOINT
    for x in (*b.HATCH,5.404,7.193,8.731,10.836,12.844):
        cut((x,v),(x,u),.036)
    # Intersections are welded, not double-faced.
    marks=sh.union_all(lines).intersection(clipped)
    cover(s,q,marks,"bays_joint",b.HEIGHT+.0021,False,adjust=grade)
    # Red transverse bands terminate on the weathered light panel.
    a,c,v=b.BAND
    shelf(s,q,sh.box(a,v,c,15.148),"bays_grey",.0058)
    shelf(s,q,sh.box(a-.049,v,a,15.148),"bays_joint",.0061)
    shelf(s,q,sh.box(c,v,c+.041,15.148),"bays_joint",.0061)
    for y in (-6.812,2.782):
        shelf(s,q,sh.box(106.424,y-.159,yu.WEST-.09,y+.162),"bays_red",.0084)
    # The thin sawcuts on these inclined strips continue the front
    # wedge. Their ends are obscured in the street-level image.
    for v in (yu.EDGE,14.274,20.311,25.813):
        r=yu.WEST if v<b.NORTH_LIP else b.ISLAND_EDGE-.05
        shelf(s,q,sh.box(yu.ROAD_END,v-.017,r,v+.017),"bays_joint",.0051)


def hardware(s):
    q=s.c.part("land","bayDrains",1)
    def cast(shape,mat,dz,wedge):
        if wedge:shelf(s,q,shape,mat,dz)
        else:cover(s,q,shape,mat,b.HEIGHT+dz,False,adjust=grade)
    for wedge,lids in ((False,b.LIDS),(True,b.EAST_LIDS)):
        for x,y,d in lids:
            disk=sh.Point(x,y)
            def disc(r):return disk.buffer(r,quad_segs=11)
            cast(disc(d+.057),"bays_kerb",.007,wedge)
            cast(disc(d+.017),"iron",.011,wedge)
            cast(disc(d-.011),"bays_iron",.015,wedge)
            cast(disc(d-.059).difference(disc(d-.077)),"iron",.018,wedge)
            for j in range(7):
                a=(j+.19)*tau/7.
                dot=sh.Point(x+d*.499*cos(a),y+d*.499*sin(a))
                cast(dot.buffer(.019,quad_segs=2),"iron",.018,wedge)
    x,y=b.GRATE
    for w,h,mat,z in ((.244,.551,"bays_kerb",.008),(.184,.489,"chrome_edge",.012),
                     (.153,.474,"iron",.016)):
        shelf(s,q,sh.box(x-w,y-h,x+w,y+h),mat,z)
    for i in range(-6,7):
        v=y+i*.074
        shelf(s,q,sh.box(x-.145,v-.011,x+.145,v+.011),"rail",.019)
