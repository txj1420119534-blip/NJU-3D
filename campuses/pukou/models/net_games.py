"""Six outdoor tennis courts and the row south of them in 3-05 and 3-11."""
from math import pi
import numpy as np

from materials import MAT
import net_site as q
import net_green


def coating(p,x,y,width,depth,tone,seed):
    # Irregular low contrast wear in the finish. One connected film for
    # each patch. Its material IDs survive glTF and FBX conversion.
    from scipy.spatial import Delaunay
    rng=np.random.default_rng(36187+seed)
    nx,ny=round(width/.451),round(depth/.446)
    index=np.array(np.meshgrid(np.arange(nx+1),np.arange(ny+1)),float).reshape(2,-1).T
    edge=[nx,ny]
    index+=rng.uniform(-.351,.351,index.shape)*(index>0)*(index<edge)
    uv=(index/edge-.5)*[width,depth]+[x,y]
    faces=Delaunay(uv).simplices
    u,v=uv[faces].mean(1).T
    a,b=u-x,v-y
    outside=np.maximum(2*abs(a)/width,2*abs(b)/depth)
    fade=np.clip((outside-.67)/.35,0,1)
    haze=.79*np.cos(.41*u+np.sin(v*.713))+.48*np.sin(v*.697-1.782*u)
    haze+=.58*np.cos(v*.52+.228*u)+.48*np.sin(.24*u+4.32*v)
    if tone=="hard":
        shadow=.563*np.sin(v*.83+u*.188)+.473*np.sin(u*.7)
        index=np.digitize(.63*haze+shadow-1.72*fade,[-1.64,-.782,.33,1.196])
    else:
        index=np.digitize(.78*haze-.592*fade+((seed%4)-1.5)*.242,[-1.6,-.638,.416,1.381])
    shades=np.array([MAT["nets_"+tone+str(i)] for i in range(5)])
    pts=np.column_stack((uv,np.full(len(uv),.0025)))
    p.add(pts.tolist(),faces.tolist(),"paint")
    p.materials[-len(faces):]=shades[index].tolist()


def lines(c):
    tennis=c.part(q.KEY,"doubles")
    volley=c.part(q.KEY,"volley")
    # Widths inside the playing area. The 23.77 m, 10.97 m and 8.23 m
    # are scale priors, not measured lengths. Leave a gap at the two
    # uprights and use a centre mark at the back of each half.
    z=.0066
    for sign in (-1,1):
        tennis.top(0.,sign*11.845,z,10.97,.08,"nets_stripe")
        tennis.top(0.,sign*11.755,z,.05,.10,"nets_stripe")
        tennis.top(sign*5.46,0.,z,.05,23.61,"nets_stripe")
        tennis.top(sign*4.09,0.,z,.05,23.61,"nets_stripe")
        tennis.top(0.,sign*6.375,z,8.13,.05,"nets_stripe")
        volley.top(0.,sign*8.975,z,9.,.05,"nets_pink")
        volley.top(sign*4.475,0.,z,.05,17.90,"nets_pink")
        volley.top(0.,sign*2.975,z,8.90,.05,"nets_pink")
        for end in (-1,1):volley.top(4.475*sign,9.275*end,z,.05,.15,"nets_pink")
    tennis.top(0.,0.,z,.05,12.70,"nets_stripe")
    volley.top(0.,0.,z,8.90,.05,"nets_pink")
    for x in q.TENNIS:c.instance(tennis,*q.world(x,q.NET,q.LEVEL),q.ANGLE)
    for x in q.PADS:c.instance(volley,*q.world(x,q.VOLLEY,q.LEVEL),q.ANGLE)
    # 3-11 shows white arcs and faint long lines beneath the eastern
    # net. Treat as partial old marks. No visible uprights for hoops.
    from sport import arc
    p=c.part(q.KEY,"older",1)
    with p.at(*q.world(q.TENNIS[-1],q.NET,q.LEVEL),q.ANGLE):
        for sign in (-1,1):
            with p.at(0.,0.,0.,pi if sign==-1 else 0.):
                p.top(0.,13.846,.0045,14.96,.058,"nets_past")
                p.top(-7.451,6.913,.0045,.058,13.826,"nets_past")
                p.top(7.451,6.913,.0045,.058,13.826,"nets_past")
                arc(p,0.,12.25,.0049,6.614,"nets_past",pi,2*pi,.063)
                arc(p,0.,8.062,.0049,1.798,"nets_past",pi,2*pi,.054)
                p.top(0.,8.052,.0053,4.892,.052,"nets_past")
                for side in (-1,1):p.top(2.421*side,10.939,.0053,.05,5.728,"nets_past")


def surfaces(c,s):
    p=c.part(q.KEY,"bed")
    k=c.part(q.KEY,"floor")
    with p.at(q.X,q.Y,q.LEVEL,q.ANGLE),k.at(q.X,q.Y,q.LEVEL,q.ANGLE):
        for left,right,south,north,tone in (
                (q.WEST,q.EAST,0.,q.NORTH,"nets_hard0"),
                (q.VWEST,q.VEAST,q.SOUTH,q.APR,"nets_mint1"),
                (q.WEST,q.VEAST,q.APR,0.,"nets_mint2")):
            if south==q.APR:net_green.aisle(p,left,right,south,north,tone)
            else:p.block(left,right,south,north,-.471,0.,tone)
            s.free(*q.world((left+right)/2.,(south+north)/2.),
                   right-left,north-south,q.ANGLE,margin=1.24)
        for i,(x,r) in enumerate(zip(q.FENCE,q.FENCE[1:])):
            coating(k,.5*(x+r),q.NET,r-x,q.BACK,"hard",i)
        for i,x in enumerate(q.PADS):
            coating(k,x,q.VOLLEY,9.,18.,"red",16+i)
    net_green.beds(c)
    lines(c)


def block(c,p,x,y,w,d,z,h,tint,foot=True):
    p.box(x,y,z+.5*h,w,d,h,tint)
    if foot:c.obstacle(q.KEY,*q.world(x,y),w,d,q.LEVEL+z,h,q.ANGLE)


def walls(c):
    concrete=c.part(q.KEY,"rebounds")
    trim=c.part(q.KEY,"flashings",1)
    with concrete.at(q.X,q.Y,q.LEVEL,q.ANGLE),trim.at(q.X,q.Y,q.LEVEL,q.ANGLE):
        for x in q.WALLS:
            block(c,concrete,x,.5*q.WALL,.326,q.WALL,0.,q.HEIGHT,"nets_render")
            concrete.box(x,.5*q.WALL,q.HEIGHT+.046,.415,q.WALL+.063,.098,"aggregate")
            for y in (.112,.25*q.WALL,.5*q.WALL,.75*q.WALL,q.WALL-.112):
                concrete.box(x,y,.5*q.HEIGHT,.383,.231,q.HEIGHT-.012,"wall")
            for i in (-1,1):
                trim.box(x+.172*i,.5*q.WALL,.348,.034,q.WALL-.041,.671,"nets_skirt")
                trim.box(x+.173*i,.5*q.WALL,.95,.027,q.WALL-.147,.043,"white")


def connector(c,s):
    # Two triangles, sharing the east edge of the flat pad and fitting
    # the actual rotated line and rise of the service road on the right.
    x0,t,z0=q.junction(q.APR)
    x1,t,z1=q.junction(0.)
    corners=[(q.VEAST,q.APR,q.LEVEL),(x0,q.APR,z0),(x1,0.,z1),(q.VEAST,0.,q.LEVEL)]
    p=c.part(q.KEY,"ramp")
    with p.at(q.X,q.Y,0.,q.ANGLE):
        pts=[*corners,*[(x,y,1.816) for x,y,_ in corners]]
        p.add(pts,[(0,1,2),(0,2,3)],"service")
        p.add(pts,[(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4),(7,6,5,4)],"aggregate")
    s.free(*q.world((q.VEAST+x0)/2,q.MID),x0-q.VEAST,-q.APR,q.ANGLE)


def cameras(c):
    def add(name,title,eye,target,lens):
        c.camera("Nets"+name,"北场 · "+title,q.world(*eye),q.world(*target),lens)
    add("Avenue","金陵大道 · 北球场树列",(-39.108,-44.052,4.956),(-8.,-42.868,6.11),29.)
    add("South","南侧回看北球场",(21.81,-62.19,18.026),(8.02,-7.45,4.788),32.)
    add("East","材料楼墙外看转角",(51.785,-28.95,3.969),(47.916,-6.,4.11),24.)
    add("Block","金陵大道以北",(-71.,-98.,93.),(-19.,5.,3.),30.)
    add("Serve","网球场南底线",(8.68,4.749,3.986),(11.32,28.15,3.375),28.)
    add("Line","中间通道向西",(37.675,q.MID,3.921),(-21.,q.MID+.722,4.451),29.)
    add("Rear","从北侧看端部及隔墙",(-42.11,35.28,4.003),(-35.7,8.55,4.429),26.)
    add("Bench","东侧并场标线",(23.86,6.671,4.27),(30.2,20.14,3.168),24.)
    add("Red","红色场地",(-24.04,-6.2,4.023),(-12.,-17.061,3.259),23.)
    add("Cross","横穿练习墙北侧",(-13.994,23.47,4.034),(2.,18.19,4.561),30.)


def build(c,s):
    c.group(q.KEY,"金陵大道北 · 网球场与排球场","prop","VR 3-05 · 3-11 · 3",
            q.world(-20.227,3.9),"Z survey with tree cover. Western and east end lines approximate.")
    surfaces(c,s)
    connector(c,s)
    import net_frames
    walls(c)
    net_frames.fittings(c)
    net_frames.fences(c)
    net_frames.sideline(c)
    net_frames.paint(c)
    cameras(c)
