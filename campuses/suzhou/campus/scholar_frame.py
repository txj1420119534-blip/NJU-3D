"""Number 51. A projected clearing on the western shoulder of Zhuangli.

Horizontal controls are in the M1 1500-px frame. The fitted slope uses
relative heights. Photography does not constrain a survey elevation.
"""
import numpy as np
from geometry import mapxy,uv,rotate,AXIS,GRID,SCALE,wing

PLACE=(817.,830.)
DUSK=(467.015509,145.223291,46.443169,176.104619,-3.233002,
      2705.316188,1929.318985,1085.024286,-.001866)
DAY=(418.286141,99.364624,38.267071,158.244154,.99143,
     2798.216270,3040.253736,1179.062464,-.019608)
WEST=(778.71,821.28)
EAST=(810.81,830.22)
SPUR=(800.62,857.61)
APRON=[SPUR,(803.91,858.97),(806.36,860.84),(809.53,863.38)]
CENTRE=[WEST,(789.2,826.4),(795.,827.41),(803.2,829.61),EAST]
UP=[WEST,(778.54,814.3),(776.7,808.5),(773.5,804.8),(772.73,801.22),
    (776.6,795.91),(783.59,788.71)]
OVER=[(798.11,779.25),(805.16,778.24),(814.17,781.01),(824.21,793.52),
      (820.59,804.14),(816.28,813.87),(813.58,823.61),EAST]
DOWN=[WEST,(771.21,823.),(766.41,827.52),(763.93,835.27),(765.61,843.92),
      (777.71,847.68),(785.33,849.83),(791.74,854.9),SPUR]
LIP=[SPUR,(807.29,856.36),(813.,852.34),(815.15,849.45),(815.44,844.66),
     (813.98,837.55),EAST]
POND=[(771.89,841.56),(771.46,836.94),(777.62,833.27),(783.91,831.74),
      (788.37,832.4),(791.72,835.56),(795.63,838.44),(802.92,839.01),
      (806.14,841.82),(801.85,844.95),(797.61,844.48),(792.28,841.71),
      (788.47,840.16),(783.5,842.33),(778.16,842.82)]
WILLOW=[(791.27,832.14),(796.98,848.64),(773.62,832.93),(781.8,843.43)]


def grade(u,v):
    return 9.625+(u-798.)*.034-(v-819.)*.021


def floor(x,y):return grade(*uv(x,y))


def cameras(s):
    from lize_frame import daylight
    from stand_frame import frame,ORIGIN
    from scholar_seat import height,axis
    for key,label,a,b,lens in [
        ('GroveLetter','弧凳前的四块深色面',(1.38,-3.44,1.63),(1.5,0.,.278),30.2),
        ('GroveSeat','从西端看分缝',(.196,-1.13,1.63),(3.47,-1.07,.61),26.5),
        ('GroveReverse','由林坡回望',(3.61,2.88,1.631),(4.18,-4.4,.54),24.1),
        ('GroveFall','从东端沿弧线回望',(8.87,-1.321,1.63),(5.4,-1.545,.707),26.5)]:
        def local(t,offset,dz):
            x,y=axis(t,offset)
            return x,y,height(x,y)+dz
        s.camera(key,'院士林 · '+label,local(*a),local(*b),lens)
    frame(s,ORIGIN,'GroveFilm','院士林 · 黄昏 V265',daylight(DUSK),3840,2160)
    frame(s,ORIGIN,'GroveLow','院士林 · 影片下缘',daylight(DUSK),2174,2174*9/16,(1420.,816.))
    frame(s,ORIGIN,'GroveCurve','院士林 · V265 弧凳',daylight(DUSK),814.,814.*9/16,(2552.,1440.))
    # A rectilinear view near the optical axis of the daylight panorama.
    frame(s,ORIGIN,'GroveDay','院士林 · 白天全景中心透视',daylight(DAY),4940,4940*9/16,
          (1004.,-158.))
    frame(s,ORIGIN,'GroveLake','山腰回望丽泽湖 · 白天全景中心',daylight(DAY),2328,2328*9/16.,
          (1012.,824.))
    def pos(u,v,z):return *mapxy(u,v),z+grade(u,v)
    for key,label,a,b,focal in [
            ('GroveRing','环路中的草坪',(805.,847.,51.),(792.,801.,8.5),39.1),
            ('GroveSeams','弧凳首段',(788.106,806.54,11.638),(782.772,799.116,8.732),25.04),
            ('GroveEnds','弧向林下',(810.,810.,13.661),(791.,797.,8.627),28.48),
            ('GrovePost','塘边小牌',(774.791,849.318,10.118),(776.837,844.463,9.122),36.186),
            ('GroveField','路口草地',(794.194,827.361,10.919),(794.601,797.922,8.577),26.264),
            ('GroveTreeLine','东北林下',(800.47,785.011,12.174),(787.266,804.425,8.521),22.197)]:
        s.camera(key,'院士林 · '+label,(*mapxy(*a[:2]),a[2]),(*mapxy(*b[:2]),b[2]),focal)
    for key,name,a,b,lens in [
        ('RidgeLawn','林间草坪',(867.24,893.7,36.91),(790.,810.,1.3),37.53),
        ('GroveFlight','山腰向西',(856.,843.,58.21),(788.,820.,.113),27.51),
        ('GroveGarden','由山径回望树阵',(808.41,783.17,8.71),(793.,816.,.93),20.54),
        ('GroveArc','弧凳与白色步道',(816.17,813.93,1.632),(790.,801.,1.017),27.81),
        ('GroveTrees','林下标记',(791.64,791.81,height(*mapxy(791.64,791.81))-
                                grade(791.64,791.81)+1.623),(779.,802.,1.423),25.62),
        ('GroveTee','东西向分岔',(810.8,830.22,1.668),(775.34,816.,1.601),23.14),
        ('GroveSmall','沿塘向东',(771.56,846.34,1.635),(787.17,837.78,.958),24.31),
        ('GroveWalk','临水弯道',(789.,852.81,1.639),(776.94,845.19,1.271),25.51),
        ('GrovePond','塘边低枝',(797.74,840.774,.91),(776.,838.,1.118),23.64),
        ('GroveReturn','回望礼堂',(813.9,838.48,2.133),(775.93,838.01,1.201),21.765),
        ('GrovePoint','小塘与弯道',(828.44,872.9,26.577),(789.,831.,.214),24.84)]:
        s.camera(key,'院士林 · '+name,pos(*a),pos(*b),lens)
    s.camera('GroveMap','院士林 · 平面',pos(796.,823.,188.),pos(796.,823.,0.),36.,245.5)


def basin():
    import shapely as sh
    from terrain import pts,chaikin
    return sh.Polygon(chaikin(pts(POND),3,True))


def lawn():
    import shapely as sh
    from terrain import pts
    return sh.Polygon(pts(UP+OVER+LIP[-2::-1]+DOWN[-2:0:-1]))


def level(t,X,Y):
    """Gently grade the clearing. Blend out within the hillside grid."""
    import shapely as sh
    from terrain import pts
    land=lawn().union(sh.LineString(pts(APRON)).buffer(3.919))
    d=sh.distance(sh.points(X,Y),land)
    w=np.clip((d-10.41)/16.24,0.,1.)
    H=floor(X,Y)-.136
    w=w*w*(3.-2.*w)
    t.h=t.h*w+(1.-w)*H
    t.scholar_pond=basin()
    sh.prepare(t.scholar_pond)


def cut(terrain,mesh,x,y,mat):
    """Cut out the actual upper mesh, including clipped boundary cells."""
    import shapely as sh
    from terrain import polygons
    from geometry import ccw
    p=getattr(terrain,'scholar_cut',terrain.scholar_pond)
    step=terrain.step
    a,b,c,d=p.bounds
    if x>c or x+step<a or y>d or y+step<b:return False
    square=sh.box(x,y,x+step,y+step)
    if not p.intersects(square):return False
    for area in polygons(square.difference(p)):
        for f in sh.constrained_delaunay_triangles(area).geoms:
            if f.area<.000001:continue
            q=ccw(list(f.exterior.coords)[:3])
            mesh.poly(mat,[(u,v,floor(u,v)-.136) for u,v in q])
    return True
