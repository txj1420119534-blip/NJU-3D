"""Higher service yard north of the former seventh canteen.

The 4 m ground alone cannot represent the sharp change between the two
west parking areas. Grade for the road and the toe of the retaining work.
Fit the actual wall and the upper pavement as separate surfaces.
"""
import numpy as np
import shapely as sh
import seven as b
import verge

KEY="sevenCourt"
DRIVE_Z=7.787
EAST_Z=7.545
PAVE=.092
RD=.098
BAYS=b.FOOT+.009
WEST_V=49.462
NORTH_V=93.874
RAMP_V=35.144
SEAM=55.891
XISHAN=(WEST_V,NORTH_V)


def ease(x,a,d):
    k=np.clip((x-a)/(d-a),.0,1.)
    return k*k*(3.-2.*k)


def yard(u):
    return EAST_Z+(DRIVE_Z-EAST_Z)*ease(u,10.,26.)


def xishan(v):
    return np.interp(v,[-22.,-8.,8.,24.,39.,44.,55.,76.,94.,102.,115.,124.],
                     [2.942,4.022,5.217,6.508,7.534,DRIVE_Z-RD,DRIVE_Z-RD,
                      7.634,7.581,7.052,6.201,5.824])


def grade(s):
    sel=(s.xx>=-518.)&(s.xx<=-408.)&(s.yy>=-196.)&(s.yy<=-46.)
    x,y,z=s.xx[sel],s.yy[sel],s.zz[sel]
    u,v=b.uv(x,y)
    original=z.copy()
    # Lower car court and the base of its shallow bank. Do not lift
    # the column footings on the concave west side of the hall.
    a=ease(u,34.,40.)*ease(u,54.8,51.1)*ease(v,-15.,1.)*ease(v,39.,32.5)
    z+=a*(BAYS-PAVE-z)
    # Protected lower foyer, kitchen wall and stair tower. The upper
    # court extends to those walls on its own base, not on a 4 m ramp.
    shelf=np.minimum(ease(v,67.7,77.1),ease(v-.609*u,79.,73.61))
    high=np.maximum(shelf,ease(u,42.611,50.24)*ease(v,32.,39.085))
    high*=ease(v,110.,94.3)*ease(u,66.,57.3)*ease(u,-12.,-4.)
    apron=yard(u)-PAVE
    z+=high*(apron-z)
    # Principal north-south lane. The west side of the low parking
    # apron is separated by a planted slope, the upper service gate is flush.
    lane=xishan(v)
    t=ease(u,51.34,57.2)
    t=np.maximum(t,ease(u,47.5,55.721)*ease(v,32.1,38.))
    t*=ease(u,87.,69.)*ease(v,-21.,-11.6)*ease(v,127.,116.)
    z+=t*(lane-z)
    # Grade the bend along its direction, preserving the fitted
    # bath crossing to the east and the end of Xishan to the north.
    d=sh.distance(verge.axis(),sh.points(x,y))
    line=np.interp(u,[-16.,-12.,-7.,-.6,7.,17.,26.,37.,45.,54.,61.],
                 [6.106,6.236,6.621,6.914,7.174,7.26,7.382,7.369,7.093,6.48,5.884])
    t=ease(d,10.742,3.961)*ease(u,-15.,-7.636)*ease(u,63.772,56.)
    z+=t*(line-z)
    # Do not touch the uphill path on the far shore of the bath road.
    retain=ease(u,-14.,-9.351)*ease(v,126.,117.)
    s.zz[sel]=original+retain*(z-original)


def within(x,y):
    u,v=b.uv(x,y)
    if 50.91<u<68.71 and -14.3<v<101.86:return True
    if u< -12.263 or v<37.03 or u>57.94:return False
    return v<min(103.3,81.32+.608*u)


def shape(uv):
    return sh.Polygon([b.world(*q) for q in uv])


def gate(axis,width,lo=53.351,hi=63.628):
    return shape([(x,v) for x,v in ((lo,axis-width/2),(lo,axis+width/2),
                                      (hi,axis+width/2),(hi,axis-width/2))])


def breaks():
    return sh.union_all([gate(WEST_V,5.814),gate(NORTH_V,5.982)])


# Between the west gate, the narrow slot behind the main kitchen roof
# and the marked parking spaces on the north side. Signed local metres.
APRON=((26.623,68.871),(41.295,69.497),(41.295,44.424),(42.584,44.424),
       (42.584,RAMP_V),(SEAM,RAMP_V),(SEAM,96.662),
       (45.613,96.662),(42.895,99.817),(41.556,102.808),
       (37.251,100.818),(26.623,92.126))
LOW_WALL=((42.136,31.127),(50.591,30.896),(50.735,32.325),(55.833,32.592),
          (SEAM,RAMP_V),(42.591,RAMP_V),(42.591,34.453),(42.136,34.453))
WEST_IN=((SEAM,46.773),(57.41,46.694),(58.688,45.954),(60.121,45.418),
         (60.108,53.202),(58.586,52.974),(57.113,52.227),(SEAM,52.175))
NORTH_IN=((SEAM,91.138),(57.813,91.138),(58.975,90.378),(60.114,89.873),
          (60.063,97.315),(58.544,97.114),(57.314,96.662),(SEAM,96.662))
PUBLIC=((31.711,3.28),(44.17,9.51),(49.765,8.02),(49.765,-2.094),
        (51.417,-.719),(51.623,13.782),(51.398,27.518),(50.305,32.185),
        (40.709,32.552),(36.044,30.089),(34.933,8.126))
GATES=(WEST_IN,NORTH_IN)
ROUTE=("SevenDelivery","SevenAlley","SevenCars")
_HIGH=sh.Polygon(APRON)


def metadata():
    return dict(west=APRON,public=PUBLIC,levels=[DRIVE_Z,BAYS],entrances=GATES,
                finish=58.369)


def level(x,y,z):
    u,v=b.uv(x,y)
    if sh.contains_xy(_HIGH,u,v):return DRIVE_Z
    if SEAM-.001<=u and (45.<v<54. or 89.<v<98.):
        k=np.clip((u-SEAM)/(58.369-SEAM),0.,1.)
        return DRIVE_Z+k*(z+RD-DRIVE_Z)
    return z+(PAVE if u<56.875 else RD)


def walks():
    deliveries=[(61.762,58.074),(61.717,54.41),(61.589,51.925),(61.365,50.97),
                (60.713,50.111),(59.73,49.629),(58.742,49.552),(56.94,49.515),
                (54.43,49.498),(52.237,49.681),(49.237,50.54),(48.111,52.673),
                (47.742,56.848),(47.685,60.714),(47.636,65.371),(47.529,68.692)]
    alley=[(61.349,87.442),(61.318,91.405),(60.934,92.735),(60.48,93.424),
           (58.918,93.742),(57.653,93.809),(55.245,93.787),(52.529,93.547),
           (48.925,93.087),(45.746,92.34),(42.717,91.232),(39.682,89.998),
           (37.776,89.356),(36.007,89.257),(33.468,89.589),(30.341,89.51),
           (28.783,89.307),(27.308,88.837)]
    car=[(24.041,-11.739),(27.351,-9.343),(32.427,-6.043),(36.342,-2.868),
         (38.871,.971),(40.876,4.887),(42.228,10.349),(43.062,14.627),
         (43.353,19.468),(43.517,25.135),(43.47,28.352)]
    return [(key,"原七食堂 · "+title,pace,[b.world(*p) for p in pts])
            for key,(title,pace,pts) in zip(ROUTE,[
                ("西山路转入上院",1.223,deliveries),
                ("从北巷到折角附房",1.209,alley),
                ("低院绕弧梯至挡墙",1.217,car)])]


def gaze(key,x,y,z,a,d,h,blend):
    u,v=b.uv(x,y)
    if key==ROUTE[0]:
        k=blend(v,50.,56.)*blend(u,56.,50.)*.747
        target=(46.735+5.263*blend(v,63.268,69.),70.493,11.657)
    elif key==ROUTE[1]:
        k=blend(u,50.,44.)*.914
        t=blend(u,41.07,33.63)
        target=(39.515-10.836*t,86.365-4.323*t,10.791+1.145*t)
    else:
        k=blend(v,4.,10.)*.824
        t=blend(v,13.,26.)
        target=(37.138+2.8*t,19.357+14.81*t,7.591+1.173*t)
    tx,ty=b.world(*target[:2])
    return a+k*(tx-a),d+k*(ty-d),h+k*(target[2]-h)
