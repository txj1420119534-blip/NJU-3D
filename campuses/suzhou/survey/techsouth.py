"""South courts in V195. Keep one angle, scale and position for all the blocks."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from tech_frame import CENTER,TELE,LEAN
from forumfit import project
from photogates import assess

# A western edge, B eastern edge, south lines, depths and widths.
# The visible front A is a low bar, separate from the raised north one.
# Height, pitch, header and onset are allowed to differ by court.
INITIAL=[-69.56,70.196,-71.878,-72.211,53.679,54.811,53.822,54.311,
         23.12,5.03,1.01,.71,41.412,3.42,.801,.721]
NOISE=[.882,1.023,1.167,1.319,1.268,1.193,1.572,1.317,
       1.02,.196,.15,.288,1.762,.151,.167,.118]

# A south, B south and B east. Architectural point = left upper reveal.
OBS=[
    ('a',0,0,1474.,1281.),('a',0,4,1583.,1282.),('a',0,8,1694.,1282.),
    ('a',2,0,1474.,1393.),('a',2,5,1610.,1394.),('a',2,8,1695.,1395.),
    ('e',0,0,2859.,1097.),('e',0,4,2921.,1092.),('e',0,8,2983.,1087.),
    ('e',0,12,3043.,1082.),('e',0,14,3075.,1079.),
    ('e',1,1,2873.,1136.),('e',1,6,2950.,1129.),('e',1,10,3012.,1124.),
    ('e',4,0,2858.,1249.),('e',4,6,2950.,1241.),('e',4,14,3074.,1229.),
    ('e',7,0,2857.,1367.),('e',7,5,2936.,1359.),('e',7,9,2996.,1351.),
    ('s',0,8,2596.,1093.),('s',0,11,2701.,1095.),('s',0,14,2804.,1096.),
    ('s',6,8,2597.,1320.),('s',6,11,2700.,1322.),('s',6,14,2804.,1324.)]
HOLD=[
    ('a',1,0,1476.,1337.),('a',1,2,1531.,1339.),('a',1,4,1585.,1339.),
    ('a',1,6,1640.,1342.),('a',1,8,1695.,1342.),
    ('e',2,5,2936.,1164.),('e',2,8,2983.,1160.),('e',2,12,3043.,1155.),
    ('e',5,2,2889.,1288.),('e',5,6,2951.,1281.),('e',5,11,3027.,1273.),
    ('e',6,0,2857.,1328.),('e',6,4,2920.,1322.),('e',6,8,2981.,1315.),
    ('s',1,8,2596.,1131.),('s',1,10,2665.,1133.),('s',1,12,2734.,1134.),
    ('s',7,9,2632.,1359.),('s',7,13,2769.,1361.)]
TOP=[(1467.,1269.),(2851.,1084.),(3091.,1067.)]


def roof(p):
    a,b,y,z=p[:4]
    return [(a,y,p[8]),(b,z,p[12]),(b,z+p[5],p[12])]


def jamb(p,f,r,j,*_):
    a,b,u,v,c,d,w,e=p[:8]
    h,t,k,x=p[8:12] if f=='a' else p[12:]
    i=x+j
    z=h-r*t-k
    if f=='a':return (a+w*i/19,u,z)
    if f=='e':return (b,v+d*i/16,z)
    if f=='s':return (b-e+e*i/16,v,z)
    raise ValueError(f)


def solve():
    def xy(pts):return project(TELE,pts,roll=LEAN)
    def cost(p):
        K=xy(roof(p))-TOP
        A=xy([jamb(p,*o) for o in OBS])-[o[3:] for o in OBS]
        return np.r_[K.ravel()/2.55,A.ravel()/3.81,(p-INITIAL)/NOISE]
    return least_squares(cost,INITIAL).x


def run(model):
    from tech_ab import SOUTH
    assert np.max(abs(solve()-SOUTH))<.00002
    def rows(pairs):
        return [(f'{f}.{r}.{j}','tech_a' if f=='a' else 'tech_b',
                jamb(SOUTH,f,r,j),(u,v)) for f,r,j,u,v in pairs]
    caps=[(f'roof.{i}','tech_a' if not i else 'tech_b',q,t)
          for i,(q,t) in enumerate(zip(roof(SOUTH),TOP,strict=True))]
    views=[('V195','TechV195',(3840,2160),TELE)]
    return assess(model,views,np.asarray(TELE),[caps+rows(OBS)],[rows(HOLD)],CENTER,
                  pad=.159,rolls=[LEAN])['V195']


def validate(r):
    assert r['fit']['count']==29 and r['other']['count']==19
    assert max(q['snap_m'] for q in r['rows'])<.007
    assert r['fit']['rms_px']<3.2 and r['other']['rms_px']<3.5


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
