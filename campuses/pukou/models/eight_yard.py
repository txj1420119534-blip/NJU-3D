"""Dormitory 8 gate and retaining wall, based on X in survey/bays_fit.py.

No external textures. The flagstones, streaks, folds and railing members
are independent of the terrain. Estimation layers are listed in notes/bays.
"""
from math import atan2,ceil,cos,hypot,pi,sin
from random import Random

import numpy as np
import shapely as sh
import eight_lane as a
import bays
from bay_room import room,base,pier
from sentry_sheds import sheet

WALLX=(-377.523,-373.682,-367.884,-361.945,-357.54,-355.123,-352.873)
CROWN=(5.581,5.608,5.387,4.859,4.411,4.136,3.974)


def face(x):
    return a.line_y(x)-a.LANE*.5-.151


def crown(x):
    return float(np.interp(x,WALLX,CROWN))


def fence(c,s,key,p,k,A,B,clear=.214):
    """Close a pair of piers with stepped uprights over a sloping sill."""
    x0,y0=A
    x1,y1=B
    length=hypot(x1-x0,y1-y0)
    d=atan2(y1-y0,x1-x0)
    ends=[(x0+cos(d)*m,y0+sin(d)*m) for m in (clear*.5,length-clear*.5)]
    h,j=[base(s,x,y) for x,y in ends]
    lo=clear*.5
    hi=length-clear*.5
    with p.at(x0,y0,0.,d),k.at(x0,y0,0.,d):
        top=[(lo,-.077,h+.236),(hi,-.077,j+.236),(hi,.077,j+.236),(lo,.077,h+.236)]
        p.add([(x,y,z-.88) for x,y,z in top]+top,
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"cap_cold")
        for t in (.32,1.495,1.818):
            k.tube((lo,0.,h+t),(hi,0.,j+t),.027,"rig_dark",6)
        n=round((hi-lo)/.158)
        for u in (np.arange(n)+.5)/n:
            k.box(lo+u*(hi-lo),0.,h+u*(j-h)+1.048,.023,.023,1.602,"rig_dark")
    c.obstacle(key,.5*(x0+x1),.5*(y0+y1),length-clear,.185,min(h,j)-.163,2.173,d)


def leaf(c,s,key,left,x,y,bearing,width):
    # Open for the approach. The closed state is visible in X. Each leaf
    # rotates about the first vertical tube in its own object.
    z=a.PORCH+.049
    p=c.part(key,"leafEast" if left else "leafWest")
    for t in (.085,.94,1.872):
        p.box(.5*width,0.,t,width,.047,.037,"rig_dark")
    for u in (.039,width-.022):
        p.box(u,0.,.957,.034,.061,1.872,"rig_green")
    for u in np.arange(.144,width-.084,.118):
        p.box(u,0.,.987,.022,.025,1.811,"rig_dark")
    p.tube((.057,-.033,.116),(width-.034,-.033,1.796),.018,"teal",6)
    p.box(width-.158,-.071,.982,.224,.038,.104,"iron")
    for t in (.159,1.518):
        p.cyl(0.,0.,t,.039,.195,"iron",8)
        p.box(.061,0.,t+.12,.168,.067,.069,"teal")
    c.instance(p,x,y,z,bearing)
    c.obstacle(key,x+.5*width*cos(bearing),y+.5*width*sin(bearing),width,.094,z,1.935,bearing)


def canopy(p,k,west,east,lo,hi,H,L,posts,tone,rib):
    def top(y):
        return H+(L-H)*(y-lo)/(hi-lo)
    with p.at(east,0.,0.,pi/2):
        sheet(p,lo,hi,0.,east-west,H,L,tone,rib)
    for j in (.18,.51,.84):
        y=lo+j*(hi-lo)
        k.box(.5*(east+west),y,top(y)-.096,east-west,.059,.102,"rig_dark")
    for x in posts:
        k.tube((x,lo,top(lo)-.141),(x,hi,top(hi)-.141),.046,"rig_dark",8)
    for y in (lo+.043,hi-.051):
        k.box(.5*(east+west),y,top(y)-.124,east-west,.096,.106,"rig_green")


def gateway(c,s):
    key=room(c,s,8)
    p=c.part(key,"piers")
    g=c.part(key,"covered")
    k=c.part(key,"rails",1)
    # Recessed threshold. The small room remains closed behind the lawn.
    for j,h in enumerate((1.057,.911)):
        p.block(-338.086,-336.999,60.693+j*.277,60.975+j*.277,.446,h,"stone")
        k.box(-337.537,60.965+j*.277,h-.023,1.088,.022,.048,"slate")
    front=[(-336.828,60.012),(-333.116,60.179)]
    for x,y in front:
        pier(c,s,key,p,x,y,3.129,.277)
        k.box(x,y,3.199,.157,.194,.213,"rig_green")
    # West pin on the inner jamb, east pin on the outside face so its
    # outward sweep clears both the pier and the east exit route.
    for h in (.251,1.610):
        z=a.PORCH+.049+h
        k.tube((-336.701,60.026,z),(-336.616,60.026,z),.034,"teal",8)
        k.tube((-333.198,60.304,z),(-333.198,60.386,z),.034,"teal",8)
    leaf(c,s,key,False,-336.616,60.026,-pi*.5+.015,1.701)
    leaf(c,s,key,True,-333.198,60.386,.062,1.707)
    # Only the thin crooked silhouette is discernible above the roof.
    x0,y0=bays.world(8,-4.297,-.427)
    z0=bays.ROOMS[8][-1]+bays.HEIGHT
    k.cyl(x0,y0,z0-.311,.078,.377,"stone",8)
    k.tube((x0,y0,z0-.013),(x0+.041,y0,z0+1.494),.026,"rail")
    k.tube((x0+.041,y0,z0+1.494),(x0-.466,y0-.175,z0+1.937),.016,"rail")
    k.tube((x0,y0,z0+.539),(-341.287,60.825,z0-.569),.01,"rail")
    canopy(g,k,-337.106,-331.984,57.402,60.51,4.099,3.264,
           [-336.828,-335.002,-333.116],"canopy_bay","canopy_fold")
    for x in (-336.828,-333.116):
        y=57.733
        z=base(s,x,y)-.241
        k.box(x,y,.5*(z+3.932),.113,.126,3.932-z,"rig_green")
        k.tube((x,y,3.362),(x,y+.794,3.632),.039,"rig_green",6)
        c.obstacle(key,x,y,.147,.147,z,3.943-z)
    # Hanger and conduit crossing in the photograph.
    k.tube((-332.074,58.455,3.973),(-337.031,59.387,3.704),.016,"porcelain")
    west=[(-344.413,60.713),(-347.548,60.794),(-350.082,61.043),(-352.968,61.203)]
    east=[front[1],(-330.175,59.681),(-327.834,59.822),(-324.742,59.512),
          (-321.647,59.343),(-318.416,59.158)]
    for row in (west,east):
        for j,(x,y) in enumerate(row):
            if j==0 and row is east:continue
            pier(c,s,key,p,x,y,max(a.datum(x)+2.134,base(s,x,y)+2.091),.237)
        for left,right in zip(row,row[1:]):
            fence(c,s,key,p,k,left,right)
    canopy(g,k,-327.987,-318.238,55.626,59.985,3.304,2.914,
           [x for x,_ in east[2:]],"canopy_cyan","canopy_rib")
    for x,y in east[2:]:
        h=base(s,x,55.942)
        k.box(x,55.942,.5*(h+3.161)-.096,.116,.106,3.161-h+.192,"rig_dark")
        tip=max(a.datum(x)+2.134,base(s,x,y)+2.091)
        k.box(x,y,.5*(tip+2.864),.114,.111,abs(2.864-tip)+.091,"rig_green")
        c.obstacle(key,x,55.942,.132,.127,h-.171,3.336-h)
    s.free(-336.41,59.15,38.713,5.582)
    c.camera("BankEightRoom","八舍 · 青棚与双窗",(-340.856,70.754,2.651),
             (-340.132,59.629,2.776),27.)
    c.camera("BankEightGate","八舍 · 从青棚向长梯",(-335.241,61.336,2.426),
             (-335.301,55.675,3.657),19.)
    c.camera("BankEightEave","八舍 · 下行与校道",(-335.243,55.037,4.297),
             (-335.164,59.681,2.643),22.)
    return key

def ledge(x):
    """Back of the stone retaining wall. One edge tracks the stair."""
    if x<=a.FIRST:
        y=56.783
        z=float(np.interp(x,[-377.523,-375.973,-373.682],[4.403,5.069,a.Z[0]-.031]))
    else:
        stations=np.r_[a.FIRST,a.FIRST+np.cumsum(a.stairs()[0][-1])]
        h=np.linspace(a.Z[0],a.Z[1],1+len(stations))[1:]
        y=56.245
        z=float(np.interp(x,stations,h))-.173
    return y,z


def earth(x,y):
    w,h=ledge(x)
    return np.interp(y,[w,face(x)-.312],[h,crown(x)-.061])


def wall(c,s,key):
    p=c.part(key,"bank")
    k=c.part(key,"rock",1)
    stations=sorted(set(WALLX).union(np.arange(WALLX[0],WALLX[-1],.516)))
    # Piecewise surface with a retaining edge; never bridge a visible
    # gap with the nominal raster, even on the 8 m preview grid.
    for x,x1 in zip(stations,stations[1:]):
        row=[]
        for a0 in (x,x1):
            y=face(a0)
            w,h=ledge(a0)
            top=crown(a0)
            z=a.datum(a0)-.645
            row.append([(a0,w,h),(a0,y-.304,top-.061),(a0,y-.304,top),
                        (a0,y,top),(a0,y,z),(a0,w,z)])
        lo,hi=row
        for j,tone in enumerate(["grass","slate","stone","retaining_mortar","stone","foundation"]):
            n=(j+1)%6
            p.panel([lo[j],hi[j],hi[n],lo[n]],tone)
        # Narrow copings with visible joints respond to sunlight.
        for j in (2,3):
            z,z1=lo[j][2],hi[j][2]
            if j==2:
                p.panel([(x,lo[2][1]-.041,z+.061),(x1,hi[2][1]-.041,z1+.061),
                         (x1,hi[3][1]+.073,z1+.061),(x,lo[3][1]+.073,z+.061)],"stone")
            else:
                p.panel([(x,lo[j][1]+.073,z+.061),(x1,hi[j][1]+.073,z1+.061),
                         (x1,hi[j][1]+.073,z1-.061),(x,lo[j][1]+.073,z-.061)],"cap_cold")
        if x==stations[0]:
            for j in range(1,5):p.panel([lo[0],lo[j],lo[j+1]],"foundation")
        if x1==stations[-1]:
            for j in range(1,5):p.panel([hi[0],hi[j+1],hi[j]],"foundation")
    # Broken granite facing. Cut in a plane before mapping to the
    # sloping kerb, and leave a real bevel to the aggregate bed.
    r=Random(38101)
    plan=sh.Polygon([*(zip(WALLX,(t-.085 for t in CROWN))),
                     *[(x,a.datum(x)-.218) for x in WALLX[::-1]]])
    seeds=[]
    for n in range(20):
        for t in np.arange(WALLX[0]-.678,WALLX[-1]+.68,.292):
            seeds.append((t+r.uniform(-.134,.134)+.117*(n%2),1.072+.259*n+r.uniform(-.119,.124)))
    facets=sh.get_parts(sh.voronoi_polygons(sh.MultiPoint(seeds)))
    for q in sh.get_parts(sh.intersection(facets,plan)):
        if q.area<.003:continue
        a0=sh.get_coordinates(sh.orient_polygons(q,exterior_cw=True))[:-1]
        centre=a0.mean(axis=0)
        inset=centre+.907*(a0-centre)
        relief=r.uniform(.017,.044)
        high=[(t,face(t)+relief,z) for t,z in inset]
        low=[(t,face(t)-.004,z) for t,z in centre+.976*(a0-centre)]
        stone=r.choice(("retaining_slate","retaining_brown","retaining_dark",
                        "retaining_grey","retaining_grey","retaining_sand"))
        k.panel(high,stone)
        for i in range(len(high)):
            k.panel([low[i-1],low[i],high[i],high[i-1]],stone)
    # Falling edge beside the road. Leave the through strip clear.
    mid=.5*(WALLX[0]+WALLX[-1])
    c.obstacle(key,mid,face(mid)-.165,WALLX[-1]-WALLX[0],.414,.653,5.271,atan2(a.line_y(1.)-a.line_y(0.),1.))
    s.free(mid,59.946,WALLX[-1]-WALLX[0],6.47)
    c.camera("BankEightWall","八舍 · 毛石挡墙与支路",
             (-351.039,65.276,2.956),(-364.415,62.339,3.385),24.)
    c.camera("BankEightVerge","八舍 · 高区临路一面",
             (-368.736,72.817,4.179),(-368.313,61.763,3.868),26.)
