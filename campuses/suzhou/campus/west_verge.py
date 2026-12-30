"""Planting by the two side entrances and outside massing seen in V125."""
from math import pi,sin,cos
from random import Random
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

from geometry import mapxy,uv,SCALE
from terrain import GRADE,fill
from side_frame import (bank,line,half,reach,street,waterline,pos,uv_local,
                        CENTRE,MAJOR,MINOR,PORTS)


def precinct(s,park):
    # Use the real mesh apertures to retire the superseded roadside row.
    # Do this after all the original draws to avoid moving unrelated assets.
    blocks=[]
    for i in (45,47):
        outline=s.meta['side_entries'][str(i)]['boundary']
        block=sh.Polygon([pos(i,*p) for p in outline]).buffer(.778)
        sh.prepare(block)
        blocks.append(block)
    removed={}
    kept=[]
    for key,m in park.kind.items():
        tree=key.startswith('leaf_')
        shrub=key.startswith('shrub_')
        if not (tree or shrub or key in ('light','bench')) or not m.transforms:continue
        xy=np.array(m.transforms)[:,:2]
        u,v=uv(*xy.T)
        cut=(sh.contains_xy(blocks[0],*xy.T)|sh.contains_xy(blocks[1],*xy.T))
        # Avoid the entire new road, towpath and yards, also at oblique
        # crossings where an old billboard crown could fill the aperture.
        cut|=((u>line(0,v)-14.8)&(u<line(1,v)+13.21)&(v>183.)&(v<1043.))
        cut|=((v>=294.)&(v<1035.)&(u>reach(v)-10.86)&(u<line(0,v)-3.))
        cut|=((u>12.)&(u<111.)&(v>366.)&(v<643.))
        for i in (45,47):
            X,Y=uv_local(i,xy).T
            cut|=(X>-44.)&(X<(-6.2 if i==45 else -9.21))&(abs(Y)<(13.911 if i==45 else 30.813))
        if tree:kept.extend(xy[~cut])
        if not cut.any():continue
        m.transforms[:]=[p for p,c in zip(m.transforms,cut) if not c]
        removed[key]=int(cut.sum())
        if tree and key.startswith(('leaf_context_','leaf_distant_')):continue
        park.count['tree' if tree else 'shrub' if shrub else key]-=int(cut.sum())
    mask=sh.union_all(blocks)
    return cKDTree(np.array(kept)),mask,removed


def plant(s,park):
    old,mask,removed=precinct(s,park)
    rng=Random(452047)
    roots=[]
    def tree(xy,scale,conf=-1,mode=1,z=GRADE,check=True):
        x,y=xy
        if check and (sh.contains_xy(mask,x,y) or old.query(xy)[0]<2.96):return
        if roots and any((u-x)**2+(v-y)**2<11.04 for u,v in roots[-25:]):return
        if conf<0:conf=rng.choice([0,1,4,1,0])
        park.put('tree',x,y,z,rng.random()*2*pi,k=scale,conf=conf,mode=mode)
        roots.append((x,y))
    # West of the road the riparian line is dark. The road and east verge
    # carry thinner, more regular rows with several gaps for side streets.
    for j in [0,1]:
        sign=2*j-1
        for index,v in enumerate(np.arange(310.234,1029.2,7.877)):
            if 669.<v<729. or 451.<v<464. or j==1 and (355.<v<549. or 555.<v<597.):continue
            if min(abs(v-q) for q in np.arange(313.61,1034.,29.67))<2.1:continue
            mode='shore' if 469.<v<672. and index%3==0 else 1
            tree(street(j,v,sign*(half(v)+.798)),rng.uniform(.694,.955),4 if index%5 else 0,
                 mode,.135)
        # Second row just inside the west campus fence. Keep clear of the
        # access drive at the sports centre and the southwest crossing.
        if j==1:
            for index,v in enumerate(np.arange(310.7,1026.7,6.871)):
                if 556.<v<601. or 670.<v<729. or 354.<v<549.:continue
                tree(street(j,v,sign*(half(v)+9.904)),rng.uniform(.783,1.154),
                     mode=0 if 535.<v<620. else 1)
    for index,v in enumerate(np.arange(310.8,1031.,5.604)):
        if min(abs(v-q) for q in PORTS)<4.2:continue
        d=bank(v)
        tree(waterline(v,d+8.643),rng.uniform(.786,1.198),rng.choice((0,1,1,3)),
             'shore' if index%3==0 and 512.<v<647. else 1)
        if index%3 and v<647.:
            tree(waterline(v,d+12.451),rng.uniform(.679,.998),mode=1)
        if v>703. and index%2==1:
            tree(waterline(v,-d-4.61),rng.uniform(.607,1.117),mode=1)
        if index%3:
            for k in range(3):
                U=waterline(v+k*1.356,d+1.915)
                park.put('shrub',*U,-.119,1.13*k+.187*v,k=rng.uniform(.52,1.04),
                         conf=rng.choice([0,3,4]))
    for j,v in enumerate(np.arange(309.,1031.,10.31)):
        if 665.<v<726. or 558.<v<590. or 414.<v<464.:continue
        tree(mapxy(.5*(line(0,v)+line(1,v)),v),rng.uniform(.457,.685),
             3 if j%4==0 else 4,1,.196)
    for i in (45,47):
        for sign in (-1,1):
            for j in range(7):
                if i==45:
                    x=-37.25+4.531*j
                    y=sign*(11.717+1.34*(j%2))
                else:
                    x=-17.34+5.847*j
                    y=sign*(17.127+2.1*(j%2))
                    if abs(x)<6.55:continue
                tree(pos(i,x,y),rng.uniform(.871,1.183),mode='sapling' if j%2 else 0)
                for k in range(3):
                    X=x+(k-1)*1.726
                    Y=y-sign*rng.uniform(.74,1.87)
                    u,v=pos(i,X,Y)
                    if not sh.contains_xy(mask,u,v):
                        # Keep the cut face of the 45 name slab legible.
                        # Retain the planting centres and the random sequence.
                        low=i==45 and -22.1<X<-19.2 and 8.52<Y<10.63
                        park.put('shrub',u,v,GRADE,.608*j+.47*k,k=.419 if low else .788,
                                 conf=(j+k)%4,mode='spec')
    # Inside the island the planting is low towards approaching pedestrians.
    for k,(x,y) in enumerate([(-4.77,-.746),(.232,1.506),(4.42,-.562)]):
        tree(pos(47,x,y),[.753,.926,.684][k],(0,1,3)[k],'sapling',.29,False)
    # The planted rectangles flanking the southern link are also visible
    # as higher-NDVI strips in all five observation windows.
    for sign in (-1,1):
        for j in range(4):
            for b in range(4):
                x=-34.11+5.817*j+.873*rng.uniform(-1.,1.)
                y=sign*(17.11+6.168*b+rng.uniform(-1.,1.))
                tree(pos(45,x,y),rng.uniform(.766,1.205),mode=0 if b==0 else 1)
    for j,t in enumerate(np.linspace(0.,2*pi,36,endpoint=False)):
        x=CENTRE+(MAJOR-1.568)*cos(t)
        y=(MINOR-1.585)*sin(t)
        if x< -8.2 and abs(y)<3.57:continue
        park.put('shrub',*pos(47,x,y),.265,t,k=rng.uniform(.533,.868),
                 conf=3 if j%5==0 else 0,mode='spec')
    s.meta['side_entries']['planting']=dict(new_trees=len(roots),removed=removed)


def yards(s):
    """Small-scale context. Footprint groups are bounded by visible roofs.
    Unit count, strip windows and all hidden elevations are illustrative.
    """
    m=s.site('12_context','channel_yards','西侧水道 | 远岸作业场坪',67.,495.,level=3)
    def pt(u,v):return ((u-67.)*SCALE,(495.-v)*SCALE)
    def patch(mat,polygon,h):
        fill(m,mat,sh.Polygon([pt(*q) for q in polygon]),h)
    patch('estate',[(29,389),(101,390),(107,464),(105,521),(88,553),
                    (103,579),(103,642),(32,638),(12,543)],-.074)
    patch('slate',[(23,528),(91,525),(106,530),(107,539),(21,542)],-.061)
    for v in PORTS[1:3]:
        x,y=pt(104.4,v)
        m.box('step',x,y,-.074,14.47,4.61,.137)
    # Pale flat-topped ranges farther north, several small sheds beyond.
    for u,v,w,d,h in [(54,450,36.,8.7,7.1),(40,433,9.8,27.,7.26),
                      (59,425,26.81,8.13,7.16),(80,438,7.88,41.17,8.6),
                      (96,434,8.71,32.62,9.22),(88.5,451,11.18,8.68,8.19),
                      (87,420,17.92,9.13,9.14),(68,402,24.16,12.03,8.56),
                      (35,418,12.98,19.01,5.35),(97,403,11.44,12.43,6.29)]:
        x,y=pt(u,v)
        m.box('cloud',x,y,h/2-.11,w,d,h+.16)
        m.box('stone',x,y,h-.052,w+.24,d+.24,.281)
        m.box('shell',x,y,h+.086,w-.27,d-.27,.109)
        for j in [1,2]:
            z=j*h*.474-1.576
            for t in np.linspace(-w*.403,w*.403,max(2,int(w/3.31))):
                m.box('distant_window',x+t,y-.5*d,z,1.711,.069,1.034)
            for t in np.linspace(-d*.411,d*.411,max(2,int(d/3.18))):
                m.box('distant_window',x+.5*w,y+t,z,.069,1.725,1.034)
    for r,(u,v,n,d,step) in enumerate([(25.,479.,8,19.81,10.13),(28.,508.,6,24.72,10.8),
                                      (31.,558.,7,25.32,10.1),(54.,611.,6,37.35,9.341),
                                      (14.,620.,4,25.64,9.8)]):
        for j in range(n):
            x,y=pt(u+step*j,v+.913*sin(j))
            w=.458*step*SCALE
            h=4.34+.327*((j+r)%4)
            m.box('mist',x,y,h*.5-.087,2*w,d,h+.139)
            for k in (-1,1):
                a=x+k*(w+.321)
                mat='court_pale' if j%3==0 else 'greyblue'
                m.inclined(mat,[(a,y-d*.51),(a,y+d*.51),(x,y+d*.51),(x,y-d*.51)],
                           [h,h,h+1.724,h+1.724],.166)
                m.poly('cloud',[(x-k*w,y-k*d*.5,h-.079),(x+k*w,y-k*d*.5,h-.079),
                                (x,y-k*d*.5,h+1.615)])
                m.box('distant_window',x,y-k*d*.501,2.217,3.188,.181,3.96)
            for a in np.linspace(-d*.415,d*.415,int(d/4.1)):
                m.box('distant_window',x+w,y+a,2.615,.078,2.172,.971)
    # Long boundary at the visible landward edge, interrupted at the bridges.
    intervals=[(385.,418.),(432.,527.),(544.,641.)]
    for a,b in intervals:
        x,y=pt(106.33,.5*(a+b))
        m.box('cloud',x,y,.78,.186,(b-a)*SCALE,1.737)
        for v in np.arange(a,b,5.67):
            m.box('stone',*pt(106.31,v),.933,.481,.452,2.01)


def cars(s):
    from garage_cars import make
    from gym_ground import parking_shape
    from gym_frame import point
    from geometry import GRID
    pool={}
    poses=[]
    for sign,indices in [(-1,[2,4,5,8,12,15]),(1,[1,3,6,7,11,13])]:
        area,a,b=parking_shape(sign)
        n=int((b-a-9.)/2.664)
        first=a+4.502 if sign<0 else b-4.502-n*2.664
        for j in indices:
            kind=(j+sign+1)%5
            if kind not in pool:pool[kind]=make(s,kind,outdoor=True)
            y=first+2.664*j+1.332
            x=-87.41+.056*cos(3.19*j)
            assert area.contains(sh.box(x-2.35,y-.971,x+2.35,y+.971))
            pool[kind].add(*point(x,y,.04),GRID)
            poses.append((kind,x,y))
    s.meta['side_entries']['parked']=poses
