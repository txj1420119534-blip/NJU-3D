"""Southern rim of Zhuangli, the western junction and Kuixing shore.

M1 and M2 are schematic. The heights are terrain samples. The two anchors
on the north arc are snapped to its mesh stations and the third to the stair
landing. Street connections include OpenStreetMap contributor data (ODbL).
"""
from geometry import uv,wing,mapxy,rotate,SCALE,AXIS
from transport import station_points
from terrain import chaikin,pts
import shapely as sh
import numpy as np

# Centre-line pairs W to shore fork, north arc and the outlet to the east.
# M1 uses the 1500-pixel index frame. M2 is the 840 px crop in the note.
W=(722.,856.)
E=(1140.,995.)
C=(900.,631.)
S=(970.,961.)
A1=[W,(729.,876.),(742.,889.),(767.,902.),(784.,922.),(791.,949.),
    (794.,984.),(801.,994.),(816.,1003.),(841.,1011.),(862.,1008.),
    (879.,999.),(902.,983.),(920.,972.),(942.,964.),(958.,959.),S]
A2=[(174,439),(181,469),(199,490),(236,513),(258,538),(274,577),(283,630),
    (293,653),(315,673),(357,689),(390,685),(416,674),(452,645),(478,628),
    (510,615),(540,607),(568,608)]
# The junction against the west stair of 57 is partly hidden by the pin.
B1=[S,(985.,941.),(992.,916.),(990.,893.),(982.,878.),(961.,869.),
    (944.,855.),(936.,843.),(934.,828.),(938.,805.),(951.,777.),(966.,756.),
    (973.,724.),(968.,694.),(951.,668.),(935.,648.),(917.,636.),C]
B2=[A2[-1],(590,583),(606,543),(606,503),(596,476),(568,452),
    (536,433),(523,417),(516,393),(517,360),(534,320),(565,274),
    (578,224),(570,167),(542,126),(516,99),(484,83),(458,74)]
D1=[S,(971.,980.),(988.,1001.),(1017.,1005.),(1046.,1002.),(1073.,1003.),
    (1102.,1000.),(1121.,1000.),E]
D2=[A2[-1],(569,640),(590,674),(619,684),(662,675),(687,679),
    (731,697),(758,688),(781,640)]
def pair():
    a=np.array([complex(*v) for v in [A1[0],B1[-1],D1[-1]]])
    b=np.array([complex(*v) for v in [A2[0],B2[-1],D2[-1]]])
    factor,offset=np.linalg.lstsq(np.c_[b,np.ones(len(b))],a,rcond=None)[0]
    paths=[]
    for p,q in ((A1,A2),(B1,B2),(D1,D2)):
        z=np.array([complex(*v) for v in q])*factor+offset
        paths.append((np.array(p),np.c_[z.real,z.imag]))
    return paths

def centres():
    from trail_frame import register
    paths=[]
    for p,q in ((A1,A2),(B1,B2),(D1,D2)):
        t=register(q,(q[0],q[-1]),(p[0],p[-1]))
        paths.append((np.array(p)+t)*.5)
    return paths


def roads(net):
    if hasattr(net,'south_loop'):return net.south_loop
    a,b,_=[np.array(pts(q)) for q in centres()]
    # The south shore is legible in M1. The drawing in M2 omits the lake.
    from wetland_frame import OUTLET
    c=np.array(pts(OUTLET))
    spine=net.s.meta['south_hill']['spine']
    xy=np.array([wing(*q[:2]) for q in spine])
    w,e=[int(np.argmin(np.linalg.norm(xy-p,axis=1))) for p in (a[0],b[-1])]
    a[0],b[-1]=xy[w],xy[e]
    b[8]=mapxy(951.-19./SCALE,828.)
    line=next(p for k,p,*_ in net.routes if k=='east_wood')
    c[-1]=line.interpolate(line.project(sh.Point(c[-1]))).coords[0]
    one,two,three,shore=[chaikin(q,3) for q in (a,b[:9],b[8:],c)]
    ring=station_points(one[:-1]+two[:-1]+three,1.49,[a[-1],b[8]])
    lake=station_points(shore,1.49)
    marks=[int(np.argmin(np.linalg.norm(ring[2]-p,axis=1))) for p in (a[-1],b[8])]
    net.south_loop=dict(s_lake=ring,crest=lake,north=[w,e],fork=marks[0],stair=marks[1])
    return net.south_loop

VIEWS=[
    ('RimPine','林下转角',13,31,2.06,2.134,20.981),
    ('RimWest','西侧分岔',7,23,1.976,2.235,21.604),
    ('RimField','院士林外缘',51,34,2.17,2.325,19.98),
    ('RimSouth','南坡外弯',151,164,2.745,2.89,21.832),
    ('RimBend','山腰错台',186,175,2.67,3.02,20.124),
    ('RimTurn','湖西升坡',267,249,2.17,2.325,22.905),
    ('RimFalls','跨坡俯视',255,273,2.255,2.31,20.871),
    ('RimEast','望湖亭下山路',335,353,2.124,2.19,22.64),
    ('RimSteep','南段长坡',373,354,2.117,2.34,21.21),
    ('RimJunction','亭西三岔',389,397,1.918,2.106,17.92),
    ('RimRest','脊线平台',412,396,2.197,2.158,21.563),
    ('RimNorth','北弯上行',460,444,2.172,2.424,21.31),
    ('RimLink','接入北径',568,579,2.131,2.444,22.046),
    ('KuixingTail','魁星湖南岸接东麓',-74,-51,1.626,2.056,19.863),
    ('KuixingWest','湖边向山脊',-24,-2,1.647,2.174,22.566),
    ('RimPass','东麓至望湖亭',301,389,125.8,8.,20.449)]


def cameras(net):
    m=roads(net)
    t=net.t
    print('Rim stations',m['north'],m['fork'],m['stair'],
          len(m['s_lake'][1]),len(m['crest'][1]))
    def point(i,h):
        pts=m['s_lake' if i>=0 else 'crest'][2]
        x,y=pts[min(len(pts)-1,abs(i))]
        return x,y,t.ground(x,y)+h
    for k,name,i,j,h,z,f in VIEWS:
        net.s.camera(k,'庄里山 · '+name,point(i,h),point(j,z),f)
    x,y,z=point(m['stair'],1.787)
    u,v=mapxy(951.,828.)
    net.s.camera('RimPavilion','西阶回望亭柱',(x,y,z),(u,v,46.768),23.074)
    x,y=mapxy(866.,840.)
    net.s.camera('RimMap','半山环线与西麓',(x,y,406.),(x,y,.053),36.,604.2)

def margins(net):
    """Retain all intercepted instances and place them back along their bank."""
    t,s=net.t,net.s
    lines=[p for k,p,*_ in net.routes if k in ('s_lake','crest')]
    avoid=sh.union_all([t.all_water,*[p.buffer(w*.5+.893,quad_segs=3)
                               for k,p,w,*_ in net.routes]])
    bases=sh.union_all([sh.Polygon(p).buffer(.73,quad_segs=2) for p in s.exclusion])
    sh.prepare(bases)
    sh.prepare(avoid)
    moved=[]
    for key,m in net.park.kind.items():
        tree=key.startswith('leaf_')
        if not tree and not key.startswith('shrub_'):continue
        if not m.transforms:continue
        pts=sh.points(np.array(m.transforms)[:,:2])
        distance=np.array([sh.distance(pts,path) for path in lines])
        for j in np.flatnonzero(distance.min(0)<(2.458 if tree else 1.936)):
            x,y,z,a,k=m.transforms[j]
            path=lines[np.argmin(distance[:,j])]
            q=path.project(pts[j])
            for off in (0.,3.,-3.,6.,-6.,10.,-10.,15.,-15.):
                d=np.clip(q+off,.05,path.length-.05)
                xy=np.array(path.interpolate(d).coords[0])
                v=np.subtract(path.interpolate(d+.043).coords[0],path.interpolate(d-.043).coords[0])
                n=v[::-1]*[-1,1]/np.linalg.norm(v)
                if n@([x,y]-xy)<0:n*=-1
                for sign in (1,-1):
                    u,v=xy+sign*n*((3.683 if tree else 2.6)+.424*(j%5))
                    if sh.contains_xy(avoid,u,v) or sh.contains_xy(bases,u,v):continue
                    m.transforms[j]=(u,v,t.ground(u,v)-(.13 if tree else .071),a,k)
                    moved.append((key,int(j),[float(x),float(y)],[float(u),float(v)]))
                    break
                else:continue
                break
            else:raise ValueError(('unresolved planting',key,j,x,y))
    s.meta['south_hill']['rim']['replanted']=moved


def low_branches(s,t,net,park,lines):
    """Clear the downhill verge. Use the native outline of each crown.

    The trial height is capped at the highest nearby tread. Shift only
    specimens whose low wood or foliage can project above the walking band.
    This leaves overhanging high branches in place.
    """
    ring=lines['s_lake']
    from scipy.spatial import cKDTree
    from math import cos,sin
    rim=s.meta['south_hill']['rim']
    floor=np.array([[*wing(x,y),z] for x,y,z in rim['s_lake']['centre']])
    samples=np.vstack([floor[:-1]+a*np.diff(floor,axis=0)
                       for a in np.arange(6)/6]+[floor[-1:]])
    trace=cKDTree(samples[:,:2])
    stems=np.array([p[:2] for key,m in park.kind.items() if key.startswith('leaf_')
                    for p in m.transforms])
    radius=sh.union_all([t.all_water,*[p.buffer(w*.5+1.151,quad_segs=3)
                          for k,p,w,*_ in net.routes],
                          *[sh.Polygon(p).buffer(.93,quad_segs=2) for p in s.exclusion]])
    sh.prepare(radius)
    moved=[]
    for key,m in park.kind.items():
        if not key.startswith('leaf_margin_') or not key.endswith('_near'):continue
        v=np.frombuffer(m.xyz,dtype='<f4').reshape(-1,3)
        r=np.linalg.norm(v[:,:2],axis=1)
        for j,(x,y,z,a,k) in enumerate(m.transforms):
            pos=sh.Point(x,y)
            d=ring.distance(pos)
            if d>r.max()*k+1.4:continue
            close=np.linalg.norm(floor[:,:2]-[x,y],axis=1)<r.max()*k+1.75
            if not close.any():continue
            high=floor[close,2].max()+2.46
            lo=r[(v[:,2]*k+z)<high].max(initial=0.)*k
            if lo+1.225<d:continue
            # Check the rotated low crown against the actual local level
            # rather than treating both sides of a rising walk as one height.
            local=v[(v[:,2]*k+z<high)&(r*k>=d-1.32)]
            xy=local[:,:2]@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])*k+[x,y]
            delta,idx=trace.query(xy)
            if not np.any((delta<1.26)&(local[:,2]*k+z<samples[idx,2]+2.432)):continue
            # Bound the required move by the full crown on the downhill bank.
            station=ring.project(pos)
            for q in (0.,2.9,-2.9,5.82,-5.82,8.7,-8.7,12.,-12.,16.,-16.,22.,-22.):
                i=np.clip(station+q,.07,ring.length-.07)
                p=np.array(ring.interpolate(i).coords[0])
                n=np.subtract(ring.interpolate(i+.06).coords[0],
                              ring.interpolate(i-.06).coords[0])[::-1]*[-1,1]
                n=n/np.linalg.norm(n)
                if n@([x,y]-p)<0:n*=-1
                dist=float(r.max())*k+1.587
                u,w=p+n*dist
                if sh.contains_xy(radius,u,w) or ring.distance(sh.Point(u,w))<dist-.2:continue
                if ((stems[:,0]-u)**2+(stems[:,1]-w)**2).min()<1.78**2:continue
                stems=np.vstack([stems,[u,w]])
                m.transforms[j]=(u,w,t.ground(u,w)-.131,a,k)
                moved.append((key,j,[float(x),float(y)],[float(u),float(w)]))
                break
            else:raise ValueError(('low branch',key,j))
    rim['canopy']=moved
