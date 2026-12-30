"""West dormitory slope. Campus-space estimates from upper_fit.py."""

# Convention x, -y, z, heading, pitch, roll.
AIR=(-389.38134967,62.06097379,75.67060596,-15.13024266,.12821227,.30302151)
WEST=(-292.53862366,-128.03136080,119.66506740,-11.17315658,.30508331,-.52517514)
DRIVE=(-389.63370170,25.59965428,3.86791412,-83.54148439,-2.67348367,-1.33695814)

# Four asymmetrical branches. Local u points north along the front,
# v west through the open passage. All heights use campus datum.
X,Y=-415.71,-22.43
KEY="bagua"
CAP=12.803
ROOF=12.293
SOFFIT=6.913
SILL=8.837
HEAD=11.032
FLOOR=3.731
RISE=.166
STEP=.345
BASE=FLOOR-4*RISE
TOE=-3.619
HALF=5.983
# Oblique outer corners, counterclockwise, starting at the SE return.
OUTLINE=((-19.257,-2.774),(-14.747,1.736),(-13.796,1.736),(-12.06,0.),
         (12.112,0.),(13.968,1.856),(15.236,1.856),(20.118,-3.026),
         (32.092,8.948),(18.665,22.375),(40.214,43.924),(28.257,55.881),
         (24.109,51.733),(22.128,53.714),(6.284,37.87),(6.284,32.18),
         (-5.821,32.18),(-5.821,37.773),(-21.125,53.077),(-34.602,39.6),
         (-18.122,23.12),(-31.637,9.606))
COURT=((-4.213,7.962),(4.051,7.962),(8.446,12.357),(6.284,14.519),
       (6.284,25.12),(-5.821,25.12),(-5.821,14.813),(-7.815,12.93),(-5.586,10.701))
BLUE=(OUTLINE[-1],OUTLINE[0],(-5.743,10.74),OUTLINE[-2])
# Keep the inner court and the rear court separate. They are one
# storey apart and no continuous accessible lift is evidenced.
PIER=.581
INNER=3.863
OUTER=INNER+PIER
EDGE=7.991
FOOT=6.247
TREAD=.337
FLIGHT=17
LIFT=.168
WIDTH=3.638
LAND=FOOT+(FLIGHT-1)*TREAD
UP=FLOOR+FLIGHT*LIFT
RETURN=LAND+1.845
BACK=7.285
TOWER=(-2.811,3.233,25.12,32.18,19.947)


def world(u,v,z=None):
    pt=X-v,Y+u
    return pt if z is None else (*pt,z)


def local(x,y):
    return y-Y,X-x


def grade(s):
    """Infer the bank under the one-storey service wings in 2-17."""
    import numpy as np
    u,v=local(s.xx,s.yy)
    def factor(a):
        t=np.clip(a,0.,1.)
        return t*t*(3.-2.*t)
    # Keep all changes west of the dormitory entrances. Do not move
    # the north terrace or the approved road bends.
    west=factor((v+33.61)/8.4)*factor((74.08-v)/9.76)
    sides=factor((52.2-u)/10.4)*factor((u+46.9)/10.97)
    e=BASE-.087-.51*factor((-v-8.7)/15.85)
    z=e+(BACK-.092-e)*factor((v-26.08)/7.72)
    s.zz+=west*sides*(z-s.zz)


def guide():
    return dict(origin=[X,Y],outline=OUTLINE,court=COURT,blue=BLUE,
                name="原八食堂 · 创业园（全景时期）",air=AIR,west=WEST,drive=DRIVE,
                tower=TOWER,cap=CAP,grade=BASE,service=BACK,porch=FLOOR,
                entry=[4,STEP,RISE,TOE,HALF],flight=[FLIGHT,TREAD,LIFT,FOOT,WIDTH,LAND,RETURN],
                turn=[9.152,7,.153,7.961,3.664],ramp=[-9.653,-8.31,-3.948,.014],
                notice="VR 3-06, 3-12, 3-13, 2-17 optical estimates. Shop interiors and back gates are inferred.")

# Preserve a clear forecourt at the intersection. Keep it the same
# shape in the curb cut and the paved area.
APRON=((-17.908,-2.36),(-16.23,-17.271),(-12.084,-22.538),
       (-6.582,-25.65),(.193,-27.73),(5.869,-28.906),
       (13.626,-26.682),(16.723,-21.443),(17.073,-13.514),
       (18.113,-10.276),(23.491,-4.131),(19.61,.663),(-16.288,.455))


def intersection():
    from shapely.geometry import Polygon
    return Polygon([world(*p) for p in APRON]).buffer(.34)


def service(x,y):
    """Return local (u, v) from the inset corner along the NW wall."""
    u,v=OUTLINE[9]
    return u+(x-y)*.7071067811865476,v+(x+y)*.7071067811865476

# The two paths are independent. Neither continues through a closed
# doorway or assumes a connection from the court to the loading yard.
def walks():
    lobby=[(-.563,-19.883),(-.418,-15.381),(-.121,-8.67),(.001,-4.83),
           (.001,-2.07),(.008,1.29),(.011,4.627),(.014,7.36),
           (.007,10.424),(-.012,11.374),(-.217,12.095),(-.795,12.422),
           (-1.796,12.474),(-2.399,12.199),(-2.673,11.613),
           (-2.721,10.353),(-2.738,9.543),(-2.731,8.789)]
    cut=[(2.928,-8.031),(2.817,-4.388),(2.774,-1.68),(2.645,1.186),
         (2.583,4.196),(2.65,7.67),(2.602,10.951),(2.596,13.895),
         (2.63,16.292),(2.201,18.641),(1.071,19.977),(-.52,20.09),
         (-1.917,19.233),(-2.622,17.873),(-2.673,15.04),(-2.62,13.2),
         (-2.662,10.41),(-2.743,6.811),(-2.842,3.927),(-2.881,.295),
         (-2.822,-3.891),(-2.851,-5.513),(-3.311,-7.401),(-4.781,-9.705)]
    return [(name,label,speed,[world(*point) for point in pts]) for name,label,speed,pts in (
        ("EighthUp","原八食堂 · 从东广场经内梯登上层",.857,lobby),
        ("EighthYard","原八食堂 · 穿过门廊绕院返回广场",1.037,cut))]


def height(name,x,y,road):
    from math import floor
    u,v=local(x,y)
    if v<TOE:return road+.014
    if v<TOE+3*STEP:return BASE+RISE*(1+floor((v-TOE)/STEP))
    if name=="EighthUp":
        if u<-WIDTH*.5:
            if v<LAND:return UP+min(7,1+floor(7*(LAND-v)/(LAND-9.152)))*.153
            return UP
        if v>=FOOT-.019:return FLOOR+min(FLIGHT,1+floor((v-FOOT+.019)/TREAD))*LIFT
    return FLOOR


def gaze(name,x,y,z,u,v,h,d,blend):
    from math import cos,sin
    m,n=local(x,y)
    if name=="EighthYard":
        q=blend(n,12.,18.)
        # Pause the tilt as we pass beneath the side gallery.
        if d>54.:
            a=blend(d,54.7,61.)
            yaw=-.36-1.846*a
            return x+3.72*cos(yaw),y+3.72*sin(yaw),z+.471*a
        return u,v,z-.103+.231*blend(n,5.1,.7)+1.192*q
    if n<-4.:
        return u,v,z+.031+.499*blend(n,-6.,-18.)
    if n<FOOT and m>-1.:
        return u,v,z+.125+.553*blend(n,1.,FOOT)
    if m<-1.58:
        pan=blend(n,11.84,8.94)
        return x+3.*cos(2.211*pan),y+3.*sin(2.211*pan),z+.282-.809*pan
    return u,v,z+.322+.485*blend(n,12.,8.51)
