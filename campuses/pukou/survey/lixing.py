"""Lixing Hall. Optical estimates, not construction drawings.

Local x along the front to the east, local y inward. Local z uses
the campus datum. The first tuple uses the survey camera convention
(x, -y, z, heading, pitch, roll). Refit with lixing_fit.py.
"""
from math import cos,sin,radians

EYE=(-411.67097820,-56.62122435,5.18103865,.84142226,.17004338,-.05194313)
BUILDING=(-422.26176837,68.74209359,-.33410651,6.11415809,.65767872,9.37870486,
          14.75101446,15.18159763,23.88544974,40.17089629,30.50073100,32.63248112,
          22.10575032,24.71717316,18.16379790,10.24950080,12.28800412,9.98361950,
          7.97785580,14.50359674,.91295253)
STAIRS=(3.71089703,6.12976258,12.32675475,-5.74158003,.33167217,.15640926,
        24.33456332,-5.52788862,.34523454,.16868654,-.11421223,.30488718,
        .16545026,5.29109536,-.19273279,-13.35854547,.37683763,.33623819,
        .16283012,-12.78040238,.16627713,12.37718609)
X,Y,YAW,BAY,PIER,BEAM,LOW,SIGN=BUILDING[:8]
REAR,LENGTH,WIDTH,RETURN,EDGE,EAST,HIGH=BUILDING[8:15]
SKY_X,SKY_Y,SKY_W,SKY_D,SKY_Z,PEAK=BUILDING[15:]
BASE,LEFT,RIGHT,FOOT,GO,RISE,END,TOE,RUN,UP=STAIRS[:10]
FIRST,TREAD,LIFT,UPPER,X0,Y0,DX,DY,DZ,Y1,LAST,LIMIT=STAIRS[10:]
ANGLE=radians(YAW)
C,S=cos(ANGLE),sin(ANGLE)
MAIN=BASE+9*RISE
SMALL=BASE+9*UP
DOOR=UPPER+3*LIFT
WEST=BASE+3*LAST
LOWER=BASE-10*DZ
CENTRE=BAY*1.5+PIER*.5


def world(x,y,z=None):
    xy=X+C*x-S*y,Y+S*x+C*y
    return xy if z is None else (*xy,z)


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)

# Horizontal extents with weaker image constraints. The old dorm ring
# used a path now under the taller wing. Keep both existing junctions.
TERRACE=26.644
LOW_EAST=26.937
# 3-01_b resolves the lawn edge best. The former value -21.737
# extended the terrace into the grass. See palm_fit.EDGE.
LOW_Y=-19.691
LOW_X=X0+9*DX
RAMP=8.816
SIDE=20.319
HEAD=FOOT+8*GO
E_HEAD=TOE+8*RUN
SEAM=X0-3*DX
BRINK=28.694
WEST_END=-6.373
WEST_Y=LOW_Y
INNER=3.651
VESTIBULE=3.283
RING=[(-380.,100.),(-384.083,96.31),(-385.904,89.47),(-386.21,72.17),
      (-386.37,61.91),(-386.983,47.234),(-388.871,39.141),
      (-389.638,28.68),(-389.739,15.04),(-389.853,6.483),(-390.523,-5.843),(-395.601,-15.32),(-397.,-22.193)]
BACK=[(-487.31,131.392),(-468.413,129.147),(-454.729,127.315),
      (-439.196,125.671),(-432.316,124.961),(-428.112,124.384),
      (-424.177,123.238),(-421.012,121.449),(-417.116,118.161),(-414.416,116.531),
      (-411.721,115.724),
      (-400.753,114.821),(-393.184,112.367),(-386.074,107.881),(-380.,100.)]
LINKS={"器材区南步道":(-1,-401.899),"运动馆西侧":(0,-423.104)}


def crossing(x):
    import numpy as np
    return x,float(np.interp(x,*zip(*BACK)))


def junctions():
    import shapely as sh
    return sh.union_all([sh.LineString([crossing(x),(x-.087,crossing(x)[1]+7.)]).buffer(2.04)
                         for _,x in LINKS.values()]+[sh.Point(q).buffer(5.34) for q in (BACK[0],BACK[-1])])


def approach(s):
    """Estimated downhill grade from the 11th block to the training mat.

    Use the northern edge of 3-11_b and the notch on 3_d. The old
    road ran directly across the new pad and bank break lines.
    """
    import numpy as np
    k=(s.xx>=-508.)&(s.xx<=-367.)&(s.yy>=85.)&(s.yy<=146.)
    x,y=s.xx[k],s.yy[k]
    centre=np.interp(x,*zip(*BACK))
    dz=np.abs(y-centre)
    def soft(q):
        q=np.clip(q,0.,1.)
        return q*q*(3.-2.*q)
    target=np.interp(x,[-492.,-482.,-472.,-453.,-435.,-425.,-420.,-414.,-400.,-385.,-380.],
                     [4.675,4.536,4.126,2.394,.487,-.473,-.756,-.82,-.82,-.812,-.812])
    # Shoulder, then short planted retaining banks. Do not lower the
    # foundation or raise the fixed first southern basketball court.
    blend=soft((13.2-dz)/7.6)*soft((x+506.)/13.)*soft((-x-369.)/11.)
    blend*=np.maximum(soft((139.9-y)/6.),soft((x+429.)/6.))
    blend*=np.maximum(soft((x+432.)/4.),soft((y-114.1)/4.9))
    blend=np.maximum(blend,soft((x+432.)/4.)*soft((-x-405.)/8.)*soft((y-107.1)/4.9))
    blend=np.maximum(blend,soft((x+440.)/6.)*soft((-x-405.)/8.)*soft((y-112.)/7.)*soft((136.-y)/8.))
    if s.step==8:
        blend=np.maximum(blend,soft((x+481.)/9.)*soft((-x-418.)/6.)*soft((y-112.)/8.)*soft((136.-y)/8.))
        blend=np.maximum(blend,soft((x+410.)/10.)*soft((-x-369.)/7.)*soft((y-96.)/8.)*soft((128.-y)/8.))
    s.zz[k]+=blend*(target-s.zz[k])
    # Long eastern return down to the playing fields. Flatten the
    # junction before meeting the bend towards the library.
    k=(s.xx>=-405.)&(s.xx<=-368.)&(s.yy>=14.)&(s.yy<=119.)
    x,y=s.xx[k],s.yy[k]
    axis=np.interp(y,*np.array(RING)[::-1,::-1].T)
    fall=np.interp(y,[14.,33.,48.,58.,63.,68.,92.,96.,100.],
                      [2.31,2.12,1.973,2.022,2.037,1.813,-.612,-.808,-.812])
    ratio=soft((12.28-np.abs(x-axis))/5.62)*soft((y-14.)/16.)*soft((119.-y)/8.)
    if s.step==8:
        outer=(x==-376.)&(y>=24.)&(y<=88.)
        ratio[outer]=1.
        fall[outer]+=np.interp(y[outer],[24.,32.,40.,48.,56.,64.],[.606,1.65,1.81,1.806,1.086,.0])
        ratio[(x==-392.)&(y>=96.)]=1.
    s.zz[k]+=ratio*(fall-s.zz[k])


def grade(s):
    """Cut the old hill away under the steps. The ground is an underlay.
    The terraces supply their own paved decks and enclosing walls.
    Keep the steep retaining bank between the 8th block and the road.
    """
    import numpy as np
    mask=(s.xx>-437.)&(s.xx<-376.5)&(s.yy>-9.)&(s.yy<120.)
    u,v=local(s.xx[mask],s.yy[mask])
    def soft(t):
        q=np.clip(t,0.,1.)
        return q*q*(3.-2.*q)
    w=soft((u+13.85)/6.18)*soft((45.-u)/5.08)*soft((v+76.)/15.)*soft((49.-v)/6.)
    # A shallow underlay along the east access, dropping to the sports
    # level to the north. Retain some grade under the grass to the south.
    east=np.interp(v,[-74.,-53.,-23.,-18.,-10.,3.,29.,39.,48.],
                      [2.763,2.28,1.98,1.988,2.156,2.75,1.458,.327,-.78])
    south=np.interp(v,[-74.,-56.,-47.,-32.,-23.,-21.,-15.,-12.,-7.,-1.,11.,38.,48.],
                       [3.08,2.36,2.286,2.043,1.99,1.771,1.63,1.95,3.298,3.48,3.742,2.372,-.81])
    h=south+(east-south)*soft((u-23.)/10.)
    # Feet of the mitred steps and the entrance from the lawn.
    box=soft((u+5.85)/7.)*soft((31.-u)/4.3)*soft((v+28.)/7.)*soft((-7.-v)/5.)
    h+=box*(1.674-h)
    west=np.interp(v,[-66.,-34.,-29.,-24.,-16.,-8.,7.,19.,33.,47.],
                      [3.17,3.498,3.926,4.034,4.031,4.221,4.812,4.682,4.691,3.63])
    h+=soft((-u+.746)/5.76)*(west-h)
    # The east branch passes under a high outer edge of the balcony.
    # Keep the wall of 8 well seated on its own bank.
    q=s.zz[mask]
    s.zz[mask]=q+w*(h-q)
    approach(s)

# Exterior path stations, including the shared corner and the shorter
# upper flight into the entrance. The dark sloping band is steep. Direct
# both public traversals to the steps on its flanks.
def walks():
    approach=[(7.084,-21.026),(7.08,-18.12),(7.084,-16.242),
              (7.083,-13.383),(7.184,-12.748),(8.624,-10.769),
              (9.368,-8.878),(9.43,-7.096),(9.472,-5.73),
              (9.488,-2.742),(9.49,-1.152),(9.504,.812),(9.508,2.418)]
    west=[(7.094,-18.613),(4.748,-18.613),(2.883,-18.618),
          (.037,-18.633),(-1.706,-18.63),(-4.962,-18.617)]
    other=[(22.213,.931),(22.191,-2.738),(22.191,-5.767),
           (22.185,-8.66),(22.183,-13.253),(22.18,-17.803),(22.18,-20.753)]
    arcade=[(22.256,-9.119),(22.229,-5.711),(22.222,-2.582),
            (21.781,-1.699),(20.589,-1.291),(15.422,-1.269),(10.228,-1.244),
            (7.346,-1.252),(5.039,-1.384),(3.761,-1.384),(3.236,-1.061)]
    deck=[(key,name,speed,[world(*p) for p in pts]) for key,name,speed,pts in (
        ("LixingWalk","力行馆 · 草坪经台地到门厅",.866,approach),
        ("LixingWest","力行馆 · 转角西上宿舍路",.823,west),
        ("LixingDown","力行馆 · 从东廊回望草坪",.829,other),
        ("LixingArcade","力行馆 · 花池后横穿连廊",.938,arcade))]
    # The western cut, two forks and the long descent are part of a
    # single road. Look around the corner before turning into the ring.
    loop=[(-480.881,130.636),*BACK[1:-1],(-382.327,103.019),
          (-381.897,100.652),(-382.169,98.418),*RING[1:6],(-388.784,39.532)]
    mat=[(-423.283,143.218),(-423.147,133.474),(-423.122,126.236),
         (-422.801,124.192),(-421.819,122.393),*BACK[7:11],
         (-406.17,115.216),(-403.921,115.49),(-402.566,116.671),
         (-401.981,118.243),(-401.884,121.587),(-401.891,124.136)]
    return deck+[("LixingLoop","十一舍北坡经力行馆后墙至八舍",1.342,loop),
                 ("LixingMat","从运动馆西侧转入器材区",1.226,mat)]


def platform(u,v):
    """Two adjacent landings. Match the diagonal used in terrace.loft."""
    if u<SEAM or u>BRINK or v<FIRST-3.2 or v>.0:return
    def cap(q):return min(1.,max(0.,q))
    h=MAIN+(UPPER-MAIN)*cap((v-HEAD)/(FIRST-HEAD))
    g=SMALL+(UPPER-SMALL)*cap((v-E_HEAD)/(-E_HEAD))
    if v<(HEAD if u<=RIGHT else E_HEAD):return
    if u<=RIGHT:return h
    if u>=SIDE:return g
    k=(u-RIGHT)/(SIDE-RIGHT)
    if v>FIRST:
        h0=UPPER
        g0=SMALL+(UPPER-SMALL)*(FIRST-E_HEAD)/(-E_HEAD)
        t=(v-FIRST)/(-FIRST)
    else:
        h0=MAIN+(UPPER-MAIN)*(E_HEAD-HEAD)/(FIRST-HEAD)
        g0=SMALL
        t=(v-E_HEAD)/(FIRST-E_HEAD)
    if k<t:return h+(g-h-(g0-h0)*(1.-t))*k/max(t,1.e-9)
    return h0+(g0-h0)*k+g-g0


def height(u,v):
    def clip(x):
        return max(0.,min(1.,x))
    def steps(x,d,n):
        return sum(clip(.5+(x-i*d)/.138) for i in range(n))
    if WEST_Y<=v<=Y1 and WEST_END<=u<=X0:
        return BASE+LAST*steps(X0-DX-u,DX,3)-DZ*steps(min(Y0-v,(u-X0)*DY/DX),DY,1)
    if Y1<v<=FOOT and X0-3*DX<=u<=X0:return BASE
    if not (X0-.032<=u<=TERRACE and LOW_Y<=v<=INNER+.163):return
    if v<Y0+.085 and u>X0:
        if RAMP<u<LIMIT:return BASE-DZ*10*clip((Y0-v)/(10*DY))
        k=min((Y0-v)/DY,(u-X0)/DX)
        return BASE-DZ*steps(k*DY,DY,10)
    if LEFT<=u<=RIGHT and v>=FOOT-.1:
        if v<FOOT+8*GO+.084:return BASE+RISE*steps(v-FOOT,GO,9)
        road=MAIN+(UPPER-MAIN)*clip((v-FOOT-8*GO)/(FIRST-FOOT-8*GO))
        return road+LIFT*steps(v-FIRST,TREAD,3)
    if SIDE<=u<=END and v>=TOE-.1:
        if v<TOE+8*RUN+.084:return BASE+UP*steps(v-TOE,RUN,9)
        return SMALL+(UPPER-SMALL)*clip((v-TOE-8*RUN)/(-TOE-8*RUN))
    deck=platform(u,v)
    if deck is not None:return deck
    if v>=0:return UPPER
    return BASE


def gaze(key,x,y,z,u,v,h,d,blend):
    _,q=local(x,y)
    if key=="LixingWalk":
        # The pediment clears the porch canopy on the terrace. Settle
        # on the glass doors during the last few metres under the beam.
        turn=blend(q,-18.,-11.)*blend(q,-3.54,-9.48)
        a,b,c=world(CENTRE,0.,12.136)
        front=blend(q,-4.5,-.5)
        return (u+turn*(a-u),v+turn*(b-v),h+turn*(c-h)+front*(DOOR+1.57-h))
    if key=="LixingDown":return u,v,h+.11
    if key=="LixingArcade":
        end=blend(local(x,y)[0],6.32,3.31)
        left,right,up=world(3.693,3.028,UPPER+1.604)
        return u+end*(left-u),v+end*(right-v),h+.069+end*(up-h-.069)
    return u,v,h-.035


def guide():
    """One copy of the measured dimensions for the offline viewer."""
    return dict(origin=(X,Y,ANGLE),stairs=STAIRS,lawn=(TERRACE,LOW_EAST,LOW_Y,LOW_X,RAMP),
                stops=(SIDE,WEST_END,WEST_Y,INNER,VESTIBULE,BRINK),
                bays=(BAY,PIER,WIDTH))
