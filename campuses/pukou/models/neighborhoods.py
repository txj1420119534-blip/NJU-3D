"""Campus precincts west of the teaching spine. Dimensions from the guide
and mapped footprints, storeys and circulation reconstructed from photographs.
"""
from math import cos, sin, pi, tau, radians
from blocks import wing, pitch_roof
from details import canopy, sign, handrail, stairs, glass_wall

# The four northwestern buildings are located and numbered from the
# 2024 map alone. 29 and 27 lie west of 28 and 26, respectively.
RESIDENCE = (
    # no., x, y, width, depth, floors, source way, absolute plinth
    (1,-237,-58,38,11,5,89782125,2.54), (2,-282,-78,48,13,5,89782180,2.54),
    (3,-280,-37,43,13,5,89782145,2.54), (4,-359,-110,42,14,5,89782153,2.54),
    (5,-357,-79,42,11,5,89782172,2.54), (6,-348,-44,64,15,5,89782154,2.54),
    (7,-323,6,68,15,5,89782148,2.54), (8,-346,47,67,14,5,89782142,3.53),
    (9,-455,38,43,12,5,89782147,3.73), (10,-454,72,45,14,5,89782156,3.53),
    (11,-453,108,45,14,5,89782134,3.63),
    (12,-379,-295,53,16,6,89782166,2.16), (13,-452,-296,59,18,6,89782178,2.16),
    (14,-452,-252,59,18,6,89782150,2.16), (15,-451,-215,59,18,6,89782187,2.16),
    (27,-738,166,48,11,5,0,2.92), (26,-676,166,48,11,5,0,2.92),
    (29,-738,202,48,11,5,0,2.92), (28,-676,202,48,11,5,0,2.92),
)


def dorms(c,s):
    keys={}
    for i,x,y,w,d,n,mapped,z in RESIDENCE:
        origin="w"+str(mapped) if mapped else "2024 guide · approximate location"
        key=c.group(f"home{i:02}","学生公寓 · "+str(i)+" 幢",ref=origin,xy=(x,y),
                    confidence="estimate" if mapped else "provisional")
        keys[i]=key
        height=3.13 if n==6 else 3.22
        style="dorm" if 12<=i<=15 else "neutral"
        a=.094 if i==7 else -.059 if i==8 else 0
        wing(c,key,x,y,z,w,d,n,style,h=height,mat="porcelain" if i>=12 else "wall",
             bay=3.65,roof="flat",sides=(0,2),angle=a)
        p=c.part(key,"stairwell")
        for side in (-1,1):
            with p.at(x,y,z,a),p.at(w*.5*side,0,0,side*pi/2):
                p.box(0,-.2,height*n/2,4.2,.6,height*n+.39,"sand")
                for k in range(n):
                    p.wall(0,-.525,.9+height*k,2.08,1.51,"pane2")
                    for t in (-1,1):p.wall(t*(d*.42),-.082,1.4+height*k,1.17,1.6,"pane3")
                if side==(1 if x<-650 else -1):
                    offset=d*.374
                    p.box(offset,-.3,10.87,1.71,.69,1.71,"tile")
                    sign(p,str(i),offset,-.69,10.85,.831,"white",spacing=.62)
        if i<=11:
            with p.at(x,y,z,a):
                for j in range(max(1,round(w/22))):
                    u=((j+.5)/max(1,round(w/22))-.5)*w
                    p.box(u,-d/2-.43,n*height/2,3.2,1.16,n*height+.86,"stone")
                    for k in range(n):p.wall(u,-d/2-1.03,k*height+1.33,1.97,1.48,"pane1")
                for j in range(round(w/11)):
                    p.box(-w/2+5+j*11,d*.29,height*n+1.31,2.19,.94,1.14,"metal")
        s.free(x,y,w+6,d+3,a)
    from jinling import houses
    houses(c,s)
    for x in (-426,-479):
        p=c.part(keys[14],"skybridge")
        p.box(x,-254,6.66,4.23,89,.41,"pale")
        for y in (-235,-275):
            for b in (-1,1):
                handrail(p,(x+2*b,y-11),(x+2*b,y+11),6.88)
            p.box(x,y,4.42,1.37,2,4.16,"stone")
    s.road("公寓西口",[(-772,145),(-771,184),(-647,184)],4.7,"service")
    s.hard(-442,-232,61,7)
    s.hard(-449,-273,61,11)
    s.road("西生活区",[(-407,-250),(-402,-269),(-402,-284)],3.7,"walk")


def food(c,s):
    from refectory import refectory
    refectory(c,s)
    # Older dining and commercial blocks use approximate footprints. No current tenant inferred.
    key=c.group("diningOld","原七食堂地段 · 生活服务",ref="w89782127 · VR 2-18 · 2024 guide",xy=(-446,-139),confidence="historical")
    wing(c,key,-448,-124,4.28,39,24,2,"office",h=4.6,mat="sand")
    p=c.part(key,"drum")
    p.cyl(-444,-151,3.13,17.85,10.59,"wall",36)
    p.cyl(-444,-151,13.68,18.5,.72,"stone",36)
    p.cyl(-444,-151,14.4,17.98,.12,"slate",36)
    for j in range(-13,14):
        a=j*tau/36
        with p.at(-444+17.88*sin(a),-151-17.88*cos(a),4.14,a):
            p.wall(0,-.02,2.18,2.58,2.73,"pane2")
            p.wall(0,-.02,6.83,2.58,2.33,"pane3")
            p.box(1.53,-.08,4.69,.26,.27,9.16,"cool")
    for a in (-1,1):
        p.box(-444+a*13.05,-165,8.86,.5,3.69,9.17,"stone")
    p.box(-444,-166.81,10.79,39,5.1,6.31,"wall")
    p.box(-444,-166.85,13.83,39.2,5.34,.32,"terra")
    for j in range(15):p.wall(-462+2.57*j,-169.41,10.9,2.17,3.38,"pane3")
    for j in range(7):p.box(-462+6*j,-168.74,5.49,.41,.43,4.75,"wall")
    c.obstacle(key,-444,-151,34,35,3.13,11.24)
    s.hard(-445,-178,41,13)
    key=c.group("twin","双亭园 · 服务区",ref="w89782149 · VR 3-06",xy=(-310,-159))
    wing(c,key,-318,-148,1.93,51,14,2,"office",mat="pale",angle=-.05)
    wing(c,key,-291,-161,1.93,43,13,2,"neutral",mat="pale")
    wing(c,key,-301,-179,1.93,14,27,2,"office",mat="pale")
    wing(c,key,-313,-158,1.93,24,8,1,"office",mat="pale",lift=3.58,h=3.83)
    portal=c.part(key,"portal")
    stairs(portal,-313,-167,1.91,13.09,6,.39,.147)
    portal.box(-313,-162.64,2.19,13.74,4.13,1.18,"stair")
    stairs(portal,-313,-160.52,2.78,9.14,8,.37,.148,base=1.61)
    for a in (-1,1):
        portal.box(-313+a*5.95,-159.01,4.13,1.27,6.25,6.58,"porcelain")
    portal.box(-313,-162.16,6.06,10.9,.56,1.77,"pale")
    sign(portal,"双亭园",-313,-162.53,6.15,.91,"brass",spacing=1.68,serif=True)
    s.free(-313,-166,22,19)
    for x in (-336,-324):
        p=c.part(key,"pavilions")
        for i in range(6):p.cyl(x+3.7*cos(i*pi/3),-163+3.7*sin(i*pi/3),1.12,.24,4.64,"wall",8)
        p.frustum(x,-163,5.54,4.94,.16,2.16,"slate",6)
    s.hard(-319,-166,52,26)
    s.road("双亭园支路",[(-313,-174),(-310,-196),(-284,-191),(-245,-161)],3.2,"walk",False)


def clinic(c,s):
    key=c.group("clinic","南京大学医院 · 浦口分院",ref="w89782144",xy=(-598,82))
    wing(c,key,-598,93,2.8,42,14,3,"office",mat="pale",h=3.7)
    wing(c,key,-611,75,2.8,14,23,3,"office",mat="pale",h=3.7)
    wing(c,key,-597,65,2.8,38,11,2,"office",mat="pale",h=3.7)
    p=c.part(key,"entry")
    p.box(-621,85,6.5,6,9.5,.41,"wall")
    p.box(-619,84.7,12.35,.26,3.84,.91,"red")
    p.box(-619,84.7,12.35,.24,.91,3.84,"red")
    s.hard(-632,87,23,32)
    key=c.group("bagua","八角楼",ref="w89782183 · 2024 guide",xy=(-442,-17))
    for i in range(4):
        a=pi/4+i*pi/2
        wing(c,key,-442+21.37*cos(a),-17+21.37*sin(a),3.23,28.71,15.21,4,"office",
             mat="sand",h=3.63,angle=a,roof="tile")
    p=c.part(key,"hub")
    p.cyl(-442,-17,1.37,12.54,16.11,"porcelain",8)
    p.frustum(-442,-17,17.46,13.76,4.11,3.56,"terra",8)
    p.cyl(-442,-17,20.99,4.6,.4,"rust",8)
    for i in range(4):
        a=i*pi/2
        with p.at(-442+11.72*sin(a),-17-11.72*cos(a),3.22,a):
            glass_wall(p,0,-.91,.35,6.2,12.49,5,4,"reflect")
            canopy(p,0,-2.3,3.49,8.67,4)
    s.free(-442,-17,64,66)
    c.obstacle(key,-442,-17,23,23,3.18,14.2)
    s.road("八角楼东侧",[(-421,-17),(-393,-17)],4.41,"walk")
    key=c.group("services","西侧实训与后勤区",ref="w89782129 · 2024 guide",xy=(-714,-230),confidence="provisional")
    wing(c,key,-680,-155,2.4,33,17,2,"simple",roof="dark")
    for x in (-725,-685):wing(c,key,x,-239,2.02,16,46,4,"neutral",mat="sand",roof="tile")
    for y in (-199,-270):wing(c,key,-707,y,2.02,66,13,3,"neutral",mat="sand",roof="tile")
    wing(c,key,-706,-301,2.02,70,19,2,"science",mat="wall",roof="dark")
    s.hard(-708,-239,68,53)
    s.road("后勤支路",[(-766,-199),(-765,-315),(-663,-315)],4.62)


def atelier(c,s):
    from artcourt import precinct
    precinct(c,s)
    key=c.group("nursery","实训大棚",ref="w593198425",xy=(-453,-350))
    p=c.part(key,"hotbeds")
    for j in range(6):
        x=-480+j*10.86
        p.box(x,-350,1.12,10.61,30.11,3.48,"frost")
        pitch_roof(p,p,x,-350,2.89,10.84,30.47,1.79,"sky_glass")
        for k in range(12):
            y=-365+2.69*k
            for i in (-1,1):
                p.tube((x+i*5.39,y,2.9),(x,y,4.7),.08,"metal",5)
                p.box(x+i*5.32,y,1.21,.085,.12,3.39,"metal")
    c.obstacle(key,-453,-350,66,31,-.3,5.1)
    s.hard(-453,-371,67,7)


def neighborhoods(c,s):
    dorms(c,s)
    food(c,s)
    clinic(c,s)
    atelier(c,s)
