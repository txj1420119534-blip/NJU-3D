"""Swimming pool, centred on the barrel in aquatic_frame.py.

V125 supplies the roof rhythm and red east end. M2 suggests the southern
crescent and entrance ellipse. The entire ground plan is an approximation.
"""
from math import pi,cos,sin
import shapely as sh

from contour import extrude
from geometry import arc,ring,rect
from aquatic_frame import (FLOOR,HALL,NORTH,SOUTH,CROWN,FAN,HATCH,
                           NENTRY,LOBE,part,deckworld,WATER)
from aquatic_roof import WINDOW
from facade import glazed

CUT=6.772
STOP=SOUTH-.311


def footprint(expand=0.):
    x,y,r=FAN
    path=arc(0.,y,x+expand,r+expand,pi,2*pi,76)
    return path+[(x+expand,CUT+expand),(-x-expand,CUT+expand)]


def oval(extra=0.):
    y,u,v=LOBE
    return sh.Polygon(ring(0.,y,u+extra,v+extra,72))


def grade(s):
    p=part(s,'pool','台基、门厅及池岸')
    floor=sh.Polygon(footprint(.413)).union(sh.box(-HALL-.798,SOUTH,HALL+.798,NORTH+.551))
    floor=floor.union(sh.box(-36.141,14.118,-26.233,20.407))
    floor=floor.union(oval())
    void=sh.box(-25.,-12.5,25.,12.5)
    extrude(p,'pool_paving',floor.difference(void),-.292,FLOOR,base='shell',edge='step')
    s.avoid(p,list(floor.exterior.coords)[:-1])
    # Leave a through opening in the whole-campus grade and the small
    # western test model. The edge falls inside the thickness of the tub.
    opening=[deckworld(x,y) for x,y in rect(0.,0.,50.212,25.212)]
    s.meta['swimming']=dict(opening=opening,level=WATER,reflection=[
        deckworld(x,y) for y in (-12.427,-6.,0.,6.,12.427) for x in (-24.9,-19.,-12.,-5.,0.,5.,12.,19.,24.9)])
    p.slab('terrazzo',-7.672,-37.923,7.672,-32.766,-.166,.026)
    for sign in (-1,1):
        x=sign*FAN[0]
        p.slab('step',x-.14,HATCH-2.321,x+sign*2.57,HATCH+2.321,-.135,.023)
    q=part(s,'pool_podium','扇面平屋盖与檐口')
    shape=sh.Polygon(footprint(.601))
    inner=sh.box(-HALL,SOUTH,HALL,NORTH)
    deck=shape.difference(inner).difference(oval(-.331))
    extrude(q,'shell',deck,CROWN-.419,CROWN-.041,base='inside',edge='ivory')
    extrude(q,'roof',deck,CROWN-.057,CROWN)
    border=shape.difference(shape.buffer(-.186)).difference(inner)
    extrude(q,'alum',border,CROWN-.131,CROWN+.341)
    for sign in (-1,1):
        for y in (4.115,-2.037,-9.981,-15.721,-20.293):
            q.cylinder('pearl',sign*37.361,y,FLOOR,CROWN-.312,.305,14)
        for x in (9.031,15.777,22.501,29.371):
            q.cylinder('pearl',sign*x,-22.11,FLOOR,CROWN-.317,.233,14)


def opening(p,a,b,z0,z1,doorway=False):
    if doorway:
        z=3.149
        p.wall('bronze',a,b,z-.066,z+.161,.434)
        p.wall('opal',a,b,z-.042,z+.033,.444)
        glazed(p,a,b,z+.162,z1,1.122,'veilglass','alum',cross=0)
        return
    p.wall('shell',a,b,z0,z0+.277,.181)
    glazed(p,a,b,z0+.277,z1,1.392,'veilglass','pearl',cross=2)


def glazing(s):
    p=part(s,'pool_windows','主池外墙与拱脚')
    for y,x,width in [(SOUTH,0.,5.746),(NORTH,NENTRY,3.12)]:
        for a,b,gate in [(-HALL,x-width/2,False),(x-width/2,x+width/2,True),
                         (x+width/2,HALL,False)]:
            opening(p,(a,y),(b,y),FLOOR,8.529,gate)
            p.wall('iron',(a,y),(b,y),8.493,9.243,.317)
            p.wall('opal',(a,y),(b,y),8.513,8.574,.331)
        p.box('alum',0.,y,5.163,HALL*2,.149,.091)
    for sign in (-1,1):
        x=sign*HALL
        for a,b,gate in [(SOUTH,HATCH-1.733,False),(HATCH-1.733,HATCH+1.733,True),
                         (HATCH+1.733,NORTH,False)]:
            opening(p,(x,a),(x,b),FLOOR,WINDOW,gate)
        for j in range(9):
            y=SOUTH+(NORTH-SOUTH)*j/8
            if abs(y-HATCH)<1.94:continue
            p.box('ivory',x,y,4.116,.431,.317,8.283)
    # The link stops just beyond the canopy belonging to #30.
    p.slab('mist',-36.1,14.436,-31.37,18.817,4.815,5.359)
    p.slab('pearl',-36.08,18.522,-27.252,18.83,4.814,5.371)
    p.slab('opal',-34.167,14.677,-33.91,18.73,4.791,4.827)
    for x in (-35.571,-32.27):
        p.cylinder('pearl',x,14.78,FLOOR,4.911,.166,14)


def crescent(s):
    p=part(s,'pool_screen','弧形下座与红色格栅')
    x,y,r=FAN
    for sign in (-1,1):
        X=x*sign
        opening(p,(X,y),(X,HATCH-2.14),FLOOR,CROWN-.367)
        opening(p,(X,HATCH-2.14),(X,HATCH+2.14),FLOOR,CROWN-.367,True)
        opening(p,(X,HATCH+2.14),(X,CUT),FLOOR,CROWN-.367)
        opening(p,(X,CUT),(HALL*sign,CUT),FLOOR,CROWN-.367)
        for j in range(50):
            v=y+(CUT-y)*(j+.5)/50
            lo=3.56 if abs(v-HATCH)<2.553 else 1.422
            high=CROWN-.366
            tone=('cherry','rouge','wine_seam','rouge')[(j%11)%4]
            p.box(tone,X+.412*sign,v,(lo+high)/2,.25,.227,high-lo,.197*sign)
    # Front entrance uses a shallow chord instead of an arc to leave the
    # opening free of glazing. The adjacent ribs follow the canopy curve.
    points=arc(0.,y,x,r,pi,2*pi,72)
    for i,(a,b) in enumerate(zip(points,points[1:])):
        if i in (35,36):continue
        j=abs(i+.5-36)
        tone='veilglass' if j<9 else 'jade'
        p.wall('shell',a,b,FLOOR,.339,.177)
        glazed(p,a,b,.337,CROWN-.349,1.055,tone,'alum',cross=1)
        for k in range(4):
            u=(k+.5)/4
            t=pi+(i+u)*pi/72
            X=(x+.392)*cos(t)
            v=y+(r+.431)*sin(t)
            lo=3.941 if j<6 else 1.034+.597*cos(8*t)
            high=CROWN-.344
            col=('rouge','cherry','wine_seam','rouge')[(i*7+k*3+i//4)%4]
            p.box(col,X,v,(lo+high)/2,.25,.183,high-lo,t+.17)
    opening(p,points[35],points[37],FLOOR,CROWN-.35,True)
    p.slab('alum',-4.283,-35.96,4.283,-33.674,3.466,3.731)
    p.slab('opal',-3.667,-35.304,3.667,-35.226,3.447,3.473)
    # Concentric rings in the guide suggest a stepped glazed lantern.
    q=part(s,'pool_lantern','南侧椭圆门斗与顶灯')
    y,u,v=LOBE
    half=sh.box(-10.,-40.,10.,STOP)
    def band(mat,outer,inner,lo,hi):
        extrude(q,mat,outer.difference(inner).intersection(half),lo,hi)
    band('pearl',oval(),oval(-.454),CROWN-.343,CROWN+.492)
    q.slab('ivory',-u,STOP-.099,u,SOUTH,CROWN-.346,CROWN+2.364)
    for i in range(4):
        a=i*1.536
        z=CROWN+.457+i*.483
        outer=oval(-a)
        inner=oval(-a-1.573)
        band('mist',outer,inner,z-.163,z)
        band('vision',oval(-a-1.49),oval(-a-1.606),z-.045,z+.391)
        for x,Y in ring(0.,y,u-a-1.56,v-a-1.56,56):
            if Y<STOP:q.box('alum',x,Y,z+.182,.134,.118,.407)
    extrude(q,'clerestory',oval(-6.039).intersection(half),CROWN+2.309,CROWN+2.362)
    for Y in (-29.17,-25.037,-20.91):
        q.box('alum',0.,Y,CROWN+.084,16.799,.161,.249)
        for x in (-1.992,1.992):
            q.box('alum',x,Y,CROWN+1.188,.105,.132,2.27)
    for sign in (-1,1):
        for v in (-26.37,-31.31,-34.43):
            q.cylinder('pearl',sign*(5.07 if v>-34. else 3.78),v,FLOOR,CROWN+.161,.214,14)
        q.slab('ivory',sign*6.27,-31.29,sign*5.12,-25.21,FLOOR,.937)
        q.slab('limestone',sign*6.374,-31.407,sign*5.01,-25.173,.927,.996)
    q.slab('opal',-.059,-29.233,.059,-20.781,CROWN-.094,CROWN-.028)


def build(s,park):
    from aquatic_roof import build as barrel
    from aquatic_pool import build as lanes
    from aquatic_entry import paths,fit
    grade(s)
    barrel(s)
    glazing(s)
    crescent(s)
    lanes(s)
    paths(s,park)
    fit(s)
