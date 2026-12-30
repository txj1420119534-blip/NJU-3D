"""Purple Garden scenery. The approximate V124 crowns and pale stacked
stone are separated from the inferred planting and courtyard detail.
"""
from math import cos,sin,pi,hypot
from random import Random
import shapely as sh
from contour import extrude
from garden_plant import bamboo,rock,arch
from terrain import GRADE
from violet_frame import TOWER,Z
from violet_walls import part

# Tall crowns first. The tree bases are shifted away from the walk,
# courtyards, wall returns and footings. None are botanical identifications.
LAYOUT=[
    (-59.12,6.71,1.061,0,'sapling'),(-56.71,38.93,1.026,1,'sapling'),
    (-43.045,47.937,.947,3,'sapling'),(-17.342,53.711,1.017,1,'sapling'),
    (-16.913,47.121,.746,0,'shore'),(-21.436,42.024,.708,4,'spec'),
    (-42.561,21.119,.91,7,'sapling'),(-11.681,54.016,.934,4,'spec'),
    (-49.71,46.448,.889,1,'spec'),(-7.42,49.226,.771,4,'shore'),
    (-45.437,12.237,.813,7,'sapling'),(-49.14,40.023,.641,1,'spec'),
    (-59.994,21.919,.589,6,'spec'),(-60.126,33.126,.934,4,'shore'),
    (-53.628,46.913,.897,3,'sapling'),(-32.014,56.771,.633,4,'shore'),
    (-39.491,34.888,.731,0,'shore'),(-37.324,25.119,.875,2,'shore'),
    (-26.494,30.433,.691,4,'spec'),(-16.717,27.531,.957,2,'sapling'),
    (-15.747,36.342,.708,4,'spec'),(-32.426,18.053,.751,1,'sapling'),
    (-46.784,23.807,.624,4,'shore'),(-52.782,5.672,1.027,1,'spec'),
    (-47.432,4.146,.721,0,'shore'),(-2.811,55.833,.633,3,'shore'),
    (7.818,62.719,.719,4,'shore'),(-7.214,65.926,.722,3,'sapling'),
    (-25.604,60.446,.733,1,'shore'),(-60.611,2.13,.638,4,'spec')]


def stone_pile(s):
    p=part(s,'violet_rock','湖石、叠山和登亭基脚')
    rng=Random(56217)
    x,y,h=TOWER
    # Broken horizontal strata at the edge of the landing. The walk
    # between the two handrails remains open from first tread to last.
    for j in range(41):
        a=2*pi*j/41
        u,v=cos(a),sin(a)
        r=(2.16+rng.uniform(.149,.641))/max(abs(u),abs(v))
        if u<0 and abs(v*r)<1.965:continue
        X,Y=x+u*r,y+v*r
        w=rng.uniform(.574,1.082)
        H=rng.uniform(1.889,2.721)
        rock(p,rng,X,Y,-.311,w,w*.841,H)
        for k in range(2):
            dr=.681+k*.453
            X,Y=x+u*(r+dr),y+v*(r+dr)
            if Y<59.962 or Y>68.471:continue
            rock(p,rng,X,Y,-.271,w*.754,w*.819,H*rng.uniform(.503,.929)/(1.+.56*k))
    for k in (-1,1):
        for j in range(10):
            r=.587+.211*sin(1.716*j)
            X=x-7.111+.52*j
            Y=y+k*(1.921+.236*cos(1.872*j))
            rock(p,rng,X,Y,-.21,r,.564,.89+.152*j+.287*sin(j*1.718))
    # The two light peaks above the screen sit against the inner face of
    # the wall. Scales and contours cannot be reconstructed individually.
    start=len(p.mat)
    for X,Y,H in [(-11.04,58.896,4.809),(-8.881,59.164,5.526),(-14.326,58.012,3.913),
                  (-6.498,59.663,4.226),(-1.224,61.221,4.014),(-2.159,65.544,2.328)]:
        for j in range(10):
            a=j*2.3999
            r=.23+.113*j
            u,v=X+1.1*r*cos(a),Y+.572*r*sin(a)
            w=rng.uniform(.472,.778)
            rock(p,rng,u,v,-.327,w,w*.832,H*(1.-j*.052)+rng.uniform(-.328,.237))
    from geometry import COLOR
    palette={COLOR['base']:COLOR['stone'],COLOR['stone']:COLOR['shell']}
    for i in range(start,len(p.mat)):p.mat[i]=palette.get(p.mat[i],p.mat[i])
    for X,Y,R,A in [(-53.961,38.629,1.587,.247),(-60.125,20.195,1.278,1.57),
                    (-45.844,19.354,1.67,-.392),(-33.862,25.811,1.173,.531),
                    (-16.817,32.687,1.34,1.341),(-28.884,61.144,.972,.181),
                    (-49.085,6.397,1.613,.818)]:
        arch(p,X,Y,R,A,rng)
        for j in range(18):
            a=j*.236+1.865
            r=rng.uniform(.311,1.682)
            rock(p,rng,X+R*r*cos(a),Y+.681*R*r*sin(a),-.221,
                 rng.uniform(.21,.544),rng.uniform(.261,.426),rng.uniform(.236,.87))


def court(s,paved):
    p=part(s,'violet_verge','小庭、铺地、矮灯和坐凳')
    zone=sh.union_all([sh.box(-62.449,.137,-42.423,24.62),
                       sh.box(-62.41,20.,-41.123,41.58),
                       sh.box(-55.109,39.,-43.562,51.16),
                       sh.box(-41.316,16.792,-29.187,25.81),
                       sh.box(-40.387,24.78,-13.733,43.758),
                       sh.box(-38.256,43.58,-17.792,56.768),
                       sh.box(-22.441,54.211,8.798,64.067)])
    edge=zone.difference(paved.buffer(.162)).buffer(-.748).buffer(.671)
    extrude(p,'moss',edge,GRADE-.092,-.042)
    for i,points in enumerate([[(-61.,35.82),(-55.663,36.87),(-51.121,39.),(-48.432,48.06)],
                               [(-53.51,6.368),(-45.982,7.741),(-45.47,12.71),(-44.211,20.52)],
                               [(-35.499,20.11),(-38.863,24.66),(-34.467,26.051),(-28.71,26.634)],
                               [(-16.56,34.4),(-16.721,27.246),(-22.31,27.231)],
                               [(-14.84,59.246),(-7.192,60.036),(3.636,62.269)]]):
        strip=sh.LineString(points).buffer(1.941,quad_segs=6).intersection(edge)
        if not strip.is_empty:extrude(p,'gravel' if i%2==0 else 'earth',strip,-.193,-.031)
    for x,y,a in [(-53.269,34.658,pi/2),(-51.788,28.644,0.),(-3.93,46.689,0.),
                  (3.496,46.689,0.),(-60.018,11.041,0.)]:
        for j in (-1,1):
            u,v=x+.894*j*cos(a),y+.894*j*sin(a)
            p.box('grey_tile',u,v,Z+.208,.211,.494,.428,a)
            p.box('base',u,v,Z+.074,.319,.621,.148,a)
        p.box('walnut',x,y,Z+.414,2.375,.491,.079,a)
        for j in (-1,0,1):
            p.box('teak',x-.172*j*sin(a),y+.172*j*cos(a),Z+.488,2.405,.153,.071,a)
    for x,y in [(-60.046,17.932),(-55.452,10.373),(-54.945,25.292),(-47.161,38.718),
                (-38.141,32.182),(-21.537,38.046),(-22.873,56.115),
                (-17.847,61.827),(-5.279,65.432),(-9.351,41.864),(-9.115,46.012)]:
        p.box('slate',x,y,.093,.47,.47,.511)
        p.box('base',x,y,.414,.312,.312,.194)
        p.box('opal',x,y,.654,.271,.271,.316)
        for j in (-1,1):
            for k in (-1,1):p.box('coalbrick',x+.139*j,y+.139*k,.662,.043,.043,.358)
        p.box('coalbrick',x,y,.856,.411,.411,.101)
        p.cylinder('slate',x,y,.894,.998,.203,8)
    return edge


def plant(s,park,edge,paved):
    from woodland import tuft
    rng=Random(56114)
    p=part(s,'violet_bamboo','疏竹与墙脚')
    for x,y in [(-61.178,23.629),(-60.646,37.238),(-53.661,49.388),(-15.273,38.726),
                (-43.444,9.093),(-39.193,17.261),(-33.282,18.243),(-44.646,23.937),
                (-39.326,34.511),(-18.732,25.823),(5.028,56.743),(-15.529,53.794)]:
        bamboo(p,x,y,rng)
    for x,y,k,c,kind in LAYOUT:
        park.local(p,'tree',x,y,-.107,rng.random()*2*pi,k=k,conf=c,mode=kind)
    grass=[park.proto(f'shrub_sedge_{i}','林下 | 草丛',1,tuft,i) for i in range(3)]
    from violet_frame import pos
    sites=[]
    live=edge.buffer(-.404)
    for j in range(1547):
        x,y=rng.uniform(-62.48,8.34),rng.uniform(.3,62.33)
        if not sh.contains_xy(live,x,y) or paved.distance(sh.Point(x,y))<.667:continue
        if -5.518<x<5.845 and y>60.:continue
        if j%4:
            a=rng.uniform(.421,1.043)
            if min(hypot(x-u,y-v) for u,v,*_ in LAYOUT)<.554:continue
            park.local(p,'shrub',x,y,-.072,rng.random()*2*pi,k=a,conf=rng.choice([1,0,3,4,4,2]),
                       mode='spec' if j%3 else 1)
            sites.append((x,y))
        else:
            for k in range(3):
                X,Y=x+.53*cos(2.1*k),y+.48*sin(2.1*k)
                grass[(j+k)%3].add(*pos(X,Y,-.077),rng.random()*pi,rng.uniform(.731,1.297))
    s.meta['violet'].update(trees=len(LAYOUT),shrubs=len(sites))
