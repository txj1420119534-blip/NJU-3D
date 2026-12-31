"""Curved stone steps below the Bamboo Hill trail, local metres.

23 nosings read in 3-11 left. The 7 above them and 4 below are estimates.
The line faces downhill. Each station marks the outer face of a riser.
Only the middle section is constrained by distinct image edges.
"""
from math import cos,sin,radians

KEY="woodSteps"
VISIBLE=23
UPPER,LOWER=7,4
BASE=4.665
# x, y of the first visible nose, two pitches, three headings (degrees),
# rise, clear width, effective dark depth (includes shadow) in that image.
SOLUTION=(-515.389,125.258,.9385,1.0365,30.835,19.706,-2.068,.1667,1.5745,.1802)
RISE,WIDTH=SOLUTION[7:9]
TOP=BASE+(UPPER+VISIBLE+LOWER)*RISE
LAMP=(-524.72,121.34)


def heading(v,t):
    a,b,d=v[4:7]
    q=max(0.,min(1.,t/(VISIBLE-1)))
    return radians(a*(1.-q)**2+(4.*b-a-d)*q*(1.-q)+d*q*q)


def flight(v=SOLUTION,lower=LOWER,upper=UPPER):
    """List of (x, y, upper surface, CCW heading) from top to bottom."""
    x,y,j,k=v[:4]
    a=heading(v,0.)
    x-=upper*j*cos(a)
    y-=upper*j*sin(a)
    out=[]
    for i in range(-upper,VISIBLE+lower):
        top=BASE+(VISIBLE+lower-i)*v[7]
        out.append((x,y,top,heading(v,i)))
        a=heading(v,i+.5)
        gap=j+(k-j)*max(0.,min(1.,(i+.5)/(VISIBLE-1)))
        x+=gap*cos(a)
        y+=gap*sin(a)
    return out


# The 2024 campus diagram gives the fork at the western road and a
# northward bow. The eastern end turns south earlier in 3-11 left.
TRAIL=[(-627.826,129.617),(-624.944,129.224),(-621.789,129.572),
       (-613.814,131.584),(-604.318,133.758),(-594.589,135.007),
       (-588.242,135.679),(-576.028,135.592),(-562.174,136.873),
       (-558.577,136.848),(-555.411,136.129),(-552.475,134.391),
       (-548.735,130.49),(-543.248,126.54),(-537.8,123.671),
       (-532.356,121.761),(-528.428,120.629),(-526.31,120.18),
       (-525.093,120.051),(-524.134,120.118),(-523.167,120.615)]
PATH=2.742
OFFSET=.077
LINK=[(-628.173,129.612),(-630.985,126.784),(-633.736,123.329),
      (-635.404,120.073),(-636.511,116.624),(-636.972,112.)]


def start():
    x,y,_,a=flight()[0]
    return x-.964*cos(a),y-.964*sin(a)


def grade(s,ramp):
    """Ease the west path. Make space below the solid treads.

    Honour the Jinling Avenue bus bays, the two clinic wings, Xishan
    Road, the mast and the annex in the courtyard beyond the slope.
    """
    import numpy as np
    import shapely as sh
    mask=(s.xx>=-636.)&(s.xx<-488.)&(s.yy>=104.)&(s.yy<152.)
    x,y,z=s.xx[mask],s.yy[mask],s.zz[mask]
    pts=sh.points(x,y)
    way=sh.LineString([*TRAIL,start()])
    distance=sh.distance(way,pts)
    centre=np.interp(x,*np.asarray(TRAIL).T)
    # Fit a mild cross tilt at the bends so the edge stays within the
    # tread of the centre. Avoid hard kinks of a nearest-point profile.
    rate=np.interp(x,[-632.,-618.,-600.,-585.,-562.,-556.,-550.,-543.,-530.,-524.],
                     [-.22,.18,.135,.015,.0,-.18,-.44,-.37,-.19,.0])
    run=x+rate*(y-centre)
    terrace=np.interp(run,[-629.,-622.,-611.,-597.,-578.,-563.,-553.,-543.,-537.],
                      [2.976,3.248,3.906,5.141,6.943,8.391,9.204,10.123,TOP-OFFSET])
    mix=ramp((18.71-distance)/8.6)*ramp((x+636.)/9.)*ramp((y-113.)/6.7)
    mix*=ramp((152.-y)/6.4)
    z+=(terrace-z)*mix

    # Extend the bed one tread up and into the level turnout at the foot.
    rows=flight()
    path=sh.LineString([start()]+[v[:2] for v in rows]+[(-488.,131.512)])
    runs=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path.coords,axis=0),axis=1))]
    levels=[TOP-.103]+[v[2]-RISE-.146 for v in rows]+[BASE-.081]
    flat=np.interp(sh.line_locate_point(path,pts),runs,levels)
    weight=ramp((17.53-sh.distance(path,pts))/6.73)*ramp((146.-y)/8.1)
    weight*=ramp((y-103.)/9.4)
    z+=(flat-z)*weight
    # The coarse preview has no x=-492 column. Ease the last two
    # cells under the fan without raising the street or shifting its edge.
    band=ramp((y-115.)/9.)*ramp((145.-y)/9.)
    z-=band*np.where(x==-492.,.105,np.where((x==-496.)&(s.step==8),.615,0.))
    s.zz[mask]=z


KEYS=("WoodClimb","WoodDescent","WoodSpur")


def walks():
    """Same 34 risers in both directions. Include the shallow west fork."""
    import yun_lane
    import banks
    down=[start(),*[q[:2] for q in flight()],(-489.405,131.525),
          banks.LINE[0],(-483.464,130.961),(-480.189,130.597),(-475.436,130.067)]
    west=[*yun_lane.join().coords,*TRAIL[1:]]
    yield KEYS[0],"西山路 · 沿弧形石阶上竹山",1.06,[*down[::-1],*west[:14:-1]]
    yield KEYS[1],"金陵大道 · 过林径下石阶到球场西南角",1.309,[*west,*down]
    yield KEYS[2],"校医院北侧 · 经西岔至金陵大道",1.273,[
        (-619.625,112.),(-629.71,112.),(-633.597,112.),(-635.434,112.385),
        (-636.546,113.998),*LINK[-2:0:-1],(-630.284,128.893),(-630.746,130.874),
        (-633.737,133.462),(-642.107,138.82),(-647.74,142.28)]


def prepare(value):
    if value is None:return None
    import numpy as np
    a,b,c=np.array(value).reshape(-1,3,3).transpose(1,0,2)
    # Barycentric coefficients in the XY projection. Vertical skirts
    # are omitted by the generator.
    u,v=b-a,c-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    if det.min()<=1.e-8:raise ValueError("Degenerate trail triangle")
    return a,u,v,1./det


def surface(guide,x,y):
    import numpy as np
    a,u,v,recip=guide
    dx,dy=x-a[:,0],y-a[:,1]
    i=(dx*v[:,1]-dy*v[:,0])*recip
    j=(u[:,0]*dy-u[:,1]*dx)*recip
    hit=(i>=-1.e-6)&(j>=-1.e-6)&(i+j<=1.000001)
    if np.any(hit):
        return float(np.max(a[hit,2]+i[hit]*u[hit,2]+j[hit]*v[hit,2]))


def level(guide,x,y,ground):
    z=surface(guide,x,y)
    if z is not None:return z
    if x>=-487.56:return ground+(.098 if -484.6<x<-477.49 else .088)
    if x<-640.:return ground+OFFSET
    if y<114. and x<-560.:return ground+.061
    return ground+.073


def gaze(key,x,y,z,u,v,h,blend):
    # Keep the near treads in view, with a gentler tilt approaching the lamp.
    near=blend(x,-535.,-523.)*blend(x,-481.,-492.)
    drop=.36 if key==KEYS[0] else .67
    return u,v,z-.11+(h-z-.23)*.72-near*drop


def old_axis():
    """Sampling only. Preserve the nursery RNG outside the corrected strip."""
    import yun_lane
    import banks
    return [*yun_lane.join().coords,(-619.,121.),(-497.,130.522),banks.LINE[0]]
