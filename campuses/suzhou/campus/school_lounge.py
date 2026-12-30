"""Estimated west teaching atrium. Uprights and pavilion from G10.
Red loop seats are original swept profiles. The furnishing count and the
position of this view inside the teaching complex are provisional.
"""
from math import pi,sin,cos
import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline
from geometry import GRID,rotate
from civic import SCHOOL,xyz
from contour import extrude
from facade import glazed

FLOOR=.057
LEVEL=4.913
WALL=-43.319
H=3.4321
POSTS=[(-60.242,4.5854),(-64.6583,-1.0742),(-58.1442,-.1931),(-55.0462,4.881)]
BAY=1.9391
ORIGIN=8.1676
CROSS=14.1358


def part(s,key,label,level=0):
    return s.site('04_science',key,'教学楼 | '+label,*SCHOOL,tags=(3,),level=level)


def timber(p):
    # Back-project a flared shade, with a small fillet at each vertex.
    plane=sh.Polygon([(-60.57,5.44),(-64.91,-1.9),(-56.15,-.77),(-53.14,6.21)])
    eave=plane.buffer(-.286).buffer(.337,quad_segs=9)
    extrude(p,'oak',eave,H,H+.199)
    extrude(p,'teak',eave.buffer(.031),H+.18,H+.262)
    extrude(p,'oak',eave.buffer(-.053),H+.256,H+.33)
    lip=eave.buffer(-.269)
    extrude(p,'light',lip.difference(lip.buffer(-.137)),H-.088,H+.053)
    liner=lip.buffer(-.177)
    extrude(p,'teak',liner,H-.023,H+.08)
    for j in range(39):
        y=-1.32+.196*j
        hit=liner.intersection(sh.LineString([(-68.,y),(-47.,y)]))
        if hit.is_empty or hit.length<.05:continue
        a,b=hit.coords[0],hit.coords[-1]
        p.wall('oak',a,b,H-.077,H-.018,.084)
    for x,y in POSTS:
        p.cylinder('oak',x,y,FLOOR,H+.032,.164,24)
        p.cylinder('brass',x,y,FLOOR,.132,.171,24)
        p.cylinder('oak',x,y,H-.081,H+.021,.202,24)
    for x,y in [(-60.17,5.13),(-62.94,1.002),(-58.67,.487)]:
        p.cylinder('light',x,y,H-.031,H+.015,.06,13)
    # Counter with a fluted timber return and stone cap.
    corner=sh.Polygon([(-56.73,5.021),(-59.079,1.33),(-56.43,.333),(-54.38,4.34)])
    shape=corner.buffer(.237,quad_segs=6)
    extrude(p,'oak',shape,.046,1.076)
    extrude(p,'ivory',shape.buffer(.066),1.062,1.169)
    extrude(p,'teak',shape.buffer(.018),.074,.147)
    for j in range(135):
        a=shape.exterior.interpolate(j/135,normalized=True)
        p.cylinder('teak',a.x,a.y,.091,1.11,.012,5)
    for j in range(8):
        x=-56.737-j*.309;y=4.619-j*.427
        p.cylinder('white',x,y,1.166,1.295,.148,12)
        for k in range(11):
            a=j*1.44+k*2.39
            u,v=x+cos(a)*.2,y+sin(a)*.2
            p.tube('fern',(x,y,1.294),(u,v,1.407+k*.014),.031,.086,5)
            p.tube('lime' if k%4==2 else 'fern',(u,v,1.407+k*.014),
                   (u+.092*cos(a),v+.092*sin(a),1.477+k*.013),.082,.01,5)


def loop(m,control,breadth=.694,depth=.38):
    """Upholstery along a 3D spline with a parallel-transported frame."""
    path=np.array(control,float)
    stations=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    spline=CubicSpline(stations,path,bc_type='natural')
    t=np.linspace(0.,stations[-1],181)
    tangent=spline(t,1)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    # A rounded rectangular cross section with a wider horizontal seat.
    xy=[]
    r=.069
    for j,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for k in range(4):
            angle=(j+k/3)*pi*.5
            xy.append((a*(breadth/2-r)+r*cos(angle),b*(depth/2-r)+r*sin(angle)))
    n=len(xy)
    side=np.cross([0,0,1],tangent[0])
    pts=[]
    centres=spline(t)
    for j,(p,T) in enumerate(zip(centres,tangent)):
        side=side-T*(side@T)
        side/=max(1e-9,np.linalg.norm(side))
        # Ease out the residual axial twist of the non-planar loop. Both
        # ends are horizontal seat pans resting on low curved plinths.
        if j>=94:
            flat=np.cross([0,0,1],T)
            flat/=np.linalg.norm(flat)
            w=min(1.,(j-94)/40)
            side=(1-w)*side+w*flat*(1 if flat@side>=0 else -1)
            side/=np.linalg.norm(side)
        normal=np.cross(T,side)
        shrink=.963 if j in (18,152) else 1.
        contour=np.array([p+shrink*(a*side+b*normal) for a,b in xy])
        contour[:,2]+=max(0.,FLOOR+.05-contour[:,2].min())
        pts.extend(contour)
    for j,(a,b) in enumerate(zip(centres[::2],centres[2::2])):
        if max(a[2],b[2])<.51:
            m.wall('oxblood',a[:2],b[:2],FLOOR-.006,min(a[2],b[2])-.049,
                   breadth*.72,extra=.069)
    base=m.verts(pts)
    for j in range(len(t)-1):
        for k in range(n):
            a=j*n+k;b=j*n+(k+1)%n
            m.index(base,[(a,b,b+n,a+n)],'wine_seam' if j in (18,152) else 'upholstery')
    last=(len(t)-1)*n
    m.index(base,[(0,j+1,j) for j in range(1,n-1)]+
                 [(last,last+j,last+j+1) for j in range(1,n-1)],'upholstery')


def seats(s,p):
    spiral=[(-66.145+.236*t,4.102+.069*t-.636*sin(t),.331+.894*(1.-cos(t)))
            for t in np.linspace(0.,2*pi,18)]
    loop(p,[(-65.89,5.799,.331),(-66.01,5.437,.331),(-66.146,4.785,.331),
            *spiral,(-64.49,3.874,.331),(-64.23,3.026,.331),
            (-63.93,2.22,.331),(-63.96,1.539,.331)],.666,.389)
    loop(p,[(-56.292,-3.437,.324),(-55.624,-3.957,.336),(-55.195,-4.319,.568),
            (-55.105,-4.512,1.227),(-55.369,-4.624,2.117),(-55.923,-4.821,2.469),
            (-56.631,-5.101,2.228),(-57.226,-5.34,1.265),(-57.55,-5.58,.523),
            (-57.45,-6.19,.353),(-56.477,-7.017,.356),(-55.727,-7.413,.356)],.605,.336)
    # Small desks around the reading area.
    for x,y,a in [(-62.,-5.988,.032),(-50.69,-11.14,.41),(-49.76,1.396,.617)]:
        p.box('oak',x,y,.881,3.204,1.396,.092,a)
        for dx in (-1.181,1.181):
            u,v=rotate(dx,0.,a)
            p.box('teak',x+u,y+v,.464,.172,1.052,.814,a)
    chair=s.part('04_science','lobby_chairs','教学楼 | 木扶手椅',tags=(3,),proto=True)
    chair.box('bronze',0.,0.,.464,.571,.584,.139)
    chair.box('teak',0.,.279,.785,.567,.061,.472)
    for i in (-1,1):
        chair.box('brass',i*.302,0.,.667,.049,.451,.061)
        for j in (-1,1):
            chair.beam('iron',(i*.292,j*.296,0.),(i*.261,j*.244,.704),.042,.042)
    for x,y,a in [(-61.42,.123,1.761),(-57.78,-2.342,.53),(-60.84,-2.78,-.99),
                  (-64.195,-4.181,-1.88),(-49.992,2.771,.318),(-52.61,-9.866,-.31),
                  (-62.874,-7.165,pi),(-62.,-4.843,0.),(-61.02,-4.803,.017),
                  (-51.01,-12.624,-2.892),(-47.83,-11.54,.29)]:
        chair.add(*xyz(SCHOOL,x,y,FLOOR),GRID+a)


def lattice(p):
    # Tall eastern lattice with paired crossing members on every bay.
    for i in range(-1,16):
        y=ORIGIN-i*BAY
        lower=FLOOR
        opening=i in (0,4,5,12)
        if i<15:
            z=4.263 if opening else FLOOR
            glazed(p,(WALL+.139,y),(WALL+.139,y-BAY),z,21.77,
                   1.91,'clear','anodized',cross=7,splits=1,mull=.093)
            if i in (-1,0,1,2,11,12,13,14):
                p.wall('bronze',(WALL+.311,y),(WALL+.311,y-BAY),7.17,21.743,.085)
            for a,b in [(y,y-BAY),(y-BAY,y)]:
                p.beam('teak',(WALL-.059,a,CROSS-2.54),
                       (WALL-.059,b,CROSS+2.54),.321,.176)
            if opening:
                p.box('teak',WALL,y-BAY*.5,4.026,.509,BAY,.436)
            else:p.box('steel',WALL,y-BAY*.5,.199,.291,BAY,.292)
        if i==5:lower=4.06
        p.box('teak',WALL+.008,y,(lower+22.146)*.5,.419,.183,22.146-lower)
        p.box('oak',WALL-.22,y,(lower+21.847)*.5,.08,.121,21.847-lower)
    for h in (5.53,10.885,16.44):
        p.box('iron',WALL+.231,-5.775,h,.171,31.57,.099)
    for side in (-1,1):
        u=ORIGIN+(1 if side>0 else -15)*BAY
        p.slab('stone',WALL-.267,u,WALL+.137,side*27.04,FLOOR,21.81)


def escalator(m,x,y):
    # A pair of fixed escalator meshes. No passenger animation.
    z=FLOOR
    for k in (-1,1):
        Y=y+k*1.489
        m.stair('steel',x,Y,z,8.84,2.239,LEVEL-z,29,0.,'iron',.346)
        m.beam('iron',(x,Y,z-.277),(x+8.84,Y,LEVEL-.277),2.281,.251)
        for sign in (-1,1):
            u=Y+sign*1.127
            for v,w,t,b in [(x-.832,x,z,z),(x,x+8.84,z,LEVEL),
                            (x+8.84,x+9.517,LEVEL,LEVEL)]:
                m.beam('oak',(v,u,t+.477),(w,u,b+.477),.197,1.085)
                m.beam('iron',(v,u,t+1.06),(w,u,b+1.06),.227,.093)
                m.beam('light',(v,u,t+.931),(w,u,b+.931),.21,.023)


def gallery(m):
    # Two occupied edge galleries with a through opening above the lobby.
    for i in range(1,5):
        z=FLOOR+i*(LEVEL-FLOOR)
        if i==1:
            outline=sh.box(-93.17,9.91,-43.54,26.58).difference(sh.box(-55.1,10.64,-46.26,16.4))
            extrude(m,'terrazzo',outline,z-.314,z,edge='oak',base='white')
            for y in (10.655,16.385):
                m.rail((-55.1,y,z),(-46.28,y,z),1.153,1.47,'oak',True)
            m.rail((-55.1,10.64,z),(-55.1,16.4,z),1.153,1.47,'oak',True)
            escalator(m,-55.1,13.52)
        else:
            m.slab('terrazzo',-93.17,9.911,-43.54,26.54,z-.319,z)
        m.slab('stone',-93.17,-26.591,-43.54,-21.045,z-.39,z)
        m.slab('walk',-95.72,-21.05,-86.72,9.919,z-.417,z)
        for y,side in [(9.956,-1),(-21.13,1)]:
            a,b=-86.72,-43.58
            m.box('oak',(a+b)*.5,y,z+.211,b-a,.517,1.227)
            for j in range(int((b-a)/.173)):
                m.box('teak',a+.088+.173*j,y+.273*side,z+.193,.071,.067,1.161)
            m.rail((a,y,z+.626),(b,y,z+.626),.687,2.623,'gunmetal',True)
            m.wall('oak',(a,y),(b,y),z+1.287,z+1.395,.181)
            m.wall('light',(a,y+side*.075),(b,y+side*.075),z-.43,z-.404,.233)
        m.rail((-86.72,-21.043,z),(-86.72,9.61,z),1.103,1.82,'brass',True)
    for y in (-25.471,24.712):
        glazed(m,(-93.,y),(-43.42,y),.334,20.841,2.042,'greyblue','charcoal',cross=8)
        for x in (-90.31,-82.48,-74.65,-66.82,-58.99,-51.16,-43.97):
            m.box('stone',x,y*.912,10.521,.71,.71,21.28)
            for h in (4.064,8.982,13.819,18.699):
                m.box('opal',x,y*(.778 if y>0 else .91),h,.152,8.91 if y>0 else 3.325,.059)
    for k in (-1,1):
        y=k*5.16
        m.box('ivory',-83.,y,1.423,.91,2.69,2.84)
        m.box('teak',-82.468,y,1.388,.217,2.458,2.183)


def build(s,park):
    p=part(s,'teaching_lobby','公共门厅、竖格与扶梯')
    p.slab('terrazzo',-96.49,-27.711,WALL+.419,27.702,-.283,FLOOR)
    lattice(p)
    gallery(p)
    m=part(s,'teaching_shade','木亭、格栅和花槽')
    timber(m)
    p=part(s,'teaching_seats','曲形软席与书桌')
    seats(s,p)
    for j,(x,y) in enumerate([(-71.,-10.27),(-87.45,3.87),(-50.206,-15.4),
                              (-68.14,16.23),(-64.29,15.421),(-45.206,14.987)]):
        park.local(m,'human',x,y,LEVEL if j>2 else FLOOR,.681*j,conf=j)
