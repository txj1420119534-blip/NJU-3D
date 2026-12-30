"""Ground, map and independent flight views of the two side approaches."""
import json
from math import atan2
import numpy as np
from geometry import SURVEY,FIT,rotate,SCALE,mapxy,uv


def site(u,v,z):
    return (*mapxy(u,v),z)


def views(s):
    from stand_frame import ORIGIN,AIR,frame
    for key,label,x,y,w in [
            ('WestMouth','西门小路口',222.,482.,637.),
            ('WestJunction','西南横道和河岸',0.,577.,638.),
            ('WestBank','水道和西侧路',0.,284.,1064.)]:
        frame(s,ORIGIN,key,'V125 · '+label,AIR,w,w*9/16,(x,y))
    for key,label,a,b,f in [
            ('WestSplit','西门 · 分流岛',(140.13,621.36,48.77),(191.84,576.9,1.76),29.4),
            ('WestApproach','西门 · 东望',(166.04,579.77,1.708),(203.27,576.09,3.415),25.7),
            ('WestExit','西门 · 回望',(210.9,575.21,1.664),(181.82,577.47,2.248),25.2),
            ('WestMargin','西门 · 沿分流岛',(180.62,586.4,1.644),(194.44,578.86,2.187),22.27),
            ('WestTurn','西门 · 沿环路',(192.93,551.31,1.66),(190.15,595.12,3.11),29.3),
            ('WestRiverside','西门 · 路外河岸',(124.58,627.5,1.632),(116.54,598.63,2.547),27.83),
            ('WestRoadway','西门 · 车行道北向',(159.4,706.91,1.657),(159.08,585.7,4.36),31.71),
            ('WestReach','校外水路 · 北端',(83.52,643.17,76.26),(152.15,538.71,1.26),28.6),
            ('SEApproach','东南门 · 北望',(1318.8,1011.59,1.67),(1315.62,965.5,3.25),30.96),
            ('SECrossing','东南门 · 外侧斜俯',(1350.3,1042.5,48.851),(1315.72,993.13,1.65),28.71),
            ('SEExit','东南门 · 南望',(1314.02,973.77,1.64),(1316.23,1005.4,2.082),24.11),
            ('SEFoot','东南门 · 虎丘大道转角',(1293.6,980.78,1.726),(1333.8,975.7,2.045),29.6)]:
        s.camera(key,label,site(*a),site(*b),f)
    for i,key,label,a,b,f in [
            (45,'SEPlate','东南门 · 题名石',(-24.38,8.44,1.782),(-19.95,8.496,1.003),28.85),
            (45,'SEArm','东南门 · 路桩与抬杆',(-28.82,1.97,1.664),(-21.6,6.08,1.98),24.83),
            (45,'SEEye','东南门 · 侧望校名',(-25.3,5.05,1.62),(-19.95,8.496,1.136),35.1),
            (47,'WestPlate','西门 · 岛前题名',(-22.74,-3.42,1.685),(-11.86,0,1.415),31),
            (47,'WestArm','西门 · 抬杆与岛缘',(-23.44,4.08,1.685),(-14.76,3,2.114),26.27)]:
        s.camera(key,label,(*pos(i,*a[:2]),a[2]),(*pos(i,*b[:2]),b[2]),f)

# © OpenStreetMap contributors, ODbL 1.0. See ../survey/NOTICE.txt.
# Local axes along each access road, +x towards campus, +y to its left.

CITY={int(k):np.array(v['p']) for k,v in
      json.loads((SURVEY/'flanks.json').read_text())['ways'].items()}
_RAW=json.loads((SURVEY/'roads.json').read_text())['ways']
GATE={47:1597405509,45:1596831413}
TIES={i:np.array(_RAW[str(k)]['p'])-[FIT['E0'],FIT['N0']] for i,k in GATE.items()}
ANCHOR={i:a[1] for i,a in TIES.items()}
ANGLE={i:atan2(*(a[1]-a[0])[::-1]) for i,a in TIES.items()}
COURSE={i:np.linalg.norm(a[1]-a[0]) for i,a in TIES.items()}
CENTRE=-3.616
MAJOR=13.624
MINOR=6.784
TOP=.052
STEP=.061
WATER=-1.38
CHANNEL=((295.26,122.978),(313.14,122.342),(353.,118.962),(434.,118.15),
         (532.,117.514),(608.,117.228),(674.,116.525),(749.,114.382),
         (802.,114.061),(865.,115.232),(948.,119.937),(1017.,125.688),(1031.1,126.71))
PORTS=(323.4,424.6,535.51,688.74)
CROSSINGS=(678.71,719.97)
AXES=((1485164296,1485164297,896835024),(1485164305,1485164306,1485164304))


def uv_local(i,P):
    return np.stack(rotate(*np.moveaxis(np.subtract(P,ANCHOR[i]),-1,0),-ANGLE[i]),axis=-1)


def pos(i,x,y):
    a,b=rotate(x,y,ANGLE[i])
    return a+ANCHOR[i][0],b+ANCHOR[i][1]


def reach(v):
    return np.interp(v,*np.array(CHANNEL).T)


def bank(v):
    # Half water width in metres. Below the last visible reach it is
    # deliberately narrower. The adjoining banks hide most of the water.
    return np.interp(v,[295,335,413,563,639,689,743,933,1012,1031],
                       [6.28,7.29,7.59,7.414,7.077,6.736,5.147,5.45,6.42,5.477])


def waterline(v,offset=0.):
    return mapxy(reach(v)+offset/SCALE,v)


def route(j):
    pieces=[CITY[k][::-1] if j else CITY[k] for k in AXES[j]]
    assert all(np.array_equal(a[-1],b[0]) for a,b in zip(pieces,pieces[1:]))
    P=np.vstack([pieces[0],*[piece[1:] for piece in pieces[1:]]])
    Q=np.stack(uv(*P.T),axis=1)
    assert np.all(np.diff(Q[:,1])>0.)
    return Q


ROAD=[route(j) for j in range(2)]


def line(j,v):
    q=ROAD[j]
    return np.interp(v,q[:,1],q[:,0])


def street(j,v,dx=0.):
    return mapxy(line(j,v)+dx/SCALE,v)


def half(v):
    return np.minimum(5.248,(line(1,v)-line(0,v))*SCALE*.5-1.183)
