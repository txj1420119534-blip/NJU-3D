"""Edge of the lower dormitories at Yuying Road, west to east."""
from random import Random
from math import sin,cos,pi,hypot,atan2,ceil
from shapely.geometry import LineString,Polygon,Point,box
import green as g
import laneway as l
import verge
from ribbons import cover
from century_road import hedge

KEY="yuying"
LEAVES="rowgarden"


def kerb(c,s,path):
    p=c.part(KEY,"kerbstone",1)
    n=ceil(path.length/1.02)
    for j in range(n):
        pts=[]
        step=path.length/n
        for d in (j*step+.003,(j+1)*step-.003):
            a,b=path.interpolate(max(0.,d-.16)).coords[0]
            x,y=path.interpolate(d).coords[0]
            u,v=path.interpolate(d+.16).coords[0]
            length=hypot(u-a,v-b)
            pts.append([(x+(b-v)*k/length,y+(u-a)*k/length) for k in (-.033,.113)])
        xyz=[(x,y,s.z(x,y)+h) for h in (-.097,.176)
             for x,y in [pts[0][0],*pts[1],pts[0][1]]]
        shell=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        p.add(xyz,shell,("stone","ash3","ash2","stone","ash3")[j%5])


def grille(c,s):
    # Capstones and course joints on each shaft are separately editable.
    # A picket span is shared between consecutive piers.
    p=c.part(KEY,"brick_piers")
    for i in g.POSTS:
        x,y,z=g.pier(i)
        with p.at(x,y,z,g.ANGLE):
            p.box(0,0,.761,.541,.552,2.573,"bluebrick0")
            p.box(0,0,g.TOP-.021,.571,.575,.042,"bluebrick4")
            for j in range(21):
                p.box(0,-.274,.053+.094*j,.548,.009,.006,"bluebrick2")
        c.obstacle(KEY,x,y,.546,.55,z-.46,g.TOP+.47,g.ANGLE)
    r=c.part(KEY,"green_iron")
    w=g.SPAN-.536
    yaw=g.ANGLE
    for d,t,mat in ((.196,.053,"teal"),(1.636,.044,"teal"),(1.849,.041,"teal")):
        r.tube((-w*.5,0,d-w*.5*g.SLOPE),(w*.5,0,d+w*.5*g.SLOPE),t*.63,mat,6)
    r.box(0.,0.,-.122,g.SPAN,.215,.522,"bluebrick3")
    for j in range(17):
        u=((j+.5)/17.-.5)*w
        b=.124+u*g.SLOPE
        r.box(u,0.,b+.911,.03,.034,1.866,"teal")
        r.frustum(u,0.,b+1.841,.032,.004,.102,"iron",5)
    r.box(0.,0.,1.048,.087,.082,1.904,"teal")
    for i in list(g.POSTS)[:-1]:
        x,y,z=g.pier(i+.5)
        c.instance(r,x,y,z,yaw,1.)
        c.obstacle(KEY,x,y,w,.203,z-.387,2.481,yaw)


def recycling(c,s):
    # Twin receptacles with slots on the street side and an overhanging lid.
    p=c.part(KEY,"sorting_bin",1)
    x,y=g.SORT
    z=s.z(x,y)+.096
    yaw=-.458
    with p.at(x,y,z,yaw):
        p.box(0,0,.034,.861,.437,.125,"iron")
        for i,mat in ((-1,"cyan_pottery"),(1,"slate")):
            a=i*.23
            p.box(a,0,.388,.442,.444,.628,"sandbed")
            p.box(a,-.018,.704,.391,.37,.021,"tread")
            p.box(a,-.225,.438,.214,.01,.281,mat)
            for a0 in (-1,1):
                p.box(a+a0*.042,-.236,.438,.017,.012,.095,"white")
                p.box(a+a0*.042,-.236,.494,.034,.011,.017,"white")
            p.box(a,0.,.878,.451,.064,.239,"chrome")
        p.box(0,0,.506,.051,.444,.941,"brushed")
        p.box(0,0,.978,.984,.493,.067,"ash1")
    c.obstacle(KEY,x,y,.95,.47,z-.042,1.087,yaw)
    x,y=g.SIGN
    z=s.z(x,y)+.091
    with p.at(x,y,z,-1.919):
        p.cyl(0.,0.,-.207,.042,3.077,"ash1",8)
        for j in range(5):p.cyl(0.,0.,.28+.514*j,.046,.245,"red",9)
        p.tube((0.,-.06,2.296),(0.,-.103,2.296),.275,"red",20)
        p.tube((0.,-.056,2.296),(0.,-.041,2.296),.281,"silver",20)
        p.box(0.,-.105,2.296,.386,.013,.083,"ivory")
    c.obstacle(KEY,x,y,.159,.159,z-.11,2.861)
    x,y=g.LAMP
    z=s.z(x,y)+.145
    with p.at(x,y,z,-1.337):
        p.frustum(0.,0.,-.221,.142,.133,1.103,"stone",10)
        p.frustum(0.,0.,.846,.062,.043,3.484,"ash2",10)
        p.tube((0.,0.,4.05),(0.,-.531,4.391),.039,"silver",8)
        p.tube((0.,-.535,4.391),(0.,-1.192,4.48),.048,"ash2",8)
        p.oval(0.,-1.163,4.509,.157,.452,.097,"ash1",12,5)
        p.oval(0.,-1.193,4.462,.144,.337,.064,"beam",12,5)
    c.obstacle(KEY,x,y,.286,.286,z-.153,4.612)


def build(c,s):
    west(c,s)
    grille(c,s)
    recycling(c,s)
    for path in g.border():kerb(c,s,path)
    c.camera("TwinRail","育英路 · 停车线对面",(-291.21,-129.796,5.714),
             (-282.976,-121.423,5.485),21.445)
    c.camera("TwinSort","育英路 · 东岔路口",(-285.717,-127.381,s.z(-285.717,-127.381)+1.712),
             (-275.219,-123.62,5.619),22.637)
    c.camera("TwinHedge","育英路 · 回望西段",(-343.716,-122.984,s.z(-343.716,-122.984)+1.67),
             (-376.021,-123.784,8.235),32.111)

def west(c,s):
    import numpy as np
    from shapely.ops import substring
    x=np.linspace(-388.,-322.663,162)
    north,south=l.sides(x)
    path=LineString(np.c_[x,north])
    # Green wall gap visible in 2 front. The short paving reaches the gate.
    opening=path.project(Point(-346.19,-120.952))
    for stem in (substring(path,0.,opening-1.469),substring(path,opening+1.5,path.length)):
        kerb(c,s,stem)
    x=np.linspace(-376.142,-354.941,64)
    south=l.sides(x)[1]
    match=c.part(KEY,"west_apron")
    cover(s,match,Polygon([*zip(x,south+.036),(-355.166,-132.568),(-376.,-134.146)]),
          "flag_hint",.104)
    paving=Polygon([(-348.63,-122.891),(-344.433,-121.596),(-344.692,-117.442),
                    (-347.247,-117.514)])
    cover(s,match,paving,"aggregate",.113)
    p=c.part(KEY,"road_lamps",1)
    for x,y in [(-388.787,-123.658),(-349.913,-121.31),(-325.638,-116.28)]:
        with p.at(x,y,s.z(x,y)):
            p.frustum(0,0,-.111,.097,.068,.936,"iron",8)
            p.frustum(0,0,.811,.058,.043,2.448,"rail",8)
            p.frustum(0,0,3.234,.073,.201,.191,"ink",12)
            p.oval(0,0,3.409,.239,.238,.128,"beam",14,6)
            p.frustum(0,0,3.465,.243,.051,.084,"silver",12)
        c.obstacle(KEY,x,y,.151,.152,s.z(x,y)-.071,3.693)
    # Five clear pier intervals on the north. Short return behind the trees.
    x0,x1=-362.734,-347.919
    y0,y1=-122.571,-119.934
    p=c.part(KEY,"fence_west")
    yaw=atan2(y1-y0,x1-x0)
    pitch=hypot(y1-y0,x1-x0)/5
    bar=c.part(KEY,"gate_span")
    for j in range(14):
        a=(j-6.5)*(pitch-.474)/14
        bar.box(a,0.,.812,.026,.032,1.463,"teal")
        bar.frustum(a,0.,1.536,.042,.002,.084,"teal",5)
    for h in (.201,1.278,1.428):bar.box(0,0,h,pitch-.421,.056,.052,"teal")
    bar.box(0.,0.,-.094,pitch-.274,.211,.392,"bluebrick3")
    for j in range(6):
        x,y=x0+(x1-x0)*j/5,y0+(y1-y0)*j/5
        z=s.z(x,y)+.016
        with p.at(x,y,z,yaw):
            p.box(0,0,.662,.452,.413,2.137,"ash3")
            p.box(0,0,1.713,.501,.515,.085,"stone")
        c.obstacle(KEY,x,y,.464,.494,z-.331,2.13,yaw)
        if j<5:
            x+=pitch*.5*cos(yaw)
            y+=pitch*.5*sin(yaw)
            c.instance(bar,x,y,s.z(x,y),yaw,1.)
            c.obstacle(KEY,x,y,pitch,.22,s.z(x,y)-.136,1.87,yaw)
    # Blue utility cabinet seen by the outer bend.
    x,y=-386.573,-123.23
    with p.at(x,y,s.z(x,y),-.69):
        p.box(0.,0.,.38,.652,.324,.911,"aggregate")
        p.box(0.,-.17,.41,.563,.048,.801,"sandbed")
        p.box(0.,-.211,.48,.067,.049,.093,"bronze")
        p.box(0.,0.,.87,.743,.381,.071,"rail")
    c.obstacle(KEY,x,y,.681,.392,s.z(x,y)-.125,1.104,-.69)
    # The service grates run along one edge, outside the walking path.
    p=c.part(KEY,"road_grate",1)
    for x,y,a in ((-385.64,-124.694,-.11),(-276.147,-133.889,-.786),(-274.418,-133.786,-.786)):
        ring=Polygon([(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)) for u,v in
                      [(-.288,-.213),(.288,-.213),(.288,.213),(-.288,.213)]])
        cover(s,p,ring,"iron",.103)
        for k in range(11):
            poly=LineString([(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
                             for v in (-.177,.177) for u in [(k-5)*.048]])
            cover(s,p,poly.buffer(.011,cap_style="flat"),"rail",.108,False)
