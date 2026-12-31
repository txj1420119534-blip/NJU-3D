"""Reopen the lower west court in front of the gallery.

A29 and A30 distinguish three horizontal cuts. A20 shows an obstruction
in the earlier interpretation, where a continuous shelf covered the room
with the tree. Keep both routes at grade and the high landing at the south.
"""
from math import atan2
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_form import (N,S,WEST,OLD,edge,xyz,trim,extract,join,blank,C,require)
from slot_rails import HALL,SILL,CROSS
from geometry import wing,rotate,AXIS

# Local d increases southwards, z=0 is the principal public floor.
FRONT=96.05
LEDGE=108.65
WALK=101.17,105.23
BED=(-10.351,98.633)
TREE='leaf_2_lspec'
SCALE=.496
LOW=6.219
LID=6.587


def outline(a=FRONT,b=LEDGE,x=WEST):
    return sh.Polygon([(x,-a),(x,-b),(edge(b),-b),(edge(a),-a)])


def constant(z):
    return lambda x,y:z


def shelf(part):
    # This end is lower than the sloping parapet, with a square overhang.
    platform=outline(LEDGE,S)
    xyz(part,'ivory',platform,constant(4.885),constant(SILL))
    d=LEDGE+.045
    x=edge(d)-.068
    part.beam('iron',(x,-d,5.126),(WEST,-d,5.126),.134,.207)
    # The fine front guard lets a standing person see the tree below.
    part.rail((x,-d-.076,SILL),(WEST+.034,-d-.076,SILL),1.082,1.6,glass=True)
    # Bridge over the preserved pedestrian approach from the teaching wing.
    north=sh.Polygon([(WEST,-CROSS),(WEST,-FRONT),(edge(FRONT),-FRONT),
                      (edge(N),-N),(OLD,-N),(OLD,-CROSS)])
    xyz(part,'ivory',north,constant(LOW),constant(LID-.093))
    xyz(part,'joint',north,constant(LID-.095),constant(LID))
    part.beam('iron',(WEST,-FRONT,LOW-.339),(edge(FRONT),-FRONT,LOW-.339),.157,.972)
    for z in (LOW+.131,LID-.019):
        part.beam('alum',(WEST,-FRONT-.087,z),(edge(FRONT),-FRONT-.087,z),.042,.032)
    # Slender roof seams and strip lights on the lower side.
    for i in range(7):
        x=WEST+.245+i
        part.box('alum',x,-93.909,LID+.004,.013,4.245,.012)
    for d in (92.71,95.32):
        part.beam('light',(WEST+.2,-d,LOW-.016),(edge(d)-.2,-d,LOW-.016),.044,.04)
    return dict(platform=platform.area,north=north.area,open_m2=outline().area)


def curtain(m,a,b,levels,n,reinforced=False,door=None):
    start,end=np.array(a),np.array(b)
    run=end-start
    L=np.linalg.norm(run)
    ux,uy=run/L
    norm=np.array([-uy,ux])
    angle=atan2(uy,ux)
    z0,z1=levels[0],levels[-1]
    grid=np.linspace(start,end,n+1)
    for i,(p,q) in enumerate(zip(grid[:-1],grid[1:],strict=True)):
        for z,Z in zip(levels[:-1],levels[1:],strict=True):
            if door==i and z<3.279:continue
            m.poly('clear',[(*p,z),(*q,z),(*q,Z),(*p,Z)])
    for point in grid:
        m.box('iron',*point,(z0+z1)*.5,.055,.111,z1-z0,angle)
        m.box('alum',*(point+.058*norm),(z0+z1)*.5,.031,.02,z1-z0,angle)
        for z in levels[1:-1]:
            m.box('steel',*(point+.042*norm),z,.188,.112,.056,angle)
            if reinforced:
                for shift in (-1.,1.):
                    t=shift*.097*run/L
                    m.cylinder('alum',*(point+t+.058*norm),z-.046,z+.046,.026,6)
    for z in levels:
        for j,(p,q) in enumerate(zip(grid[:-1],grid[1:],strict=True)):
            if door==j and z<3.279:continue
            m.beam('steel',(*p,z),(*q,z),.076,.091 if z==z0 else .031)


def return_walls(m):
    # Keep the existing 4.06 m opening of the lower west wall.
    # Inside the transverse passage leave a second opening, directly
    # opposite, without adding any threshold or curb across it.
    levels=(.053,1.035,3.28,5.234)
    spans=[FRONT,*WALK,LEDGE,S]
    for j,(a,b) in enumerate(zip(spans[:-1],spans[1:],strict=True)):
        curtain(m,(edge(a)+.011,-a),(edge(b)+.011,-b),levels if j<2 else (*levels[:-1],4.905),
                [3,3,2,2][j],True,1 if j==1 else None)
    # North face below the flat bridge. Let daylight through the whole wall.
    curtain(m,(-13.056,-FRONT),(edge(FRONT),-FRONT),
            (.061,.959,1.442,3.448,5.691),5)
    m.wall('charcoal',(-13.057,-FRONT),(edge(FRONT),-FRONT),5.613,LOW-.331,.123)
    m.wall('alum',(-13.071,-FRONT),(WEST,-FRONT),.003,4.895,.189)
    m.wall('charcoal',(-13.062,-FRONT),(-13.062,-LEDGE),4.927,5.242,.398)
    for d in (FRONT,LEDGE):
        m.box('charcoal',edge(d),-d,2.609,.186,.188,5.214)
    # A20 shows a transverse lintel above a thin guard in the foreground.
    # Keep the open passage clear at floor level.
    curtain(m,(-13.046,-LEDGE),(edge(LEDGE),-LEDGE),(.063,1.061,3.28,4.883),4)
    m.beam('iron',(-13.124,-LEDGE,4.845),(edge(LEDGE),-LEDGE,4.845),.24,.155)
    # Return to the grass below the low end of the fold.
    curtain(m,(-13.047,-S),(edge(S),-S),(.066,1.073,3.28,4.881),3,False,1)


def planted(m):
    # Separate the paved crossing from the small gravel bed. Nothing here
    # cuts the garage ceiling or adds an unsupported deck over the garage.
    ground=outline(FRONT+.152,WALK[0]-.16,-12.894).buffer(-.146,join_style='mitre')
    paved=outline(WALK[1]+.22,LEDGE-.215,-12.749).buffer(-.147,join_style='mitre')
    require(min(ground.area,paved.area)>9.,'planter width')
    for p in (ground,paved):
        xyz(m,'limestone',p,constant(.001),constant(.126))
        xyz(m,'gravel',p.buffer(-.159,join_style='mitre'),constant(.125),constant(.147))
    trunk=sh.Point(BED[0],-BED[1])
    ring=trunk.buffer(1.429,quad_segs=14)
    require(ground.contains(ring),'tree grate')
    xyz(m,'steel',ring,constant(.146),constant(.204))
    xyz(m,'earth',trunk.buffer(1.379,quad_segs=14),constant(.203),constant(.222))
    xyz(m,'moss',trunk.buffer(1.305,quad_segs=14),constant(.221),constant(.235))
    # First visible cross guard at the bed. Keep the 101.17..105.23
    # passage open. The protected side faces the trees and loose gravel.
    d=WALK[0]-.22
    a,b=-12.983,edge(d)-.127
    m.rail((a,-d,0.),(b,-d,0.),1.118,1.438,glass=True)
    for x in np.linspace(a+.488,b-.486,4):
        m.box('iron',x,-d+.47,.183,.335,.276,.33)
        m.box('light',x,-d+.473,.341,.222,.191,.046)
    for x,y,w in [(-11.903,-106.812,.44),(-10.996,-106.922,.286),(-9.726,-106.271,.381)]:
        m.tube('slate',(x,y,.128),(x+.076,y-.201,.412+w*.64),w,.65*w,7)


def revise(source):
    v,f,m,t=source
    require(len(f)==3138 and np.all(m[3106:3120]==C['ivory'])
            and np.allclose(v[f[3106:3120],2].max(),SILL),'shelf identity')
    keep=np.ones(len(f),bool)
    keep[3106:]=False
    for j,d in enumerate((98.1,107.)):
        ids=np.arange(2728+112*j,2840+112*j)
        arr=v[f[ids]]
        require((m[ids[:56]]==C['white']).all() and (m[ids[56:]]==C['alum']).all() and
                np.allclose((arr.max((0,1))+arr.min((0,1)))[:2]*.5,[-8.94,-d],atol=.001),
                'floating support')
        keep[ids]=False
    part=blank(HALL)
    info=shelf(part)
    return_walls(part)
    planted(part)
    return join(trim(source,keep),extract(part)),info


def tree(row):
    v,f,m,t=row
    require(len(t)==11 and np.isclose(v[:,2].max(),9.189,atol=.001),'courtyard specimen')
    x,y=wing(BED[0],-BED[1])
    frame=np.array([[x,y,.227,AXIS-.89,SCALE]],dtype='<f4')
    w=np.vstack((t,frame))
    u,h=rotate(*map(float,w[-1,:2]),-AXIS)
    require(np.allclose([u,-h],BED,rtol=0,atol=5.e-6),'tree grate alignment')
    return (v,f,m,w),dict(type=TREE,index=len(t),frame=frame[0].tolist(),local=[u,-h],
                          crown_m=float(frame[0,2]+v[:,2].max()*frame[0,-1]))
