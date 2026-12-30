"""Lize north channel in the fixed local axes of Research 3.

The span tracks both banks. The 2.52 m path was traced on M1, constrained
by two local fits to V125 and the oblique G07. See survey/archfit.py.
"""
from math import atan2,cos,sin
import numpy as np
from geometry import rotate
from lize_frame import daylight
from stand_frame import ORIGIN,frame
from three_frame import AX,point

X,Y=99.104,209.663
ANGLE=atan2(8.44,12.49)
HALF,FLAT,WIDTH=7.224,.882,3.86
LEVEL,RISE,STEPS=.052,1.908,12
BORE,SPRING,LIFT=3.92,-.663,1.884
STEP=(HALF-FLAT)/STEPS

# Independent local image poses in #14 coordinates.
TRIAL=(553.1346403,-22.1442475,52.4588754,155.0135464,-3.3847785,
       4219.9671654,2738.7581768,1345.4967738,.00199268209)
PHOTO=(506.,22.77069077,74.,148.45897313,-7.04629574,
       3677.23799695,3351.65586483,1355.78353546,.00058126929)
VIDEO=(146.9646436,-1355.6824339,572.2049601,98.0838384,-19.4258552,
       11572.5337704,1924.3656058,1080.0102316,-.00744157003)
LINE=[(107.315,213.452),(111.,207.325924),(117.4,202.426655),
      (130.,195.803203),(145.4,192.021443),(159.,191.964585),
      (168.,191.368189),(178.,188.972629),(192.,180.914051),
      (200.,180.49),(206.,180.47)]
BEAM=2.52
H=.057


def spline(control,n=321):
    from scipy.interpolate import CubicSpline
    curve=CubicSpline(*np.asarray(control).T,bc_type=((1,-1.23),(1,.007)))
    x=np.linspace(control[0][0],control[-1][0],n)
    normal=np.c_[-curve(x,1),np.ones(n)]
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    return np.c_[x,curve(x)],normal


def at(u,v=0.,z=LEVEL):
    a,b=rotate(u,v,ANGLE)
    return X+a,Y+b,z


def ramp(u):
    return LEVEL+RISE*min(1.,max(0.,(HALF-abs(u))/(HALF-FLAT)))


def passages():
    """Exclude the full reed clump, not only its stem, at each shore joint."""
    import shapely as sh
    def trace(xy,width):
        return sh.LineString([point(x,y,0.)[:2] for x,y in xy]).buffer(width*.5+1.103)
    return trace(spline(LINE)[0],BEAM).union(trace([at(k*HALF)[:2] for k in (-1,1)],WIDTH))


def shore(lake):
    """Reposition only the north cove. Keep the cutouts and RNG perimeter."""
    import shapely as sh
    from scipy.interpolate import CubicSpline
    c,s=cos(AX),sin(AX)
    r=np.array([[c,-s],[s,c]])
    loc=np.asarray(point(0.,0.,0.)[:2])
    pts=np.array(lake.exterior.coords)
    a=(pts-loc)@r
    j=np.flatnonzero((a[:,0]>107.)&(a[:,0]<177.)&(a[:,1]>192.))
    desired=[209.245,207.66,204.38,201.12,198.73,197.334,197.151,197.58,197.649,197.348]
    assert len(j)==len(desired) and np.all(np.diff(a[j,0])>0.)
    a[j,1]=desired
    lo,hi=j[0],j[-1]+8
    # Maintain the tangent near the arch and at the east landing.
    sample=a[lo-1:hi+2]
    u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(sample,axis=0),axis=1))]
    v=np.r_[np.concatenate([np.linspace(x,y,5,endpoint=False)
                            for x,y in zip(u[1:-2],u[2:-1])]),u[-2]]
    insert=CubicSpline(u,sample,axis=0)(v)
    pts=np.vstack((pts[:lo],insert@r.T+loc,pts[hi+1:]))
    shape=sh.Polygon(pts,[list(g.coords) for g in lake.interiors])
    assert shape.is_valid and shape.area>lake.area
    return shape


def cameras(s):
    for key,pose,start,width in [('ArchPhoto',PHOTO,(2780.,1379.),584.),
                                 ('ArchFlight',VIDEO,(2786.,826.),1054.)]:
        frame(s,ORIGIN,key,'丽泽湖 · '+('G07' if key=='ArchPhoto' else 'V125'),
              daylight(pose),width,width*9./16.,start)
    for key,title,a,b,lens in [
            ('ArchStone','从南面看券面',(116.381,187.462,1.231),(X,Y,.857),46.75),
            ('ArchSide','从北汊看拱洞',(87.493,225.282,.543),(X,Y,.865),34.13),
            ('ArchWest','由食堂向礼堂',at(-13.064,.37,1.714),at(3.19,.254,3.27),26.8),
            ('ArchTop','望湖心亭',at(.328,-.789,3.566),(144.177,150.718,1.078),28.34),
            ('ArchTurn','回望小桥',(110.49,208.212,1.672),(99.537,210.18,1.97),21.25),
            ('ArchCurve','向东过水',(116.417,203.56,1.681),(132.144,193.424,2.37),25.1),
            ('ArchMiddle','临湖看礼堂',(158.813,191.901,1.683),(152.513,225.241,8.33),21.19),
            ('ArchBend','向西转弯',(188.187,182.646,1.692),(155.211,193.711,2.27),22.11),
            ('ArchEnd','东岸接坡',(205.259,179.164,1.705),(184.635,184.732,2.52),25.695),
            ('ArchSpan','在湖心亭望北',(150.354,136.581,1.714),(145.671,213.805,4.867),31.57),
            ('ArchPath','东岸望食堂',(196.256,136.479,44.135),(137.761,193.281,.422),31.813),
            ('ArchChannel','水径和草岸',(94.239,164.107,58.839),(150.114,190.726,1.686),26.526)]:
        s.camera(key,'丽泽湖 · '+title,point(*a),point(*b),lens)
