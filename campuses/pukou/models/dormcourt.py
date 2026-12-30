"""1–11 student apartments, planters and access on the north slope.

A single wing is parameterised from the left of its south elevation.
Window lights, tubular rails and condenser banks are local prototypes
inside each exportable block. Building-to-building repetition does not
depend on links into a neighbour's blend file.
"""
from math import pi
from details import sign
from four_wings import condenser
import gables as g
from terrace_tiles import deck

W=g.WIDTH
FINISH="tile_cream"


def light(p,x,y,z,w,h,bars=2,shift=0,fan=.0):
    """Framed window facing south with a concrete sill."""
    colors=("pane0","pane2","pane3","pane2","pane1","pane2","pane1","pane3")
    for k in range(bars):
        xx=x-w/2+(k+.5)*w/bars
        p.wall(xx,y,z,w/bars,h,colors[(shift+k)%len(colors)])
    for k in range(bars+1):
        xx=x-w/2+k*w/bars
        p.box(xx,y-.016,z,.043,.066,h,"metal")
    for k in (-1,1):p.box(x,y-.019,z+k*h/2,w+.048,.072,.046,"metal")
    if fan:p.box(x,y-.026,z+h/2-fan,w,.074,.042,"metal")
    p.box(x,y-.075,z-h/2-.042,w+.127,.205,.074,"cap_cold")


def edge(p,x,y,z,w):
    # Corners of tiled belts darken sooner than the rest of the wall.
    for side in (-1,1):
        for d in range(3):
            dx=(.245,.416,.291)[d]
            p.wall(x+side*(w-dx)/2,y,z+.257*d,dx,.244,"tile_grey" if d==1 else "stone")


def shade(p,w,depth,tint):
    z=.122
    p.panel([(-w/2,-depth,z-.289),(w/2,-depth,z-.289),(w/2,0,z),(-w/2,0,z)],tint)
    p.box(0,-depth,z-.313,w,.098,.113,"cap_warm")
    for xx in (-w/2+.021,w/2-.021):
        p.tube((xx,-depth,z-.295),(xx,0,z),.052,"cap_warm",6)
        p.tube((xx,-depth+.025,z-.291),(xx,0,z-.81),.046,"cap_warm",7)
    for j in range(1,9):
        y=j/9.
        p.box(0,-depth*y,z-.289*y+.002,w,.021,.025,"slope_soot" if tint=="slope_dark" else "tile_brown")


def screen(p,w,sill,height,count,fan=False):
    """Transparent outer sheets and a separate sliding rail at the corner."""
    z=sill+height*.5
    p.wall(0,0,z,w,height,"curtain")
    for j in range(count+1):
        p.box(w*(j/count-.5),-.01,z,.048,.061,height+.066,"brushed")
    for level in (sill,sill+height):
        p.box(0,-.018,level,w+.033,.088,.058,"metal")
    if fan:p.box(0,-.025,sill+height-.523,w,.086,.059,"brushed")
    p.box(0,-.032,sill-.046,w+.048,.133,.043,"weatherbar")


def glazed(p,i,side,variant,attic):
    """South projecting loggia. East and west widths are independent."""
    _,w,depth,sill=g.projection(i,side)
    d=depth+.148
    rise=g.STOREY[i]
    last=rise+(g.FRIEZE[i]-.067 if attic else .0)
    opened=i in g.SINGLE
    if opened:sill=1.103
    p.box(0,-d/2,.096,w,d,.192,"cap_warm")
    p.box(0,-d+.071,sill*.5,w,.141,sill,FINISH)
    p.box(0,-d,sill-.015,w+.052,.174,.049,"pale")
    for sign_ in (-1,1):
        x=(w-.128)*.5*sign_
        p.box(x,-d/2,sill*.5,.125,d,sill,"pale")
    if opened:
        light(p,0,-.092,1.57,3.54,2.316,4,variant,.455)
        for x in (-2.117,2.117):p.box(x,-.178,1.729,.162,.313,2.942,"tile_cream")
        p.box(0,-d/2,2.993,w,d,.145,FINISH)
        with p.at(0,-d+.034,3.05):shade(p,w+.118,.51,"slope_fawn")
    else:
        height=g.WINDOWS[4][7] if i in (4,5) else 1.714
        if attic:height+=g.WINDOWS[4][8] if i in (4,5) else .301
        stop=sill+height
        # The inner doors and opaque dividing wall are visible through the
        # ends. Leave the upper strip clear to see the second frame.
        light(p,.616 if variant==1 else -.562,-.104,1.547,1.956,2.376,3,variant,.484)
        p.box(0,-d/2,(stop+last)*.5,w,d,last-stop,"pale")
        with p.at(0,-d):
            screen(p,w,sill,height,6,attic)
        for side_ in (-1,1):
            with p.at(side_*w*.5,-d*.5,0,side_*pi/2):
                screen(p,d-.029,sill,height,2,attic)
        # Drips collect at selected fasteners instead of the full sill.
        for k in ((0,4,6) if variant==1 else (1,2,5)):
            high=(.324 if k%2 else .174)+.041*(k%3)
            x=(k/6-.5)*w+(.037 if k<3 else -.037)
            p.wall(x,-d-.004,sill-high*.5,.054,high,"tile_grey")
        p.box(0,-d+.37,stop-.174,w-.334,.036,.038,"weatherbar")
        for sign_ in (-1,1):
            p.box(sign_*(w/2-.187),-d+.37,stop-.085,.032,.039,.198,"metal")
    p.box(0,-d-.009,.121,w+.039,.025,.036,"tile_grey")


def small(p,variant,side):
    """High light mirrors about the centre of the building."""
    light(p,0,0,1.343,1.337,1.128,2,variant)
    light(p,side*.208,0,2.202,.894,.478,1,variant+2)
    for j in range(7):
        x=-.582+.194*j
        p.box(x,-.155,1.056,.018,.019,.633,"rail")
    p.box(0,-.147,1.367,1.316,.046,.044,"metal")


def riser(p,variant):
    for k in range(3):
        x=(k-1)*1.532
        light(p,x,0,1.532,.735,1.274,2,variant+k)
    for x in (-3.966,3.966):
        p.box(x,-.067,1.656,.197,.146,3.151,"service_duct")
    p.wall(0,-.005,.036,7.989,.041,"tile_grey")
    edge(p,0,-.013,1.56,7.98)


def sidewall(p,variant):
    for u in (-.812,.813):
        light(p,u,0,1.79,.724,1.995,2,variant,.711)
    p.wall(0,-.005,.04,4.365,.035,"tile_grey")
    edge(p,0,-.009,1.692,4.41)


def prototypes(c,key,i):
    kit={}
    for name,build in (("recessW",lambda p,v:small(p,v,-1)),("recessE",lambda p,v:small(p,v,1)),
                       ("stair",riser),("north",sidewall)):
        for n in range(2):
            tmp=c.part(key,name+str(n))
            build(tmp,1+4*n)
            kit[name,n]=tmp
    for side in range(2):
        for n in range(2):
            for roof in (0,1):
                tmp=c.part(key,f"gallery{side}_{n}_{roof}")
                glazed(tmp,i,side,1+4*n,roof)
                kit["gallery",side,n,roof]=tmp
    ac=c.part(key,"machines",1)
    condenser(ac)
    kit["ac"]=ac
    return kit


def front(c,key,i,j,kit):
    """South face, adjoining air conditioning units and balcony columns."""
    origin=g.place(i,j,0,0,0)
    h=g.height(i)
    rise=g.STOREY[i]
    p=c.part(key,"south")
    with p.at(*origin,g.ANGLE):
        p.block(.09,W-.09,.066,g.RUN+.117,-h,-.349,FINISH)
        p.block(.097,W-.097,.052,g.RUN+.116,-h-g.depth(i,j),-h,"cap_cold")
        for k in range(g.LEVELS[i]):
            z=k*rise-h
            p.wall(W/2,.04,z+.038,W-.126,.022,"tile_grey")
            for side in (0,1):
                x=1.739 if not side else W-1.784
                c.instance(kit["recessE" if side else "recessW",(j+k+side)%2],*p.pos(x,.055,z),g.ANGLE)
                x=g.projection(i,side)[0]
                c.instance(kit["gallery",side,(j+k//2+side)%2,int(k==g.LEVELS[i]-1)],
                           *p.pos(x,.148,z),g.ANGLE)
            for n,x in enumerate((.619,3.449,9.05,9.937,W-3.469,W-.562)):
                if (k+3*i+7*j+n)%13:
                    c.instance(kit["ac"],*p.pos(x,.054,z+1.108),g.ANGLE)
            for x in (.723,W-.761):
                p.box(x,.031,z+2.604,.359,.047,.032,"tile_grey")
        for x in (3.996,9.441,W-3.998):
            p.cyl(x,-.067,-h-.166,.048,h+.061,"cool",9)
            for level in range(g.LEVELS[i]):
                p.box(x,.01,-h+.253+level*rise,.193,.191,.062,"bracket")
        for side in range(2):
            x,w,depth,_=g.projection(i,side)
            if i not in g.SINGLE:
                with p.at(x,.051,-.053):
                    shade(p,w+.106,depth+.302,"slope_plum" if i==4 else "slope_fawn")
        # Narrow control joints return across the visible gables.
        for side in (-1,1):
            with p.at(.083 if side<0 else W-.083,2.228,0,side*pi/2):
                for k in range(g.LEVELS[i]):
                    p.wall(0,0,-h+k*rise+.22,4.331,.024,"stone")
                    edge(p,0,-.007,-h+k*rise+1.985,4.251)


def loggia(c,p,key,i,j):
    """Gaps in the northern roof are real. Side walls stop at each return."""
    h=g.height(i)
    rise=g.STOREY[i]
    # Interior shared passage between the two separated roof lines.
    p.block(.123,W-.123,4.421,5.663,-h,-.171,"wall")
    p.block(.143,W-.143,4.55,5.628,-h-g.depth(i,j),-h,"cap_cold")
    for lo,hi in ((g.ENDS[1],g.ENDS[2]),(g.ENDS[3],g.ENDS[4])):
        middle=(lo+hi)*.5
        n=hi-lo+.202
        p.block(lo-.082,hi+.082,5.58,8.65,-h-1.62,-h-.115,"cap_cold")
        for k in range(g.LEVELS[i]):
            z=rise*k-h
            p.block(lo-.093,hi+.093,5.51,8.681,z-.145,z,"stair")
            with p.at(middle,5.681,z,pi):
                if k:
                    light(p,0,0,1.5,1.56,1.752,3,k+1,.388)
                    p.box(0,-2.89,.446,n,.125,.889,"cap_warm")
                    p.box(0,-2.902,.917,n+.045,.187,.071,"stone")
                    p.box(0,-2.904,1.082,n,.036,.046,"iron")
                    for x in (-.78,0,.78):p.box(x,-2.908,1.,.04,.045,.201,"rail")
                else:
                    p.box(0,-.059,1.191,1.655,.112,2.392,"dark")
                    for side in (-1,1):
                        p.box(.392*side,-.137,1.153,.744,.085,2.259,"door_ochre")
                        p.wall(.392*side,-.183,1.473,.482,.808,"pane1")
                        p.box(.095*side,-.204,1.112,.046,.066,.338,"brass")
                    p.box(0,-1.38,2.987,.816,.175,.065,"tube_light")
                for u in (-1,1):
                    with p.at(u*(n*.5-.032),-1.384,0,-u*pi/2):
                        p.wall(0,0,1.701,.743,1.295,"pane0")
        for x in (lo+.011,hi-.014):
            p.cyl(x,8.567,-h-.249,.053,h+.148,"metal",8)
        if j==0:
            # Direction of the canopy and landing taken from the northern flight.
            p.box(middle,9.062,-h+3.001,n+.72,2.152,.116,"stone")
            with p.at(middle,8.066,-h+3.073,pi):
                shade(p,n+.81,2.168,"slope_plum")


def rear(c,key,i,j,kit):
    p=c.part(key,"north_core")
    origin=g.place(i,j,0,0,0)
    h=g.height(i)
    with p.at(*origin,g.ANGLE):
        loggia(c,p,key,i,j)
        for n in range(3):
            left,right,y,h1,far,h2=g.profile(i,j,n)
            cx=(left+right)*.5
            cap=h2-(g.TOWER if n==1 and (i,j) in g.HIGH_ROOMS else 0.)
            p.block(left+.062,right-.062,y+.052,far-.087,-h,cap-.334,"pale")
            p.block(left+.084,right-.084,y+.063,far-.099,-h-g.depth(i,j),-h,"cap_cold")
            with p.at(cx,far-.072,0.,pi):
                for k in range(g.LEVELS[i]):
                    z=k*g.STOREY[i]-h
                    c.instance(kit["stair" if n==1 else "north",(k+j+n)%2],
                               *p.pos(0,0,z),pi+g.ANGLE)
                    if n!=1:
                        if (3*k+i+5*j+n)%4!=0:
                            c.instance(kit["ac"],*p.pos(-.003,-.05,z+.684),pi+g.ANGLE)
                if n==1:
                    for x in (-3.71,3.72):
                        p.cyl(x,-.09,-h-.171,.056,h-.056,"metal",8)
                    for k in range(g.LEVELS[i]):
                        p.wall(0,-.024,k*g.STOREY[i]-h+2.513,7.673,.028,"tile_grey")
                else:
                    p.cyl(.03,-.072,-h-.172,.045,h-.038,"cap_cold",8)
            if n!=1 and (n==0 and not j or n==2 and j+1==g.count(i)):
                # External return of the rear wing and a recessed stair landing.
                side=-1 if n==0 else 1
                x=left+.054 if n==0 else right-.054
                middle=(x+(.109 if side<0 else W-.109))/2
                p.box(middle,5.048,-h-.773,1.526,1.097,1.397,"cap_cold")
                with p.at(x,(y+far)*.5,0,side*pi/2):
                    for k in range(g.LEVELS[i]):
                        z=k*g.STOREY[i]-h
                        p.wall(0,0,z+.027,far-y-.181,.023,"tile_grey")
                        edge(p,0,-.008,z+1.749,far-y-.15)
                for k in range(g.LEVELS[i]):
                    z=k*g.STOREY[i]-h
                    p.box(middle,5.047,z-.061,1.663,1.152,.141,"pale")
                    p.box(middle,4.524,z+.51,1.601,.115,1.076,"cap_warm")
                    p.box(x,5.033,z+.509,.109,1.107,1.063,"cap_warm")
                    p.box(middle,4.519,z+2.799,1.672,.151,.582,"pale")
                    if i not in g.SINGLE:
                        with p.at(middle,4.639,z):light(p,0,0,1.784,1.518,1.438,2,k)
                        with p.at(x-side*.073,5.092,z,side*pi/2):
                            light(p,0,0,1.781,.845,1.437,2,k)
                if side>0:
                    with p.at(x+.009,5.055,-h+4.074,pi/2):
                        p.box(0,-.043,0,1.114,.113,.561,"guide_blue")
                        sign(p,str(i)+"幢",0,-.105,0,.301,"ivory",spacing=1.035,thick=.022)


def link_wings(c,key,i,j):
    a,b,h=g.offset(i,j)
    d,e,k=g.offset(i,j+1)
    left=a+W-.15
    right=d+.15
    span=right-left
    top=min(h,k)
    f=max(b,e)+2.17
    back=max(b,e)+5.733
    p=c.part(key,"links")
    with p.at(*g.BASE[i],g.ANGLE):
        p.block(left,right,f,back,top-g.height(i)-1.781,top-.183,"wall")
        p.box((left+right)/2,(back+f)/2,top-.109,span+.033,back-f+.029,.177,"membrane")
        for floor in range(g.LEVELS[i]):
            z=top-g.height(i)+floor*g.STOREY[i]
            light(p,(left+right)/2,f-.018,z+1.669,1.746,1.48,2,j+floor,.324)
        p.cyl((left+right)/2+.995,f-.122,top-g.height(i),.052,g.height(i)-.089,"iron",8)


def footprint(i):
    return (g.count(i)-1)*g.PITCH+W


def body(c,s,i):
    src=f"w{g.WAYS[i-1]} · 2024 guide · 2-08, 2-17, 2-07, 3-12, 3-11, 3"
    width=footprint(i)
    centre=g.world(i,width*.5,5.21+g.offset(i,g.count(i)-1)[1]*.5)
    key=c.group(f"home{i:02}",f"学生公寓 · {i} 幢",xy=centre,ref=src)
    kit=prototypes(c,key,i)
    for j in range(g.count(i)):
        deck(c,key,i,j)
        front(c,key,i,j,kit)
        rear(c,key,i,j,kit)
        if j:link_wings(c,key,i,j-1)
        h=g.height(i)
        low=g.plinth(i,j)-.25
        def fence(a,b,y0,y1):
            mid=g.place(i,j,(a+b)/2,(y0+y1)/2)
            c.obstacle(key,*mid,b-a,y1-y0,low,h+.335,g.ANGLE)
        fence(.12,W-.12,.071,5.665)
        for n in range(2):
            x,w,depth,_=g.projection(i,n)
            fence(x-w*.5,x+w*.5,-depth-.045,.082)
        for bay in range(3):
            a,b,_,_,y,_=g.profile(i,j,bay)
            fence(a+.07,b-.07,5.55,y-.08)
        if j:
            prior=g.offset(i,j-1)[1]-g.offset(i,j)[1]
            fence(-g.GAP-.13,.13,max(prior,0.)+2.17,max(prior,0.)+5.73)
        s.free(*g.place(i,j,W*.5,4.5),W+4.64,16.32,g.ANGLE)
    c.glazing(key)


def cameras(c):
    for i in range(1,12):
        w=footprint(i)
        x=w/2
        y=4.7+g.offset(i,g.count(i)-1)[1]*.5
        levels=range(g.count(i))
        lo=min(g.offset(i,a)[2]-g.height(i)-g.depth(i,a) for a in levels)
        hi=max(g.offset(i,a)[2]+(6. if (i,a) in g.HIGH_ROOMS else 3. if i>=10 else 1.82)
               for a in levels)
        target=g.world(i,x,y,(hi+lo)*.5)
        side=(hi-lo+3.9)*16/9
        end=max(w+8.,side)
        for k,label,u,v,width in (("Main","南面",x,-89.,end),("Rear","北面",x,101.,end),
                ("End","东山墙",w+82.,y,side),("Return","西山墙",-82.,y,side)):
            c.camera(f"Gable{i}{k}",f"{i} 幢 · {label}",(*g.world(i,u,v),target[2]),target,52,ortho=width)
    for name,label,eye,aim,lens in (
        ("GableAir","宿舍区 · 南向鸟瞰",(-325.,-180.,96.),(-358.,-17.,8.),28.4),
        ("GableCross","三舍至六舍间",(-313.86,-62.34,9.375),(-344.36,-44.,13.),23.),
        ("GableRidge","二舍北顶望六舍",(-281.461,-108.705,41.184),(-322.324,-41.111,16.3),30.),
        ("GableStep","八舍 · 落坡",(-287.12,6.049,27.623),(-345.,46.,15.),33.),
        ("GableUnit","五舍南 · 挑窗",(-339.637,-99.121,6.03),(-351.192,-86.,12.32),19.),
        ("GableBank","四舍 · 路边栏杆",(-341.52,-124.03,6.96),(-353.45,-115.,8.66),21.),
        ("GableShade","四舍 · 挑窗外",(-345.063,-118.927,6.972),(-343.74,-117.8,7.989),18.),
        ("GableTree","四舍 · 树列上俯看",(-330.53,-124.2,18.4),(-346.24,-111.,10.84),23.),
        ("GableTen","十舍 · 侧立面",(-416.87,55.544,7.791),(-447.258,70.875,14.864),24.),
        ("GableRoof","十一舍 · 太阳能板",(-449.15,82.435,40.234),(-453.849,112.457,26.18),27.),
        ("GableBack","十一舍 · 北面",(-451.361,137.662,12.97),(-453.713,111.034,14.524),19.)):
        c.camera(name,label,eye,aim,lens)


def build(c,s):
    for i in range(1,12):body(c,s,i)
    # Horizontal walk on the north side of 3 and 6. Cross-streets follow
    # the gaps between the eaves, not the old fitted bounding boxes.
    for y,x,w in ((-94.,-323.,3.66),(-60.,-301.,3.339),(-24.,-262.,3.91),(28.,-305.,3.81)):
        s.road("学生公寓支路",[(-397.,y),(-344.,y),(x,y+.85)],w,"walk",False,offset=.079)
    cameras(c)
