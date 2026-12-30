"""Working measurements of the paired porticoes at Xuefu Road. See gate_house_fit."""
import stations as s

# Half separation, roof front, breadth, depth and height, pillar pitch,
# front setback, top of fluting and ground floor above the gate datum.
HOUSE=(26.169088,-6.724240,12.110125,8.391084,5.627575,3.713757,.434427,3.896396,.201593)
X,Y,W,D,H,PITCH,SET,NECK,DECK=HOUSE
BACK=Y+D
C=(-.761667,-13.011861,.675766,-41.292876,.077976,.722699)
HISTORY=(-.793017,47.058388,1.742873,3.569443,7.007461,-.466757)


# C is inside the junction, with the cross road behind the paired roofs.
# Retain the remote way segments and ease onto a common local tangent.
CROSS_Y=-386.27
EAST_ROAD=((0.,CROSS_Y),(36.46,CROSS_Y),(95.,-389.023),
           (119.,-324.),(119.,-166.),(164.,-53.),(173.,23.))
WEST_ROAD=((-493.,-322.),(-493.,-388.),(-350.,-389.),(-249.,-390.),
           (-183.,-390.),(-103.,-388.139),(-56.276,-386.951),(-33.962,CROSS_Y),(0.,CROSS_Y))


def key(side):
    return "porterWest" if side<0 else "porterEast"


def station(pose):
    x,south,z,*angles=pose
    return (x,south-s.GATE,z+s.ENTRY,*angles)


def windows():
    # Front at A, both side faces at B. Rear cameras at C are independently
    # located from the towers. The archival lens is rounded to 924 pixels.
    a=station(s.A)
    b=station(s.B)
    c=station(C)
    return {
        "southRecord":("YXNDTP-08-073","f",station(HISTORY),1848,37,543,1774,786),
        "southGroup":("1-01","f",a,2432,144,797,2152,604),
        "southWest":("1-01","f",a,4864,480,1867,1110,523),
        "southEast":("1-01","f",a,4864,3490,1991,1110,523),
        "southCourtW":("1-12","l",b,2560,1922,912,638,560),
        "southCourtE":("1-12","r",b,2560,0,912,638,560),
        "southReverseW":("1-13","l",c,2240,996,644,956,676),
        "southReverseE":("1-13","b",c,2240,0,644,921,676),
        "southArch":("1-12","f",b,1702,179,358,1255,717),
        "southRailE":("1-12","r",b,2560,432,972,1096,566),
        "southRailW":("1-12","l",b,2560,1032,972,1096,566),
        "southParkingE":("1-01","r",a,1280,19,344,1214,548),
        "southParkingW":("1-01","l",a,1280,46,344,1214,548),
        "southRoad":("1-12","b",b,1280,0,250,1280,654),
        "xuefuSouth":("1-01","b",a,1165,0,183,1165,603),
        "xuefuEast":("1-12","r",b,2560,1024,1024,1536,512),
        "xuefuWest":("1-12","l",b,2560,0,1024,1536,512),
    }


def cameras(c):
    def at(x,y,z):return (x,s.GATE+y,s.ENTRY+z)
    for name,label,eye,target,f in [
        ("SouthPorch","西侧廊柱",(-18.45,-12.92,1.71),(-26.,-4.51,2.383),23.6),
        ("SouthLedge","东廊下入口", (17.82,-7.29,1.653),(26.308,-4.886,1.954),22.7),
        ("SouthCanopy","西廊下的檐口",(-29.44,-8.648,1.753),(-26.11,-5.66,3.232),20.),
        ("SouthCorner","东侧门房背面", (21.802,9.02,1.671),(26.198,1.241,2.449),21.4),
        ("SouthPiers","内侧向西",(-8.21,6.437,1.811),(-23.331,-.021,2.43),22.64),
        ("SouthOut","校内回望南一门",(-.023,23.672,1.765),(.06,.11,4.253),16.86),
        ("SouthWing","门楼与两翼",(-25.86,-36.71,20.631),(1.842,-1.276,2.691),24.87),
    ]:
        c.camera(name,"南一门 · "+label,at(*eye),at(*target),f)

    c.camera("GateInsideOrtho","南一门 · 双塔和门房内侧",at(0.,78.,6.344),at(0.,.0,6.344),ortho=75.)
    for side in (-1,1):
        stem="PorterW" if side<0 else "PorterE"
        label="南一门 · "+("西门房" if side<0 else "东门房")
        def offset(x,y,z):return at(side*X+x,Y+D*.5+y,z)
        for k,suffix,q,v in [("Front","南向",0.,-22.),("Back","北向",0.,22.),
                             ("Inside","靠门楼",-side*22.,0.),("Outer","外侧",side*22.,0.)]:
            c.camera(stem+k,label+suffix,offset(q,v,2.742),offset(0.,0.,2.742),
                     ortho=14.69 if q==0 else 12.488)


# Both inboard bays show a paved lip at A and a sloping edge at B.
# The ramp extends under the forecourt and deck. Their visible intersection
# is shorter by 0.1256 m and 0.020 m, respectively.
RAMP=1.412
RAMP_BOTTOM=(-1.710,.086)
RAMP_TOP=(-.083,DECK+.001)
PAD=(W*.5+.047,-.103,D+.113)
KEYS=("GateWestPorch","GateEastPorch","GateReturn")


def grade(v):
    a,h=RAMP_BOTTOM
    b,k=RAMP_TOP
    return h+(k-h)*(v-a)/(b-a)


def guide():
    return dict(base=[X,s.GATE+Y,s.ENTRY,DECK],pad=list(PAD),
                ramp=[PITCH,RAMP,*RAMP_BOTTOM,*RAMP_TOP])


def level(x,y,base):
    u=abs(x)-X
    v=y-(s.GATE+Y)
    w,a,b=PAD
    if abs(u)<=w and a<=v<=b:return s.ENTRY+DECK
    if abs(u+PITCH)<=RAMP and RAMP_BOTTOM[0]<=v<a:
        return s.ENTRY+max(.095,grade(v))
    if abs(x)<=33.2 and -405.5<=y<=-382.5:return s.ENTRY+.095
    if abs(x)<=38 and -438.5<=y<-391.:return s.ENTRY+.071
    return base


def walks():
    out=[]
    # Come in through the inboard bay and leave one step below the outer
    # bay. The offices inside the glass screens are closed to the route.
    for sign,name,side in ((-1,KEYS[0],"西"),(1,KEYS[1],"东")):
        path=[(-9.83,-9.),(-7.6,-6.52),(-4.34,-4.17),(-3.792,-3.239),
              (-3.728,-2.22),(-3.719,-.82),(-3.658,.561),(-3.431,1.262),
              (-2.824,1.566),(-1.64,1.579),(.211,1.589),(2.412,1.591),
              (3.193,1.45),(3.63,.85),(3.724,-.34),(3.721,-1.441),
              (3.422,-2.662),(2.412,-3.42),(.017,-4.19),(-3.671,-4.49),
              (-7.425,-4.52)]
        xyz=[(sign*(X+u),s.GATE+Y+v) for u,v in path]
        out.append((name,"南一门 · "+side+"侧坡道和柱廊",1.083,xyz))
    out.append((KEYS[2],"南一门 · 翠坪路穿过中央大道至东环路",1.413,
                [(-37.,-386.143),(-26.1,-386.209),(-16.1,-386.276),
                 (-12.57,-385.914),(-9.314,-384.269),(-7.395,-380.81),
                 (-4.337,-377.521),(-.21,-376.503),(3.969,-377.601),
                 (6.632,-380.548),(8.92,-384.13),(12.11,-385.932),
                 (16.961,-386.167),(22.596,-386.213),(32.01,-386.238),
                 (38.,-386.319)]))
    return out
