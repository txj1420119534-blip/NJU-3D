"""The bend of Zhuoying Avenue outside Ren, in the residence court frame.

Alignment based on way 1596831414 © OpenStreetMap contributors, ODbL 1.0,
with local revisions from M2 and F. See survey/NOTICE.txt.
"""
from math import cos,sin,pi,atan2
import numpy as np
import shapely as sh
from geometry import rotate
from ren_frame import site
from ren import THETA
from terrain import GRADE,chaikin


def cameras(s):
    def xyz(x,y,z):return *site(x,y),z
    for key,label,a,b,f in [
            ('RenRoadSouth','濯缨大道 · 仁园乙东面',(77.44,26.14,1.67),(73.49,44.61,2.07),21.7),
            ('RenRoadSouthDoor','南入口 · 由环路到架空层',(72.94,34.28,1.68),(54.44,37.35,2.61),22.31),
            ('RenRoadRound','半圆平台 · 近河侧',(73.85,58.57,1.686),(57.31,51.51,3.46),21.78),
            ('RenRoadHill','濯缨大道 · 自北向南',(30.97,122.07,1.666),(41.9,97.63,2.718),23.5),
            ('RenRoadEast','濯缨大道 · 由桥下望河',(41.93,80.35,1.675),(56.1,80.06,1.644),18.7),
            ('RenRoadBridge','濯缨大道 · 楼梯与连桥',(56.69,79.02,1.678),(37.63,81.1,3.92),23.174),
            ('RenRoadNorth','北厅 · 入口铺装',(30.07,129.84,1.651),(16.09,121.03,3.35),21.37),
            ('RenRoadYong','勇园丙 · 通向门诊部',(4.41,124.84,1.668),(-18.12,125.11,1.872),20.61),
            ('RenRoadBend','勇园丙前的弯道',(-.88,149.35,1.674),(17.114,139.157,1.993),21.5),
            ('RenRoadRiver','河滩 · 回望校舍',(56.26,109.54,2.181),(34.7,84.13,8.12),23.3),
            ('RenRoadUAV','濯缨大道 · 转弯航线',(67.,139.27,53.13),(30.04,86.71,.19),21.2)]:
        s.camera(key,label,xyz(*a),xyz(*b),f)
    s.camera('RenRoadPlan','仁园和勇园 · 东段路缘',xyz(40.74,76.37,209.),xyz(40.74,76.37,0.),36.,303.)


# Guide polyline prior to corner cutting. The northern and southern ends
# are tied back to unedited stations on the existing loop.
BEND=[(95.65,-5.22),(88.,6.78),(80.87,17.11),(78.11,23.6),(75.27,35.4),
      (74.31,44.71),(73.62,52.72),(71.09,60.91),(66.77,67.07),(55.18,80.21),
      (47.04,91.07),(41.77,99.84),(37.62,107.6),(31.63,120.35),(28.68,125.74),
      (24.01,131.16),(17.21,138.29),(10.17,142.97),(1.02,148.28),(-6.92,153.16),
      (-11.3,155.62)]
SURFACE=.041
EDGE=.008
WIDTH=2.865
STRIP=.474


def local(x,y):
    X,Y=site(0.,0.)
    return rotate(x-X,y-Y,-THETA)


def realign(net,part,path,d,A,N,lw,shoulders,grade,edge):
    """Retain the number of stations, the old endpoints and all other arcs."""
    from shapely.ops import substring
    def near(x,y):
        dist=np.linalg.norm(A-site(x,y),axis=1)
        j=int(np.argmin(dist))
        assert dist[j]<.27
        return j
    a,b=near(99.63,-13.50),near(-17.55,156.3)
    guide=chaikin([A[a],*[site(*p) for p in BEND],A[b]],3)
    updated=sh.LineString(guide)
    pre=substring(path,0.,d[a])
    post=substring(path,d[b],path.length)
    path=sh.LineString([*pre.coords,*guide[1:-1],*post.coords])
    distance=np.linspace(0.,updated.length,b-a+1)
    sub=slice(a,b+1)
    A[sub]=sh.get_coordinates(sh.line_interpolate_point(updated,distance))
    d=np.r_[d[:a],d[a]+distance,d[b+1:]-d[b]+d[a]+updated.length]
    assert len(d)==len(A)==len(N) and np.min(np.diff(d))>.96
    assert abs(d[-1]-path.length)<.001
    tangent=A[a+1:b+2]-A[a-1:b]
    N[sub]=tangent[:,::-1]*[-1.,1.]/np.linalg.norm(tangent,axis=1)[:,None]
    t=np.clip(np.minimum((distance-7.11)/22.69,(updated.length-distance-2.71)/20.42),0.,1.)
    t=t*t*(3.-2.*t)
    half=np.full((len(A),1),lw)
    half[sub,0]+=t*(WIDTH*.5-lw)
    shoulders[sub,0]+=t*(STRIP-shoulders[sub,0])
    grade[sub]+=t*(SURFACE-GRADE-grade[sub])
    edge[sub]+=t*(EDGE-edge[sub])
    width=half+shoulders
    sides=[A[sub]+N[sub]*width[sub]*sign for sign in (1,-1)]
    road=sh.Polygon([*sides[0],*sides[1][::-1]])
    assert road.is_valid and not road.intersects(net.t.all_water)
    net.s.avoid(part,list(road.buffer(.136).exterior.coords)[:-1])
    pts=[[*local(*p),2*r[0],v[0],h+GRADE,e]
         for p,r,v,h,e in zip(A[sub],half[sub],shoulders[sub],grade[sub],edge[sub])]
    net.s.meta['ren_lane']=dict(width=WIDTH,edge=STRIP,span=[a,b],
            nodes=np.round(pts,6).tolist(),length_m=round(updated.length,5))
    net.ren=(a,b,road,sides)
    no_dash=set(np.flatnonzero((t[:-1]+t[1:])>.164).tolist())
    return path,d,A,N,half,{j+a for j in no_dash}


def in_bend(x,y):
    u,v=local(x,y)
    return -16.2<u<99.5 and 4.69<v<168.8


def arrow(p,x,y,a):
    """A single travel direction marker as seen at the two branches."""
    z=SURFACE+.004
    p.box('line',x,y,z,1.163,.101,.006,a)
    head=rotate(.979,0.,a)
    for sign in (-1,1):
        tail=rotate(.332,.226*sign,a)
        p.beam('line',(x+head[0],y+head[1],z+.001),(x+tail[0],y+tail[1],z+.001),.095,.006)


def place(x,y,z):
    """Blend the two existing courts into the slightly higher street."""
    def between(t):return min(1.,max(0.,t))
    if y<50.:
        h=.013+.04*between((x-67.14)/5.87)+.025*between((59.74-x)/2.44)
    elif y<93.:
        h=.054
    else:
        h=.054-.026*between((5.26-x)/12.364)
        h-=.015*between((120.56-y)/1.52)*between((13.17-x)/2.11)
    return x,y,h+z


def paving(net):
    """Four approach aprons clipped at the campus side of the kerb."""
    from contour import extrude
    from terrain import polygons
    a,b,road,sides=net.ren
    s=net.s
    edge=[local(*q) for q in sides[0]]
    court=sh.Polygon([*edge,(-120.,180.),(-120.,-60.),(92.,-60.)])
    assert court.is_valid
    # Rounded inside corners of the triangular garden. The short links
    # at the north end reach both the clinic walk and the Ren courtyard.
    def walk(row,w):
        return sh.LineString(row).buffer(w*.5,quad_segs=6,cap_style='flat')
    paths=[walk([(57.11,36.44),(77.04,36.44)],4.46),
           walk([(46.64,80.386),(54.33,79.625),(57.81,79.76)],4.249),
           walk([(20.61,118.94),(20.61,124.19)],4.58),
           walk([(32.96,122.99),(17.21,124.14),(1.51,124.05),(-13.79,125.21)],4.521),
           # Carry the diagonal from the courtyard past the western edge
           # of the old strip, providing support across the whole turn.
           walk([(-11.29,116.17),(-11.29,125.04)],5.71),
           walk([(1.51,124.09),(1.51,140.23),(1.48,149.131)],4.371)]
    # The paving flares where each walk meets the curved carriageway.
    mouths=[[(20.61,121.81),(25.48,120.419),(30.76,116.47),(33.98,116.81),
             (29.52,130.81),(20.44,132.12),(21.69,129.83),(21.868,127.098),(18.88,125.34)],
            [(-6.182,153.021),(-4.826,147.33),(-.77,142.16),(3.468,138.53),
             (4.55,141.501),(8.544,143.64),(13.23,143.93)]]
    patch=sh.union_all([*paths,*[sh.Polygon(shape) for shape in mouths]])
    patch=patch.buffer(2.436,quad_segs=7).buffer(-2.436,quad_segs=7)
    floor=sh.set_precision(patch.intersection(court.buffer(.123)),.001)
    assert floor.is_valid
    nodes=s.meta['ren_lane']['nodes']
    p=s.part('09_roads','ren_paths','濯缨大道 | 门厅支路和三角庭园',
             (*site(0.,0.),0.),THETA)
    extrude(p,'step',sh.segmentize(floor,1.522),-.243,0.,place=place,base='base',edge='stone')
    s.meta['ren_lane']['area_m2']=round(floor.area,3)
    # Place the paint at the interpolated direction of the actual asphalt.
    for j in (18,39):
        x,y=nodes[j][:2]
        X,Y=nodes[j+1][:2]
        arrow(p,x,y,atan2(Y-y,X-x))
    for shape in polygons(floor):
        net.s.avoid(next(m for m in s.parts if m.key=='link_east_loop'),
                    [site(*q) for q in list(shape.exterior.coords)[:-1]])
    net.ren_walk=floor


def finish(s,t,net,park):
    """Plant the two verges and the triangular lawn after the coarse sampler."""
    from random import Random
    from seventeen import footprint
    shape=net.ren_walk
    row=s.meta['ren_lane']
    nodes=np.array(row['nodes'])
    center=sh.LineString(nodes[:,:2])
    paved=sh.Polygon([[*local(*q)] for q in net.ren[2].exterior.coords]).union(shape)
    match=sh.LineString([local(*q)for q in next(v[1] for v in net.placement
                                              if v[0]=='east_loop').coords])
    # In the study strip, replace coarse trees along the old street. Keep
    # courtyard planting and the saplings beyond the adjacent junctions.
    removed={}
    def keep(who,x,y,z,*rest):
        u,v=local(x,y)
        if not (-19.<u<94. and 13.<v<160.):return True
        pt=sh.Point(u,v)
        if paved.distance(pt)<(.73 if who!='tree' else 1.17):return False
        if who=='human':
            return not (match.distance(pt)<5.84 and z>GRADE+.091)
        return z>.001 or (center.distance(pt)>6.49 and match.distance(pt)>6.24)
    for key,m in park.kind.items():
        if key.startswith(('leaf_context','leaf_grove')):continue
        if key.startswith('leaf_'):kind='tree'
        elif key.startswith('shrub_'):kind='shrub'
        elif key.startswith('person_'):kind='human'
        else:continue
        n=len(m.transforms)
        m.transforms[:]=[q for q in m.transforms if keep(kind,*q)]
        if len(m.transforms)<n:
            park.count[kind]-=n-len(m.transforms)
            removed[key]=n-len(m.transforms)
    m=s.part('10_places','ren_verge','濯缨大道 | 灯杆和树木支架',
             (*site(0.,0.),0.),THETA,level=1)
    rng=Random(172324)
    target=sh.union_all([*footprint(),sh.box(-50.5,127.24,-8.75,142.93),
                         sh.box(-6.,77.43,9.19,119.),sh.box(46.46,-6.,60.67,34.7),
                         sh.box(54.,32.84,68.19,39.045)])
    # Keep the approaches and the near sightlines to the stairs and signs open.
    sight=sh.union_all([sh.LineString([a,b]).buffer(w) for a,b,w in [
        ((60.,79.02),(37.63,81.1),2.14),((30.07,129.84),(16.09,121.03),2.04),
        ((73.85,58.57),(57.31,51.51),1.46),((72.94,34.28),(54.44,37.35),1.76),
        ((56.26,109.54),(34.7,84.13),1.69)]])
    trees=[];bushes=[];lights=[]
    def free(x,y,r):
        q=sh.Point(x,y)
        return (target.distance(q)>r and paved.distance(q)>r*.73 and
                sh.Point(site(x,y)).distance(t.all_water)>r+1.16)
    def frame(x,y,k,a):
        # Small timber braces and one soft tie around the lower stem.
        for i in range(3):
            u,v=rotate(.647*k,0.,a+i*2*pi/3)
            m.tube('cedar',(x+u,y+v,GRADE-.014),
                   (x+.041*k+u*.092,y+.01*k+v*.092,GRADE+k*1.314),.034, n=6)
        m.cylinder('iron',x+.03*k,y+.016*k,GRADE+1.247*k,GRADE+1.323*k,.142*k,9)
    def plant(x,y,k,mode='sapling'):
        if not free(x,y,1.7*k) or sh.contains_xy(sight,x,y):return
        if any((x-u)**2+(y-v)**2<14.1 for u,v in trees):return
        if any((x-u)**2+(y-v)**2<3.34 for u,v in lights):return
        a=rng.random()*2*pi
        park.local(m,'tree',x,y,GRADE,a,k=k,mode=mode,conf=rng.randrange(5))
        trees.append((x,y))
        if len(trees)%3!=1:frame(x,y,k,a)
    def shrub(x,y,k):
        if not free(x,y,k*.89):return
        if any((x-u)**2+(y-v)**2<.539 for u,v in bushes):return
        park.local(m,'shrub',x,y,GRADE,rng.random()*2*pi,k=k,conf=rng.choice([0,1,3,4]),mode='spec')
        bushes.append((x,y))
    def offset(j,r):
        x,y=nodes[j,:2]
        v,u=nodes[j+1,:2]-nodes[j-1,:2]
        a=atan2(u,v)+pi/2
        return x+r*cos(a),y+r*sin(a),a
    for j in (11,19,26,34,41,48,53):
        x,y,a=offset(j,-2.596)
        if free(x,y,.48):
            park.local(m,'light',x,y,GRADE,a,k=1.094)
            lights.append((x,y))
    for j in range(10,56,2):
        for sign in (-1.,1.):
            x,y,a=offset(j,sign*rng.uniform(3.24,4.18))
            plant(x,y,rng.uniform(.798,1.097),'shore' if j%4==0 else 'sapling')
            if j%3:
                for u,v in [(-1.,.2),(-.21,.44),(.81,.35),(1.691,-.09)]:
                    shrub(x+u,y+v,rng.uniform(.45,.831))
    for x,y,k in [(6.43,130.3,.977),(15.41,130.14,.853),(9.45,136.04,.811),
                  (-4.18,132.71,1.),(-4.47,141.43,.92),(42.01,88.37,.81)]:
        plant(x,y,k)
    for x,y in [(5.09,128.11),(13.,129.546),(14.706,132.77),(9.43,135.08),
                (-4.21,131.37),(24.13,128.61),(5.19,138.434)]:
        for i in range(6):
            u,v=rotate(.848+.13*i,0.,.91*i)
            shrub(x+u,y+v,rng.uniform(.61,1.038))
    # Use the curb for scale figures, outside the two-way test line.
    for j,sign in ((17,-1),(35,1),(51,-1)):
        x,y,a=offset(j,sign*1.653)
        park.local(m,'human',x,y,SURFACE+EDGE,a-pi*.5*sign,conf=j%8)
    row.update(trees=len(trees),shrubs=len(bushes),lamps=len(lights),removed=removed)
