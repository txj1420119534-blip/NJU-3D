"""The planted bank in panorama X. Reuse existing twig generators with
restricted crown envelopes inside the sloping strip. Coordinates in metres.
"""
from math import atan2,cos,pi,sin
from random import Random

import numpy as np

import eight_lane as a
from eight_yard import WALLX,face,crown,earth,ledge
from arbor import topiary,spray
from court_tree import crown as tree
from north_wood import small,low
from bay_green import foliage
from materials import MAT

KEY="eightWood"


def drape(p,r,shade):
    """Mounds at the lip with long shoots over the vertical edge."""
    p.tube((0.,-.231,-.338),(0.,-.153,.488),.071,"bark",6,end=.033)
    p.oval(0.,.042,.502,1.267,.846,.699,f"leaf{shade}_1",9,5,r,.233)
    for i in range(31):
        az=2.4*i+.151
        u,v=1.186*cos(az),.828*sin(az)
        h=r.uniform(.343,1.014)
        col=r.choice([0,0,1,1,2,3])
        p.oval(u,v,h,.378,.349,.33,f"leaf{shade}_{col}",7,4,r,.547)
        for j in range(6):
            t=az-.994+.407*j
            pt=(u+.324*cos(t),v+.316*sin(t),h+r.uniform(-.257,.281))
            spray(p,r,pt,t,col,shade,.161)
    for i in range(13):
        x=r.uniform(-1.172,1.198)
        previous=(x*.5,-.027,.534)
        for j in range(r.randint(4,10)):
            tip=(x+r.uniform(-.114,.124),r.uniform(.896,1.129),.81-.173*j)
            p.tube(previous,tip,.012,"bark",5)
            previous=tip
            for side in (-1,1):
                t=1.57+side*r.uniform(.317,1.474)
                spray(p,r,tip,t,r.choice((0,1,2)),shade,.171)


def stock(c,kind,j,width,depth,height):
    seed=385451+j
    r=Random(seed)
    p=c.part(KEY,kind+str(j))
    shade=(2,2,0,2,0,2,4)[j%7]
    if kind=='tree':tree(p,seed,False,shade)
    elif kind=='high':
        tree(p,seed,True,shade)
        # The slender trunks rise through the narrow strip between two
        # walks. The side branches spread only above the porch roofs.
        v=np.asarray(p.vertices)
        v[:,:2]*=np.interp(v[:,2],[3.,5.75],[.811,1.])[:,None]
        v[:,2]+=np.clip(v[:,2]*.291,0.,1.258)
        p.vertices[:]=list(map(tuple,v))
    elif kind=='plant':small(p,r,shade)
    elif kind=='bush':low(p,r,shade)
    elif kind=='mound':topiary(p,r,shade)
    elif kind=='tip':drape(p,r,shade)
    elif kind=='slim':foliage(p,r,seed)
    else:raise ValueError(kind)
    ax,ay,az=np.abs(p.vertices).max(axis=0)
    p.vertices[:]=[(x*width/ax,y*depth/ay,z*height/az) for x,y,z in p.vertices]
    shade_map={MAT[f"leaf{s}_{i}"]:MAT[f"leaf2_{max(0,i-1)}"] for s in [0,2,4] for i in range(5)}
    shade_map[MAT["whitewash"]]=MAT["trunk_grey"]
    p.materials[:]=[shade_map.get(m,m) if (k+2*j)%19<7 else m for k,m in enumerate(p.materials)]
    return p


def plot(c,s,p,x,y,z,yaw,scale,r):
    c.instance(p,x,y,z,yaw,scale)
    if r:
        c.obstacle(KEY,x,y,2*r,2*r,z-.36,2.373*scale+.461)
        s.free(x,y,2*r+.273,2*r+.273,margin=.368)


def ground(c,s):
    # The medium-height platform meets the back of the roadside hut.
    # Extend its grass downhill to the first solid fence rail. Return
    # the soil against the western retaining wall, slightly below its lip.
    p=c.part(KEY,"earth")
    def hillside(x,y):
        z=float(np.interp(x,[WALLX[-1],a.REACH],
                          [ledge(WALLX[-1])[1]-.018,a.Z[1]-.031]))
        t=(y-56.439)/(60.891-.043*(x+350)-56.439)
        return (1.-t)*z+t*(a.datum(x)-.032)+.649*t*(1.-t)
    stations=[WALLX[-1]-.002,a.REACH,-349.394,-347.166,-345.735,-344.599]
    strips=[]
    for x in stations:
        y0=56.222 if x<a.REACH else 56.439
        y1=60.891-.043*(x+350)
        strips.append([(x,y,hillside(x,y)) for y in np.linspace(y0,y1,8)])
    for row,next_row in zip(strips,strips[1:]):
        for j in range(7):
            p.panel([row[j],next_row[j],next_row[j+1],row[j+1]],"grass")
        for j,k in ((0,1),(-1,-1)):
            t,w=row[j],next_row[j]
            corners=[(*t[:2],.262),(*w[:2],.262),w,t]
            p.panel(corners[::k],"foundation")
    for row,step in ((strips[0],-1),(strips[-1],1)):
        for t,w in zip(row,row[1:]):
            p.panel([(*t[:2],.263),(*w[:2],.263),w,t][::step],"cap_cold")
    # Narrow margin between the sill and the porch. Leave low shrubs and
    # a continuous parapet at the exposed edge of the raised approach.
    p.block(-344.607,-336.806,56.443,57.344,-.073,a.Z[1]-.058,"grass")
    p.block(-344.655,-336.768,56.424,56.563,2.314,2.711,"stone")
    k=c.part(KEY,"ramp",1)
    for x in np.linspace(-344.561,-336.819,9):
        k.cyl(x,56.478,2.675,.032,.874,"rail",8)
    for z in (3.097,3.527):
        k.tube((-344.576,56.478,z),(-336.806,56.478,z),.031,"rail",8)
    c.obstacle(KEY,-340.695,56.474,7.87,.154,2.371,1.223)
    return hillside


def cheek(c):
    # Return the stonework perpendicular to the two ends of the wall.
    # The pattern and depth are inferred. No survey of this side.
    p=c.part(KEY,"returns",1)
    r=Random(38693)
    for x,side in [(WALLX[0],-1.),(WALLX[-1],1.)]:
        y0,h=ledge(x)
        y1=face(x)
        end=crown(x)
        low=a.datum(x)-.106
        with p.at(x,y0,low,pi*.5):
            row=0
            while low+.253*row<max(h,end)-.038:
                u=.034
                z=.253*row
                row+=1
                while u<y1-y0-.096:
                    v=min(y1-y0-.017,u+r.uniform(.312,.688))
                    base=min(h+(end-h)*t/(y1-y0) for t in (u,v))-.027
                    height=min(base-low-z,r.uniform(.204,.246))
                    if height>.077:
                        p.box((u+v)*.5,-.011*side,z+.5*height,v-u-.018,r.uniform(.051,.123),height,
                              r.choice(["retaining_slate","retaining_grey","retaining_dark",
                                        "retaining_brown","retaining_sand"]))
                    u=v
            p.tube((0.,0.,h-low-.032),(y1-y0-.087,0.,end-low-.031),.061,"stone",6)
        c.obstacle(KEY,x,.5*(y0+y1),.171,y1-y0,low-.197,end-low+.264)


def build(c,s):
    c.group(KEY,"八舍北 · 挡墙两端与坡上林带","veg","VR 3",(-355.753,59.403),
            "Visible planted areas. Trunks, species, hidden retaining returns and backfill estimated.")
    cheek(c)
    hillside=ground(c,s)
    r=Random(386481)
    # Keep the foliage high over the stair balusters. Upright evergreen
    # forms behind the mound contrast with spreading foreground branches.
    trees=[stock(c,"tree",j,2.652,2.014,7.883) for j in range(2)]
    medium=[stock(c,"plant",j+1,2.251,1.769,5.936) for j in range(3)]
    low_forms=[stock(c,"bush",j,1.726,1.242,3.864) for j in range(3)]
    mounds=[stock(c,"mound",j+2,1.59,1.343,1.843) for j in range(3)]
    edge=[stock(c,"tip",j,1.914,1.306,1.41) for j in range(3)]
    for j,(x,y,k) in enumerate([(-376.783,59.316,.87),(-372.895,59.104,.932),
                    (-369.102,60.181,.854),(-365.711,59.537,.973),
                    (-362.272,58.972,.881),(-358.814,59.271,.945),(-355.105,59.117,.972)]):
        p=medium[j%3] if j not in (1,5) else trees[j//4]
        plot(c,s,p,x,y,earth(x,y),r.uniform(-.195,.203),k,.166)
    for j in range(11):
        x=-376.983+2.319*j
        y=face(x)-r.uniform(1.392,2.251)
        plot(c,s,low_forms[j%3],x,y,earth(x,y),r.uniform(-.227,.239),r.uniform(.561,.841),.092)
        x+=.525
        y=face(x)-r.uniform(.473,.791)
        plot(c,s,edge[j%3],x,y,earth(x,y),-.041+.047*r.random(),r.uniform(.83,1.068),None)
    for j in range(17):
        x=-376.713+j*1.402
        y=57.873+r.uniform(-.126,.548)
        plot(c,s,mounds[j%3],x,y,earth(x,y),r.uniform(-.773,.54),r.uniform(.463,.805),.091)
    for i,x in enumerate([-375.237,-371.417,-367.311,-363.991,-360.134,-356.996,-354.113]):
        y=58.847+.883*(i%2)
        plot(c,s,low_forms[i%3],x,y,earth(x,y),.187,1.113 if i in (2,5) else .931,.112)
    # Transitional bed behind parked vehicles.
    slim=stock(c,"slim",0,1.716,1.412,6.130)
    for p,x,y,k in [(slim,-346.113,58.669,.834),(trees[1],-349.623,58.637,1.023),
                     (medium[2],-352.07,58.674,.951)]:
        plot(c,s,p,x,y,hillside(x,y),-.068,k,.167)
    for i,x in enumerate([-351.033,-348.341,-346.716]):
        y=58.426-.134*i
        plot(c,s,low_forms[i],x,y,hillside(x,y),.119,.986 if i else 1.05,.085)
    for j in range(6):
        x=-352.22+1.267*j
        y=59.993-.036*(x+352.)
        plot(c,s,mounds[j%3],x,y,hillside(x,y),.152,r.uniform(.641,.936),.083)
    for j in range(9):
        x=-344.233+.856*j
        plot(c,s,mounds[j%3],x,56.877,a.Z[1]-.063,0.,.285,None)
    # Trees near, but clear of, the aisle and rear posts of the blue roof.
    for p,x,y,k in [(slim,-329.573,57.039,.873),(trees[0],-315.113,57.831,1.076),
                     (medium[1],-313.131,56.765,.957),(medium[0],-311.873,58.249,.923),
                     (trees[1],-379.111,59.313,.956)]:
        plot(c,s,p,x,y,s.z(x,y),0.,k,.178)
    high=stock(c,"high",1,3.144,3.089,10.712)
    for x,y,j in [(-325.559,54.894,1.03),(-321.157,54.873,1.058)]:
        plot(c,s,high,x,y,s.z(x,y),(j-1.)*59.,j,.188)
    for i,x in enumerate([-378.873,-378.724,-378.881,-378.959]):
        j=(i+1)%3
        y=57.4+1.382*i
        plot(c,s,low_forms[j],x,y,s.z(x,y),-.124,.674,.091)
    for i in range(7):
        x=-317.519+i*.921
        y=59.557-.039*(x+317)+r.uniform(-.223,.292)
        plot(c,s,mounds[i%3],x,y,s.z(x,y),-.041,r.uniform(.533,.793),.093)
    for i in range(10):
        x=-328.455+i*1.111
        y=60.076-.058*(x+328.)
        plot(c,s,mounds[i%3],x,y,s.z(x,y),-.141,r.uniform(.292,.429),None)
    front=stock(c,"mound",7,1.397,.611,1.819)
    for j in range(5):
        x=-343.056+j*.311
        y=60.927+.046*r.random()
        plot(c,s,front,x,y,s.z(x,y),.021,r.uniform(.17,.306),None)
    c.camera("BankEightGarden","八舍 · 与台地平齐的树冠",
             (-364.948,56.018,7.468),(-356.071,57.842,6.015),23.)
    c.camera("BankEightEnd","八舍 · 挡墙西端",
             (-380.283,63.495,3.737),(-373.765,62.716,4.607),26.)
    c.camera("BankEightSlope","八舍 · 双窗与挡墙",
             (-347.803,77.015,7.081),(-348.154,59.671,4.238),22.)
