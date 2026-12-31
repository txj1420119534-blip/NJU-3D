"""Instanced running-bond cladding, north entrance, metres.

A18 near pier. 76 intervals from the top bed joint to the red line.
The strongest horizontal period is 14.71 px on a 1080 x 1399 source.
Head joints alternate at x about 894/947/1000 and 868/921/973/1026.
The stone plinth, mitres, bed thickness and variation are estimates.
"""
from math import pi, ceil
from random import Random

from fit import PIER, DEPTH, station
from geometry import AXIS, wing
from wenzheng import WEST, BAY

KEYS=('porch_tiles','wenzheng_tiles','return_one','return_two','return_three')
COURSES=76
PITCH=.415
JOINT=.008
SKIN=.0165
TOP_GAP=.043
COLOURS=('base','dust','plinth17','renash','renash','renash','estate','mist',
         'stone','stone','alabaster','lintel','dust','renash','plinth17')


def tile(p,mat,normal,width,depth,u,v,b,t,offset):
    nx,ny=normal
    ou,ov=-ny,nx
    bevel=.0028
    if min(v-u,t-b)<2*bevel+.001:
        raise ValueError('no space for joint')
    pts=[]
    for inset,delta in ((SKIN+.0002,0.),(bevel+offset,0.),(offset,bevel)):
        # The back recedes towards the centre line at the returns.
        x0=max(u+delta,-width*.5+inset+.0005)
        x1=min(v-delta,width*.5-inset-.0005)
        if not x0<x1:raise ValueError('check mitred width')
        for x,z in ((x0,b+delta),(x1,b+delta),(x1,t-delta),(x0,t-delta)):
            pts.append((nx*(depth/2-inset)+ou*x,ny*(depth/2-inset)+ov*x,z))
    faces=[(3,2,1,0),(8,9,10,11)]
    for base in (0,4):
        for a in range(4):
            i,j=base+a,base+(a+1)%4
            faces.append((i,j,j+4,i+4))
    p.index(p.verts(pts),faces,mat)


def shaft(p,w,d,low,high,rng,courses=COURSES,colours=COLOURS):
    total=0
    step=(high-low)/courses
    for n,width,depth in [((0,-1),w,d),((1,0),d,w),((0,1),w,d),((-1,0),d,w)]:
        for j in range(courses):
            joints=[-width/2]
            run=PITCH if width>.8 else width*.5
            for k in range(-ceil(width/run),ceil(width/run)+1):
                x=(k+.5*((j+1)%2))*run
                if abs(x)<width*.5-.057:joints.append(x)
            joints.append(width/2)
            a=low+step*j
            for i,(left,right) in enumerate(zip(joints,joints[1:])):
                u=left+(.0011 if i==0 else JOINT*.5)
                v=right-(.0011 if i==len(joints)-2 else JOINT*.5)
                tile(p,rng.choice(colours),n,width,depth,u,v,a+JOINT/2,
                     a+step-JOINT/2,rng.uniform(0.,.0017))
                total+=1
    return total


def returns(d):
    """Three slightly stepped leaves per wall.

    Measured ends of the outboard blade. Internal end depths are inferred
    from the perspective and meeting with the reading room. X stagger is
    approximate. Mirror this construction to the south.
    """
    for j,stop in enumerate([68.54,70.54,d[8]]):
        x,y=d[2*j:2*j+2]
        length=(stop-y)/3
        centres=[(x-d[6]/2+.088*k,y+length*(k+.5)) for k in range(3)]
        yield j,length-.016,centres


def skins(scene,col,line,dims):
    # Local origin at the axis and ground. Each unique jointed prototype
    # serves a row of piers. No per-brick scene objects or texture images.
    deck,trim=col[9:11]
    rng=Random(220127)
    sizes={}
    for key,label,tags,w,d,centres in [
        (KEYS[0],'天枢楼 | 东廊灰砖与留缝',(9,44),2*col[13],2*DEPTH,
         [(PIER,y) for y in station(col)]+[(PIER,44.05-4.44*j) for j in range(7)]),
        (KEYS[1],'文正楼 | 前廊灰砖与留缝',(10,),.587,1.38,
         [(WEST+BAY*j,line) for j in range(12)])]:
        p=scene.east(key,label,tags=tags,proto=True)
        count=shaft(p,w,d,trim+.017,deck-TOP_GAP,rng)
        for j,(x,y) in enumerate(centres):
            p.add(*wing(x,y),0.,AXIS+pi*(j%2))
        sizes[key]=dict(tiles=count,copies=len(centres),courses=COURSES,
                        width_m=w,depth_m=d,pitch_m=PITCH,joint_m=JOINT,
                        low_m=trim+.017,high_m=deck-TOP_GAP)
    for j,depth,centres in returns(dims):
        key=KEYS[j+2]
        w=dims[6]
        p=scene.east(key,'天枢楼 | 入口错列墙 %d'%(j+1),tags=(9,44),proto=True)
        low=dims[7]+.012
        high=(dims[9] if j<2 else deck+.032)-.014
        n=round((high-low)*COURSES/(deck-TOP_GAP-trim-.017))
        count=shaft(p,w,depth,low,high,rng,n)
        for x,y in centres:
            p.add(*wing(x,y),0.,AXIS)
            p.add(*wing(x,114.-y),0.,AXIS+pi)
        sizes[key]=dict(tiles=count,copies=6,courses=n,width_m=w,depth_m=depth,
                        pitch_m=PITCH,joint_m=JOINT,low_m=low,high_m=high)
    return sizes
