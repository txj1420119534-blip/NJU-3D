"""Aligned Xingzhi Road and tie-in to Yuying Road. See notes/xingzhi.md."""
import shapely as sh
import numpy as np
import plaza as p
import xingzhi as x
import lion_site as rock
import gallery_site as notice
import bend_site as sign
from ribbons import cover,lane


def local(l,r,b,t):
    return sh.Polygon([p.world(u,v) for u,v in [(l,b),(r,b),(r,t),(l,t)]])


def streets(s):
    from laneway import END
    # Keep the western tangent at END. The continuous centreline for
    # the guide is recorded in century_road with the western curve.
    route=sh.LineString(x.lane())
    lane(s,"行知路",route,x.WIDTH)
    west=route.buffer(x.WIDTH/2,cap_style="flat")
    rim=west.difference(route.buffer(x.WIDTH/2-.187))
    assert END==sign.TURN[0][0]
    cross=sh.LineString([sign.TURN[0],*x.NORTH_ROAD])
    street=cross.buffer(5.,cap_style="flat")
    s.reserve.append(cross.buffer(6.15))
    curb=street.difference(cross.buffer(4.774))
    bays=sh.Polygon([x.bay(i,d) for i,d in [(-.024,-.381),(6.024,-.381),
                                              (6.024,x.DEPTH+.131),(-.024,x.DEPTH+.131)]])
    # The north arm starts about 12 m east of the south arm. The
    # granite curb is visible in both the ground and aerial panoramas.
    bend=sh.LineString([x.bay(5.98,x.DEPTH+.039),*rock.BEND[:8]])
    turn=sh.Polygon([*bend.coords,(-156.27,-142.159),(-156.27,-152.714),
                     (-167.553,-152.714)])
    # Open up the paved south corner up to the gallery and bike stand.
    # Local v is measured south from the row of posts. The slight overlap
    # under the deck is intentional so no turf is visible along its foot.
    tip=notice.xy(notice.EAST,notice.EDGE+.104)
    apron=sh.Polygon([(-217.518,-150.943),(-210.136,-166.107),
                       notice.xy(notice.WEST,notice.EDGE+.104),tip,
                       (-170.492,-166.492),(-169.121,-155.356)])
    white=sh.LineString(sign.WHITE)
    outer=white.offset_curve(x.DEPTH+.042,join_style="mitre")
    inner=white.offset_curve(-.578,join_style="mitre")
    extension=sh.Polygon([*inner.coords,*reversed(outer.coords)])
    s.reserve.append(extension.buffer(1.145))
    pullout=sign.turnout()
    east=sh.union_all([street,bays,turn,apron,extension,pullout])
    s.reserve.append(pullout.buffer(.492))
    s.reserve.append(apron.buffer(.814))
    stand=sh.Polygon([tip,(-170.492,-166.492),(-170.46,-171.104),
                      (-170.871,-189.458),(-175.658,-189.03)])
    stand=stand.difference(west)
    s.reserve.append(stand.buffer(.712))
    cover(s,s.paths,stand,"concrete",.112)
    s.reserve.append(turn.buffer(.835))
    s.reserve.append(bays.buffer(1.668))
    exterior=sh.Polygon([x.bay(i,d) for i,d in [(0,x.DEPTH-.052),(6,x.DEPTH-.052),
                                                    (6,x.DEPTH+.129),(0,x.DEPTH+.129)]])
    curb=curb.difference(bays.buffer(.074)).difference(turn.buffer(.074)).difference(extension.buffer(.095))
    lip=exterior.union(bend.buffer(.091,cap_style="flat"))
    cover(s,s.p,west,"service",x.LIP)
    cover(s,s.p,east,"asphalt",.097)
    s.markings.append((s.grades,white.buffer(.063,cap_style="flat"),"paint"))
    for d in (5.49,10.99,16.203):
        a=white.interpolate(white.length-d)
        b=white.interpolate(white.length-d+.15)
        dx,dy=(b.x-a.x)/.15,(b.y-a.y)/.15
        s.strip(s.grades,(a.x,a.y),(a.x-1.886*dy,a.y+1.886*dx),.107,"paint")
    cover(s,s.grades,outer.buffer(.085,cap_style="flat"),"edge",.18)
    s.strip(s.grades,x.bay(0,0),x.bay(6,0),.126,"paint")
    for i in range(7):
        s.strip(s.grades,x.bay(i,.047),x.bay(i,1.89),.118,"paint")
    # Keep the asphalt exposed at portals and intersecting lanes.
    courts=[local(37.517,40.176,66.404,x.SIDE),
            local(-p.INSIDE,-p.CENTER,p.FAR+.286,x.SIDE),
            local(p.CENTER,p.INSIDE,p.FAR+.286,x.SIDE)]
    adj=sh.union_all([*courts,local(69.683,72.814,77.,80.)])
    def threshold(xy,z):
        # All sampled boundary vertices agree at both interfaces, including
        # where the 8 m terrain changes diagonal inside the approach.
        u,v=p.local(*xy.T)
        h=np.where(u<0,x.SOUTH,np.where(u>30.,x.BASE,x.NORTH))
        near=np.where(u>30.,66.404,p.FAR+.286)
        return np.where(abs(v-near)<.0002,h,z)
    cover(s,s.paths,sh.union_all(courts),"concrete",x.LIP,adjust=threshold)
    eastcuts=sh.union_all([west.buffer(.347),apron.buffer(.164),pullout.buffer(.139),
                  sh.box(-132.,-167.,-124.,-154.),
                  sh.box(-30.,-169.,-22.,-151.),sh.box(-20.,-172.,21.,-153.)])
    northcuts=sh.union_all([street.buffer(.266),turn.buffer(.103),apron.buffer(.13),adj.buffer(.32),
                  sh.box(-160.,-138.14,-157.,-135.65),
                  sh.box(-198.,-330.,-171.,-315.),sh.box(-197.,-396.,-174.,-385.),
                  sh.box(-169.,-51.,-154.,-38.)])
    cover(s,s.grades,rim.difference(northcuts),"edge",x.LIP+.029)
    cover(s,s.grades,curb.difference(eastcuts),"edge",.124)
    cover(s,s.grades,lip,"edge",.18)


def verge(c,s):
    """Row west of the street and denser woodland set behind it on 2-07_d."""
    from math import atan,pi,tau
    from random import Random
    from landscape import broadleaf
    from motor import on_slope
    key=c.group("xingzhiTrees","行知路 · 教学楼旁的林带","veg","VR 2-07",p.world(45.,89.),
                "visible crowns, inferred trunks")
    r=Random(81116)
    def tree(q,x0,y0,k):
        m=c.part(key,"row"+str(q),1)
        if not m.faces:broadleaf(m,Random(193+q),q%3,q==2,True,q<3)
        z=s.z(x0,y0)
        c.instance(m,x0,y0,z-.021,r.uniform(0.,tau),k)
        c.obstacle(key,x0,y0,.43*k,.43*k,z,3.231*k)
    anchors={18:(-173.65,-177.778),19:(-174.364,-170.683),20:(-174.847,-166.192)}
    for i,u in enumerate([-26.8,-21.07,-14.64,-8.86,-2.31,3.727,9.57,17.612,23.19,
                          29.86,36.439,42.417,48.563,54.092,60.248,66.315,72.597,
                          78.387,84.711,90.153,96.341]):
        v=88.691+r.uniform(-.629,.812)
        tree((i+1)%3,*anchors.get(i,p.world(u,v)),r.uniform(1.212,1.637))
    for i in range(15):
        u=-18.796+i*7.903+r.uniform(-1.1,1.1)
        v=r.uniform(94.804,98.123)
        if u>94.:u=90.262
        tree(3+i%2,*p.world(u,v),r.uniform(1.174,1.892))
    for i in range(10):
        u=100.111+r.uniform(-.415,.496)
        v=74.421-i*7.346+r.uniform(-.611,.431)
        u+=(1.66,1.43,.53,1.105,.96,.482,.0,.0,-.261,-.323)[i]
        k=r.uniform(.86,1.026)
        tree(i%3,*p.world(u,v),k*(.869 if i==3 else .957 if i==4 else 1.))
    for i,(t,d) in enumerate([(-1.61,4.671),(-.733,4.128),(.139,3.563),
                               (.947,3.532),(1.783,3.447),(2.59,3.383)]):
        tree(3+i%2,*x.bay(t,d),r.uniform(1.1,1.591))
    fleet=c.group("yuyingCars","育英路 · 北侧泊位配景","life","VR 2-07",x.bay(.5,1.1),
                  "illustration only")
    on_slope(c,fleet,s,[(*x.bay(.501,1.138),atan(x.BAY_SLOPE)-pi/2,"metal")],.097)
