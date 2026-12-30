"""Physical northern edge and the short continuation to Lanshan Road."""
from math import hypot,atan2,ceil,pi

import shapely as sh

from ribbons import cover,lane
import lanshan as q


def avenue(s):
    # Taper the old broad collector into the narrower service road.
    # The plateau is triangulated against the actual DEM diagonals.
    line=sh.LineString(q.LANE)
    street=line.buffer(q.WIDTH*.5,cap_style="flat",quad_segs=5)
    tie=sh.LineString([q.JUNCTION,q.TURN])
    flare=sh.union_all([sh.Point(q.TURN).buffer(5.49,quad_segs=14),
                        sh.Point(q.LANE[1]).buffer(q.WIDTH/2)]).convex_hull
    pad=street.union(flare).union(tie.buffer(5.5,cap_style="flat"))
    lane(s,"金陵大道北门段",line,q.WIDTH)
    cover(s,s.p,pad,"service",.083)
    narrow=sh.box(-329.,317.,q.LIP[0]-1.,365.)
    lip=street.difference(line.buffer(q.WIDTH*.5-.164)).intersection(narrow)
    cover(s,s.grades,lip,"edge",.127)
    # Expose the same road outside the gate in a standalone north tile.
    if getattr(s.c,"north_tile",False):
        from district import context,LOCAL
        region=sh.box(-283.,204.,-123.,469.)
        streets=[]
        for way,tags,geom in context():
            if way not in (884840076,884840080):continue
            strip=geom.intersection(region).buffer(LOCAL["兰山路"]*.5,quad_segs=2)
            streets.append(strip)
            s.reserve.append(strip)
        cover(s,s.p,sh.union_all(streets),"asphalt",.116)


def plank(p,a,b,low,top,w,mat):
    x,y,z=a
    u,v,h=b
    scale=w/(2*hypot(x-u,y-v))
    dx,dy=scale*(y-v),scale*(u-x)
    def layer(e):return [(x-dx,y-dy,z+e),(u-dx,v-dy,h+e),(u+dx,v+dy,h+e),(x+dx,y+dy,z+e)]
    p.add(layer(low)+layer(top),[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def ends(c,s,key,p,d):
    # Shallow jambs approximately the width of the white wall, no
    # gatehouse or arch assumed from the two squares on the map.
    for sign in (-1,1):
        y=q.LIP[1]+sign*q.HALF
        x=q.LIP[0]
        z=s.z(x,y)
        p.box(x,y,z+.915,.854,.774,2.66,"stone")
        p.box(x,y,z+2.212,.936,.853,.086,"clad")
        p.box(x,y,z+2.318,.854,.758,.126,"pearl")
        p.box(x,y,z+.24,.94,.854,.568,"concrete")
        c.obstacle(key,x,y,.94,.854,z-.09,2.48)
        for face in (-1,1):
            d.box(x+.432*face,y,z+1.37,.03,.433,.84,"cool")
            d.box(x+.451*face,y,z+1.44,.012,.318,.492,"slate")
            for i in range(4):
                d.box(x+.463*face,y,z+1.324+i*.063,.013,.175,.017,"clad")
        # Loose gravel on the two short returns.
        ledge=sh.box(x-4.62,min(y,y+sign*2.78),x-.271,max(y,y+sign*2.78))
        cover(s,d,ledge,"aggregate",.061)
    c.camera("BankNorthEntry","北门 · 校内东望（位置推定）",
             (-223.83,347.71,s.z(-223.83,347.71)+1.736),(-206.1,348.829,4.57),26)


def wall(c,s):
    key=c.group("northGate","北门与兰山路围墙（推定）","prop",
                "2024 guide · 3-05_f · 3-12_f · OSM w884840076",q.LIP,"provisional")
    p=c.part(key,"wall")
    d=c.part(key,"piers",1)
    ends(c,s,key,p,d)
    xy=list(s.boundary.exterior.coords)
    for a,b in zip(xy,xy[1:]):
        if not q.north_segment(a,b):continue
        if a==q.SIDE[5] and b==q.SIDE[6]:continue
        length=hypot(b[0]-a[0],b[1]-a[1])
        count=max(1,ceil(length/4.53))
        az=atan2(b[1]-a[1],b[0]-a[0])
        def pos(i):
            k=i/count
            x,y=a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])
            return x,y,s.z(x,y)
        for i in range(count):
            u=pos(i)
            v=pos(i+1)
            x,y,z=pos(i+.5)
            plank(p,u,v,-.576,.36,.327,"concrete")
            plank(p,u,v,.36,1.824,.226,"clad")
            plank(p,u,v,1.824,1.917,.293,"pale")
            c.obstacle(key,x,y,length/count+.025,.327,min(u[-1],v[-1])-.33,
                       2.368+abs(u[-1]-v[-1]),az)
            if i or a!=q.SIDE[6]:
                d.box(*u[:2],u[-1]+.982,.169,.312,1.909,"stone",az)
        s.reserve.append(sh.LineString([a,b]).buffer(1.03))
