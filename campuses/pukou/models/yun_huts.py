"""Yun Lake drive court. Small roofs from views 2-17 and 3-05.

Construction below the tree tops and the use of the blue canopy are
inferred. Static vehicles have their own group for a clear inspection.
"""
from math import pi

import motor
import yun_lane as a


def window(p,x,w,z,h,n,*,sill=True,frost=False):
    with p.at(x,.0,z):
        p.box(0.,.079,.5*h,w-.021,.064,h-.019,"yun_frost" if frost else "yun_blue")
        for i in range(n+1):
            p.box(w*(i/n-.5),.023,h*.5,.042,.09,h,"yun_sash")
        for t in (0.,h-.302,h):
            p.box(0.,.028,t,w+.054,.105,.042,"yun_sash")
        if sill:p.box(0.,.0,-.047,w+.164,.358,.093,"yun_pale")


def booth(c,s):
    x,y,w,d=a.HUT
    floor=a.MARGIN+a.COURT+.114
    h=6.192-floor
    key=c.group("yunHut","云湖北 · 28 幢旁附房",ref="2-17 R · 2024 campus plan",
                xy=(x,y))
    p=c.part(key)
    q=c.part(key,"frame",1)
    l,r=.5*w-.239,.5*d-.263
    with p.at(x,y,floor),q.at(x,y,floor):
        p.box(.0,.0,-.321,w-.317,d-.356,.642,"yun_base")
        p.box(.0,.0,-.045,w-.287,d-.307,.09,"yun_cap")
        p.box(.0,.038,h*.5-.121,l*2.,2*r-.129,h-.216,"yun_room")
        # South side. One small window, a narrow door, and a wide bay
        # under the projecting hood. The rear wall is not visible.
        with p.at(.0,-r,.0),q.at(.0,-r,.0):
            p.box(.0,-.019,.174,2*l+.041,.123,.348,"tile_amber")
            window(q,-1.77,1.075,1.046,1.199,2,frost=True)
            window(q,1.52,2.524,.927,1.321,4,sill=False)
            p.box(1.499,-.019,.569,2.614,.188,.712,"yun_pale")
            p.box(1.499,-.071,.893,2.785,.314,.083,"yun_cap")
            p.box(-.522,.002,1.132,1.065,.147,2.264,"yun_well")
            p.box(-.522,-.076,1.122,.943,.033,2.209,"rail")
            p.box(-.522,-.104,1.517,.82,.029,1.233,"yun_deep")
            for t in (-.955,-.089):
                q.box(t,-.111,1.118,.044,.077,2.236,"yun_silver")
            q.box(-.229,-.14,1.178,.028,.052,.417,"yun_silver")
            p.box(.896,-.473,2.458,4.181,1.253,.156,"canopy_slip")
            q.box(.896,-1.095,2.486,4.237,.079,.104,"yun_rail")
            for t in (-.957,.123,1.391,2.661):
                q.box(t,.028,2.246,.072,.245,.378,"rail")
                q.tube((t,-.08,2.104),(t,-.864,2.382),.026,"rail",6)
            p.box(-.526,-.406,-.061,1.614,.863,.122,"stair")
        with q.at(l+.127,.0,.0,pi/2):
            window(q,.164,1.847,.945,1.315,3)
        for side in (-1,1):
            p.box(side*l,.0,.171,.049,2*r-.01,.342,"tile_amber")
        p.box(.0,.0,h-.188,w-.094,d-.122,.202,"weatherboard")
        p.box(.0,.0,h-.056,w,d,.112,"canopy_slip")
        p.box(.0,.0,h-.005,w-.271,d-.283,.014,"tar")
        for side in (-1,1):
            p.box(.0,side*(d-.073)/2,h+.026,w,.075,.101,"iron")
            p.box(side*(w-.073)/2,.0,h+.026,.074,d-.151,.101,"iron")
            q.tube((side*(l+.058),r-.066,-.151),
                   (side*(l+.058),r-.066,h-.117),.044,"rail",8)
    c.obstacle(key,x,y,w-.255,d-.268,floor-.71,h+.83)
    s.free(x,y,w,d)


def sheet(p,lo,hi,y0,y1,a0,a1,thickness,mat):
    """Slope along x. The z arguments are the two upper edges."""
    pts=[(lo,y0,a0),(hi,y0,a1),(hi,y1,a1),(lo,y1,a0)]
    p.add([(x,y,z-thickness) for x,y,z in pts]+pts,
          ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),mat)


def blue(c,s):
    x,y,w,d,h=a.BLUE
    bottom=a.MARGIN+a.COURT
    key=c.group("yunBlue","云湖北 · 26 幢东侧蓝棚","prop",
                "2-17 R · provisional height and interpretation",(x,y),"inferred")
    p=c.part(key)
    q=c.part(key,"frame",1)
    left,right=.5*w*(-1),.5*w
    high,low=h,h-.263
    with p.at(x,y),q.at(x,y):
        sheet(p,left,right,-d/2,d/2,high,low,.05,"service_blue")
        for i in range(44):
            t=d*(i/43.-.5)
            sheet(q,left,right,t-.022,t+.022,high+.037,low+.037,.046,"service_edge")
        for i in range(5):
            b=(d-1.061)*(i/4.-.5)
            sheet(p,left+.046,right-.089,b-.043,b+.043,high-.037,low-.031,.144,"rail")
            for v in (-1,1):
                u=v*(right-.344)
                z=h-.134-.263*u/w
                p.box(u,b,.5*(bottom+z)-.088,.113,.113,z-bottom+.107,"brushed")
                p.box(u,b,bottom+.019,.248,.235,.047,"rail")
                head=u-v*.577
                q.tube((u,b,z-.612),(head,b,h-.257-.263*head/w),.032,"rail",6)
                c.obstacle(key,x+u,y+b,.217,.229,bottom-.172,z-bottom+.172)
        for u in (left+.344,right-.344):
            p.box(u,0.,h-.233-.263*u/w,.083,d-.163,.108,"canopy_slip")
        # Blue folded fascia and a small rainwater pipe to the south.
        p.box(right+.043,0.,low-.058,.137,d+.066,.128,"service_edge")
        q.tube((right+.063,-d/2+.171,bottom-.15),(right+.063,-d/2+.171,low-.09),
               .057,"chrome",8)
        c.obstacle(key,x+right+.063,y-d/2+.171,.136,.136,bottom-.15,low-bottom+.15)
        for t in (-d/2,d/2):
            sheet(p,left,right,t-.028,t+.028,high+.021,low+.021,.182,"service_edge")
    s.free(x,y,w,d)


def outbuilding(c,s,back):
    x,y,w,d,z=a.REAR if back else a.STORE
    k,label=("yunFieldHouse","苗圃西侧附房") if back else ("yunStore","公寓西端附房")
    key=c.group(k,"云湖北 · "+label,ref="3-05 L · roof, walls provisional",
                xy=(x,y),confidence="inferred")
    p=c.part(key)
    q=c.part(key,"siding",1)
    # Shallow double pitch. Approximate frame and door spacing only.
    rot=-pi/2 if back else pi/2
    floor=2.913 if back else a.MARGIN+a.COURT+.096
    h=z-floor
    l=.5*d-.336
    r=.5*w-.359
    eave=h-.316
    with p.at(x,y,floor,rot),q.at(x,y,floor,rot):
        p.box(.0,.0,-.351,2*l+.086,2*r+.095,.702,"stone")
        p.box(.0,.0,.5*eave,2*l,2*r,eave,"clad")
        p.box(.0,.0,.109,2*l+.081,2*r+.074,.218,"slate")
        # The paired long edges are gutters. The roof pitches east
        # and west. Longitudinal seams run to the eaves.
        with p.at(.0,.0,.0,pi/2),q.at(.0,.0,.0,pi/2):
            for side in (-1.,1.):
                with p.at(.0,.0,.0,pi if side<0 else .0),q.at(.0,.0,.0,pi if side<0 else .0):
                    sheet(p,.0,w/2,-d/2,d/2,h,eave,.079,"pearl")
                    sheet(p,.0,r,-l,l,h-.056,eave-.018,.333,"clad")
                    n=round(d/.638)
                    for j in range(n+1):
                        t=(j/n-.5)*d
                        sheet(q,.0,w/2,t-.016,t+.016,h+.025,eave+.026,.043,"cap_cold")
                    p.box(w*.5,.0,eave-.057,.114,d+.08,.124,"chrome")
                    for v in (-1,1):
                        q.tube((r+.055,v*(l-.127),-.289),(r+.055,v*(l-.127),eave-.134),
                               .051,"brushed",8)
                        q.tube((r+.055,v*(l-.127),eave-.139),
                               (w*.5,v*(l-.127),eave-.089),.051,"brushed",8)
                        sheet(q,.0,w/2,v*d/2-.023,v*d/2+.023,h+.017,eave+.024,.162,"brushed")
            p.box(.0,.0,h,.216,d+.087,.085,"cap_cold")
        panels=7 if back else 6
        for side in (False,True):
            with q.at(.0,.0,.0,pi if side else .0):
                for j in range(panels+1):
                    q.box(2*l*(j/panels-.5),-r,.5*eave,.096,.125,eave,"brushed")
                for j in range(panels):
                    u=2*l*((j+.5)/panels-.5)
                    with q.at(u,-r-.125):
                        if not side and j in ((2,5) if back else (1,4)):
                            q.box(.0,.046,1.155,2.062,.198,2.31,"canopy_slip")
                            for i in range(16):
                                q.box(.0,-.063,.141+i*.136,1.978,.044,.121,"slate")
                            q.box(.0,-.114,.904,.316,.076,.045,"brushed")
                            q.box(.0,-.324,-.228,2.227,.812,.443,"concrete")
                        else:
                            window(q,.0,1.256,1.19,.876,3)
        for sign in (-1.,1.):
            for j in range(1,7):
                q.box(l*sign,2*r*(j/7.-.5),eave*.5,.074,.061,eave,"weatherbar")
    c.obstacle(key,x,y,2*r+.176,2*l+.082,floor-.702,h+.756)
    s.free(x,y,w,d)


def cars(c,s):
    key=c.group("yunCars","云湖北 · 院内车位示意","prop",
                "3-05 L · transient illustration",(a.TWIN_X,a.CROSS_Y),"illustration")
    poses=[]
    for i,j,colour in [(0,0,"car_gray"),(0,2,"white"),(2,0,"car_blue"),
                       (3,0,"brushed"),(3,1,"white"),(3,2,"car_gray"),
                       (1,0,"car_gray"),(4,1,"silver"),(5,0,"white"),
                       (6,1,"car_red"),(7,0,"chrome")]:
        x0,x1,side=a.BAYS[i]
        n=round((x1-x0)/6.33)
        x=x0+.291+(x1-x0-.582)*(j+.5)/n
        angle=(-pi/2 if side<0 else pi/2)-.00456
        poses.append((x,a.yn(x)+side*a.BAY_Y,angle,colour))
    motor.on_slope(c,key,s,poses,a.COURT,tall=[1,3,8])


def bicycles(c,s):
    from bike_street import bicycle
    x,y,w,d,_=a.BLUE
    key=c.group("yunCycles","云湖北 · 棚下自行车示意","prop",
                "Use unconfirmed · optional",(x,y),"illustration")
    templates=[]
    for i,colour in enumerate(("teal","silver","blue")):
        p=c.part(key,"bicycle_"+str(i),1)
        bicycle(p,colour,grade=0.)
        templates.append(p)
    rack=c.part(key,"racks")
    for j,(t,delta,k) in enumerate([(-4.594,.074,0),(-3.751,-.135,2),
                                    (-1.772,.028,1),(.979,.035,0),
                                    (3.478,-.049,1),(4.383,.136,2)]):
        angle=pi/2+delta
        u=x-.529+.036*(j%3)
        v=y+t
        z=s.z(u,v)+a.COURT
        c.instance(templates[k],u,v,z-.00223,angle)
        c.obstacle(key,u,v,.636,1.811,z-.041,1.197,angle)
        with rack.at(u,v,z,angle):
            for i in (-1,1):
                rack.tube((i*.063,.264,-.039),(i*.063,.641,.357),.018,"brushed",7)
                rack.tube((i*.063,.641,.357),(i*.063,.941,-.027),.018,"brushed",7)
            rack.box(.0,.866,.027,.36,.051,.062,"rail")


def build(c,s):
    booth(c,s)
    blue(c,s)
    outbuilding(c,s,False)
    outbuilding(c,s,True)
    cars(c,s)
    bicycles(c,s)
    for name,label,x,y,u,v,h,lens in [
            ("YunOffice","28 幢旁附房",-658.472,172.414,-662.266,181.027,4.647,31),
            ("YunRows","院内停车",-762.996,173.235,-693.616,173.124,7.62,30),
            ("YunCover","26 幢东侧",-657.412,143.508,-657.366,156.175,4.85,25),
            ("YunShade","蓝棚下向北",-657.076,150.344,-657.127,166.242,4.48,25),
            ("YunBike","棚内回望",-656.185,162.576,-657.683,158.977,3.885,22),
            ("YunTin","苗圃西侧",-788.615,236.404,-782.2,251.264,5.39,24),
            ("YunRoofline","由南排到苗圃",-691.56,118.76,-713.2,209.681,4.781,33)]:
        rise=40. if name=="YunRoofline" else 1.744
        c.camera(name,"云湖北 · "+label,(x,y,s.z(x,y)+rise),(u,v,h),lens)
