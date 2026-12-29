"""Illustrative bay layout. Keep car volumes and walking paths disjoint."""
from math import floor
from random import Random

from garage_frame import LEVEL as Z,ROOF as R,WEST as W,EAST as E,NORTH as N,SOUTH as S,XS,WELL
from garage_cars import fleet,PATTERNS

DRIVES=(-36.21,-8.21,27.051,53.93)
TRANSVERSE=(8.91,27.131,46.551,62.312,90.221,108.21)
BANKS=(-.125,17.947,36.807,54.341,71.688,99.47,116.732)


def stalls():
    xs=(W,)+XS+(E,)
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        if any(a<v<b for v in DRIVES):continue
        n=floor((b-a-.797)/2.524)
        if n==0:continue
        for j,d in enumerate(BANKS):
            for side in (-1,1):
                if side>0 and j==len(BANKS)-1:continue
                centre=d+side*2.763
                if centre>82. and min(abs(a+14.21),abs(b+14.21))<.72:continue
                if centre>69.-2.96 and centre<89.+2.96 and a<WELL[2]+.94 and b>WELL[0]-.94:continue
                # Leave a cross passage behind the depressed courtyard.
                if centre>90 and -13.14<a<18:continue
                for k in range(n):
                    x=(a+b)*.5+2.539*(k-(n-1)/2)
                    yield i,j,k,x,centre,side


def parking(scene):
    rng=Random(120916)
    m=scene.east('garage_stripe','南雍楼 | 停车带 · 暂定')
    bump=scene.part('10_places','garage_stop_block','南雍楼 | 止退块',
                    tags=(8,),proto=True)
    bump.box('iron',0,0,.063,1.665,.146,.126)
    for h in (-1,0,1):
        bump.box('ochre',.55*h,0,.107,.221,.151,.052)
    from geometry import wing,AXIS
    poses=[]
    spaces=list(stalls())
    for i,j,k,x,d,side in spaces:
        for end in (-1,1):
            if end<0 and k:continue
            m.box('line',x+end*1.2695,-d,Z-.009,.077,5.131,.022)
        m.box('line',x,-d+2.57*side,Z-.009,2.539,.071,.022)
        for end in (-1,1):
            m.box('line',x+end*1.034,-d-2.562*side,Z-.009,.467,.094,.022)
        u,v=wing(x,-d+1.842*side)
        bump.add(u,v,Z,AXIS)
        if rng.random()<.593:
            # All placements are generated from the stall centre. Stop blocks
            # remain behind the rear axle and clear the tyre wall.
            idx=rng.randrange(len(PATTERNS))
            poses.append((idx,x+rng.uniform(-.104,.104),d+side*rng.uniform(.013,.117),Z,side))
    ids=fleet(scene,poses)
    scene.meta['garage'].update(illustrative_stalls=len(spaces),vehicles=len(poses),models=ids)
    direction(scene)


def direction(scene):
    m=scene.east('garage_mark','南雍楼 | 地库车道、斑马线和分道箭头')
    for i,x in enumerate(DRIVES):
        for d,D in [(-8.,4.94),(12.84,23.72),(30.73,42.57),(50.71,58.66),
                    (66.13,79.57),(94.47,104.269),(111.816,116.614)]:
            if i==1 and d>78:continue
            for k in range(round((D-d)/3.41)):
                m.box('ochre',x,-d-1.268-3.415*k,Z-.004,.084,2.29,.014)
            for sign in (-1,1):
                m.box('line',x+sign*3.11,-(d+D)/2,Z-.006,.093,D-d,.018)
                if D-d<5.84:continue
                y=-(d+D)*.5
                a=x+sign*1.506
                m.box('line',a,y,Z-.002,.147,2.261,.012)
                for b in (-1,1):
                    m.wall('line',(a,y+1.134*sign),(a+b*.443,y+.399*sign),Z-.009,Z+.004,.147)
    for i,d in enumerate(TRANSVERSE):
        for x in (-25.837,-17.718,1.81,13.109,20.994,36.47,46.44):
            if i>=4 and x<-15:continue
            for k in range(-1,2):m.box('line',x+2.612*k,-d,Z-.004,1.449,.084,.014)
    # Painted pedestrian strip between the ramp and the west circulation aisle.
    for i in range(11):
        m.box('line',-33.602-i*.523,-86.949,Z-.002,.268,1.791,.012)
    for sign in (-1,1):
        m.box('ochre',-24.968,-86.954+sign*.858,Z-.006,16.043,.097,.017)


def services(scene):
    """Pipes follow the span under the lower flange; stop at the courtyard."""
    p=scene.east('garage_mep','南雍楼 | 风管与吊杆 · 示意',level=1)
    lights=scene.east('garage_light','南雍楼 | 地库通道灯',level=1)
    for k,x in enumerate(DRIVES):
        y=-(N+S)*.5
        for j,r in enumerate((.067,.052,.11)):
            X=x-.667+.305*j
            p.tube('vermilion' if j<2 else 'steel',(X,-N,R-1.076),(X,-S,R-1.076),r,n=8)
        p.box('alum',x+.756,y,R-1.147,.941,S-N,.452)
        p.box('steel',x+.756,y,R-1.379,.97,S-N,.045)
        for j in range(32):
            Y=-N-.621-j*3.97
            p.box('steel',x+.756,Y,R-1.131,1.017,.076,.56)
            if j%2:continue
            p.box('iron',x-.423,Y,R-1.212,1.081,.057,.055)
            for offset in (-.905,-.036,.196,1.321):
                p.box('iron',x+offset,Y,R-.693,.023,.023,1.371)
            p.box('iron',x+.76,Y,R-1.413,1.207,.053,.047)
    for d in TRANSVERSE:
        if 69<d<89:continue
        for i in (-1,1):
            p.tube('scarlet',(W,-d+.247*i,R-.844),(E,-d+.247*i,R-.844),.056,n=8)
        for k in range(18):
            x=W+2.541+k*5.672
            for s in (-1,1):
                lights.box('iron',x+.731*s,-d,R-.989,.024,.024,1.951)
            lights.box('steel',x,-d,R-1.936,2.112,.213,.126)
            lights.box('light',x,-d,R-2.004,1.967,.174,.047)
    for x in DRIVES:
        for i in range(26):
            d=-6.912+i*4.835
            if min(abs(d-u) for u in TRANSVERSE)<1.654:continue
            for j in (-1,1):
                X=x+j*1.918
                lights.box('iron',X,-d,R-.644,.032,.032,1.279)
                lights.box('alum',X,-d,R-1.279,.166,2.468,.127)
                lights.box('light',X,-d,R-1.351,.143,2.331,.031)
    for j in range(7):
        for s in (-1,1):
            lights.box('steel',-16.81+3.4*j+s*.911,-85.224,R-.818,.026,.026,1.614)
        lights.box('iron',-16.81+3.4*j,-85.224,R-1.621,2.671,.223,.112)
        lights.box('light',-16.81+3.4*j,-85.224,R-1.693,2.42,.17,.055)
    for j in range(7):
        for s in (-1,1):
            lights.box('steel',-14.23,-89.32-4.511*j+s*1.12,R-.697,.026,.026,1.381)
        lights.box('iron',-14.23,-89.32-4.511*j,R-1.391,.203,3.092,.125)
        lights.box('light',-14.23,-89.32-4.511*j,R-1.467,.165,2.984,.043)
