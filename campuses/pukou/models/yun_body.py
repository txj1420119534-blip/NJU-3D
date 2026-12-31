"""Houses 26–29 between Yun Lake and the north grounds.

Southern glass bays follow the piers of the large dormers. The unusual
end-wall wells and the two widths of opening are legible in winter. All
hidden north rooms, circulation and entries remain editable estimates.
"""
from math import pi

from masonry import SchoolWalls
import yun as u
import yun_roof
import yun_steps
import yun_foyer

FLOOR=u.FINISH
DZ=u.HEIGHT
BASE=1.582
TOP=u.EAVE-.155
LIGHT="yun_pale"
TRIM="yun_edge"
BRICK="yun_gable"
RENDER="yun_room"
REAR=u.BACK-.153


def bay_frame(p,width,big,kind):
    """Plant a lightweight frame, panes, balcony rail and operable vents.

    The room behind the glass is a shade card. Four different pane and
    blind layouts repeat at different levels, independently of the wall.
    """
    shades=("yun_green","yun_cloud","yun_blue","yun_green","yun_deep",
            "yun_cloud","yun_green","yun_blind")
    a=width*.5
    n=4 if big else 3
    base=.389 if big else .752
    top=DZ-.266
    bead=.061
    p.box(.0,.227,.5*(top+base),width,.039,top-base,"ink")
    for z in (base+.034,base+.833 if big else top-.584,top-.037):
        p.box(.0,.093,z,width,.097,bead,"yun_sash")
    for i in range(n+1):
        x=-a+width*i/n
        p.box(x,.104,(base+top)*.5,bead,.108,top-base,"yun_sash")
    for i in range(n):
        x=-a+width*(i+.5)/n
        color=shades[(i*3+kind*3+i//2)%len(shades)]
        p.wall(x,.147,(top+base)*.5,width/n,top-base,color)
        if kind==2 and i in (1,2):
            p.wall(x,.139,(top*1.45+base*.55)*.5,width/n-.021,(top-base)*.547,"yun_blind")
    # A single raised sash and a thin bottom guard in front of the glass.
    x=-a+width*(.5+(1 if kind in (0,2) else n-1))/n
    p.box(x,.043,top-.48,width/n-.012,.059,.05,"yun_sash")
    p.box(x,.006,top-.536,.18,.057,.043,"yun_louvre")
    if big:
        for z in (.527,1.116):
            p.box(.0,-.047,z,width,.058,.056,"yun_rail")
        for i in range(10):
            x=-a+(i+.5)*width/10
            p.box(x,-.046,.808,.016,.022,.583,"yun_rail")
        p.box(.0,-.092,.362,width+.061,.21,.08,"yun_pale")
    else:
        p.box(.0,-.016,.726,width+.01,.229,.089,"yun_pale")
        p.box(.0,-.004,.288,width,.084,.263,"yun_detail")


def vents(p,wide,units):
    # There are stacked mechanical trays between the glazed pairs. The
    # exact number in use varies. Leave several trays empty.
    w=1.015 if wide else .936
    p.box(.0,.231,DZ*.5,w,.07,DZ,"yun_well")
    for y,z in ((-.013,.246),(.026,1.532),(.026,2.823)):
        p.box(.0,y,z,w,.505,.088,RENDER if wide else LIGHT)
    for slot in units:
        z=.336+slot*1.292
        p.box(.0,-.021,z+.311,.831,.301,.622,"yun_silver")
        with p.at(-.036,-.186,z+.314,0.):
            p.tube((0.,.0,.0),(.0,-.029,.0),.241,"yun_louvre",10)
            p.tube((0.,-.028,.0),(.0,-.05,.0),.08,"yun_well",8)
            for j in range(-2,3):
                p.box(.0,-.051,.088*j,.434-.046*abs(j),.014,.021,"yun_silver")
    if not wide:
        p.box(w*.5-.043,-.084,.5*DZ,.044,.062,DZ,"yun_sash")


def south(p,q,kit,number):
    y=u.GARDEN
    for i,(a,b,big) in enumerate(u.bays(number)):
        # Head and return widths differ on recessed and glazed stacks.
        mid=(a+b)*.5
        centre=(.557 if big else .511)
        one=(b-a)<5.
        if one:mid=b-.757 if number%2==0 else a+.757
        near=y if big else y+.186
        colour="yun_balcony" if big else "yun_sand"
        low=FLOOR
        # Main vertical ceramic strips at every change of window format.
        for side,x in ((-1,a),(1,b)):
            p.box(x-side*.075,near+.158,(TOP+low)*.5,.15,.421,TOP-low,colour)
            if side==-1:
                q.box(x,y-.018,(TOP+low)*.5,.133,.224,TOP-low,"yun_pale")
        base=low+DZ if number>=28 and i==3 else low
        for k in (-1.,1.):
            p.box(mid+k*(centre-.035),near+.102,(TOP+base)*.5,.089,.394,
                  TOP-base,RENDER if big else LIGHT)
        windows=[(a+.147,mid-centre),(mid+centre,b-.147)]
        for j in range(6):
            z=FLOOR+DZ*j
            # One of the middle rooms opens into the predicted lobby.
            if number>=28 and i==3 and j==0:
                continue
            for n,(l,r) in enumerate(windows):
                if r-l<.7:
                    if r-l>.01:p.block(l-.02,r+.02,near,near+.316,z,z+DZ,colour)
                    continue
                start=z+(.389 if big else .752)
                p.block(l,r,near,near+.346,z,start,colour)
                p.block(l,r,near,near+.346,z+DZ-.266,z+DZ,colour)
                kind=(number*17+i*7+n*13+j*5+j//2)%3
                opts=(r-l,big,kind)
                style="balcony" if big else "room"
                label=f"{style}_{round((r-l)*1000)}_{kind}"
                kit.repeat(p,label,((l+r)/2,near,z,.0),bay_frame,*opts,detail=0)
            units=((0,1),(1,),(0,),(),(0,1))[(j*3+i*4+number)%5]
            kit.repeat(p,"tray_"+str(int(big))+"_"+"".join(map(str,units)),
                       (mid,near,z,.0),vents,big,units,detail=0)


def flight(p):
    """One stacked floor in the recessed gable stair, outer face at x=0.

    Two flights turn at an open landing. Step counts and rails are
    plausible estimates behind the openings. No public route is implied.
    """
    h=DZ/18.
    # Stairs face outward on the first flight. Keep the landing clear
    # of the returning flight overhead.
    outer,inner=-1.127,-3.6
    depth=(outer-inner)/8.
    p.block(-4.772,inner,-1.257,1.257,-.197,0.,"yun_concrete")
    p.block(outer,.103,-1.257,1.257,9*h-.197,9*h,"yun_concrete")
    for k in range(2):
        z=9*h*k
        direction=1-2*k
        start=inner if not k else outer
        s=.612*direction
        for j in range(8):
            t=start+direction*depth*(j+.5)
            p.box(t,s,z+h*(j+1)-.139,depth,1.166,.278,"yun_step")
            p.box(t-direction*(depth*.5-.041),s,z+h*(j+1)-.009,
                  .044,1.082,.022,"yun_edge")
        # Thin guard along the inner stringer.
        a=start+.007*direction
        b=start+direction*depth*8
        y=direction*.064
        for j in (0,2,4,6,8):
            x=a+(b-a)*j/8
            p.box(x,y,z+h*(1+j)+.439,.045,.045,.925,"yun_rail")
        p.tube((a,y,z+h+.894),(b,y,z+9*h+.894),.032,"yun_rail",6)
        y=direction*1.166
        p.tube((a,y,z+h+.874),(b,y,z+9*h+.874),.031,"yun_silver",8)
        for j in (0,4,8):
            p.box(a+(b-a)*j/8,direction*1.212,z+h*(1+j)+.84,
                  .049,.148,.079,"yun_silver")
    p.block(-.091,.128,-1.24,1.24,9*h-.163,9*h+.435,RENDER)
    p.box(.088,.0,9*h+.469,.181,2.556,.111,LIGHT)
    for v in (-1.155,.0,1.155):
        p.box(.024,v,9*h+.739,.052,.052,.471,"yun_rail")
    p.box(.026,.0,9*h+.970,.085,2.396,.071,"yun_rail")
    p.box(-4.657,.0,DZ*.478,.026,1.155,DZ*.956,"yun_well")
    p.box(-4.637,.0,1.058,.031,1.003,2.081,"yun_glass")


def gable(p,q,kit,west):
    edge=u.WEST if west else u.EAST
    lo,hi=(-REAR,-u.GARDEN) if west else (u.GARDEN,REAR)
    angle=pi if west else .0
    with p.at(edge,.0,.0,angle),q.at(edge,.0,.0,angle):
        for left,right in [(lo,-u.WELL),(u.WELL,hi)]:
            p.block(-.354,.0,left,right,FLOOR,TOP+.021,BRICK)
        p.block(-.331,.0,-u.WELL,u.WELL,TOP-.361,TOP+.021,BRICK)
        for k in (-1.,1.):
            p.box(.027,k*(u.WELL+.145),.5*(TOP+FLOOR)-.036,.327,.323,TOP-FLOOR-.058,LIGHT)
            p.box(-2.353,k*(u.WELL+.057),.5*(TOP+FLOOR),4.716,.128,TOP-FLOOR,"yun_sand")
        p.box(.035,0.,TOP-.32,.334,2.754,.302,LIGHT)
        p.box(-4.83,.0,.5*(TOP+FLOOR),.317,2.741,TOP-FLOOR,"yun_shade")
        for i in range(6):
            kit.repeat(p,"stair_flights",(0.,0.,FLOOR+DZ*i,0.),flight,detail=0)
        # An attic landing, instead of running the last return flight
        # into a solid soffit. No claim of unrestricted access.
        p.block(-4.863,-3.6,-1.279,1.279,TOP-.197,TOP,"yun_concrete")
        p.block(-4.951,-4.710,-1.371,1.371,TOP-.004,TOP+2.202,"yun_sand")
        p.box(-4.632,.0,TOP+1.025,.166,1.103,2.051,"yun_shade")
        for y in (lo+.218,hi-.218):
            p.box(.018,y,.5*(TOP+FLOOR),.243,.417,TOP-FLOOR,LIGHT)
            q.cyl(.173,y+.128,FLOOR-.054,.058,TOP-FLOOR+.138,"yun_silver",8)
            for i in range(6):q.box(.156,y+.128,FLOOR+DZ*i+.209,.204,.135,.056,"yun_rail")


def north(p,q,kit,number):
    # Inset ordinary casements, at a repeat guided by the south rooms.
    # There is no face-on view of this side.
    for i,(a,b,big) in enumerate(u.bays(number)):
        span=b-a
        near=REAR if big else REAR-.17
        split=span>5.
        head=2.546
        sill=.968
        entrance=number<28 and i==3
        with p.at(b,near,.0,pi),q.at(b,near,.0,pi):
            for k in range(int(entrance),6):
                h=FLOOR+k*DZ
                material="yun_sand" if big else LIGHT
                p.block(.0,span,.0,.377,h,h+sill,material)
                p.block(.0,span,.0,.377,h+head,h+DZ,material)
                slots=2 if split else 1
                w=(2.824 if big else 2.32) if split else 2.104
                end=0.
                for j in range(slots):
                    x=span*(j+.5)/slots
                    p.block(end,x-w*.5,.0,.377,h+sill,h+head,material)
                    kit.window(p,x,h+sill,w,head-sill,panels=4 if big else 3,
                               guard=(k==0),seed=number*7+i*3+j+4*k,sash="yun_sash")
                    end=x+w*.5
                p.block(end,span,.0,.377,h+sill,h+head,material)
                if split and (k+i)%3!=1:
                    kit.ac(p,span*.5,-.07,h+.774)
                q.box(span*.5,-.009,h+.081,span,.087,.136,RENDER)
            p.box(.052,-.013,(FLOOR+TOP)*.5,.141,.143,TOP-FLOOR,TRIM)
            q.cyl(.082,-.172,FLOOR-.036,.061,TOP-FLOOR+.082,"yun_rail",8)
            for k in range(6):
                q.box(.082,-.124,FLOOR+DZ*k+.236,.164,.268,.055,"yun_edge")
    p.block(u.WEST,u.EAST,REAR-.3,REAR+.054,TOP-.138,TOP+.251,TRIM)


def main_slabs(p):
    # Only the corridor and window returns are needed behind the closed
    # rooms. Floor edges stop at the side stairs.
    p.block(u.WEST,u.EAST,u.GARDEN,REAR,BASE,FLOOR-.131,"yun_base")
    p.block(u.WEST-.046,u.EAST+.046,u.GARDEN-.073,REAR+.056,FLOOR-.131,FLOOR,TRIM)
    for j in range(1,7):
        z=FLOOR+j*DZ
        p.block(u.WEST+4.847,u.EAST-4.847,u.GARDEN+.336,REAR-.346,z-.142,z,"yun_concrete")
    p.block(u.WEST+4.841,u.EAST-4.841,u.GARDEN,REAR,TOP,TOP+.115,"yun_soffit")
    for a,b in ((u.WEST,u.WEST+4.841),(u.EAST-4.841,u.EAST)):
        for y,t in ((u.GARDEN,-u.WELL),(u.WELL,REAR)):
            p.block(a,b,y,t,TOP,TOP+.115,"yun_soffit")


def front_entry(p,num):
    """The outer lobby glazing faces the shared forecourt."""
    x=u.entry(num)
    side=u.GARDEN if num>=28 else REAR
    with p.at(x,side,FLOOR,0. if num>=28 else pi):
        p.block(-4.035,4.035,.01,.315,2.557,DZ,LIGHT)
        for k in (-1.,1.):
            p.box(k*3.878,.174,1.277,.321,.361,2.554,RENDER)
            p.box(k*2.446,.189,1.261,2.429,.121,2.522,
                  "curtain" if num==yun_steps.OPEN else "yun_blue")
            for x in (1.256,2.167,2.947,3.659):
                p.box(k*x,.071,1.29,.071,.248,2.58,"yun_sash")
            p.box(k*2.442,.089,.89,2.388,.124,.057,"yun_sash")
            p.box(k*2.442,.137,.237,2.447,.232,.474,"yun_pale")
            p.box(k*1.181,.107,1.286,.155,.274,2.571,"yun_rail")
        p.block(-1.146,1.146,.107,.312,2.412,2.563,"yun_sash")
        p.box(0.,.092,2.711,4.482,2.187,.203,TRIM)


def build(c,s,numbers=u.NUMBERS):
    for num in numbers:
        x,y=u.world(num)
        mid=u.world(num,-u.LENGTH/2,-.07)
        source="2024 guide · VR 3-05/3-13/2-17/2-20/2-06/3-04 · Sentinel-2 2024–26 · rear provisional"
        key=c.group(f"home{num:02}","学生公寓 · "+str(num)+" 幢",ref=source,xy=mid)
        p=c.part(key,"walls")
        q=c.part(key,"services",1)
        kit=SchoolWalls(c,key)
        with p.at(x,y,.0,u.AZ),q.at(x,y,.0,u.AZ):
            main_slabs(p)
            south(p,q,kit,num)
            north(p,q,kit,num)
            gable(p,q,kit,False)
            gable(p,q,kit,True)
            front_entry(p,num)
        yun_roof.roof(c,kit,key,num)
        if num!=yun_steps.OPEN:
            c.obstacle(key,*mid,u.LENGTH-.217,u.SOUTH+u.BACK-.174,BASE,u.RIDGE-BASE,u.AZ)
        yun_foyer.porch(c,key,num)
        if s:s.free(*mid,u.LENGTH+1.918,u.SOUTH+u.BACK+2.372,u.AZ)
        # Compare the two pairs at the same scale, from the same side.
        # The slope of the ground is deliberately absent in this layer.
        for side,label,dx,dy,width in (
                ("S","南",0.,-83.,57.),("N","北",0.,83.,57.),
                ("E","东",83.,0.,48.),("W","西",-83.,0.,48.)):
            xy=u.world(num,-u.LENGTH/2+dx,dy-.07)
            c.camera(f"Yun{num}{side}Ortho",f"{num} 幢 · {label}立面",
                     (*xy,13.482),(*mid,13.482),ortho=width)
    if 26 in numbers:
        for name,title,a,b,lens in (
            ("YunFront","南立面",(-25.,-57.684,26.47),(-25.,.0,13.75),29.37),
            ("YunWell","东山墙梯间",(6.715,-.314,5.12),(-.42,.0,8.31),17.33),
            ("YunAttics","老虎窗与檐沟",(-12.76,-16.,23.95),(-19.17,-4.5,22.31),30),
            ("YunWindow","南窗与机位",(-25.42,-10.62,4.5),(-20.13,-5.22,6.39),23),
            ("YunCaps","背面退台",(-39.52,17.11,32.18),(-20.51,3.76,20.76),29),
            ("YunStair","半层转台",(-.50,.03,FLOOR+.5*DZ+1.62),(-4.5,-.50,FLOOR+DZ+.54),16)):
            c.camera(name,"26 幢 · "+title,(*u.world(26,*a[:2]),a[2]),
                     (*u.world(26,*b[:2]),b[2]),lens)
