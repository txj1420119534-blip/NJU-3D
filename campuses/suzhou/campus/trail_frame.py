"""South Zhuangli trail between the two foothill walks, local d = −y.

Read from two independent maps. Only the shared controls at both ends of
the cross-hill road register the crops. OSM anchors under ODbL 1.0.
"""
from geometry import wing,rotate,AXIS
import numpy as np
import shapely as sh
from terrain import chaikin

# Paired traces in cropped and rotated M1 and M2. x right, d down.
P1=[(733,234),(675,256),(647,247),(626,235),(578,211),(528,205),
    (479,215),(432,242),(409,263),(388,297),(369,331),(344,372),
    (319,394),(298,402),(258,402),(211,389),(181,384),(144,392),
    (111,411),(78,444),(63,455),(31,447)]
P2=[(791,247),(706,283),(673,279),(650,266),(599,243),(561,241),
    (511,251),(466,274),(433,311),(416,344),(398,382),(373,417),
    (349,435),(321,442),(280,439),(244,429),(211,426),(174,436),
    (145,455),(119,483),(96,496),(46,487)]


def register(p,uv,target):
    a,b=[complex(*v) for v in uv]
    c,d=[complex(*v) for v in target]
    rot=(d-c)/(b-a)
    xy=c+(np.array([complex(*v) for v in p])-a)*rot
    return np.c_[xy.real,xy.imag]


def paths():
    w=(-344.4,110.3)
    p=register(P1,[(295,35),(753,67)],[w,(-103.66,129.09)])
    q=register(P2,[(320,72),(787,101)],[w,(-88.534,130.401)])
    return p,q


def centre(net):
    walks={k:p for k,p,*_ in net.routes}
    q=np.mean(paths(),axis=0)
    for j,key in [(0,'east_wood'),(-1,'west_wood')]:
        line=walks[key]
        pt=sh.Point(*wing(q[j,0],-q[j,1]))
        hit=line.interpolate(line.project(pt))
        x,y=rotate(*hit.coords[0],-AXIS)
        q[j]=x,-y
    return [wing(x,-y) for x,y in chaikin(q,3)]


def margins(s,t,net,park):
    """Preserve the random source sample. Move only trunks in the new path."""
    path=next(p for k,p,*_ in net.routes if k=='n_lake')
    others=sh.union_all([p.buffer(w/2+.41,quad_segs=3) for k,p,w,*_ in net.routes
                         if k in ('east_wood','west_wood','s_lake','cross_hill')])
    moved=[]
    for key,m in park.kind.items():
        if not key.startswith('leaf_'):continue
        T=np.asarray(m.transforms)
        if not len(T):continue
        for j in np.flatnonzero(sh.dwithin(sh.points(T[:,:2]),path,2.18)):
            x,y,z,a,k=m.transforms[j]
            q=path.project(sh.Point(x,y))
            for off in (0.,4.,-4.,8.,-8.,12.,-12.):
                d=np.clip(q+off,.05,path.length-.05)
                X,Y=path.interpolate(d).coords[0]
                v=np.subtract(path.interpolate(d+.043).coords[0],path.interpolate(d-.043).coords[0])
                n=v[::-1]*[-1,1]/np.linalg.norm(v)
                if n@[x-X,y-Y]<0:n*=-1
                u,w=np.array([X,Y])+n*(3.42+.351*(j%5))
                if sh.contains_xy(others,u,w) or sh.contains_xy(t.all_water,u,w):continue
                m.transforms[j]=(u,w,t.ground(u,w)-.127,a,k)
                moved.append([key,int(j)])
                break
            else:raise ValueError((key,j,'trial path encroaches on trees'))
    s.meta['south_hill']['replanted']=moved


def record(s,A,t):
    from link_frame import point
    points=[]
    for x,y in A:
        u,v=rotate(x,y,-AXIS)
        points.append([float(u),float(v),float(t.ground(x,y)+.136)])
    s.meta['south_hill']=dict(spine=points)
    for key,title,i,j,h,w,lens in [
        ('WoodJoin','南坡环径东口',2,19,1.623,1.91,21.41),
        ('WoodFoot','南坡林缘仰看山径',7,21,1.707,1.933,23.21),
        ('WoodTread','南坡中段仰视',19,30,2.225,2.16,22.84),
        ('WoodDrop','由半山平台回望东区',28,12,2.088,3.111,22.52),
        ('WoodSpur','南坡转弯处回望',36,23,2.056,1.711,21.33),
        ('WoodRise','山道向西',30,53,1.571,2.308,21.36),
        ('WoodEast','回望田径场',37,1,1.587,2.914,24.38),
        ('WoodWest','南坡环径西口',-2,-18,1.624,1.836,23.115),
        ('WoodView','南坡下看联络道',125,61,83.789,3.85,21.78),
        ('WoodRidge','从山腰看林间路',119,138,1.642,2.19,22.86)]:
        x,y,z=points[i]
        u,v,b=points[j]
        s.camera(key,'庄里山 · '+title,point(x,y,z+h),point(u,v,b+w),lens)
