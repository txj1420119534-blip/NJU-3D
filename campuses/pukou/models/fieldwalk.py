"""Drape the broad elbow at the exercise ground and the upper terraces."""
import numpy as np
import shapely as sh

import inlet as q
import banks
from ribbons import cover,lane,triangulate,ground


def end(s,p,start,op):
    """Clip the loop to the visible north segment at the exercise apron."""
    import stand_trees
    line=sh.LineString(banks.RING)
    base=start.intersection(sh.box(-398.,167.48,-247.,334.))
    cover(s,p,base,"concrete",.089)
    lip=base.difference(line.buffer(banks.LANE*.5-.24)).difference(op)
    lip=lip.difference(sh.box(-364.46,160.,-362.97,191.508))
    lo,hi=stand_trees.RET
    lip=lip.difference(sh.box(-363.1,lo,-361.5,hi))
    cover(s,s.grades,lip,"edge",.118)
    # Two different materials meet diagonally. The south branch and
    # the approach from block 11 run into the same asphalt triangle.
    toe=[q.FORK[-1],q.INNER[0]]
    shape=sh.Polygon([*toe,*q.SERVICE[2:],(-354.27,133.09),
                      (q.rim(133.09),133.09),(q.RIM,164.282),(q.RIM,168.041),
                      (-372.526,168.041),(-380.793,165.624),
                      *q.CRIMP[:1],*q.WEST[::-1]])
    if not shape.is_valid:raise ValueError("Exercise apron outline")
    cover(s,p,shape,"concrete",.089)
    s.reserve.append(shape)
    # Saw-cut joints are visible in 3_d and at the low crossing in 3-03.
    cuts=[sh.LineString([(-369.226,128.),(-368.007,169.)])]
    for y in (134.377,141.127,147.882,154.623,159.89,164.95):
        cuts.append(sh.LineString([(-384.,y),(-363.,y+.041)]))
    cover(s,s.paths,shape.intersection(sh.union_all(cuts).buffer(.012)),"slate",.0916,False)
    # Truncate the lip on each side of the tiled route from the bars.
    strip=sh.LineString(q.WEST).buffer(.079,cap_style="flat")
    cover(s,s.grades,strip.intersection(sh.box(-382.,138.876,-378.,160.)),"edge",q.CURB)
    enter=sh.LineString(q.CRIMP).buffer(.085,cap_style="flat")
    cover(s,s.grades,enter,"edge",q.CURB)
    # Flaring at the fork follows the measured edge, not the centre
    # line of the oblique lane.
    y=sh.LineString(q.DIAGONAL)
    wedge=sh.Polygon([*q.CRIMP,(-414.577,205.2),*q.DIAGONAL[::-1],
                      (-378.967,165.107),(-379.476,161.238)])
    road=y.buffer(2.047).union(wedge)
    cover(s,p,road,"walk",.083)
    lane(s,"运动馆绿岛西侧",y,4.094)


def bend(s,p,shape,lift):
    asphalt=sh.Polygon([*q.FORK,*q.INNER,(-373.93,111.807),(-376.09,105.72),
                        (-382.931,106.03),(-390.661,109.793),(-393.72,114.652),
                        (-394.192,117.657)])
    center=sh.LineString(q.DOWN)
    lane(s,"田径场南坡",center,q.WIDTH)
    ramp=center.buffer(q.WIDTH*.5,cap_style="round")
    shape=sh.union_all([shape,asphalt,ramp])
    s.reserve.append(asphalt.buffer(.613))
    cover(s,p,shape,"asphalt",lift)
    stripe=sh.LineString(q.FORK).offset_curve(-.091).buffer(.069,cap_style="flat")
    stripe=stripe.intersection(shape)
    cover(s,s.grades,stripe,"paint",lift+.004,False)
    lines=ramp.difference(center.buffer(q.WIDTH*.5-.167)).intersection(
        sh.box(-375.21,90.,-325.952,117.))
    cover(s,s.grades,lines,"paint",lift+.004,False)
    lane(s,"运动馆西南口",sh.LineString([(-393.184,117.363),(-386.532,117.759),
           (-382.392,119.778),(-377.05,126.841),(-374.14,132.177)]),6.959)


def promenade(s,p,axis):
    xy,faces=triangulate(s,axis)
    level=np.array([q.top(y) for _,y in xy])
    z=ground(s,xy)
    if np.min(level-z)<.06:raise ValueError(("Buried walk",np.min(level-z)))
    xyz=np.c_[xy,level]
    p.add(xyz.tolist(),faces.tolist(),"concrete")
    sides=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,indices,counts=np.unique(np.sort(sides,axis=1),axis=0,return_index=True,return_counts=True)
    feet=np.c_[xy,z-.17]
    for i,j in sides[indices[counts==1]]:
        p.panel([xyz[i],feet[i],feet[j],xyz[j]],"foundation")


def beds(s,top,detail):
    axis=sh.Polygon(q.border(q.SOUTH,q.NORTH))
    promenade(s,top,axis)
    s.reserve.append(axis)
    runs=[q.SOUTH,q.TAPER[0],q.TAPER[1],q.NORTH]
    for label,lo,hi in zip(("看台上沿","看台上沿收口","看台上沿北"),runs,runs[1:]):
        path=sh.LineString([(q.centre(y),y) for y in q.cuts(lo,hi)])
        lane(s,label,path,q.WAY-q.narrow(hi))
    # Three breaks in four separate beds. The higher grass along the
    # promenade has its own masonry edging and a shallow vertical face.
    limits=[(133.087,q.AISLES[0][0]-q.AISLES[0][1]/2)]
    for i,(y,w) in enumerate(q.AISLES):
        path=sh.LineString([(q.rim(y)-.204,y),(q.west(y)+.026,y)])
        cover(s,top,path.buffer(w*.5,cap_style="flat"),"asphalt",q.LIFT-.004)
        lane(s,"西看台横道"+str(i+1),path,w)
        b,d=q.AISLES[i+1] if i+1<len(q.AISLES) else (191.58,.0)
        limits.append((y+w*.5,b-d*.5))
    for i,(a,b) in enumerate(limits):
        u,v=q.rim(a),q.rim(b)
        turf=sh.Polygon([(u,a),(q.west(a)-q.extra(a),a),(q.west(b)-q.extra(b),b),(v,b)])
        box=sh.box(u-4.,a-4.,max(q.west(a),q.west(b))-1.951,b+4.)
        lip=turf.buffer(-.978,join_style="mitre").buffer(.978,quad_segs=11).intersection(box)
        lip=lip.union(turf.difference(box))
        # The edging closes the outer vertical face. A second skirt
        # in exactly the same plane caused speckling at eye height.
        cover(s,top,lip,"turf_straw" if i%3 else "turf3",q.BED,False)
        cover(s,detail,lip.difference(lip.buffer(-.163)),"edge",q.CURB)
        inner=turf.intersection(sh.box((u+v)*.5+3.409,a+.173,-350.,b-.173))
        inner=inner.buffer(-.824,join_style="mitre").buffer(.824,quad_segs=9)
        cover(s,top,inner,"turf3" if i%2 else "turf2",q.BED+q.UP,False)
        cover(s,detail,inner.difference(inner.buffer(-.14)),"edge",q.CURB+q.UP)
        s.reserve.append(turf)
    # Divide the walk at the scale of the visible transverse panels.
    for j in range(51):
        y=131.137+3.048*j
        seam=q.border(y,y+.023)
        detail.panel([(u,v,q.top(v)+.0032) for u,v in reversed(seam)],"granite")


def build(c,s):
    k=c.group("westwalk","田径场 · 西看台上沿和三条横路","road",
              "3-03 · 3 · 3-05",(-358.877,164.985),confidence="Estimated west path and raised beds.")
    beds(s,c.part(k,"lane"),c.part(k,"rim",1))
    import stand_street
    stand_street.build(c,s,k)
    q.cameras(c)
