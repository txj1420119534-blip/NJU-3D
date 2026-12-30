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
    planting(c,s)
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
    # The hedge stops here, but the enlarged 2_f view still shows rails
    # behind this gap. End the paving before the slope to the first bay.
    paving=Polygon([(-348.63,-122.891),(-344.433,-121.596),(-344.956,-119.404),
                    (-347.919,-119.934)])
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
    # The last panel follows the bank down to the new lower pier.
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
    x2,y2=-344.956,-119.404
    z2=s.z(x2,y2)+.018
    z1=s.z(x1,y1)+.016
    with p.at(x2,y2,z2,yaw):
        p.box(0,0,.596,.452,.413,2.269,"ash3")
        p.box(0,0,1.713,.501,.515,.085,"stone")
    c.obstacle(KEY,x2,y2,.464,.494,z2-.536,2.29,yaw)
    width=hypot(x2-x1,y2-y1)
    end=c.part(KEY,"bank_panel")
    with end.at(x1,y1,z1,yaw):
        for v in (.212,1.268,1.428):
            end.tube((.144,0,v),(width-.144,0,v+z2-z1),.03,"teal",7)
        for j in range(14):
            u=.236+(width-.472)*(j+.5)/14
            dz=(z2-z1)*u/width
            end.box(u,0,dz+.816,.025,.034,1.471,"teal")
            end.frustum(u,0,dz+1.54,.041,.002,.085,"teal",5)
        deck=[]
        for u in (.138,width-.138):
            top=(z2-z1)*u/width+.105
            deck.extend([(u,y,v) for v in (top-.688,top) for y in (-.136,.136)])
        end.add(deck,[(0,2,3,1),(4,5,7,6),(0,4,6,2),(1,3,7,5),(2,6,7,3),(0,1,5,4)],"bluebrick3")
    c.obstacle(KEY,(x1+x2)/2,(y1+y2)/2,width,.287,z2-.481,2.477,yaw)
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

def planting(c,s):
    import rowtree
    from arbor import topiary
    key=c.group(LEAVES,"育英路 · 树列和东边竹丛","veg","VR 2-02 / 2-08 / 2-10 / 2",
                (-303.13,-117.549),"trunk centres estimated, species provisional")
    # The three near trunks below are tied to 2-02. Intervening trunk
    # positions are estimated where only the crown is visible from above.
    gen=Random("Yuying/2-02/December")
    trees=[]
    for k,shade in enumerate((0,1,2,4,3)):
        p=c.part(key,"crown"+str(k))
        rowtree.tree(p,Random(32972+k),shade,k not in (1,4))
        trees.append(p)
    # The narrow interval between the fourth block and Yuying Road
    # supports a taller crown along the street, with shorter lateral
    # branches on the facade side. Preserve the base and main fork.
    p=c.part(key,"crown5")
    rowtree.tree(p,Random(32973),1,False)
    def row_shape(x,y,z):
        k=min(max((z-1.896)/1.626,0.),1.)
        return (x*(1.-.161*k),y*(1.-k*(.593 if y>0. else .181)),z)
    p.vertices[:]=[row_shape(*point) for point in p.vertices]
    trees.append(p)
    turns={-364.048:2.477,-358.029:-.069,-352.704:-2.55,-349.181:0.,-343.002:.035}
    for x,y,alpha,j in [
        (-384.749,-122.951,1.28,1),(-389.897,-117.578,1.47,2),
        (-373.649,-122.564,1.26,4),(-369.268,-122.195,1.079,0),
        (-364.048,-121.544,.937,2),(-358.029,-121.139,.846,3),
        (-352.704,-120.237,.846,1),(-349.181,-119.204,.875,5),
        (-343.002,-119.156,.901,5),(-328.756,-101.731,1.287,2),
        (-334.017,-117.716,1.248,1),(-328.991,-115.012,1.36,0),
        (-323.332,-114.957,1.112,2),(-328.955,-89.503,1.365,3),
        (-329.916,-109.315,1.328,0),(-325.785,-107.171,1.48,2),
        (-317.48,-113.239,.909,1),(-296.784,-116.829,1.544,2),
        (-292.659,-117.987,1.315,0),(-287.935,-115.986,1.107,2),
        (-283.899,-120.993,1.342,0),(-280.988,-117.316,1.284,1),
        (-294.523,-113.907,1.01,3),(-286.619,-113.242,1.18,0),
        (-276.16,-111.832,1.076,3),(-270.987,-124.479,1.247,1),
        (-271.382,-127.829,1.074,0),(-266.973,-131.474,1.231,3),
        (-264.243,-128.041,1.281,2),(-266.884,-120.713,1.338,0),
        (-263.554,-132.617,1.181,1),(-258.868,-133.834,1.187,3),
        (-253.69,-135.087,1.289,0),(-377.195,-133.391,1.051,1)]:
        z=s.z(x,y)-.021
        c.instance(trees[j],x,y,z,turns.get(x,gen.uniform(-pi,pi)),alpha)
        c.obstacle(key,x,y,.472*alpha,.472*alpha,z-.132,3.944*alpha)
        s.reserve.append(Point(x,y).buffer(3.943))
    # Intermittent berries and rounded shrubs in the gap underneath.
    kit=[]
    for j in (0,1,2,4):
        p=c.part(key,"shrub"+str(j),1)
        topiary(p,gen,j)
        kit.append(p)
    for j,(x,y,d) in enumerate([
        (-302.075,-115.088,.82),(-300.811,-114.816,.743),(-299.433,-116.165,.832),
        (-294.871,-117.024,.835),(-290.548,-118.444,.973),(-286.068,-120.214,.931),
        (-281.184,-122.035,1.081),(-279.818,-121.747,.84),(-277.182,-116.588,.81),
        (-269.574,-124.392,.89),(-268.232,-125.72,1.047),(-270.897,-126.386,.87),
        (-271.744,-126.259,.859),(-267.031,-122.672,.98),
        (-328.046,-114.206,.651),(-330.423,-116.102,.782),(-334.858,-116.693,.88),
        (-344.622,-119.054,.854),(-338.921,-117.677,.708),(-357.043,-119.106,.87),
        (-309.484,-114.537,.812),(-311.156,-114.917,.836),(-312.733,-114.117,.872),
        (-316.044,-114.523,.911),(-318.364,-114.854,.888),(-319.816,-114.765,.949)]):
        z=s.z(x,y)
        c.instance(kit[(j+j//4)%4],x,y,z-.066,gen.uniform(-pi,pi),d)
        c.obstacle(key,x,y,1.637*d,1.592*d,z-.113,d*1.45)
    # West continuous sheared line. Use the two different alignments on
    # either side of the access. Leave clearance at the right end.
    for line,h,w in [
        ([(-388.444,-121.296),(-383.836,-121.222),(-377.274,-121.526),
          (-374.136,-121.739),(-372.123,-123.939),(-368.461,-123.812),
          (-363.148,-123.692),(-358.351,-123.214),(-355.621,-122.834),
          (-352.658,-122.252),(-348.377,-121.081)],1.193,1.163),
        ([(-344.811,-120.097),(-341.652,-119.575),(-338.148,-118.667),
          (-333.643,-117.519),(-330.874,-116.874)],.997,1.033),
        ([(-327.723,-116.524),(-325.481,-116.036),(-322.111,-115.641),
          (-320.861,-115.363)],1.128,1.018)]:
        hedge(c,s,key,line,h,w,gen)
    # Seen edge-on below the shop sign in 2-02. The species is unknown.
    p=c.part(key,"soil")
    soil=Polygon(g.SOIL)
    cover(s,p,soil,"soil",.137)
    kerb(c,s,LineString(g.SOIL[:7]))
    screen=[]
    for i in range(3):
        p=c.part(key,"canes"+str(i))
        rowtree.screen(p,Random(671451+i),(0,2,1)[i])
        screen.append(p)
    for j,(x,y) in enumerate(g.AXES):
        z=s.z(x,y)
        c.instance(screen[j%3],x,y,z+.092,gen.uniform(-pi,pi),gen.uniform(.837,1.031))
    s.reserve.append(soil)
    c.obstacle(key,-279.237,-144.778,8.462,6.692,3.782,5.421)
    c.obstacle(key,-278.924,-140.962,4.641,2.741,3.781,5.434,-.368)
    c.obstacle(key,-274.291,-144.992,3.798,5.452,3.648,5.324,.648)
    # Square resurfaced areas and three distinct inspection covers.
    from shapely.affinity import rotate
    p=c.part(KEY,"covers",1)
    for j,(x,y,r) in enumerate(g.LIDS):
        if j<2:
            patch=rotate(box(x-.607,y-.603,x+.607,y+.603),-31.5)
            cover(s,p,patch,"tar",g.ROAD+.004,False)
        cover(s,p,Point(x,y).buffer(r+.044,quad_segs=9),"iron" if j<2 else "stone",
              g.ROAD+.007,False)
        cover(s,p,Point(x,y).buffer(r,quad_segs=9),"tar",g.ROAD+.012,False)
        cover(s,p,Point(x,y).buffer(r-.026,quad_segs=9),"rail",g.ROAD+.014,False)
