"""Optical control for former Dining Hall Seven, in metres.

u increases to the west, v to the north from the south-east parapet.
The vertical datum is the entrance to the Science Hall. The image
station convention is x, -y, z, heading, pitch, roll in degrees.
"""
from math import radians,cos,sin
import numpy as np
import gables
import upper

# Solution of seven_fit.solve(), prior to any block or road construction.
# Values rounded only for storage. They are estimates, not survey accuracy.
NORTH=(-417.9449671,-178.6760602,-.1369856,
       7.0245513,.4314583,3.5692979,7.1232815,13.6054079,7.1177033,
       .3487574,.1474769,.0999906,
       -6.8444857,35.4117099,-5.3117438,45.0618687,18.8106577,
       42.2805679,35.7045576,43.0558067,45.3001857,23.4561364,
       14.1210191,35.7876222,24.9069755,39.6222901,15.8404912,
       15.7434348,41.0941600,3.0218963,2.8997130,15.9585606,14.5396160,
       22.4212458,22.3338811,18.8238420,16.3304711,28.7455269,
       .8280019,51.7848924,55.8697665,
       -416.9469782,198.70546,4.4803472,-.3981142,-1.5268991,.447631,
       .0305944,-.0018442,.0161077,.2797997,.0580043,-.1672338,
       -.0168131,.1266718,.1435455,-.2033521,-.1184998,.0745247)


def solution():
    return np.array(NORTH)


# The 2-17 pose from the housing survey to the south differs from the
# one used in the north. Fit a local map between the two reconstructions.
# These parameters never move a neighbouring building or its cameras.
ANCHORS=np.array([-427.581092081,-173.937778988,.280995713,.974049382,3.665577863,
                  .165014933,.177399913,-.091129446,.167023244,.346429974,-.219761514,
                  -.616387694,.275771675,-.026235670,1.782349627,.048313563,-.033438715,
                  .053349549,-.078834431,-.063019304])


def move(pose,q,v):
    x,y,t,factor,plinth=v[:5]
    a=radians(t)
    c,g=cos(a),sin(a)
    u,h,z,yaw,pitch,roll=pose
    return (x+((u-q[0])*c+(h+q[1])*g)*factor,-y+((h+q[1])*c-(u-q[0])*g)*factor,
            plinth+(z-q[5])*factor,yaw-t,pitch,roll)


def before_move(q,v):
    p=np.array(q,copy=True)
    p[41:47]+=v[11:17]
    p[[3,8,4]]+=v[17:20]
    return p


def place(q,v):
    x,y,t,factor,plinth=v[:5]
    p=before_move(q,v)
    r=p[:47].copy()
    r[:3]=[x,y,p[2]+t]
    r[3:41]*=factor
    r[[5,6,7,16,21,26,31,32,36]]+=plinth-q[5]*factor
    r[41:47]=move(p[41:47],q,v)
    return r


MODEL=place(solution(),ANCHORS)
X,Y,ANGLE,PITCH,EDGE,STEP,SOFFIT,TOP,SPAN,RUN,RISE,LIP=MODEL[:12]
EAST,WEST,CABIN=MODEL[12:17],MODEL[17:22],MODEL[22:27]
GLASS,ARC,SETBACK=MODEL[27:33],MODEL[33:38],MODEL[38:41]
EYE=tuple(MODEL[41:47])
YAW=radians(ANGLE)
CS,SN=cos(YAW),sin(YAW)
DEPTH,WIDTH=4*PITCH+2*EDGE,3*SPAN+2*EDGE
FOOT=STEP-4*RISE
TOE=LIP-3*RUN


def world(u,v):
    return X-u*CS-v*SN,Y-u*SN+v*CS


def uv(x,y):
    return -(x-X)*CS-(y-Y)*SN,-(x-X)*SN+(y-Y)*CS


def air():
    old=(gables.BAMBOO,gables.LANE,gables.WINTER,upper.AIR)
    q=solution()
    return tuple(move((*pose[:3],*(pose[3:]+q[47+3*i:50+3*i])),q,ANCHORS)
                 for i,pose in enumerate(old))


def transform(q,local):
    x,y,theta=q[:3]
    u,v,z=np.moveaxis(np.asarray(local,dtype=float),-1,0)
    a=radians(theta)
    return np.stack([x-u*cos(a)-v*sin(a),y-u*sin(a)+v*cos(a),z],axis=-1)


def corners(q):
    x,y,a,p,d,j,h,b,k,run,rise,lip=q[:12]
    depth=2*d+4*p
    width=2*d+3*k
    t={"se":(0.,0.,b),"se2":(width,0.,b),"es":(0.,depth,b),
       "sFin":(0.,0.,h),"far":(width,0.,h)}
    for i in range(4):
        t[f"c{i}"]=(d,d+i*p,j)
        t[f"f{i}"]=(d+i*k,d,j)
    for i in range(5):
        r=lip-run*min(i,3)
        t[f"nose{i}"]=(r,r,j-i*rise)
    for index,prefix in ((12,"east"),(17,"top"),(22,"box")):
        e,s,w,n,z=q[index:index+5]
        t.update({prefix+k:(u,v,z) for k,(u,v) in zip(("SE","NE","SW","NW"),[(e,s),(e,n),(w,s),(w,n)])})
    u,v,dx,dy,z,f=q[27:33]
    for m in range(3):
        for l in range(5):
            t[f"a{m}{l}"]=(u+m*dx,v+l*dy,z)
    for k,i,l in (("se",-.5,-.5),("ne",-.5,4.5),("nw",2.5,4.5),("sw",2.5,-.5)):
        t["roof"+k]=(u+i*dx,v+l*dy,f)
    cx,cy,r,h,end=q[33:38]
    t.update(arc=(cx-r,end,h))
    e,n,y0=q[38:41]
    t.update(en=(q[12],n,b),n0=(e,n,b),n1=(e,y0,b))
    return t


def points(q):
    t=corners(q)
    return dict(zip(t,transform(q,list(t.values()))))


def windows(study=False):
    import orchard
    bam,lane,winter,above=(gables.BAMBOO,gables.LANE,gables.WINTER,upper.AIR) if study else air()
    eye=tuple(NORTH[41:47]) if study else EYE
    return {
        "sevenDistant":("2-04","f",orchard.ORCHARD,4055,0,1959,1429,614),
        "sevenCentre":("2","f",orchard.GARDEN,3548,0,2444,1075,921),
        "sevenRoof":("2-17","d",bam,2089,0,1229,872,811),
        "sevenStacks":("2-17","d",bam,3743,666,2561,780,858),
        "sevenDucts":("2-08","l",lane,4832,2390,2926,820,292),
        "sevenDrums":("3-12","l",winter,6440,1894,4167,1110,570),
        "sevenRake":("3-13","d",above,5309,0,4060,922,928),
        "sevenDoor":("3-12","l",winter,10444,3865,7372,734,420),
        "sevenCentreStep":("2-17","d",bam,5483,780,4536,849,732),
        "sevenGateStep":("3-13","d",above,4352,320,3072,915,882),
        "sevenNorthWing":("2-17","d",bam,4700,1428,3870,1054,828),
        "sevenWingAir":("3-12","l",winter,5483,2258,3294,965,790),
        "sevenPlant":("3-13","l",above,4526,1067,3482,1059,1038),
        "sevenFence":("3-13","l",above,3917,1,2575,1374,860),
        "sevenYards":("2-17","d",bam,3830,1126,1839,901,1311),
        "sevenNotch":("2-17","d",bam,9661,3525,7667,998,771),
        "sevenReturn":("3-13","l",above,6789,1597,6203,1111,581),
        "sevenPavement":("2-17","d",bam,10706,1996,9488,977,889),
        "sevenPassage":("3-13","d",above,7747,971,5481,1136,1095),
        "sevenAllotment":("3-13","l",above,5568,2406,4331,826,1094),
        "sevenEast":("2-08","l",lane,2365,860,1290,861,430),
        "sevenWinter":("3-12","l",winter,3482,620,2148,1076,508),
        "sevenNorth":("3-13","b",above,3046,1804,2216,873,752),
        "sevenRear":("3-13","l",above,3046,0,2161,854,683),
        "sevenSouth":("2-18","f",eye,1689,0,360,1068,554),
        "sevenFlight":("2-18","l",eye,2309,1668,776,641,586),
        "sevenGate":("2-18","f",eye,3204,0,1036,1641,691),
        "sevenHill":("2-18","f",eye,1988,1002,720,986,422),
        **{"sevenFace"+d.upper():("2-18",d,eye,720,0,0,720,720) for d in "flbr"},
    }
