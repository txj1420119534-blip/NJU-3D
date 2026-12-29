"""Estimate the screen, double-storey rhythm and sign band at building 35.

Coordinates from V195 are in a fixed camera calibrated on buildings 8, 21
and 24. The oblique gate G19 and close flight F6 use the fitted geometry.
Their principal points are nuisance variables, not camera metadata.
"""
import argparse
from pathlib import Path
import json
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from tech_frame import CENTER,TELE,LEAN
from conference_frame import depth,level,wall,rib,SHAPE
from photogates import assess


PRIOR=[16.24,-193.51,55.14,55.73,61.,1.01,3.345,1.16,4.211,.74,.61]
SCALE=[3.012,3.947,2.181,2.247,4.066,.21,.155,.224,.251,.116,.392]
# j is a blade index starting at the west for S or south for E.
# r=-1 coping, 0 first thin transom, 3.5 bottom of the top screen.
NEAR=[
    ('W',0,-1,1731.,876.),('E',0,-1,2295.,882.),('E',38,-1,2569.,870.),
    ('E',1,0,2304.,896.),('E',5,1,2334.,935.),('E',32,1,2530.,923.),
    ('E',1,3,2304.,1019.),('E',5,3.5,2334.,1031.),('E',36,3.5,2559.,1016.),
    ('E',1,4,2304.,1059.),('E',5,4,2334.,1056.),('E',36,4,2559.,1040.),
    ('E',5,7,2334.,1180.),('E',33,7,2538.,1163.),
    ('E',5,11,2334.,1344.),('E',36,11,2559.,1321.),
    ('E',1,13,2304.,1429.),('E',5,13,2334.,1426.),('E',36,13,2559.,1401.),
    ('S',0,3,1787.,1014.),('S',4,3,1969.,1016.),('S',8,3,2151.,1019.),
    ('S',10,3,2243.,1021.),('S',0,7,1787.,1176.),('S',2,7,1878.,1178.),
    ('S',6,7,2060.,1182.),('S',10,7,2243.,1185.),
    ('S',4,13,1969.,1424.),('S',6,13,2060.,1427.),('S',10,13,2244.,1432.)]
CHECK=[
    ('S',1,5,1832.,1097.),('S',4,5,1969.,1098.),('S',6,5,2060.,1100.),
    ('S',8,5,2151.,1101.),('S',10,5,2243.,1104.),
    ('S',0,9,1787.,1256.),('S',2,9,1878.,1259.),('S',4,9,1969.,1261.),
    ('S',8,9,2151.,1264.),('S',10,9,2243.,1267.),
    ('S',0,11,1787.,1338.),('S',2,11,1878.,1340.),('S',6,11,2060.,1344.),
    ('E',5,2,2334.,976.),('E',36,2,2559.,961.),('E',5,5,2334.,1099.),
    ('E',1,6,2304.,1143.),('E',36,6,2559.,1121.),('E',5,8,2334.,1221.),
    ('E',1,9,2304.,1265.),('E',5,10,2334.,1303.),('E',36,10,2559.,1281.),
    ('E',5,12,2334.,1385.),('E',36,12,2559.,1361.)]


def mark(q,face,j,r,*_):
    if face=='S':return rib(q,j,r)
    return wall(q,j,r,int(face=='E'))


def predict(q,rows,cam=TELE,roll=LEAN):
    return project(cam,[mark(q,*p) for p in rows],roll=roll,trial=True)


def err(q,rows,cam=TELE,roll=LEAN):
    return predict(q,rows,cam,roll)-np.array([p[-2:] for p in rows])


def solve():
    def cost(q):
        e=err(q,NEAR)
        return np.r_[(q-PRIOR)/SCALE,(e/[1.94,1.87]).ravel()]
    return least_squares(cost,PRIOR).x

# G19 and F6 are independent resection tests. The tower does not change to
# reduce error in them. Coordinates are observations in the native image.
GALLERY=[
    ('W',0,-1,78.,149.),('E',0,-1,150.,58.),('E',38,-1,323.5,132.),
    ('W',0,3.5,75.,188.),('E',0,3.5,146.,112.),('E',38,3.5,324.,171.),
    ('W',0,4,74.,196.),('E',0,4,145.,121.),('E',38,4,325.,178.),
    ('W',0,11,71.,263.),('E',0,11,141.,232.),
    ('W',0,13,70.,285.),('E',0,13,140.,269.),
    ('S',1,-1,89.,134.),('S',3,-1,98.,122.),('S',7,-1,122.,94.),
    ('S',9,-1,135.,77.),('E',9,4,203.,139.),('E',19,4,252.,154.)]
GTEST=[
    ('E',0,1,148.,76.),('E',0,2,147.,91.),('E',0,3,147.,105.),
    ('E',0,5,145.,137.),('E',0,7,144.,168.),('E',0,9,143.,199.),
    ('E',0,12,140.,251.),('W',0,1,77.,164.),('W',0,2,76.,175.),
    ('W',0,7,72.,225.),('W',0,9,71.,243.)]
FLIGHT=[
    ('E',0,-1,179.,231.),('E',38,-1,1779.,252.),
    ('E',0,0,178.,269.),('E',38,0,1784.,275.),
    ('E',0,2,174.,513.),('E',38,2,1808.,437.),
    ('E',0,3.5,171.,687.),('E',38,3.5,1824.,544.),
    ('E',3,0,354.,269.),('E',8,0,649.,272.),('E',13,0,895.,274.),
    ('E',22,0,1270.,276.),('E',29,0,1516.,276.),('E',35,0,1706.,276.),
    ('E',3,2,357.,506.),('E',8,2,658.,490.),('E',13,2,911.,478.),
    ('E',22,2,1293.,459.),('E',29,2,1539.,446.),('E',35,2,1730.,439.)]
FTEST=[
    ('E',0,1,176.,390.),('E',3,1,356.,387.),('E',6,1,541.,382.),
    ('E',10,1,757.,378.),('E',33,1,1655.,357.),('E',38,1,1797.,354.),
    ('E',0,3,172.,640.),('E',2,3,292.,633.),('E',7,3,604.,609.),
    ('E',11,3,821.,593.),('E',16,3,1062.,574.),('E',24,3,1384.,549.),
    ('E',31,3,1622.,530.),('E',38,3,1821.,516.)]


def resection(q,flight=False):
    if flight:
        case=FLIGHT
        start=[91.,-193.,53.,155.,1.,866.,960.,540.,0.]
        spread=[24.,32.,16.,35.,14.,249.,26.,19.,.2]
        step=4.3
    else:
        case=GALLERY
        start=[148.,-235.,2.1,151.,13.,452.,299.5,200.,0.]
        spread=[54.,42.,.85,35.,12.,169.,16.,22.,.047]
        step=1.65
    def cost(c):
        return np.r_[(c-start)/spread,(err(q,case,c[:8],c[8])/step).ravel()]
    init=[88.,-170.,52.,172.,3.,544.,979.,541.,-.076] if flight else start
    return least_squares(cost,init).x


def run(model):
    from conference_frame import STILLS,TILT
    q=solve()
    assert np.max(abs(q-SHAPE))<1.e-5
    for j,(_,_,_,pose) in enumerate(STILLS):
        assert np.max(abs(resection(q,j)-np.r_[pose,TILT[j]]))<5.e-4
    def entries(rows):
        return [(f'{side}.{j}.{r}','forum_ribs' if side=='S' else 'forum_screen',
                 mark(SHAPE,side,j,r),(x,y)) for side,j,r,x,y in rows]
    views=[('V195','TechV195',(3840,2160),TELE),*STILLS]
    return assess(model,views,np.concatenate([t[3] for t in views]),
                  [entries(r) for r in (NEAR,GALLERY,FLIGHT)],
                  [entries(r) for r in (CHECK,GTEST,FTEST)],CENTER,pad=.163,rolls=[LEAN,*TILT])


def validate(r):
    for code,n,k,t in [('V195',30,24,2.5),('G19',19,11,4.2),('F6',20,14,6.9)]:
        d=r[code]
        assert d['fit']['count']==n and d['other']['count']==k
        assert max(row['snap_m'] for row in d['rows'])<.002
        assert max(d[s]['rms_px'] for s in ('fit','other'))<t


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    if args.strict:validate(report)
