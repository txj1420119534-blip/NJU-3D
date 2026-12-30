"""Registration of the two Yuying Road intersections. See laneway_fit.py."""
from math import cos,sin,radians

JUNCTION=(-390.86434,130.853981,8.516436,145.401256,.310685,-1.007712)
X,Y,Z=-374.784176,-135.943116,11.291244
ANG=radians(3.379872)
W,D=19.396142,6.165359
PINK=(15.657041,4.680882,11.759304)
BLUE=(-345.632744,-153.769726,3.736147,7.111955,12.898264)
STALL=(-342.629243,-128.537681,3.629085,14.242395,9.977582)
WEST=[(-383.92738,-124.82367),(-383.31413,-125.1803),(-382.70089,-125.53693),
      (-382.08764,-125.89356),(-379.35843,-132.72689)]
EAST=[(-303.082292,-124.261756),(-303.033735,-122.701383),(-303.037833,-121.610338),
      (-302.392323,-121.174751),(-302.448708,-118.549053)]


def shop(u,v):
    return X+u*cos(ANG)+v*sin(ANG),Y+u*sin(ANG)-v*cos(ANG)


GRADE_CONTROL=[(-391.346,-129.322),(-387.671,-129.214),(-382.195,-128.753),
      (-375.409,-127.792),(-365.023,-126.281),(-355.113,-125.411),
      (-347.28,-124.021),(-341.182,-123.452),(-333.84,-122.152),
      (-327.21,-121.61),(-319.91,-121.33),(-311.71,-121.38)]
# Across the west shopfronts the shop pavement and the road are distinct.
# North hedge / south stone pavers from 2-08 left, 2-08 down, and 2 front.
BOTH=[(-391.346,-124.381,-134.263),(-388.131,-124.127,-134.194),
      (-385.413,-124.183,-133.864),(-382.212,-124.891,-133.341),
      (-379.251,-125.727,-133.131),(-376.348,-125.724,-131.897),
      (-372.148,-125.461,-131.165),(-367.451,-125.011,-130.744),
      (-363.471,-124.787,-130.476),(-358.792,-124.377,-129.92),
      (-355.721,-123.911,-129.631),(-349.762,-122.358,-128.179),
      (-345.938,-121.45,-127.387),(-339.661,-120.116,-126.081),
      (-334.129,-118.689,-125.658),(-327.837,-117.643,-125.78),
      (-324.33,-116.925,-125.94),(-319.91,-116.392,-126.268)]
LANE=[(x,(a+b)*.5) for x,a,b in BOTH]+[(-311.71,-121.38)]
DEPTH=.106
WIDE=9.876
END=-248.43


def roadway():
    from shapely.geometry import LineString
    from verge import spline
    import twin
    points=twin.course()
    stop=next(i for i,p in enumerate(points) if p[0]==END)
    curve=spline(points[:stop]+[(END-1.927,points[stop][1])],.263)
    # Last tangent and end cap coincide with the straight east segment.
    return LineString([*curve.coords,points[stop]])


def sides(x):
    import numpy as np
    from scipy.interpolate import PchipInterpolator
    xx,n,s=np.array(BOTH).T
    return np.stack([PchipInterpolator(xx,p)(x) for p in (n,s)])


def bed(curve):
    from shapely.geometry import Polygon,LineString
    import numpy as np
    # The ribbon and the old constant-width eastern section overlap at
    # the bicycle bay, well away from the measured south paving seam.
    x=np.linspace(BOTH[0][0],BOTH[-1][0],275)
    n,s=sides(x)
    band=Polygon(np.r_[np.c_[x,n],np.c_[x,s][::-1]])
    tail=LineString([(-321.642,-121.378),*[p for p in curve.coords if p[0]>-319.91]])
    return band.union(tail.buffer(WIDE*.5,cap_style="flat"))


def grade(s,level):
    import numpy as np
    import verge as v
    x,y=s.xx,s.yy
    old=s.zz.copy()
    # Elevation controls are at each street, not in the tree belt.
    u=np.interp(x,[-402.,-391.15,-381.32,-375.,-363.,-355.,-342.22,-331.24,-317.,-303.29,-299.291],
                [6.841,6.927,6.919928,6.876,6.324,5.734,5.21,5.126,5.047,4.909043,4.209])
    xi,yi=np.array(GRADE_CONTROL).T
    path=np.interp(x,xi,yi)
    import twin as t
    facing=t.local(x,y)[0]
    slope=np.clip((facing-5.159)/4.668,0.,1.)*np.clip((-x-290.)/6.,0.,1.)
    e=np.maximum(np.clip((-x-304.)/4.52,0.,1.),slope)
    u=np.maximum(u,4.909043)
    # Do not raise the front stair nose even when sampled on a coarse mesh.
    u+=np.clip((y-path)*np.interp(x,[-382.,-366.,-333.,-307.,-299.29],
                    [-.013,-.01,.0,.015708,.015708]),-.045,.044)
    level(-391.,-296.96,-138.,-116.39,u-DEPTH,12.13)
    # The northern tree belt is reached across the cycle bay. Carry the
    # same gentle crossfall to the far curb, even in the 8 m preview.
    z=np.interp(x,[-344.,-331.24,-317.,-303.29,-295.],
                [5.21,5.126,5.047,4.909043,4.909043])
    z+=np.clip(y+121.55,-8.,12.)*.00654
    level(-324.,-295.44,-120.,-111.94,z-DEPTH,6.274)
    # The service strip between the retainers is slightly higher.
    level(-368.13,-354.35,-153.29,-143.695,6.131,7.189)
    level(-353.861,-341.71,-150.315,-145.84,5.87,6.28)
    # Service lane between the single red roof and the taller west wall.
    shop_z=5.189-.0104*(x+338.93)-.0042*(y+134.31)
    level(-339.41,-329.415,-145.44,-131.343,shop_z-.117,4.381)
    s.zz[:]=old+e*(s.zz-old)
    k=(x>-422.)&(x<-334.)&(y>-175.)&(y<-103.)
    q,l=v.distances(x[k],y[k])
    m=np.clip((12.743-abs(l))/7.311,0.,1.)*np.clip((q+96.)/14.,0.,1.)*np.clip((-q-22.)/7.,0.,1.)
    s.zz[k]+=m*m*(3.-2*m)*(v.level(q)-v.HEIGHT-s.zz[k])
    # Preserve the crossfall seen across the speed table. Control its
    # extent in both axes to leave the far side of the bend unchanged.
    u=np.clip((x+393.)/8.,0.,1.)*np.clip((-x-370.)/6.,0.,1.)
    w=np.clip((y+142.34)/8.,0.,1.)*np.clip((-y-115.78)/7.,0.,1.)
    s.zz[:]+=u*w*np.clip((-y-127.02)*.0236,-.051,.143)


# Bypass the southern half of the five east bollards along the wider
# northern break on the street. Leave a visible margin to the bicycle bay.
ALONG=[(JUNCTION[0],-JUNCTION[1]),(-388.37,-130.109),(-385.71,-129.597),
       (-382.1,-129.141),(-379.856,-128.982),(-375.041,-128.624),
       (-370.131,-128.201),(-362.721,-127.594),(-357.811,-127.114),
       (-352.541,-126.132),(-347.719,-124.991),(-343.682,-124.188),
       (-338.446,-123.019),(-332.073,-122.241),(-326.492,-121.918),
       (-319.187,-121.529),(-313.112,-121.31),(-308.042,-120.934),
       (-305.617,-120.371),(-303.425,-119.957),(-302.337,-119.933),
       (-300.917,-120.227),(-298.871,-121.403),(-296.163,-123.414),
       (-294.36,-125.34),(-292.813,-127.766),(-291.211,-129.797)]
WALKS=[("TwinLane","育英路 · 自西口沿店街至双亭园",1.324,ALONG),
       ("TwinRide","育英路 · 沿非机动车泊位回到西口",1.481,ALONG[::-1])]


def gaze(key,x,y,z,u,v,h,d,blend):
    if key=="TwinLane":
        eye=blend(x,-302.318,-292.224)
        u+=eye*(-301.051-u)
        v+=eye*(-140.193-v)
        h=z+.24+1.315*eye
    else:
        pause=blend(x,-322.53,-331.06)*blend(x,-349.44,-338.99)
        v-=2.352*pause
        h=z+.324+.96*pause
    return u,v,h
