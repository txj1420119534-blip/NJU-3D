"""Shops on both sides of the narrow raised court above Yuying Road."""
from math import atan2,hypot,pi
from random import Random
from shapely import Polygon
from library import conditioner
from shuang_market import frontage,metal,band
from service_yard import flat,service_door
from details import handrail
from ribbons import cover
import backcourt as b
import laneway as l
import arcade as a

K="westmarket"
F=a.FLOOR
E=a.E
T=a.END


def block(c,q,r,z,h,w=.148):
    x,y=q
    u,v=r
    c.obstacle(K,(x+u)*.5,(y+v)*.5,hypot(u-x,v-y),w,z,h,atan2(v-y,u-x))


def stairs(c,s):
    p=c.part(K,"treads")
    q=c.part(K,"railings",1)
    platform=c.part(K,"platform")
    raised=Polygon(a.TERRACE)
    platform.prism(raised,4.73,F-.077,"weatherboard")
    platform.prism(raised,F-.077,F,"flag_hint")
    s.reserve.append(raised.buffer(1.613))
    # The lower pavement is continuous with the asphalt. The deck has
    # a real notch, so the stairs are open to the sky all the way up.
    apron=Polygon([(-358.185,-128.84),(-344.683,-126.573),(-340.28,-125.958),
                   (-344.22,-133.99),(-356.42,-135.07)])
    cover(s,platform,apron,"aggregate",.111)
    s.reserve.append(apron.buffer(.631))
    with p.at(a.X,a.Y,0.,a.A),q.at(a.X,a.Y,0.,a.A):
        for i in range(a.N-1):
            u=(i+.5)*a.STEP
            h=F-(i+1)*a.RISE
            p.box(u,0.,(4.839+h-.048)*.5,a.STEP,a.WIDTH,h-4.839-.048,"stair")
            p.box(u+.007,0.,h-.024,a.STEP+.014,a.WIDTH,.048,"flamed_granite")
            q.box(u+.13,0.,h+.001,.008,a.WIDTH-.046,.002,"joint")
            p.box(u,E+.078,(4.82+h)*.5+.071,a.STEP,.16,h-4.82+.142,"weatherboard")
            p.box(u,E+.078,h+.146,a.STEP,.177,.03,"sand")
        # Keep the top surface flush and the nosing behind the guard.
        p.box(.01,0.,F-.023,.023,a.WIDTH,.046,"flamed_granite")
        v=E+.038
        for i in range(5):
            x=i*T/4
            h=F-i*(a.N-1)*a.RISE/4
            q.cyl(x,v,h-a.RISE-.026,.035,.994+a.RISE,"metal",10)
        for dz,d in ((.413,.018),(.681,.018),(.968,.041)):
            q.tube((0.,v,F+dz),(T,v,F+dz-a.RISE*(a.N-1)),d,"brushed",10)
        block(c,a.at(0,v),a.at(T,v),a.GROUND-.014,3.051,.093)
        q.girder((0,E+.09),(-2.614,E+.186),F-.162,F+.041,.203,"stone")
        handrail(q,(0.,E+.043),(-2.614,E+.137),F,.966,1.214,"brushed")
        block(c,a.at(.0,E+.043),a.at(-2.614,E+.137),5.532,2.969)
    u,v,w=a.TERRACE[1:4]
    # Along the platform rather than across the walking line.
    for start,end in ((u,v),(v,w)):
        handrail(q,start,end,F,.926,1.215,"brushed")
        block(c,start,end,5.112,3.348)
    block(c,*a.TERRACE[-2:],5.313,2.183)
    for y in [-134.97,-137.933,-140.892]:
        platform.box(-349.701,y,F+.0007,9.771,.012,.0014,"joint")
    for x in (-353.081,-349.97,-346.85):
        platform.box(x,-138.866,F+.0008,.012,10.477,.0016,"joint")

def parcel(c,s,body):
    s.reserve.append(body.buffer(1.051))
    points=list(body.exterior.coords)
    for u,v in zip(points,points[1:]):block(c,u,v,3.117,8.314,.142)


def buildings(c,s):
    p=c.part(K,"street_wing")
    points=[l.shop(u,d) for u,d in ((0,0),(l.W,0),(l.W,l.D),(l.PINK[0],l.D),
                                    (l.PINK[0],9.94),(0.,9.94))]
    body=Polygon(points)
    parcel(c,s,body)
    flat(p,body,l.Z,"membrane","stone",.421,.173)
    south=Polygon([points[-1],points[-2],(-359.144,-152.483),l.shop(4.82,17.392)])
    parcel(c,s,south)
    flat(p,south,12.088,"membrane","tile_dark",.728)
    x,y,w,d,h=l.STALL
    stall=Polygon([(x,y),(x+w,y),(x+w,y-d),(x-1.581,y-d),(x-1.581,y-2.329),(x,y-2.329)])
    parcel(c,s,stall)
    c.part(K,"red_annex").prism(stall,4.273,h-.117,"sand")


def build(c,s):
    c.group(K,"育英路 · 临街小院","bld","VR 2 / 2-08 / 2-10 / 2-17",(-352.281,-138.512))
    stairs(c,s)
    buildings(c,s)
    rear(c,s)
    boards(c,s)
    fronts(c,s)
    red_stall(c,s)
    lane(c,s)
    sheet_roof(c)
    c.camera("TwinOuter","育英路 · 店前外梯",(*a.at(7.771,.991),6.989),
             (*a.at(-1.393,-.093),8.081),23.169)
    c.camera("TwinBalcony","育英路 · 平台俯看",(*a.at(-1.733,-.039),F+1.66),
             (*a.at(4.312,-.114),6.79),18.18)
    c.camera("TwinSquare","育英路 · 西店小院",(-353.59,-141.104,F+1.65),
             (-343.611,-135.824,8.993),21.84)
    c.camera("TwinNews","育英路 · 告示橱窗",(-360.411,-127.53,7.899),
             (-369.581,-134.001,8.211),24.755)
    c.camera("TwinCorner","育英路 · 内街接角",(-346.129,-133.633,F+1.66),
             (-357.03,-141.252,9.174),24.51)
    c.camera("TwinTerrace","育英路 · 西店屋面",(-365.471,-112.623,29.85),
             (-352.624,-139.292,7.361),26.171)
    c.camera("TwinAlley","育英路 · 侧巷",(-334.542,-126.895,6.84),
             (-334.703,-141.103,8.376),20.24)
    c.camera("TwinAnnex","育英路 · 西铺后窗",(-364.642,-158.495,8.292),
             (-364.016,-152.833,9.387),16.741)
    c.camera("TwinRearPad","育英路 · 后窗与院地",(-364.642,-159.143,8.329),
             (-364.016,-152.833,8.944),16.741)
    c.camera("TwinPorch","育英路 · 沿街北面",(-368.34,-119.782,9.218),
             (-365.816,-135.682,8.522),22.638)

def boards(c,s):
    """Four masonry planters with two-legged bronze display cases."""
    from arbor import spray
    g=Random(31149)
    p=c.part(K,"front_paving")
    trim=c.part(K,"bill_cases",1)
    sprig=c.part(K,"bed_green",1)
    for j in range(4):
        for i in range(3):
            spray(sprig,g,(0.,0.,.037*j),j*1.54+i*2.094,2,i,.172)
    edge=[-1.035,3.47,7.849,12.217,16.612]
    with p.at(l.X,l.Y,0.,l.ANG):
        for i,(x0,x1) in enumerate(zip(edge,edge[1:])):
            w=x1-x0
            x=(x0+x1)*.5
            y=4.473+.047*i
            top=s.z(*l.shop(x,-3.678))+.334
            # The slabs step down towards the east. Keep the outer lip
            # just proud of each slab and the road visible beyond it.
            quads=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
            ends=[(x0,.056),(x1,.056),(x1,y),(x0,y)]
            p.add([(u,v,h-(u-x)*.021) for h in (top-1.024,top) for u,v in ends],
                  quads,("flag_grey","aggregate","flag_dusk","aggregate")[i])
            p.box(x,1.171,top-.08,w-.012,2.344,.754,"brown_granite")
            for k in range(10):
                t=x0+(k+.5)*w/10
                p.box(t,2.354,top-.047,w/10-.009,.077,.674,
                      ("terrace_rose","terrace_sand","terrace_tan","brown_granite")[(k*7+i)%4])
                p.box(t,2.289,top+.321,w/10-.008,.289,.065,"porphyry_face")
            p.box(x,1.027,top+.317,w-.119,2.068,.053,"peat")
            for k in range(18):
                t=x0+(.6+k)*w/18
                c.instance(sprig,*l.shop(t,-g.uniform(.95,2.038)),top+.349,
                           g.uniform(-pi,pi),g.uniform(.68,1.04))
            with trim.at(*l.shop(x+.127,-1.785),top+.325,pi+l.ANG):
                for j in (-1,1):
                    trim.box(j*1.227,.05,.753,.077,.091,1.53,"bronze")
                trim.box(0,.0,1.053,2.816,.166,1.437,"bronze")
                trim.box(0.,-.093,1.054,2.678,.029,1.31,"shadowline")
                trim.box(0,.014,1.822,3.084,.524,.113,"brass")
                trim.box(0,.011,1.91,3.02,.477,.081,"wheat")
                for j in (-1,1):
                    trim.box(j*1.404,-.027,1.054,.063,.227,1.463,"brass")
                    trim.box(0.,-.101,1.055+j*.691,2.79,.043,.047,"brass")
                # Neutral graphic blocks, no scans, faces or shop listings.
                for j in range(3):
                    u=(j-1)*.868
                    sheet=("ivory","ash2","paper","flag_light")[(j+i)%4]
                    trim.wall(u,-.112,1.031,.841,1.128,sheet)
                    hue=("teal","red","blue","tile_amber")[i]
                    trim.wall(u,-.116,1.487,.752,.099,hue)
                    trim.wall(u-.097,-.116,1.248,.513,.262,"seat" if j==1 else hue)
                    for k in range(6):
                        trim.wall(u-.032,-.116,1.014-k*.082,.62+.081*((k+j)%2),.021,"fawn")
            block(c,l.shop(x0,0.),l.shop(x1,0.),top-.25,2.491,4.827)
        for x in (3.026,8.217,12.884,17.331):
            p.box(x,.054,8.872,.176,.171,3.944,"stone")
            p.cyl(x+.156,.099,5.965,.043,5.21,"chrome",8)
        for x in (1.541,5.673,10.481,14.933,18.216):
            with p.at(x,.0,0.,pi):
                metal(p,0.,-.009,8.481,1.61 if x>18. else 2.42,1.376,3,False)

def rear(c,s):
    # The three windows face a recessed paved patch. Two stacks between
    # them split the roof edge into sections visible from across the road.
    p=c.part(K,"south_wall")
    x0,y0=l.shop(4.82,17.392)
    with p.at(x0,y0,0.,l.ANG):
        for u in (1.742,4.978,8.236):
            metal(p,u,-.019,8.335,1.282,1.894,3,False)
            for h in (8.337,8.811,9.283,9.757,10.231):
                p.box(u,-.143,h,1.264,.032,.024,"metal")
        for i in (3.384,6.612):
            for du in (-.098,.098):
                p.cyl(i+du,-.083,6.724,.066,4.681,"ash2",9)
                p.cyl(i+du,-.083,6.47,.066,.267,"ash2",9)
                p.tube((i+du,-.083,6.484),(i+du,-.247,6.354),.069,"ash2",9)
                for h in (7.496,9.117,10.876):
                    p.cyl(i+du,-.083,h,.071,.064,"bracket",10)
            p.box(i-.364,-.124,9.172,.304,.258,.369,"silver")
            p.tube((i-.32,-.141,9.251),(i-.124,-.141,9.436),.023,"iron",7)
            p.box(i,3.503,11.601,.124,6.999,.674,"bracket")
            p.box(i,3.503,11.963,.138,6.999,.051,"tile_dark")
        p.box(0.,3.601,11.651,.143,7.159,.571,"bracket")
        p.box(.021,3.603,11.977,.169,7.259,.083,"tile_dark")
    edge=l.shop(0,9.94)
    length=hypot(x0-edge[0],y0-edge[1])
    with p.at(*edge,0.,atan2(y0-edge[1],x0-edge[0])):
        metal(p,length*.257,-.014,8.914,1.217,1.31,2,False)
        conditioner(p,length*.422,-.242,8.683)
        p.cyl(length-.416,-.102,6.416,.056,4.902,"silver",9)
    # Keep all raised paving and the two short returns clear of the bend.
    from verge import axis
    polygon=Polygon([(x0-.32,y0+.39),(-358.981,-152.031),(-358.981,-158.36),
                     (-361.721,-161.268),(-365.31,-158.794),(-371.27,-154.48)])
    polygon=polygon.difference(axis().buffer(3.511))
    cover(s,p,polygon,"aggregate",.128)
    s.reserve.append(polygon.buffer(.303))
    # Pink folded metal over the roof, central line of fixing heads.
    top=l.PINK[2]
    with p.at(l.X,l.Y,0.,l.ANG):
        w=l.PINK[0]
        p.box(w*.5,-7.604,11.394,w-.17,4.562,.81,"pale")
        p.box(w*.5,-7.616,top+.028,w,4.695,.102,"blush")
        for i in range(73):
            p.box((i+.5)*w/73,-7.613,top+.094,.022,4.691,.034,"pink_granite")
        for d in (5.262,9.967):
            p.box(w*.5,-d,top+.091,w,.086,.092,"pearl")
        p.box(8.939,-5.355,top+.119,1.257,1.263,.04,"paper")
        for i in (14.73,16.002,17.301):
            p.girder((i,-.568),(i-.823,-2.047),10.977,11.052,.047,"iron")
            p.cyl(i,-.586,10.848,.031,.591,"iron",8)
        p.tube((14.641,-.593,11.412),(17.461,-.593,11.412),.029,"iron",8)
        p.box(11.417,-5.068,10.922,1.816,.224,.212,"stone")

def fronts(c,s):
    p=c.part(K,"windowed_ends")
    # The AC units stand off the wall on the raised terrace.
    with p.at(*l.shop(l.W,0.),0.,pi*.5+l.ANG):
        metal(p,-2.52,-.018,8.516,1.422,1.487,2,False)
        p.box(-3.074,-.071,10.778,6.17,.164,.94,"ivory")
        for x in (-.917,-2.003,-3.474):conditioner(p,x,-.309,F+.108)
        p.cyl(-.173,-.108,F,.056,3.762,"silver",10)
        p.cyl(-4.846,-.109,F,.042,3.762,"brushed",8)
        p.box(-4.582,-.022,9.285,.661,.071,.213,"teal")
        p.box(-4.581,-.064,9.284,.551,.021,.041,"white")
        p.box(-5.614,-.391,10.776,.938,.789,1.044,"tile_amber")
        p.tube((-5.619,-.779,10.761),(-5.619,-.805,10.761),.306,"paper",22)
        p.box(-5.617,-.812,10.749,.331,.015,.074,"ink")
    with p.at(*l.shop(l.PINK[0],0.),0.,l.ANG+pi*.5):
        frontage(p,-8.071,-.096,F+.012,2.938,2.343)
        band(p,-8.021,-.081,10.793,3.735,.356,1.398,"ash2","silver")
    # Back of the terrace. This shopfront and the annex below it
    # must remain together when individual building files are opened.
    p=c.part("twin","upper_shops")
    angle=atan2(.972,25.494)
    with p.at(-355.12,-145.164,0.,pi+angle):
        for i in range(4):
            x=-1.399-i*2.812
            frontage(p,x,-.012,F+.051,2.607,2.271)
            band(p,x,-.104,10.454,2.801,.249,.813,
                 ("blue","tile_amber","door_ochre","teal")[i],"white_tile")
            p.box(x,-.334,F+.017,2.727,.821,.094,"stone")
        metal(p,1.138,-.071,F+.771,1.454,1.174,2,False)

def sloped(p,x0,x1,y0,y1,z0,z1,depth,mat):
    """Folded sheet or wedge with its high end on the left."""
    corners=[(x0,y0,z0),(x1,y0,z1),(x1,y1,z1),(x0,y1,z0)]
    points=[(x,y,z-d) for d in (depth,0.) for x,y,z in corners]
    p.add(points,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                  (2,3,7,6),(3,0,4,7)],mat)


def billboard(p,u,v,z,w,h,hue,words):
    """Generic category labels, never tenant names or a present-day inventory."""
    from details import sign
    band(p,u,v,z,w,.261,h,hue,"ash2")
    ink="ivory" if hue not in ("paper","white","pale") else "teal"
    size=min(h*.642,w/(len(words)*1.25+1.531))
    with p.at(u,v-.141,z):
        sign(p,words,0,0,0,size,ink,spacing=1.22,thick=.021)
        for d in (-1,1):
            p.box(d*w*.416,-.012,0.,w*.093,.032,.032,ink)
            p.box(d*w*.426,-.012,-.088,w*.072,.032,.019,ink)


def red_stall(c,s):
    x,y,w,d,h=l.STALL
    west,east=x-1.581,x+w
    p=c.part(K,"red_annex")
    q=c.part(K,"stall_metal",1)
    # A thin, weathered corrugated roof. Its notch sits over the end bay.
    # The upper front is on the west, shutters at the lane open east.
    def z(u):return h+.106+(east-u)*.162
    sloped(p,west,x,y-d,y-2.329,z(west)-.044,z(x)-.044,1.096,"sand")
    sloped(p,x,east,y-d,y,z(x)-.044,z(east)-.044,.767,"sand")
    for x0,x1,y1 in [(west-.179,x-.182,y-2.102),(x-.182,east+.207,y+.118)]:
        sloped(p,x0,x1,y-d-.203,y1,z(x0),z(x1),.116,"tile_maroon")
        for j in range(round((y1-y+d+.128)/.207)):
            t=y-d-.128+j*.207
            sloped(q,x0,x1,t,t+.033,z(x0)+.031,z(x1)+.031,.04,"rust" if j%11 else "bracket")
        q.box(x0,(y-d-.203+y1)*.5,z(x0)-.04,.106,y1-y+d+.223,.193,"awning_lip")
    q.box(east+.155,y-d*.5,z(east)-.091,.172,d+.328,.186,"chrome")
    for v in (y-.678,y-7.185,y-13.973):
        q.cyl(east+.115,v,4.773,.058,z(east)-4.914,"silver",9)
    with q.at(west,y,0.,-pi*.5):
        for j,(left,right,mat) in enumerate(((2.331,5.51,"tile_amber"),
                          (5.51,9.787,"jade_roof"),(9.787,13.991,"awning_wine"))):
            u=(left+right)*.5
            width=right-left
            frontage(q,u,-.048,F+.073,width-.147,2.164)
            billboard(q,u,-.159,10.172,width-.055,.744,mat,("茶饮","小吃","简餐")[j])
            q.box(u,-.329,9.772,width-.031,.712,.081,"wheat")
            q.box(u,-.243,F+.021,width-.084,.49,.087,"flag_grey")
            if j==0:
                for side in (-1,1):q.box(u+side*.934,-.183,F+.983,.645,.046,1.814,
                                          "yellow" if side>0 else "teal")
            else:
                for sign in (-1,1):
                    t=u+sign*.917
                    q.wall(t,-.174,F+1.514,.378,.509,"paper")
                    q.wall(t,-.179,F+1.676,.309,.101,mat)
                    for k in range(6):q.wall(t,-.181,F+1.563-.044*k,.26-.02*(k%3),.013,"fawn")
        q.box(2.327,-.049,F+1.478,.104,.244,3.11,"stone")
    with p.at(east,y,0.,pi*.5):
        for i,off in enumerate((2.522,7.035,11.71)):
            metal(p,-off,-.046,8.211,1.21,1.403,2,True)
            conditioner(p,-off+1.093,-.319,8.085)
            if i>0:frontage(p,-off+.178,-.042,5.251,2.698,2.043)
            else:service_door(p,-off,.046,5.209,1.419,2.196)
        for mid,width in ((5.616,1.78),(8.637,2.863),(12.546,1.803)):
            p.box(-mid,-.487,7.462,width,.979,.102,"teal")
            p.box(-mid,-.973,7.375,width,.046,.192,"jade_lite")
            for j in (-1,1):
                p.tube((-mid+width*.439*j,-.044,7.987),(-mid+width*.439*j,-.913,7.496),.023,"rail",6)
    with q.at(x,y,0.,pi):
        q.box(-1.79,-.031,9.873,3.66,.134,.229,"stone")
        q.cyl(-3.118,-.123,5.186,.06,4.774,"bracket")
        q.box(-1.119,-.206,6.948,.616,.483,.818,"teal")
    with q.at(x,y,0.,-pi/2):
        billboard(q,1.177,-.111,10.142,2.309,.668,"tile_amber","香锅")
    # Painted retaining return and short planter beneath the high corner.
    p.girder(a.TERRACE[3],(x,y-2.334),4.763,F,.151,"stone")
    shrub=Polygon([a.at(i,j) for i,j in [(4.23,-.672),(7.785,-.72),(7.747,-.386),(4.338,-.305)]])
    p.prism(shrub,5.081,5.673,"stone")
    p.prism(shrub.buffer(-.042),5.673,5.704,"peat")
    for i in range(14):
        pos=a.at(4.49+.231*i,-.517)
        p.oval(*pos,5.764,.196,.17,.137,"hedge" if i%4 else "hedge2",7,4)
    s.reserve.append(shrub)
    block(c,a.at(4.22,-.51),a.at(7.794,-.508),5.135,.826,.457)

def lane(c,s):
    """Shop-house wall, opposite low storefront and small service courtyard."""
    p=c.part(K,"alley")
    r=c.part(K,"outlets",1)
    strip=Polygon([(-344.184,-145.034),(-344.184,-142.56),(-342.874,-142.085),
                  (-342.874,-126.234),(-337.512,-125.441),(-328.973,-125.317),
                  (-328.973,-144.887)])
    s.reserve.append(strip)
    cover(s,p,strip,"aggregate",.117)
    # The paving and the opposite stall belong to the street. Attach the
    # fittings on the Shuangtingyuan side to their supporting building.
    p=c.part("twin","lane_shops")
    # The high west fascia in the two street views. No commercial logo.
    with p.at(-329.626,-128.213,0.,-pi/2):
        ends=(.106,3.348,6.118,10.948,14.108,15.89)
        for j,(u,v) in enumerate(zip(ends,ends[1:])):
            x,w=(u+v)*.5,v-u
            hue=("tile_amber","paper","jade_lite","awning_wine","blue")[j]
            billboard(p,x,-.133,13.226,w-.051,1.392,hue,
                      ("文印","通信","校园服务","通信","零售")[j])
            metal(p,x,-.016,10.211,w-.164,1.846,max(2,round(w/.751)),j%2==0)
            if j<3:
                frontage(p,x,-.119,5.258,w-.107,2.461)
                band(p,x,-.181,8.127,w-.094,.317,.637,hue,"white")
                p.box(x,-.417,5.194,w-.037,.883,.159,"stair")
            if j in (1,2,3):conditioner(p,v-.724,-.292,9.126)
        service_door(p,12.781,-.062,5.249,2.427,2.458,True)
        metal(p,14.98,-.081,6.311,1.423,1.225,2,True)
        for t in (5.541,9.897,12.315):
            p.box(7.984,-.11,t,15.807,.264,.079,"ivory")
        for x in (.125,6.1,15.838):p.cyl(x,-.141,4.98,.059,8.154,"brushed",8)
    with p.at(-335.839,-144.474,0.,pi+.03811):
        service_door(p,0.,.001,5.291,2.525,2.211)
        p.box(0.,-.61,5.227,2.931,1.373,.189,"flag_dusk")
        metal(p,-3.581,.006,6.227,1.931,1.724,3)
        metal(p,2.217,.006,6.118,1.533,1.408,2)
        p.cyl(3.092,-.123,5.135,.061,5.737,"chrome",9)
    # A blank upper return above a rhythm of narrow openings on Yuying Road.
    with p.at(-313.37,-128.213,0.,pi):
        for j in range(6):
            u=1.431+j*2.598
            metal(p,u,-.037,6.521,1.247,1.367,2)
            if j in (1,3,4):conditioner(p,u-.05,-.314,8.642)
        p.box(8.197,-.068,5.424,16.089,.137,.69,"aggregate")
        for x in (.531,6.735,13.008,15.912):
            p.cyl(x,-.102,4.619,.072,9.443,"ash2",9)
        p.box(8.129,-.014,10.279,16.24,.182,.073,"plaza")
        p.box(8.129,-.017,13.954,16.249,.233,.096,"pearl")
    # A fabric canopy over the side stall. Kept out of the lane centreline.
    with r.at(-340.636,-128.386,0.,0.):
        for i in (-1,1):r.cyl(i*.944,1.671,5.123,.036,2.371,"chrome",9)
        for j in range(2):
            x0=-1.107+j*1.107
            sloped(r,x0,x0+1.107,-.061,1.887,7.438+.573*j,8.011-.573*j,.075,"red")
            r.box(x0+.552,1.874,7.384,1.107,.042,.168,"tile_maroon")
        r.box(0.,.294,5.749,1.915,.436,1.192,"brushed")
        r.box(0.,.301,6.365,2.015,.691,.068,"ivory")
    block(c,(-341.691,-126.62),(-339.58,-126.62),5.13,2.44,.111)
    s.free(-340.643,-127.24,2.161,2.193,margin=.129)

def sheet_roof(c):
    # Blue bent sheet over the low west wing, next to a ventilation cap
    # and the smaller weather covers. Equipment underneath is inferred.
    p=c.part("twin","barrel_roof")
    q=c.part("twin","air_handling",1)
    x,y,w,d,h=l.BLUE
    deck=b.WEST_TOP-.509
    with p.at(x,y),q.at(x,y):
        r=w*.5
        def crown(u):return h+.494*(1.-(u/r)**2)
        for j in range(24):
            u=r*(j/12.-1.)
            v=r*((j+1)/12.-1.)
            sloped(p,u,v,-d*.5,d*.5,crown(u),crown(v),.046,"cloth_cool")
            for k in range(6):
                t=(k-2.5)*(d-.077)/5
                p.tube((u,t,crown(u)+.009),(v,t,crown(v)+.009),.019,"chrome",6)
            if j%3==1:
                p.tube((u,-d*.5,crown(u)),(u,d*.5,crown(u)),.014,"blue",6)
        for i in (-1,1):
            for k in (-1,0,1):
                p.cyl(i*(r-.14),k*(d*.5-.196),deck-.08,.045,h-deck+.118,"bracket",8)
            p.box(i*(r-.103),0,h-.058,.149,d,.108,"blue")
        for i in range(4):
            v=(i-1.5)*1.572
            q.box(.0,v,deck+.608,1.394,1.377,1.172,"silver")
            q.cyl(0.,v,deck+1.187,.514,.046,"iron",18)
            for j in range(9):
                u=(j-4)*.096
                q.box(u,v,deck+1.241,.044,2*(.496**2-u**2)**.5,.019,"metal")
        q.box(.918,.0,deck+.262,.476,5.953,.339,"ash2")
    with q.at(-356.366,-153.832,deck):
        q.box(0.,0.,.72,1.049,1.153,1.488,"white")
        q.box(0.,0.,1.532,.985,1.091,.201,"iron")
        q.box(0.,0.,1.674,1.176,1.26,.114,"metal")
        q.box(1.416,-.126,.177,2.364,.657,.37,"ash2")
    for y0,y1,x0,x1 in ((-151.205,-144.921,-339.113,-336.342),(-153.124,-150.881,-336.164,-333.295)):
        for x in (x0+.161,x1-.161):
            for y in (y0+.126,y1-.126):
                q.cyl(x,y,deck-.073,.048,1.321-(x-x0)*.106,"iron",8)
        z0,z1=deck+1.311,deck+1.029
        sloped(q,x0,x1,y0,y1,z0,z1,.074,"wheat")
        for i in range(7):
            t=y0+.09+(y1-y0-.19)*i/6
            sloped(q,x0,x1,t,t+.041,z0+.037,z1+.037,.041,"ash2")
    for j in range(3):
        q.tube((-353.728,-151.223-.236*j,deck+.189),
               (-347.292,-151.223-.236*j,deck+.189),.071,"bracket",8)
    c.camera("TwinSheet","育英路 · 蓝棚与侧巷",(-367.671,-138.084,26.087),
             (-342.98,-148.416,10.842),29.016)
