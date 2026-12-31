"""Ten student residences, pedestrian approaches and Jinling Avenue.

See survey/residence.py for the shared street frame. Old OSM ways anchor
the district only. The winter and summer estimates refer to roof corners,
not the centre of the cadastral footprint.
"""
from math import pi,sin,cos,radians
import dining as g
import residence as r
import east_grid as agrid
from residence_wings import wing,place
from end_wing import endhouse
import end_house
from round_halls import lobby
from masonry import SchoolWalls

WAYS=(89782181,89782151,89782136,89782133,89782179,89782155,89782175,
      89782169,89782159,89782171)
KEY="jinling"
NORTH,SOUTH=173.5,-162.5


def houses(c,site):
    for i,way in enumerate(WAYS,16):
        src=f"w{way} · 2024 guide · VR 2-03, 2-06, 2-17, 3-02, 3-04, 2-20"
        if i<=21:
            src+=" · east stair from 2-11 / 2-12 / 3-10" if i in (18,19,21) else " · rear transferred"
        if i==19:src+=" · 2026-09 visit · common rooms schematic"
        if i in (16,17,19,22):src+=" · entrance transferred"
        if i==25:
            x,y,w,d,*_=end_house.ROOF
            src+=" · 3-05 / 3-11 · south roof and paired window grid · west door assumed"
            centre=g.world(x-.5*w,y+d*.5)
        else:
            x,y,h,t,cap,w,d=r.wing(i)
            centre=g.world(x+t*(w-r.TIP)*.5,y)
        key=c.group(f"home{i:02}","学生公寓 · "+str(i)+" 幢",ref=src,xy=centre,
                    confidence="estimate" if i!=25 else "provisional")
        if i==25:endhouse(c,key,site)
        else:
            kit=wing(c,key,i,site)
            if i in r.PAIRS:lobby(c,key,i,kit,site)
    c.group(KEY,"金陵大道 · 公寓前场与庭院","prop","VR 3-04_d, 3-02, 2-03, 2-06, 2-20",
            g.world(agrid.AXIS,6.2),"estimate")
    street(c,site)
    backyards(c,site)
    from avenue_plants import belt
    belt(c,SchoolWalls(c,KEY),site)


def drain(p):
    # 3-04_d, two small covers per gully, each with a central bar.
    # The supports extend below the paving but the bars stay flush.
    p.box(0.,0.,-.047,.456,.644,.092,"seam")
    p.box(0.,0.,.0005,.398,.578,.002,"shadowline")
    for x in (-.195,0.,.195):p.box(x,0.,.002,.024,.591,.003,"rail")
    for i in range(-3,4):p.box(0.,i*.093,.0025,.392,.028,.003,"rail")


def bays(q,x,sign,a,b,depth):
    px=x+sign*depth
    q.box(px,(a+b)*.5,.006,.116,b-a+.051,.007,"paint")
    for j,y in enumerate((a,b)):
        q.box(x+sign*depth*.5,y,.006,depth+.062,.108,.008,"paint")
        q.box(px-sign*1.064,y+(1 if not j else -1)*.481,.008,.062,.817,.01,"paint")
    yy=a+1.05 if sign==1 else b-.97
    with q.at(x+sign*depth*.54,yy,.011,0. if sign==1 else pi):
        q.box(0.,0.,0.,.069,.574,.008,"paint")
        q.panel([(-.177,-.114,.006),(.0,-.492,.006),(.177,-.114,.006)],"paint")
    n=max(1,round((b-a)/5.85))
    for j in range(1,n):
        q.box(px-sign*.522,a+(b-a)*j/n,.006,.986,.083,.009,"paint")


def speed_table(p):
    # Seen on the 2-06 floor face just north of the dining entrance.
    # Rounded 39 mm profile, alternating rubber pads. Height illustrative.
    from dining_apron import slope
    count=24
    x0=-36.279
    span=11.724/count
    for j in range(count):
        u=x0+j*span
        shade="yellow" if j%2 else "rubber"
        for k in range(4):
            y=26.962+k*.102
            low,high=[.008+.031*sin(t*pi*.25) for t in (k,k+1)]
            slope(p,u+.003,u+span-.003,y,y+.102,-.024,-.024,low,high,shade)
        for i in (-1,1):p.cyl(u+span*.5+i*.124,27.166,.037,.024,.004,"brushed",6)


def street(c,site):
    w,e=r.VERGE_W,r.VERGE_E
    kit=SchoolWalls(c,KEY)
    with place(c,KEY,"avenue",0.,0.) as p,place(c,KEY,"inlets",0.,0.,detail=1) as q:
        low,high=-35.648+g.DY,35.302+g.DY
        for a,b,x in ((SOUTH,low,e),(low,high,g.STREET_JOIN),(high,NORTH,e)):
            p.block(w,x,a,b,-.219,0.,"concrete")
        for j in range(1,4):
            x=w+j*(e-w)*.25
            q.box(x,.5*(NORTH+SOUTH),.001,.026,NORTH-SOUTH,.006,"seam")
        for j in range(-46,7):
            y=137.168+j*6.454
            if not SOUTH<y<NORTH:continue
            right=g.STREET_JOIN if low<y<high else e
            q.box(.5*(w+right),y,.001,right-w,.024,.006,"weatherbar")
        for sign,x in ((1,w),(-1,e)):
            pair=agrid.GRATES[:2] if sign==1 else agrid.GRATES[2:]
            for j in range(-14,3):
                for u,v in pair:
                    y=v+j*21.49
                    if not SOUTH+.41<y<NORTH-.41 or low-.87<y<high+.87:continue
                    kit.repeat(p,"road_drain",(u,y,.001,0.),drain,detail=0)
            for index in range(6):
                if sign==1 and index<3:continue
                # On the northern crossing the four ends in 3-04_d
                # are visible. The concrete ramps continue past them.
                lo,hi=r.verge_plot(index,-sign)
                a,b=lo+.16,hi-.16
                if index==4:b=117.937 if sign==1 else 120.849
                if index==5:a=137.379 if sign==1 else 135.848
                bays(q,x,sign,a,b,2.748 if sign==1 else 2.545)
        for t in (2.004,-27.017):
            kit.repeat(p,"road_drain",(g.STREET_JOIN-.278,t,.001,0.),drain,detail=0)
        for y0,y1 in ((-50.66,-20.26),(-11.221,5.644),(9.448,26.16),(28.418,45.571)):
            bays(q,w,1,y0,y1,2.959)
        speed_table(q)
        for j in range(3):
            q.box(agrid.AXIS,163.041+j*.52,.004,10.113,.198,.012,"paint")
    if site:site.free(*g.world(-36.15,5.5),16.103,336.074,g.ANGLE)


def backyards(c,site):
    from ribbons import cover
    from back_lane import axis
    approaches=c.part(KEY,"rear_approaches")
    with place(c,KEY,"rear_lanes",0.,0.) as p,place(c,KEY,"courtyard_fences",0.,0.,detail=1) as q:
        for i in r.PAIRS:
            _,x,y,s,*_=r.layout(i)
            back=-136.23 if s>0 else 61.6
            # The guide and 3-04 show a planted yard, not a drive-through
            # between the staircases. Retain two narrow maintenance strips.
            at=x-s*8.12
            a,b=sorted((back,at))
            for t in (-1,1):
                if s<0 and site is not None:
                    line=axis([(a,y+t*10.79),(back+.084,y+t*10.79)])
                    cover(site,approaches,line.buffer(1.479*.5,cap_style="flat"),"light_walk",.067)
                else:p.box((a+b)*.5,y+t*10.79,-.063,b-a,1.479,.083,"light_walk")
            for j in range(6):
                u=x-s*(29.986+4.021*j)
                for t in (-1,1):
                    q.cyl(u,y+t*8.617,-.103,.037,2.58,"court_net",7)
                    q.box(u,y+t*8.617,2.402,.074,1.181,.087,"court_net")
                    if j:
                        for dy in (-.46,.46):
                            q.box(u+s*2.01,y+t*8.617+dy,2.426,4.041,.026,.025,"rail")
            for j in range(9):
                low=y-12.234+j*2.721
                if j==4:continue
                def delta(v):
                    if s>0 or site is None:return 0.
                    return site.z(*g.world(back,v))-g.Z+.089
                q.box(back,low,1.005+delta(low),.079,.078,2.324,"court_net")
                start,end=delta(low),delta(low+2.721)
                for z in (.278,1.383,1.943):
                    if s>0:q.box(back,low+1.36,z,.071,2.726,.06,"court_net")
                    else:q.tube((back,low,z+start),(back,low+2.721,z+end),.037,"court_net",6)
                for k in range(1,14):
                    v=low+.194*k
                    q.box(back,v,.992+start+(end-start)*k/14,.029,.032,2.041,"court_net")
            for t in (-1,1):
                c.obstacle(KEY, *g.world(back,y+t*6.795),.119,10.926,g.Z-.113,2.311,g.ANGLE)
            if s>0 or site is None:p.box(back-s*1.531,y,-.075,2.971,24.723,.109,"concrete")
            if site:
                ax,ay,*_=r.survey_portal(i)
                u,v=sorted((back,ax-s*8.12))
                site.free(*g.world((u+v)*.5,ay),v-u,24.491,g.ANGLE)


def cameras(c):
    import rear_lane
    rear_lane.cameras(c)
    # Standalone fixed views, distinct from the measured VR cube rotations.
    # The framed orthos exclude the neighboring wings and movable plantings.
    for key,title,a,b,lens in (
        ("Homes","金陵大道 · 南区向北",(-36.3,-167.,17.23),(-36.,79.,3.46),36.),
        ("HomesSouth","金陵大道 · 北区向南",(-36.,154.18,13.384),(-36.,-56.,4.12),38.),
        ("JinlingEye","金陵大道 · 雪松与公寓",(-38.32,134.19,1.66),(-35.,91.2,2.51),28.79),
        ("JinlingCross","食堂北望宿舍",(-35.61,2.84,3.81),(-29.89,73.61,9.67),25.26),
        ("JinNotice","金陵大道 · 树下的公告栏，内容示意",(-36.625,-1.113,1.66),(-44.15,-.474,2.24),26.14),
        ("JinSouth","金陵大道 · 食堂向南",(-31.072,-1.611,1.66),(-30.91,-38.57,4.63),19.57),
        ("JinNorth","金陵大道 · 路灯与停车带",(-31.123,-1.653,1.66),(-30.33,36.21,4.71),19.38),
        ("JinGrove","金陵大道 · 食堂前场与绿岛",(-47.823,-48.116,44.239),(-24.112,6.82,1.36),19.32),
        ("Dorm","金陵大道 · 23 与 24 幢",(-39.362,128.744,12.19),(-76.94,128.5,10.139),17.97),
        ("DormEast","金陵大道 · 20 与 21 幢",(-36.096,128.161,9.612),(-.268,127.899,9.626),19.55),
        ("Dorm19","学生公寓 · 19 幢",(-35.271,84.348,6.31),(1.21,78.29,8.707),19.11),
        ("DormBack","公寓后巷 · 20 至 21 幢", (64.018,137.34,14.577),(29.15,129.08,8.737),18.34),
        ("Dorm16","公寓南院 · 楼端",(-12.359,-153.394,15.128),(-3.62,-150.612,10.791),17.),
        ("Dorm17","学生公寓 · 17 幢",(-18.71,-88.061,9.918),(-2.785,-109.321,11.86),20.71),
        ("Dorm18","学生公寓 · 18 幢",(-23.734,-45.9,15.512),(-.603,-63.199,11.128),19.11),
        ("Dorm22","学生公寓 · 22 幢",(-54.76,44.236,9.94),(-74.881,61.713,11.771),19.31),
        ("Dorm24","学生公寓 · 24 幢",(-55.022,132.628,11.713),(-70.051,149.793,12.311),20.77),
        ("DormRidge","公寓南院 · 双坡顶",(41.77,-108.36,62.785),(15.81,-95.33,9.373),24.),
        ("DormSide","公寓内院 · 23 幢",( -94.84,134.183,11.33),(-82.15,116.66,11.627),22.),
        ("DormGable","公寓 · 弧形楼梯与阳台",(-54.612,118.127,12.923),(-70.76,111.11,14.52),26.7),
        ("DormRear","公寓 · 23 与 24 幢院内",(-113.72,126.145,8.418),(-87.8,128.03,5.331),21.1),
        ("Dorm25","学生公寓 · 25 幢南面",(-56.011,165.324,10.066),(-78.791,189.18,12.726),20.6),
        ("Dorm25Rear","学生公寓 · 25 幢背面推定",(-103.042,220.34,14.184),(-92.616,205.3,10.668),18.43),
        ("DormAir","公寓楼群与第十五食堂",(-122.18,-189.13,138.85),(-28.,16.62,6.299),21.837)):
        c.camera(key,title,g.world(*a),g.world(*b),lens)
    for key,title,i,eye,aim,lens in (
        ("RoundWest","西圆厅 · 九级弧梯",23,(24.381,.12,1.68),(1.296,0.,4.501),23.9),
        ("RoundEast","东圆厅 · 六级弧梯",20,(21.904,-1.833,1.869),(2.028,.27,3.511),23.6),
        ("RoundSteps","西圆厅 · 石阶与花池",23,(13.549,2.112,2.148),(5.861,.539,2.886),18.348),
        ("RoundPorch","东圆厅 · 弧形门廊",20,(7.496,.033,3.211),(1.634,-.47,2.871),18.61),
        ("RoundReturn","西圆厅 · 门内回望推定",23,(-2.314,-.744,3.86),(5.533,.075,3.205),19.61),
        ("RoundLobby","19 幢 · 公共过厅推定",19,(2.359,-.089,3.212),(-3.838,-.324,3.118),16.441),
        ("RoundStudy","19 幢 · 自习室位置与陈设推定",19,(-3.19,2.929,3.208),(-3.721,7.68,2.902),16.8),
        ("RoundLaundry","19 幢 · 洗衣房位置与陈设推定",19,(-3.874,-3.48,3.042),(-2.5,-7.55,2.966),16.5),
        ("RoundCycles","西侧停车带 · 示意",23,(13.083,7.537,2.113),(3.62,9.535,1.911),24.)):
        c.camera(key,title,g.world(*r.centre(i,*eye)),g.world(*r.centre(i,*aim)),lens)
    # The lowest curved stair extends beyond the wing by almost 8 m.
    pos=(-88.01,118.97,14.948)
    for key,title,eye,w in (
        ("DormOrtho","公寓 23 幢 · 临街东面及门厅",(54.,pos[1],pos[2]),61.63),
        ("DormRearOrtho","公寓 23 幢 · 背面推定",(-203.,pos[1],pos[2]),61.63),
        ("DormNorthOrtho","公寓 23 幢 · 北面",(pos[0],223.,pos[2]),78.71),
        ("DormSouthOrtho","公寓 23 幢 · 南面",(pos[0],-12.,pos[2]),78.71)):
        c.camera(key,title,g.world(*eye),g.world(*pos),ortho=w)
    a,b,w,d,*_=end_house.ROOF
    a-=w*.5+1.461
    b+=d*.5
    centre=g.world(a,b,11.719)
    for name,title,dx,dy,width in (("","南",0.,-82.,77.16),("N","北",0.,82.,77.16),
                                   ("W","西",-62.,0.,48.84),("E","东",62.,0.,48.84)):
        c.camera("Dorm25"+name+"Ortho","公寓 25 幢 · "+title+"面",
                 g.world(a+dx,b+dy,11.719),centre,ortho=width)
