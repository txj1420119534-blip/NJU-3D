"""Three flights from the lower court to the road on the ridge.

Coordinates and elevations are optical estimates in the avenue frame.
Compare the lane in OSM w99661971 with the outbound and reverse VRs.
"""
from math import cos,sin,radians
import numpy as np
from shapely import LineString,Polygon,Point
import seven as b
import verge


BEFORE=(-414.17850442,-147.94643991,26.57161158,3.10246249,
        .35611401,.14351528,2.48382579,4.03665282,.83527166)
DIMENSIONS=(-414.182748469,-147.944308478,26.244556018,3.099465497,
            .377652095,.1225,2.513832756,3.940266192,.932760507)
RETURN=3.418203587
SHIFT=(.650059639,.909254441,.063728728,.233831061,.973411885,1.046298662)
X,Y,A,BASE,GO,UP,FLAT,WIDTH,RAIL=DIMENSIONS
YAW=radians(A)
C,S=cos(YAW),sin(YAW)
END=30*GO+2*FLAT
TOP=BASE+33*UP
KEY="sevenHill"
STEP_GROUP="sevenRise"
TRACE=tuple((11*i+k, i*(10*GO+FLAT)+k*GO, BASE+(11*i+k+1)*UP)
            for i in range(3) for k in range(11))
NAME="原七食堂东坡步阶"


def point(t,r=0.):
    return X+t*C-r*S,Y+t*S+r*C


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)


def strip(a,d,lo,hi):
    return Polygon([point(a,lo),point(d,lo),point(d,hi),point(a,hi)])


def span(a,d):
    return strip(a,d,-WIDTH*.5,WIDTH*.5)


def ridge():
    ray=LineString([point(END),point(END+30.)])
    end=ray.intersection(verge.axis())
    if not isinstance(end,Point):raise ValueError("Stair to ridge")
    return float(local(end.x,end.y)[0])


def lip():
    return span(ridge()-6.,ridge()+1.).buffer(.155)


TAIL=((-421.931,-151.71),(-421.847,-159.595),(-421.621,-172.818),
      (-421.353,-178.974),(-420.693,-183.958),(-419.321,-189.966),
      (-417.86,-195.35),(-417.68,-208.),(-417.68,-237.),
      (-417.71,-294.),(-417.43,-322.04))


def grade(s):
    import shapely as sh
    region=(s.xx>-491.)&(s.xx<-358.)&(s.yy>-210.)&(s.yy<-97.)
    x,y,z=s.xx[region],s.yy[region],s.zz[region]
    old=z.copy()
    def smooth(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)
    def ease(a,start,end):
        return smooth((a-start)/(end-start))
    apron=b.FOOT-.083
    # Level court, near-flat parking and the higher service end at the rear.
    datum=np.interp(y,[-209.,-200.,-194.,-187.,-181.,-142.,-133.,-119.,-110.],
                      [2.627,2.763,2.801,2.916,apron,apron,3.219,3.327,4.106])
    w=ease(x,-488.,-473.)*ease(x,-390.,-419.)*ease(y,-209.,-199.)*ease(y,-99.,-112.)
    z+=w*(datum-z)
    # Grass slope beyond the last parking bay. Leave a strip along
    # the outside of the court for lamps and the start of the stair.
    up=TOP-.109
    high=np.interp(y,[-202.,-189.,-173.,-147.,-133.,-121.],
                   [4.003,4.179,5.812,up,up,6.69])
    shoulder=np.interp(y,[-196.,-179.,-163.,-146.,-135.,-124.],
                       [-411.8,-412.53,-412.916,-412.76,-416.,-419.])
    hill=datum+(high-datum)*np.clip((x-shoulder)/18.7,0.,1.)
    w=ease(x,-424.,-417.)*ease(x,-364.,-388.)*ease(y,-208.,-198.)*ease(y,-108.,-126.)
    z+=w*(hill-z)
    # Clear an underslab across the three runs and both landings.
    a,r=local(x,y)
    slope=BASE-.12+(TOP-BASE)*np.clip((a-1.425)/END,0.,1.)
    slope=np.where(a<s.step*1.056,BASE-.113,slope)
    w=ease(abs(r),max(10.08,s.step+5.),max(6.13,s.step+1.88))*ease(a,-6.5,-1.98)*ease(a,28.,20.5)
    z+=w*(slope-z)
    # Rejoin the validated curb near the northern approach at the north
    # and preserve the original bend towards Kongzi Road to the south.
    station=verge.axis()
    pts=sh.points(x,y)
    d=sh.distance(station,pts)
    # Preserve the calibrated west entrance to Yuying Road, including
    # all ten bollards and the speed table. The last part of the stair
    # approach takes out the small residual difference under the trees.
    w=np.maximum(ease(d,11.318,6.483),ease(x,-399.,-392.)*ease(y,-158.,-145.))
    z+=w*(old-z)
    stop=ease(y,-99.,-114.)*ease(x,-384.,-409.)
    z=old+np.maximum(stop,ease(y,-108.,-132.))*(z-old)
    s.zz[region]=z


PAD=END+RETURN+1.093
MEET=ridge()
SEAM=MEET-3.282
CROSS_MIN,CROSS_MAX=PAD-.916,PAD+.256
SIDE=(10.261,8.328)
RISE_KEYS=("SevenClimb","SevenDown","SevenLateral")
APRON=.092


def profile(t):
    return BASE+sum(UP for _,u,_ in TRACE if t>=u-1.e-6)


def crossing(edge):
    t=MEET
    return point(t,edge)


def metadata():
    return dict(frame=[X,Y,C,S],width=WIDTH,origin=BASE,flight=TRACE,
                link=[PAD,SEAM,MEET],upper=TOP,apron=APRON,
                traverse=[CROSS_MIN,CROSS_MAX,*SIDE])


def height(x,y,ground):
    t,r=local(x,y)
    if abs(r)<WIDTH*.5+.04 and 0.<=t<=MEET:
        if t<PAD:return profile(t)
        a=max(0.,min(1.,(t-PAD)/(SEAM-PAD)))
        return TOP+a*(ground+.089-TOP)
    if CROSS_MIN<=t<=CROSS_MAX and abs(r)<SIDE[int(r>0.)]:
        arm=SIDE[int(r>0.)]
        a=max(0.,min(1.,(abs(r)-WIDTH*.5)/(arm-WIDTH*.5)))
        return TOP+a*(ground+.094-TOP)
    if t>MEET-2.5:return ground+verge.HEIGHT
    return ground+APRON


def walks():
    road=verge.axis()
    station=road.project(Point(*point(MEET)))
    low=[(-421.924,-170.523),(-421.831,-162.907),(-421.393,-155.095),(-420.913,-152.926),
         (-419.691,-151.091),point(-4.377),point(-2.24),point(-.896)]
    stairs=[point(t) for t in (-.325,.025,1.,3.15,4.73,6.,8.,10.,12.3,14.,16.,19.2,23.5,MEET-2.)]
    link=[point(MEET-.895),point(MEET-.351),point(MEET)]
    top=[road.interpolate(station-t).coords[0] for t in (.31,.783,1.75,3.825,8.,12.,17.,21.,24.1,25.18)]
    side=[point(PAD-.319,t) for t in (-9.85,-8.,-6.,-4.,-2.,0.,1.8,3.2,5.4,7.89)]
    return [(RISE_KEYS[0],"原七食堂 · 经三段坡阶上育英路",1.13,low+stairs+link+top),
            (RISE_KEYS[1],"育英路 · 下坡阶回望原七食堂",1.163,(low+stairs+link+top)[::-1]),
            (RISE_KEYS[2],"东坡 · 上平台林下横径",1.16,side)]


def gaze(key,x,y,z,u,v,h,blend):
    t,r=local(x,y)
    if key==RISE_KEYS[2]:
        f=blend(r,-4.5,-.85)*blend(r,4.15,1.112)*.841
        tx,ty=point(5.334,0.)
        return u+f*(tx-u),v+f*(ty-v),h+f*(BASE+1.595-h)
    if -12.<t<MEET-4. and abs(r)<5.97:
        k=1. if key==RISE_KEYS[0] else -1.
        a=blend(t,-8.,0.)*blend(t,MEET-3.,MEET-9.)
        h-=a*(.365 if k>0 else .58)
        if k<0.:
            q=blend(t,5.,.6)*blend(t,-7.,-2.)*.696
            u+=(-430.86-u)*q
            v+=(-162.13-v)*q
            h+=(6.42-h)*q
    return u,v,h


def within(x,y):
    """Replace illustrative trees, lamps and cars inside the observed yards."""
    import seven_yard
    if seven_yard.within(x,y):return True
    if -479.3<x<-411.5 and -205.1<y<-101.9:return True
    if -414.<x<-385.7 and -195.<y<-122.:return True
    if -386.6<x<-374. and -164.13<y<-127. and -416.2<x+.65*(y+150.)<-382.69:return True
    return False


def windows():
    import laneway as l
    fitted=tuple(np.asarray(l.JUNCTION)+SHIFT)
    return {
        "sevenOver":("2-10","r",fitted,3686,737,1475,1475,691),
        "sevenBack":("2-10","r",l.JUNCTION,3686,737,1475,1475,691),
        "sevenStrip":("2-10","r",fitted,1741,0,822,1393,707),
        "sevenSteps":("2-17","d",b.air()[0],8704,614,6511,863,974),
        "sevenBend":("2-10","l",l.JUNCTION,1792,358,538,1434,729),
    }
