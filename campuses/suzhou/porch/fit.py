"""Metric trial for the two-storey Wenzheng and the Tianshu forecourt.

Manual architectural observations only. Unit of residuals is the recorded
image, including crops. The flight is stabilised. Its virtual focal scale
can change between frames. The camera fits are estimates, never EXIF data.
"""
from pathlib import Path
from math import radians, cos, sin, tan
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'survey'), str(HERE.parent/'campus')]
from forumfit import project
from geometry import wing

# A18, 1080 x 1399. x of inner front edge, junction at ceiling, base,
# x of outer front edge if not hidden, and the horizontal red joint.
# Omit foot readings behind the pedestrian. Both sets are inferred photos.
A18 = np.array([
    [855, 119, 1338, 1038, 1243], [680, 472, 1259, 797, 1197],
    [596, 640, 1220, np.nan, 1176], [547, 735, 1198, np.nan, 1163],
    [515, 801, np.nan, np.nan, np.nan], [492, 847, 1172, np.nan, 1146],
    [474, 882, 1163, np.nan, 1141], [454, 924, 1154, np.nan, np.nan],
    [445, 939, 1149, np.nan, np.nan]])
# Existing axes follow frontal G14. A29 provides approximate priors for the
# two further supports. Omit every other foot and two middle shafts in A18.
PLAN = .385*(387-np.array([207,196.5,185.5,174.5,164,153,142.5,123.5,113.25]))
AXIS = 69.95 + 4.44*np.arange(7)
FEET = np.array([0, 2, 4, 6, 8])
# The painted joint, both feet away from the near end and both rear angles
# are useful checks on the solution, but not independent camera information.
TRAIN = np.isfinite(A18)
TRAIN[FEET,2] = False
TRAIN[[2,5]] = False
TRAIN[3:,4] = False

# X, Y, Z, azimuth, elevation, f_px, cx, cy, roll_rad, soffit, red trim,
# then two northern Y stations and the half-width of the piers.
# The long transverse edges in A18 run level to within a few pixels.
# Include their direction and the G14 beam height. Both are soft priors.
PRIOR_A = np.array([-22.2,61.7,1.63,86.,0.,995.,524.,1115.,0.,9.52,.742,*PLAN[-2:]])
SIGMA_A = np.array([1.,2.,.23,6.,.13,120.,95.,55.,.003,.29,.08,1.42,1.55])
PIER = -17.65
HALF, DEPTH = .745, .527


def station(p):
    return np.r_[AXIS, p[11:13]]


def edge(p):
    def uv(x,h):
        pts = [(PIER+x, y-DEPTH, h) for y in station(p)]
        return project(p[:8], pts, trial=True, roll=p[8])
    return np.c_[uv(-p[13],p[9]),uv(-p[13],-.01)[:,1],
                 uv(p[13],p[9])[:,0],uv(-p[13],p[10])[:,1]]


def fit_colonnade():
    def loss(p):
        err = (edge(p)-A18)/[1.65,1.8,1.95,2.7,3.]
        return np.r_[(p[:13]-PRIOR_A)/SIGMA_A, (p[12]-p[11]-4.16)/.48, err[TRAIN],
                     (p[3]-90.)/.32,(p[9]-9.559)/.051,(p[13]-HALF)/.04]
    solution = least_squares(loss,np.r_[PRIOR_A,HALF])
    if not solution.success:
        raise ValueError(solution.message)
    p = solution.x
    if not (101. < p[11] < 104.8 and 105. < p[12] < 108.52 and 9.21 < p[9] < 9.79):
        raise ValueError(p)
    return p


# The two views were taken at different distances. Both have white motto
# lettering, unlike A10 and the early FPV. Horizontal and elevation readings
# are left, right, top, bottom. V129 has both banks. G14 has only one.
FRONTAL = [
    ((269,899,107.5,228.5), (429,739.8,249.6,364.5),
     (254,910,330.5,373.5), (562,608,317.,374.), 375., None),
    ((225,721,177.,272.), (354,592,291.,381.),
     (284,648,369.,392.), (459,482,365.,393.), 397.,424.)]
# M2, the existing 200 dpi local crop. Exclude the map icon. See survey/forumfit.py.
M2_SOURCE = ((1197,1190),(1481,1012))
M2_WATER = ((17.62,34.98),(25.74,74.91))
# [X_eye, z, focal, cx, cy] twice, then west and east lips, water height,
# letters X/width/base/crown, shield width/crest.
PRIOR_W = np.array([26.4,.72,515.56,583,355,34.4,1.05,470.,474,369.,
                    17.85,25.994,.108,17.36,11.7,.18,1.17,.75,1.3])
SIGMA_W = np.array([1.,.21,13,4,5,4.,.28,62.,3,8.,.79,.82,.025,.95,1.6,.1,.2,.16,.2])


def front_residuals(x,n):
    west,east,level,let,width,lo,hi,W,crest = x[10:]
    fold,pier,text,plate,bank,front = FRONTAL[n]
    eye,h,f,u,v = x[n*5:n*5+5]

    def line(X,span,bottom,top,mark,sigma):
        a=f/(eye-X)
        return (np.array([u-span*a/2,u+span*a/2,v-(top-h)*a,v-(bottom-h)*a])-mark)/sigma

    parts = [line(-20.3,57.24,12.12,23.11,fold,[2.8,2.8,2.2,2.6]),
             line(-16.89,25.98,0.,9.57,pier,[2.7,2.7,1.6,2.]),
             line(let,width,lo,hi,text,[8,8,2.8,2.9]),
             line(let,W,.098,crest,plate,[6.,6.,2.,1.9]),
             [(v+(h-level)*f/(eye-west)-bank)/1.2]]
    if front is not None:
        parts.append([(v+(h-level)*f/(eye-east)-front)/2.])
    return np.concatenate(parts)


def frontal_pose(p,n):
    eye,h,f,u,v = p[n*5:n*5+5]
    return np.array([eye,57.,h,180.,0.,f,u,v,0.])


def fit_water():
    def residual(p):
        w,e,level,let = p[10:14]
        # In G14 the reflection continues past the bottom edge. The first
        # unconstrained fit put the near lip at v=494, cutting the reflection.
        # Keep it past the frame with an 8 px margin. Do not fit the crest
        # of the inverted screen. Reserve it as a separate test.
        eye,h,f,_,v=p[:5]
        crop=max(0.,eye-e-(h-.118)*f/(660.-v))/.0008
        return np.r_[(p-PRIOR_W)/SIGMA_W,
                     (w-e+M2_WATER[1][0]-M2_WATER[0][0])/.34,(let+.48-w)/.54,
                     front_residuals(p,0),front_residuals(p,1),crop,(level-.108)/.001]
    solution=least_squares(residual,PRIOR_W)
    if not solution.success or not (15 < solution.x[13] < solution.x[10] < solution.x[11] < 26.28):
        raise ValueError(solution.message)
    return solution.x


def point(x,y,z):
    return *wing(x,y),z


def add_camera(s,key,title,standard,pose):
    w,h=standard
    x,y,z,a,e,f,u,v,roll=map(float,pose)
    a,e=radians(a),radians(e)
    s.camera(key,title,point(x,y,z),point(x+20*cos(a),y+20*sin(a),z+20*tan(e)),
             f*36/w,offset=(u/w-.5,(v-h/2)/w),roll=roll)
    s.meta.setdefault('photo_gates',{})[key]=[w,h]

# F44, reduced from the flight to 1060 x 596. F79.20, native 1920 x 1080.
# Original axis of the building and its seven piers stay fixed throughout.
WATER_HALF = 19.38
LIP = 9.94
FRONT = 108.89


def gates44(water):
    points=[]
    for i,sgn in enumerate((-1,1)):
        for j,z in enumerate((23.107,12.12)):
            at = [[(369,154),(374,224)],[(751,108),(756,183)]][i][j]
            points.append((f'fold.{i}.{j}',(-20.3,57.+28.62*sgn,z),at,2.94,True))
        for j in range(7):
            y=57+sgn*(12.95+j*4.44)
            u=[[481,452,425,398,371,345,318],[656,687,717,749,780,812,845]][i][j]
            v=[[296,299,301,304,306,308,310],[280,278,275,273,270,267,266]][i][j]
            points.append((f'pier.{i}.{j}',(-16.905,y,.0),(u,v),2.59,j not in (1,4)))
        for j,x in enumerate(water[10:12]):
            at=[[(288,343),(188,374)],[(900,291),(1055,303)]][i][j]
            points.append((f'bank.{i}.{j}',(x,57.+sgn*WATER_HALF,.117),at,6.,j==1))
    return points


def gates79(col,water):
    points=[]
    for j,(y,top,bottom) in enumerate(zip(station(col),
            [(1006,512),(1027,510),(1044,508),(1060,506),(1073,505),(1084,504),
             (1095,503),(1110,503),(1117,503)],
            [(986,685),(1008,669),(1027,655),(1043,643),(1058,633),(1070,623),
             (1081,616),(1099,605),(1107,598)], strict=True)):
        for key,pixel,z in [('head',top,col[9]),('foot',bottom,-.01)]:
            points.append((f'{key}.{j}',(PIER+col[13],y-DEPTH,z),pixel,3.,j not in (1,3,5,8)))
    for j,(y,top,bottom) in enumerate(zip([44.05,39.61,35.17],
            [(697,542),(547,560),(295,581)],[(657,928),(502,1040),None],strict=True)):
        for key,pixel,z in [('head',top,9.6),('foot',bottom,-.01)]:
            if pixel:
                points.append((f'other.{key}.{j}',(PIER+HALF,y+DEPTH,z),pixel,5.,True))
    # Keep peripheral discrepancies even when the prism ends and hedge are
    # identified only approximately. Do not use the Wenzheng roof in the fit.
    return points + [
        ('pleat',(-20.3,85.62,23.107),(1005,295),7.,False),
        ('pleat_base',(-20.3,85.62,12.12),(990,442),7.,False),
        ('south_lip',(-16.73,44.51,9.92),(702,517),5.,True),
        ('north_lip',(-16.73,69.49,LIP),(1005,497),3.,True),
        ('lawn',(-8.62,89.84,.006),(1146,627),8.,False),
        ('pool',(water[10],57+WATER_HALF,.108),(1722,787),9.,False),
        ('elbow',(-16.725,FRONT,LIP),(1123,493),4.,False),
        ('soffit_east',(29.085,FRONT,LIP),(1700,558),5.,False),
        ('foot_east',(28.875,109.644,.038),(1672,676),8.,False)]


def flight(which,col,water):
    if which == 'F44':
        rows = gates44(water)
        start = np.array([46.,55.,4.5,187.,-6.,440.,530.,298.,-.093])
        sigma = np.array([5.,3.5,1.7,6.,5.,35.,12.,14.,.045])
    elif which == 'F79':
        rows = gates79(col,water)
        start = np.array([-4.,28.,12.,110.,-4.,804.,960.,540.,.1])
        sigma = np.array([8.,8.,4.,12.,8.,85.,22.,23.,.08])
    else:
        raise ValueError(which)
    _,world,uv,scale,take = zip(*rows)
    take=np.array(take)

    def loss(p):
        errors=project(p[:8],world,roll=p[8],trial=True)-uv
        return np.r_[(p-start)/sigma,(errors[take]/np.array(scale)[take,None]).ravel()]

    found=least_squares(loss,start,loss='soft_l1')
    if not found.success:
        raise ValueError(found.message)
    return found.x,rows


def cameras(scene,col,water):
    for key,title,shape,pose in [
        ('EastA18','A18 · 北向檐廊',(1080,1399),col[:9]),
        ('NorthF79','F79.2 · 向北飞近大廊',(1920,1080),flight('F79',col,water)[0]),
        ('EastF44','F44 · 越过题名石',(1060,596),flight('F44',col,water)[0]),
        ('PondG14','G14 · 校训与镜池',(1160,652),frontal_pose(water,0)),
        ('PondV129','V129 · 暮色与池岸',(947,533),frontal_pose(water,1))]:
        add_camera(scene,key,title,shape,pose)
    for key,title,eye,goal,lens in [
        ('PorchCorner','北廊转角向文正楼',(-19.814,97.81,1.661),(-17.812,111.3,4.11),21.3),
        ('PorchReturn','文正楼南廊回望天枢楼',(8.4,111.688,1.69),(-21.55,107.49,4.19),18.1),
        ('PorchDoor','沿草坪近看文正楼',(1.71,88.665,1.662),(.31,119.,5.08),20.05),
        ('PorchAbove','文正楼屋顶与天枢楼北翼',(39.26,156.728,40.916),(-6.58,104.,8.1),28.43),
        ('PorchOffice','内廊与二层梯厅',(-9.59,121.23,6.083),(-14.09,123.53,5.855),19.39),
        ('PorchLip','镜池向廊下',(24.8,35.57,1.61),(-3.2,76.42,6.26),20.3)]:
        scene.camera(key,title,point(*eye),point(*goal),lens)
