"""West drive and perforated canopy. Coordinates in the Tianshu frame.

Road data © OpenStreetMap contributors, ODbL 1.0. See survey/NOTICE.txt.
The two trees, openings and curb position are image estimates. Limits on
the road correction retain both tie-ins and the surveyed southern drive.
"""
from array import array
from math import pi,cos,sin,sqrt
from random import Random

import numpy as np
from scipy.interpolate import CubicSpline
import shapely as sh

from geometry import AXIS,wing,COLOR,lerp
from canopy import bough
from facade import glazed
import brick
import beds

Y=57.
TREE=-50.15
DY=8.53
R=2.993
KERB=-66.61
LAWN=-66.148
FRONT=-64.51
END=-56.75
# A17. The return behind the cream brick is glass, then a red wall.
# The 154 / 259 / 277 / 309 px readings locate four separate edges.
# Re-use the existing 13.61 m reading-room line as the inner face.
JAMB=-53.404
CORNER=-52.135
OUTER=18.801
INNER=13.61
SCARLET=-49.238
END_WALL=-41.848
EDGE=-43.597
UNDER=8.584
POSTS=(-8.279,-3.04,8.48,20.)
MARGIN=37.504
BRIDGE=5.21
PORTAL=(-46.445,-43.495)
TAPER=np.array([[-5.5,0.],[8.,.991],[28.,3.73],[43.,5.49],[57.,6.55],
                [76.,7.278],[88.,7.214],[101.,6.113],[114.,3.86],
                [129.,1.051],[145.,0.]])
CURVE=CubicSpline(*TAPER.T,bc_type='clamped')
KEYS=('gate_garden','link_east_inner')
ADDED=('west_bond','west_tree_s','west_tree_n')


def offset(y):
    """A bounded transverse adjustment, not a new branch of the network."""
    return CURVE(np.clip(y,TAPER[0,0],TAPER[-1,0]))


def local(T):
    c,s=cos(AXIS),sin(AXIS)
    return T[:,:2].astype(float)@np.array([[c,-s],[s,c]])


def street(part,data):
    v,f,m,t=data
    if len(t)!=1 or not np.array_equal(t[0],(0.,0.,0.,0.,1.)):
        raise ValueError('drive pose')
    x,y=local(v).T
    use=(y>TAPER[0,0])&(y<TAPER[-1,0])
    if np.any(np.abs(x[use]+77.)>13.):
        raise ValueError('unexpected road segments')
    v=v.copy()
    v[use,:2]+=np.column_stack(wing(offset(y[use]),0.))
    part.xyz=array('f',v.ravel())
    part.faces=array('I',f.ravel())
    part.mat=array('H',m)


def lid(p,material,shape,lo,hi):
    """Through-cut slab with wall normals facing each opening."""
    area=sh.orient_polygons(shape)
    triangles=sh.constrained_delaunay_triangles(area)
    faces=sh.get_parts(triangles)
    if not np.isclose(sh.area(faces).sum(),area.area,rtol=0.,atol=1.e-7):
        raise ValueError('roof area')
    for triangle in sh.orient_polygons(faces):
        loop=list(triangle.exterior.coords)[:-1]
        p.poly(material,[(x,y,hi) for x,y in loop])
        p.poly(material,[(x,y,lo) for x,y in reversed(loop)])
    for ring in [area.exterior,*area.interiors]:
        for a,b in zip(ring.coords,list(ring.coords)[1:]):
            p.poly(material,[(*a,lo),(*b,lo),(*b,hi),(*a,hi)])


def ring(p,material,y,r0,r1,z,Z,n=64):
    for j in range(n):
        a,b=2*pi*j/n,2*pi*(j+1)/n
        p.solid(material,[(TREE+r*cos(t),y+r*sin(t),h) for h in (z,Z)
                          for t,r in ((a,r0),(a,r1),(b,r1),(b,r0))])


def canopy(p):
    cut=sh.union_all([sh.Point(TREE,Y+side*DY).buffer(R,quad_segs=16) for side in (-1,1)])
    # Notch out both reading rooms. Their interior finish and window line
    # are retained. The narrower middle span is the cross-gallery floor.
    def profile(x,w,east):
        shape=sh.union_all([sh.box(x,Y-w,-47.92,Y+w),
                            sh.box(-47.92,Y-13.61,east,Y+13.61)])
        return shape.difference(cut)
    base=profile(-53.84,22.22,-39.84)
    cover=profile(-53.93,22.3,-46.613)
    if len(cover.interiors)!=2 or len(base.interiors)!=2:
        raise ValueError('open roof')
    lid(p,'stone',base,4.43,5.11)
    lid(p,'base',cover,5.11,5.263)
    p.box('ivory',-53.957,Y,4.856,.129,44.61,.884)
    p.box('steel',-54.02,Y,5.32,.12,44.61,.099)
    for j in range(27):
        y=Y+(j-13)*1.652
        p.box('dust',-54.023,y,4.857,.007,.011,.864)
        # Recessed ceiling joints end at the reveals of the two openings.
        length=abs(abs(y-Y)-DY)
        spans=[(-53.81,-39.922 if abs(y-Y)<13.61 else -47.96)]
        if length<R+.028:
            d=sqrt((R+.029)**2-length**2)
            spans=[(-53.81,TREE-d),(TREE+d,-39.922)]
        for x,X in spans:
            p.box('iron',(x+X)/2,y,4.4295,X-x,.016,.013)
    for side in (-1,1):
        y=Y+side*DY
        ring(p,'stone',y,R-.048,R+.009,4.413,5.341)
        ring(p,'steel',y,R-.084,R+.021,4.398,4.414)
        ring(p,'iron',y,R-.067,R+.078,5.337,5.379)
        for j in range(32):
            a,b=2*pi*j/32,2*pi*(j+1)/32
            def at(t):return TREE+(R+.061)*cos(t),y+(R+.061)*sin(t)
            if j%2==0:
                p.box('steel',*at(a),5.895,.037,.037,1.069)
            p.beam('steel',(*at(a),6.414),(*at(b),6.414),.047)
            p.wall('clear',at(a),at(b),5.39,6.386,.016)
        p.tube('limestone',(TREE,y,.018),(TREE,y,.426),2.096,2.221,64)
        ring(p,'alabaster',y,2.016,2.223,.423,.458)
        p.cylinder('earth',TREE,y,.426,.444,2.018,64)
        ring(p,'moss',y,.82,2.005,.444,.459)


def columns(p,joints):
    # A17 stone plinth, red reveal and staggered facing courses.
    rng=Random(1648)
    facing=('stone','white','ivory','cloud','alabaster','mist','ivory','cloud',
            'ivory','alabaster','limestone','ivory','white','ivory','lab_ash','ivory')
    x=(JAMB+CORNER)*.5
    w=CORNER-JAMB
    d=OUTER-INNER
    brick.shaft(joints,w,d,.419,4.379,rng,courses=34,colours=facing)
    for sign in (-1,1):
        u=Y+sign*(OUTER+INNER)*.5
        p.box('base',x,u,2.396,w-2*brick.SKIN,d-2*brick.SKIN,3.978)
        joints.add(*wing(x,u),0.,AXIS)
        p.box('alabaster',x,u,.183,w+.029,d+.029,.452)
        p.box('vermilion',x,u,.412,w+.036,d+.037,.016)
        p.box('vermilion',x,u,4.402,w+.061,d+.061,.057)
        along=Y+sign*INNER
        glazed(p,(CORNER+.018,along),(SCARLET,along),.027,4.428,
               1.54,'ink','anodized',cross=0,mull=.051,splits=2)
        p.slab('scarlet',SCARLET,Y+sign*13.446,END_WALL,Y+sign*13.552,-.021,4.43)
        p.slab('vermilion',END_WALL,Y+sign*9.142,-38.295,Y+sign*13.467,-.025,8.645)
        p.box('scarlet',END_WALL-.038,Y+sign*11.285,2.204,.089,4.38,4.452)
        p.box('anodized',SCARLET,Y+sign*13.526,2.212,.081,.165,4.413)
        # The glass continues towards the first tall pier. The exact
        # configuration behind the opaque wall remains an estimate.
        glazed(p,(CORNER+.033,Y+sign*OUTER),(-52.578,Y+sign*22.39),
               -.011,4.42,1.3,'clear','iron',cross=0,mull=.057)
        p.box('steel',CORNER+.006,Y+sign*OUTER,2.202,.132,.083,4.426)
        # The deep side of the recess is backed by the west glazing of
        # the reading room. Do not seal the way into it with the facing.
        p.box('slate',-49.817,Y+sign*16.21,.029,4.584,5.198,.011)
        p.slab('lawn',-52.208,Y+sign*12.214,-47.978,Y+sign*21.121,5.263,5.365)
        p.rail((-53.62,Y+sign*12.09,5.276),(-53.62,Y+sign*21.202,5.276),
               h=1.13,glass=True)
        p.rail((-53.62,Y+sign*21.202,5.276),(-47.978,Y+sign*21.202,5.276),
               h=1.13,glass=True)
    # Compare both ends of the passage. G14 shows daylight immediately
    # under the high soffit and two transparent parapets. Retain A17's
    # verticals but separate its lower rail from the upper window band.
    x=-46.679
    glazed(p,(x,Y-13.61),(x,Y+13.61),7.785,10.499,
           1.942,'clear','anodized',cross=0,splits=14,mull=.064)
    glazed(p,(EDGE+.0225,Y-13.473),(EDGE+.0225,Y+13.473),UNDER,10.498,
           1.942,'sky','anodized',cross=0,splits=14,mull=.055)
    p.slab('steel',x-.036,Y-13.609,x+.114,Y+13.609,BRIDGE,6.689)
    p.slab('walk',-46.613,Y-13.61,-39.73,Y+13.61,5.11,BRIDGE)
    p.rail((x,Y-13.61,6.685),(x,Y+13.61,6.685),1.1,1.944,'anodized',True)
    # East face of the bridge. The vertical seams break up the fascia.
    p.slab('steel',-39.99,Y-13.6,-39.704,Y+13.6,4.991,6.092)
    p.slab('iron',-39.883,Y-13.6,-39.702,Y+13.6,4.427,4.662)
    for j in range(-11,12):
        p.box('iron',-39.699,Y+j*1.225,5.541,.021,.026,1.106)
    p.rail((-39.806,Y-13.555,6.087),(-39.806,Y+13.555,6.087),
           1.421,1.225,'anodized',True)
    for side in (-1,1):
        y=Y+side*13.596
        p.box('vermilion',x-.058,Y+side*11.625,6.524,.039,3.858,2.53)
        p.box('iron',-47.948,y,8.064,.178,.154,5.611)
        p.box('vermilion',(x-47.948)*.5,y,6.273,x+47.948,.123,2.06)
        glazed(p,(-47.948,y),(x,y),7.296,10.507,1.33,'sky','anodized',cross=0)
    p.slab('walk',-47.99,Y-13.07,-37.,Y+13.07,-.11,.034)

def pavement(p,forecourt):
    # The earlier transverse paving continued through the asphalt. Stop
    # it under the canopy and finish the transition with a small bevel.
    a=np.frombuffer(forecourt.xyz,dtype='<f4').reshape(-1,3)
    step=a[16:24]
    if not np.isclose(step[:,0].min(),-73.) or not np.isclose(step[:,2].max(),.006):
        raise ValueError('recheck transverse paving')
    step[:,0]=np.maximum(step[:,0],-53.001)
    p.slab('walk',KERB+.125,15.5,-46.9,97.,-.175,-.049)
    p.slab('step',KERB+.46,Y-4.31,-53.001,Y+4.31,-.107,.006)
    for edge in [-4.27,-2.49,2.49,4.27]:
        p.box('dust',(KERB+.46-53.)/2,Y+edge,.0062,-53.-KERB-.46,.014,.0016)
    p.solid('stone',[(x,y,z) for i in range(2)
        for x,y,z0 in [(KERB-.031,Y-4.32,-.031),(KERB+.46,Y-4.32,.006),
                        (KERB+.46,Y+4.32,.006),(KERB-.031,Y+4.32,-.031)]
        for z in [z0 if i else -.132]])
    for side in (-1,1):
        p.slab('lawn',LAWN,Y+side*4.31,-49.96,Y+side*38.66,-.079,.021)
        p.slab('walk',-56.673,Y+side*4.31,-43.55,Y+side*17.36,-.106,.027)
        p.slab('base',LAWN,Y+side*4.31,LAWN+.18,Y+side*38.66,-.044,.016)
        p.slab('stone',FRONT,Y+side*1.994,END,Y+side*2.058,-.002,.039)
        for k in range(12):
            x=KERB+.48+k*.822
            p.box('base',x,Y+side*3.211,.006,.011,2.134,.003)
        p.box('base',KERB+1.242,Y+side*1.012,.006,.011,2.024,.003)
    p.slab('fern',FRONT,Y-1.994,END,Y+1.994,.006,.054)
    for x in (FRONT,END):
        p.box('stone',x,Y,.022,.062,4.086,.032)


def undergrowth(scene):
    # A low mix of groundcover and taller tufts on the central rectangle.
    ps=[next(p for p in scene.parts if p.key==k) for k in beds.KEYS]
    rng=Random(14961)
    for j in range(23):
        for i in range(11):
            x=FRONT+.249+j*.33+rng.uniform(-.099,.099)
            y=Y-1.726+i*.345+rng.uniform(-.084,.084)
            k=rng.choice([3,3,3,3,1,1,0,2])
            size=rng.uniform(.72,1.38)
            if i in (0,10) or j in (0,22):
                size*=.6
            ps[k].add(*wing(x,y),.055,AXIS+rng.random()*2*pi,size)
    return {p.key:len(p.transforms) for p in ps}


def place(scene,forecourt,road,labels):
    p=scene.east(KEYS[0],labels[0],tags=(9,44))
    street(scene.part('09_roads',KEYS[1],labels[1]),road)
    joints=scene.part('01_nanyong',ADDED[0],'天枢楼 | 西入口两组错缝砖墙',
                      proto=True,tags=(9,44))
    pavement(p,forecourt)
    canopy(p)
    columns(p,joints)
    access(next(a for a in scene.parts if a.key=='tianshu'))
    skywell(scene,forecourt)
    return dict(trees=[[TREE,Y+i*DY,.444] for i in (-1,1)],
                hole_radius_m=R,clear_radius_m=R-.084,porch=KERB,bed=[FRONT,END],
                lawn_m=LAWN,drive_xy_shift_m=TAPER.tolist(),
                connection=dict(level_m=BRIDGE,door_axes_m=PORTAL,estimate=True))


def notch(p):
    # Two packs of 237 rectangular plates and facade boxes. Keep the
    # two upper window heads, remove the glass and sill below the central
    # transom over the new threshold. Leave every other opening alone.
    boxes=np.frombuffer(p.xyz,dtype='<f4',count=2*237*8*3).reshape(2,237,8,3)
    for b,s in zip(boxes,(-1,1),strict=True):
        if (not np.allclose(b[123].min(0),[-47.92,Y+s*13.61-.0225,BRIDGE])
                or not np.allclose(b[123].max(0),[-36.12,Y+s*13.61+.0225,10.55])
                or not np.allclose(b[[125,127],:,0].mean(1),PORTAL)
                or not np.isclose(b[133,:,0].max(),-36.12)
                or not np.isclose(b[135,:,2].mean(),7.88)):
            raise ValueError('verify upper return glazing')
        for j in (123,126):
            b[j,:,2]=np.maximum(b[j,:,2],7.88)
        b[133,:,0]=np.minimum(b[133,:,0],PORTAL[0])


def access(p):
    """Two conjectural doors, 2.95 m between axes, open in the model."""
    notch(p)
    left,right=PORTAL
    for side in (-1,1):
        y=Y+side*13.61
        for a,b in [(-47.92,left),(right,-36.12)]:
            p.slab('clear',a,y-.0225,b,y+.0225,BRIDGE,7.88)
        p.slab('anodized',right,y-.04608,-36.12,y+.04608,5.214,5.286)
        # Both leaves park outside the clear opening, behind the jambs.
        for x,s in [(left,-1),(right,1)]:
            centre=x+s*.725
            p.box('clear',centre,y+side*.078,6.542,1.369,.021,2.548)
            for a in (-1,1):
                p.box('steel',centre+.679*a,y+side*.078,6.542,.041,.045,2.583)
            p.box('pearl',x+s*.113,y+side*.111,6.28,.029,.042,.634)
            for z in (5.279,7.811):
                p.box('anodized',centre,y+side*.078,z,1.361,.042,.053)
            p.box('dust',centre,y+side*.063,6.514,1.33,.016,.06)
        p.box('anodized',(left+right)*.5,y,7.826,3.032,.153,.133)


def cameras(scene):
    for name,label,eye,target,lens in [
        ('GardenName','羲和广场 | 首片砖墙题名',(-21.179,60.169,1.68),(-28.09,64.91,4.167),41.558),
        ('GardenLink','天枢楼 | 桥下向西',(-25.527,53.01,1.667),(-43.517,58.66,5.029),22.394),
        ('GardenRail','天枢楼 | 廊桥向东',(-42.619,53.736,6.81),(-22.899,57.64,6.227),26.172),
        ('GardenDoor','天枢楼 | 南侧阅览室通往连桥',(-45.843,40.376,6.814),(-44.298,46.89,6.612),23.756),
        ('GardenBridge','天枢楼 | 从廊桥走进北阅览室',(-44.257,63.955,6.81),(-44.878,71.97,6.292),24.361),
        ('GardenHole','树池 | 西雨篷仰视',(-55.635,59.331,1.62),(-49.03,65.07,5.01),18.3),
        ('GardenLine','树池 | 双洞下的通道',(-59.385,54.22,1.62),(-42.89,60.68,3.477),17.55),
        ('GardenHigh','天枢楼 | 西雨篷与树阵',(-69.952,78.923,18.77),(-49.612,59.59,4.856),23.91),
        ('GardenTurn','天枢楼 | 西面横穿山路',(-69.739,32.18,1.686),(-57.55,74.37,6.383),25.214),
        ('GardenWay','庄里山 | 西向人行步道',(-60.76,53.974,1.62),(-86.,58.95,1.42),25.875),
        ('GardenEdge','天枢楼 | 门前坡脚',(-72.234,52.225,1.66),(-64.777,54.603,.481),29.26)]:
        scene.camera(name,label,(*wing(*eye[:2]),eye[2]),(*wing(*target[:2]),target[2]),lens)

# The shared prototypes keep their material and topology. Apply only
# specific, counted changes to their placement table after the porch edits.
FOLIAGE=tuple('shrub_'+str(i)+suffix for suffix in ('','_close') for i in range(5))
LANDSCAPE=FOLIAGE+tuple('leaf_'+str(i)+'_l0' for i in range(5))
ATTACHED=LANDSCAPE+('light','leaf_1_lspec','leaf_1_l1','bike',
                    'person_3','person_4','person_5')
LOCAL=set(ATTACHED)|{'leaf_0_lspec','leaf_2_lspec','leaf_0_l1','leaf_2_l1',
                     'leaf_3_l1','leaf_4_l1','link_east_wood','person_0',
                     'person_1','person_2','leaf_0_lsapling','leaf_1_lsapling',
                     'leaf_2_lsapling','leaf_3_lsapling','leaf_4_lsapling'}


def local_rows(key,records):
    # Reduce shared roadside assets to a conservative neighbourhood for
    # study views only. Use the same old indices on both sides of a pair.
    X,V=local(records).T
    return np.flatnonzero((X>-96.)&(X<54.)&(V>-4.)&(V<148.))


def positions(key,t):
    X,V=local(t).T
    side=np.sign(V-Y)
    dy=abs(V-Y)
    out=t.copy()
    def shift(mask,a,b,expected,z=None,scale=None):
        n=np.count_nonzero(mask)
        if n!=expected:
            raise ValueError((key,n,expected))
        qx,qy=wing(np.broadcast_to(a,X.shape)[mask],np.broadcast_to(b,X.shape)[mask])
        out[mask,:2]=np.column_stack((qx,qy))
        if z is not None:
            out[mask,2]=np.broadcast_to(z,X.shape)[mask]
        if scale is not None:
            out[mask,4]*=scale
    if key in FOLIAGE:
        j=int(key[6])
        k=key.endswith('_close')
        select=(X>-72.)&(X<-57.)&(dy<2.1)
        if k:
            u=(X+71.39)/13.52
            shift(select,FRONT+.464+(END-FRONT-.926)*u,Y+(V-Y)*.88,
                  1 if j==2 else 2,z=.054,scale=.906)
        else:
            u=(X+70.03)/11.55
            shift(select,FRONT+.68+(END-FRONT-1.36)*u,Y+side*1.264,
                  4 if j==1 else 2,z=.054,scale=.923)
    elif key=='leaf_1_lspec':
        select=(abs(X+54.91)<.01)&(abs(dy-7.02)<.01)
        shift(select,-10.468,Y+side*35.77,2,z=.024,scale=.71)
    elif key in LANDSCAPE:
        select=(dy>=25.)&(dy<39.)&(X< -60.)&(X>-67.4)
        shift(select,X+2.383,V,2,z=.021)
        if key=='leaf_0_l0':
            shift((abs(X+73.69)<.06)&(abs(V-117.66)<.04),X+offset(V),V,1)
    elif key=='leaf_1_l1':
        shift((abs(X+73.05)<.06)&(abs(V-107.98)<.04),X+offset(V),V,1)
    elif key=='light':
        select=(V>13.)&(V<118.)&(X<-70.8)&(X>-83.)
        # Keep the lamp outside the unobstructed A17 sightline.
        move=abs(V-49.36)<.08
        shift(select,np.where(move,-66.338,X+offset(V)),np.where(move,35.4,V),
              4,z=np.where(move,-.049,t[:,2]))
        edge=(dy<33.)&(abs(X+9.06)<.003)
        station=np.rint((dy-13.23)/5.91).astype(int)
        if sorted(station[edge])!=sorted(list(range(4))*2):
            raise ValueError('check perimeter light positions')
        shift(edge,np.take(POSTS,station,mode='clip'),Y+side*MARGIN,8,z=.095)
        out[edge,3]=AXIS+side[edge]*pi*.5
    elif key=='bike':
        shift((V>21.)&(V<27.)&(abs(X+11.45)<.01),-14.73,V,6)
    elif key.startswith('person_'):
        j=int(key[-1])
        shift((abs(X-4.1-j*3.98)<.003)&(V>29.)&(V<31.),X,V,1,z=.006)
    else:
        raise ValueError(key)
    return out

def crown(m,north):
    """Forked stems and shoots pass through a clear throat in the canopy.

    Silhouette and asymmetry from A17. Stem diameters and species inferred.
    """
    rng=Random(783497 if north else 51368)
    tones=('gan','green','linden') if north else ('box','leaf','flax')
    scale=1.0 if north else .821
    for j in range(4):
        phi=j*pi/2+rng.uniform(-.24,.24)
        dx,dy=cos(phi),sin(phi)
        radius=(.793,1.167,1.022,.431)[j]
        base=(.131*dx,.131*dy,-.064)
        node=(.37*dx,.37*dy,1.214+j*.116)
        shoulder=(.743*radius*dx,.743*radius*dy,3.675-.322*(j%2))
        neck=(.963*radius*dx,.963*radius*dy,6.117)
        tip=(1.16*radius*dx,1.16*radius*dy,scale*(8.91+.283*j))
        for a,b,r,t in [(base,node,.127,.095),(node,shoulder,.095,.074),
                        (shoulder,neck,.074,.052),(neck,tip,.052,.024)]:
            m.tube('bark',a,b,r,t,8)
        for k in range(7):
            angle=phi+(1 if k%2 else -1)*rng.uniform(.466,1.824)
            if k<2:
                root=lerp(node,shoulder,.334+.315*k)
                d=.882+.294*k
                z=root[2]+.947
                size=.537
            elif k<4:
                root=lerp(shoulder,neck,.107+.42*(k-2))
                d=.526
                z=root[2]+1.025
                size=.411
            else:
                root=lerp(neck,tip,(k-4)*.344)
                d=.736 if k==4 else rng.uniform(.881,1.55)
                z=root[2]+rng.uniform(.474,1.027)
                size=rng.uniform(.68,.97)
            end=(root[0]+d*cos(angle),root[1]+d*sin(angle),z)
            m.tube('bark',root,end,.039,.018,6)
            bough(m,root,end,angle,size,tones,rng,detail=1)
        bough(m,neck,tip,phi,.849,tones,rng,detail=2)


def skywell(scene,forecourt):
    for side in (-1,1):
        key=ADDED[1 if side<0 else 2]
        p=scene.part('07_landscape_assets',key,
                     '天枢楼 | 西雨篷'+('南' if side<0 else '北')+'树池乔木',
                     proto=True,tags=(9,44))
        crown(p,side>0)
        p.add(*wing(TREE,Y+side*DY),.444,AXIS)
        # At 78.0 s one of the trees nearly touches the corner of the
        # lawn. Keep its trunk and earthen collar just inside this edge.
        y=Y+side*35.77
        forecourt.cylinder('earth',-10.468,y,.004,.017,.62,24)
        forecourt.cylinder('grass_dark',-10.468,y,.017,.024,.547,24)
        # V128 / G08 show short coloured banners near the two rows of
        # trees, not a row of tall lamps along the main lawn. The new
        # positions are inferred. Keep the eight existing fixtures.
        y=Y+side*MARGIN
        for j,x in enumerate(POSTS):
            forecourt.cylinder('limestone',x,y,.013,.102,.239,12)
            for level in (2.284,3.413):
                forecourt.box('steel',x,y,level,.036,1.253,.041)
            for direction in (-1,1):
                forecourt.box('scarlet' if j in (0,3) else 'lilac',
                              x,y+direction*.371,2.848,.022,.442,1.092)


def eaves(boxes,colours):
    # First opaque horizontal return above the opening from the G14 side.
    # The old short edge stopped at x = -42.515.
    soffit=boxes[338]
    if not np.isclose(soffit[:,0].min(),-42.515):raise ValueError('soffit order')
    soffit[soffit[:,0]<-42.,0]=EDGE+.06
    # In V129 the lights run across the passage. The old longitudinal
    # fittings would cross the new ones. Reuse them as panel joints.
    for k in (354,355):
        if colours[k*6]!=COLOR['light']:raise ValueError('soffit lighting')
        colours[k*6:(k+1)*6]=COLOR['dust']
        boxes[k,:,1]=Y+(-1 if k==354 else 1)*8.584+np.sign(boxes[k,:,1]-boxes[k,:,1].mean())*.007
        boxes[k,:,2]=8.924+np.sign(boxes[k,:,2]-boxes[k,:,2].mean())*.005
    # A17 exposes the sloping underside of BOTH lateral wings, including
    # a brick jamb standing in front of the western glazing.
    for side,first in ((-1,139),(1,324)):
        if colours[first*6]!=COLOR['roof'] or colours[first*6+6]!=COLOR['base']:
            raise ValueError('west eave order')
        for i in (first,first+1):
            a=boxes[i]
            a[:,1]=Y+side*np.maximum(side*(a[:,1]-Y),21.276)
            if i==first:
                a[a[:,0]<-50.,0]=-54.778
            else:
                a[:,0]-=1.715
                a[:,2]+=.036
    mid=boxes.mean(axis=1)
    take=(abs(mid[:,0]+52.07)<.85)&(abs(mid[:,1]-Y)<40.)&(abs(mid[:,1]-Y)>21.)
    if take.sum()!=50:raise ValueError(('west piers',take.sum()))
    # At the first pier A17 shows a narrow west face and a deep return.
    # Its inner side meets the end of the low canopy, clear of its fascia.
    # Keep the original offsets of the red trim relative to the substrate.
    for i in np.flatnonzero(take):
        a=boxes[i]
        s=np.sign(a[:,1].mean()-Y)
        pitch=4.44*round((s*(mid[i,1]-Y)-21.83)/4.44)
        a[:,0]=-53.562+(a[:,0]+52.07)*(2.043/1.49)
        a[:,1]=Y+s*(22.681+pitch+(s*(a[:,1]-Y)-21.83-pitch)*(.582/1.054))


def shadows(p):
    # Give the two returns the narrow metal edges and drip reveal seen
    # against the A17 opening. The linear lights are conjectural.
    for sign in (-1,1):
        y=Y+sign*21.293
        p.box('pearl',-50.03,y,9.751,9.516,.117,.361)
        p.box('iron',-50.03,y,9.949,9.54,.134,.041)
        p.box('steel',-50.08,y,9.562,9.406,.123,.024)
        for j in range(8):
            p.box('light',-50.897,y+sign*(1.192+2.477*j),9.521,1.64,.049,.029)
    # The soffit panel grid is visible reflected in the pool. Avoid
    # overlays on the cross joints retained from the original model.
    p.slab('steel',EDGE+.046,Y-13.471,-42.516,Y+13.471,UNDER,8.927)
    for k in range(-6,7):
        p.box('dust',-34.257,Y+1.226*k,8.9234,16.502,.013,.009)
    p.box('dust',-42.352,Y,8.924,.016,14.14,.0085)
    for j in range(3):
        x=-30.064-j*5.782
        for k in range(-4,5):
            p.box('steel',x,Y+1.49*k,8.899,.164,1.438,.058)
            p.box('opal',x,Y+1.49*k,8.863,.116,1.382,.025)
