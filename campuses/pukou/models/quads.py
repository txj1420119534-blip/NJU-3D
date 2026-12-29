"""The teaching platform, Yuhui bridges and the west and north forecourts."""
from math import pi,sin,cos
from blocks import wing
from details import stairs,handrail,canopy,glass_wall,gridded,sign

PLATFORM=-3.55


def teaching(c):
    key=c.group("teaching","教学楼 · 大平台",ref="w89782170 · VR 1-02 / 11 / 15",xy=(-96,-245))
    z=PLATFORM+.15
    # West teaching quadrangles. Split old closed OSM polygon to keep both courts.
    for y in (-299,-245):
        wing(c,key,-119,y,z,78,16,4,"school",h=3.72,mat="porcelain")
    wing(c,key,-164,-271.8,z,40,12,4,"school",h=3.72,angle=pi/2,mat="porcelain")
    wing(c,key,-105,-190,z,64,16,4,"school",h=3.72,mat="porcelain")
    wing(c,key,-154,-185,z,31,18,4,"school",h=3.72,mat="porcelain")
    wing(c,key,-68,-217,z,41,13,5,"school",angle=pi/2,mat="porcelain")
    # The many-sided 109 lecture room and its entrance.
    p=c.part(key,"cortile")
    q=c.part(key,"screens",1)
    p.cyl(-160,-217,z-1,15.85,11.4,"porcelain",8)
    p.cyl(-160,-217,z+10.35,16.1,.56,"stone",8)
    p.cyl(-160,-217,z+10.92,15.72,.22,"slate",8)
    for i in range(8):
        a=pi/8+i*pi/4
        with q.at(-160,-217,z,a):
            for j in (-3.5,0,3.5):q.wall(j,-14.74,7.08,2.31,3.8,"pane1")
    c.obstacle(key,-160,-217,27,27,z,11)
    for y in (-199,-235):p.box(-162,y,z+4,4.88,10,8.1,"stone")
    # Three east fingers overlook the approach. Two narrow sky bridges stay raised.
    for y in (-189,-213,-238):
        wing(c,key,-38.5,y,z,46,13,2,"office",h=3.67,mat="porcelain")
    for y in (-200,-225):
        wing(c,key,-25,y,z,8.3,15,1,"simple",h=3.39,lift=3.95,mat="porcelain")
    # Entrance on east face, 5 deep bays. Open slabs lead through to a courtyard.
    cx,cy=-76.8,-272
    with p.at(cx,cy,z,pi/2),q.at(cx,cy,z,pi/2):
        p.box(0,0,1.41,44,12,2.9,"cool")
        p.box(0,0,2.88,45.2,12.7,.22,"plaza")
        p.box(0,0,10.8,45,13,.51,"pearl")
        p.box(0,0,12.5,45,13.2,3.17,"porcelain")
        p.box(0,0,14.31,45.5,13.5,.45,"stone")
        p.top(0,0,14.55,44.8,12.87,"slate")
        for i in (-1,1):
            p.box(i*17.95,-5.9,4.14,8.9,.42,2.45,"porcelain")
            p.box(i*17.95,0,5.27,8.9,11.9,.37,"stone")
            p.box(i*17.95,-5.9,7.14,8.9,.44,1.47,"porcelain")
            p.box(i*17.95,0,6.59,8.9,11.9,.39,"porcelain")
            p.box(i*17.95,0,9.62,8.9,11.9,.41,"stone")
            p.box(i*17.95,-5.9,9.81,8.9,.46,1.28,"porcelain")
        for i in range(6):
            for y in (-5.93,2.2):
                p.box(i*8.86-22.15,y,6.95,.82,.96,8.32,"pearl")
        for y in (-3,1,4):
            for i in range(5):q.box(i*8.86-17.72,y,10.46,6.8,.26,.17,"metal")
        for i in range(15):q.box((i-7)*2.93,-6.67,12.52,.018,.03,3.1,"stone")
        stairs(p,0,-12.4,0,22.2,18,.334,.165,base=-.5)
        p.box(0,-27,-.075,42,29.4,.18,"plaza")
        for i in range(12):p.top((i-5.5)*3.52,-26.96,.022,.14,29.34,"smoke")
        for i in range(9):p.top(0,-12.66-3.54*i,.024,41.95,.14,"smoke")
        for s in (-1,1):p.box(s*20.58,-27.08,.25,.88,29.3,.68,"stone")
        # Narrow stair facing the avenue and matching side planting boxes.
        stairs(p,0,-42.3,-.312,39,2,.35,.156,curbs=False)
        for x in (-14,14):
            p.box(x,-47,.15,5.5,3.2,.67,"stone")
            p.box(x,-47,.68,5.32,3.15,.69,"hedge")
        p.cyl(0,-47,.01,.098,14.35,"chrome",12)
        p.cyl(0,-47,.01,.51,.34,"stone",12)
        p.cyl(0,-47,.31,.22,.37,"metal",12)
        p.panel([(0,-47,13.9),(3.25,-46.65,13.64),(3.18,-46.7,11.55),(0,-47,11.8)],"red")
    # Raised passage, stairs down to the quad and to the lower forecourt.
    stairs(p,-88.9,cy,z,15,18,.32,.165,yaw=-pi/2,base=z-.43)
    for x,y,w,d,h in [(-71,-244,13,12.8,25.4),(-72,-298,12.7,10.6,15.8)]:
        p.box(x,y,z+h/2,w,d,h,"porcelain")
        p.box(x,y,z+h,w+.35,d+.49,.48,"stone")
        p.box(x,y,z+h+.51,w-.85,d-1.2,.75,"cool")
        for j in range(1,int(h//3.55)):
            with q.at(x+w/2+.06,y,z+3.52*j,pi/2):
                q.wall(-d*.31,0,0,d*.32,2.51,"pane0")
                q.box(-d*.31,-.068,-.28,d*.31,.19,.134,"metal")
                q.box(-d*.31,-.2,.8,d*.32,.34,.14,"stone")
        c.obstacle(key,x,y,w,d,z,h)
    with p.at(-129,-272,z):
        p.top(0,0,.045,53,37,"turf2")
        p.top(0,0,.068,55,2.45,"walk")
        p.top(0,0,.07,2.43,38,"walk")
        p.cyl(0,0,.071,3.32,.06,"light_walk",24)
        p.cyl(0,0,.125,1.12,.37,"stone",12)
        p.box(0,0,1.16,1.27,1.27,1.5,"slate")
        p.oval(0,0,2.43,.73,.52,.67,"bronze")
    for y in (-198,-224,-268):
        for x in (-126,-105):
            if y!=-268:p.cyl(x,y,z+.12,.8,.42,"cool")


def yuhui(c):
    key=c.group("yuhui","玉辉楼 · 实验楼",ref="w89782128 · VR 1-04 / 06 / 23",xy=(67,-246))
    p=c.part(key,"towers")
    q=c.part(key,"names",1)
    z=PLATFORM+.075
    # North and south bars, two elevated east-west connections, four courts.
    wing(c,key,71,-188,z,80,13.4,5,"yuhui",h=3.78,mat="porcelain")
    wing(c,key,76,-210,z,73,13,5,"yuhui",h=3.78,mat="porcelain")
    wing(c,key,72,-304,z,59,14,5,"yuhui",h=3.85,mat="porcelain")
    wing(c,key,104,-259,z,90,13.5,5,"yuhui",h=3.82,angle=pi/2,mat="porcelain")
    wing(c,key,103,-199,z,11,10,5,"yuhui",h=3.82,mat="porcelain")
    wing(c,key,68,-199,z,9,11,5,"yuhui",h=3.82,mat="porcelain")
    wing(c,key,42,-199,z,9,11,5,"yuhui",h=3.82,mat="porcelain")
    # East-west main bar is set back at ground level on pilotis.
    wing(c,key,54.8,-255,z,85,17,6,"yuhui",h=3.62,mat="pearl",lift=3.89,bay=4.92)
    wing(c,key,69,-229.5,z,27,13,4,"yuhui",h=3.74,angle=pi/2,lift=3.95,mat="porcelain")
    wing(c,key,38.5,-229.5,z,29,12.8,2,"yuhui",h=3.92,angle=pi/2,lift=4.74,mat="porcelain")
    wing(c,key,64,-280.3,z,34,11.3,3,"yuhui",h=3.92,angle=pi/2,lift=4.27,mat="porcelain")
    for x,y,w,d,h in [(17,-254.7,11,16.8,26.9),(40,-214,11.78,13.6,20.2),(43,-301,12.8,13,21.14)]:
        p.box(x,y,z+h/2,w,d,h,"porcelain")
        p.box(x,y,z+h,w+.45,d+.52,.39,"pearl")
        p.box(x+.36,y,z+h+.61,w-1.55,d-1.42,.88,"stone")
        with p.at(x-w/2-.025,y,z,-pi/2):
            for i in range(int(h/3.6)):
                p.wall(2.52,0,i*3.66+1.81,2.27,2.81,"pane1")
                for j in range(3):p.box(2.52,-.05,i*3.66+.73+j*.86,2.21,.13,.102,"metal")
                p.wall(5.1,0,i*3.66+1.79,2.24,2.89,"smoke")
                p.box(5.1,-.1,i*3.66+.71,2.29,.14,.73,"clad")
            p.box(6.37,-.22,h/2,.62,.66,h+.35,"pearl")
        c.obstacle(key,x,y,w,d,z,h)
    sign(q,"玉辉楼",11.41,-252.2,z+17.34,1.3,"gold",yaw=-pi/2,spacing=2.35,vertical=True,serif=True)
    sign(q,"实验大楼",32.01,-227.1,z+8.97,1.19,"gold",yaw=-pi/2,spacing=1.74,vertical=True,serif=True)
    for a,b,w,d in [(47,-228,12,22),(85,-232,19,23),(82,-282,22,26)]:
        p.box(a,b,z-.02,w,d,.11,"turf1")
        for i in (-1,1):p.box(a+i*w*.39,b,z+.31,1.63,d*.68,.63,"hedge")
    stairs(p,30,-255,z,25.5,5,.313,.131,yaw=-pi/2,base=z-.32)
    p.box(32.65,-255,z+.32,2.45,25.5,.66,"plaza")
    for y in (-239,-270):
        p.box(32.75,y,z+.12,7.22,6.2,.4,"stone")
        p.box(32.75,y,z+.61,7.12,5.97,.64,"hedge")


def humanities(c):
    key=c.group("humanities","文科综合楼",ref="w835972451 · VR 1-03 / 08 / 17",xy=(-79,-91))
    p=c.part(key,"entry")
    z=-3.08
    # Recessed glazing below the strict rhythm of the stone face.
    for x in (-110,-39.5):
        wing(c,key,x,-91,z,37.6,17.3,3,"office",h=3.75,angle=pi/2,lift=3.91,
             mat="clad",supports=False,bay=4.45)
        with p.at(x,-91,z):
            p.box(0,0,1.89,16.4,36.7,3.78,"dark")
            for s in (-1,1):
                with p.at(s*8.36,0,0,s*pi/2):
                    glass_wall(p,0,0,0,37.1,3.57,1,19,"frost")
                    p.box(0,-.66,3.53,37.8,1.46,.129,"rail")
            for s in (-1,1):
                with p.at(0,s*18.47,0,pi if s>0 else 0):
                    glass_wall(p,0,0,0,16.48,3.58,1,8,"frost")
            p.box(0,0,.1,18.3,38.1,.22,"slate")
        c.obstacle(key,x,-91,16.8,37.2,z,16)
    wing(c,key,-75,-75,z,53.1,10.45,4,"office",h=3.8,mat="clad")
    wing(c,key,-75,-109,z,53.1,10.5,4,"office",h=3.8,mat="clad")
    p.box(-75,-116,z+2.31,16,5.65,4.55,"wall")
    glass_wall(p,-75,-118.89,z,14.45,3.87,1,8)
    canopy(p,-75,-120,z+3.78,16.9,3.2)
    stairs(p,-75,-123,z-.36,15.5,6,.38,.14,base=z-.65)
    sign(p,"文科综合楼",-30.73,-107.51,z+10.19,.86,"gold",yaw=pi/2,spacing=1.64,vertical=True,serif=True)
    c.obstacle(key,-75,-116,16,5.65,z,4.6)


def library(c):
    key=c.group("siyuan","思源图书馆",ref="w89782158 · VR 1-09 / 1-19",xy=(-186,28))
    p=c.part(key,"portico");trim=c.part(key,"relief",1);z=-.64
    # Northeast slab, inner court and diagonal west lecture wing.
    wing(c,key,-186,40,z,98,35,5,"office",h=4.03,mat="clad",bay=4.63)
    wing(c,key,-153.4,10,z,28.8,25.8,4,"office",h=4.15,mat="clad")
    wing(c,key,-220.1,13.5,z,49,18,4,"office",h=4.15,angle=-.64,mat="clad")
    p.box(-147.7,11,z-1.51,20.81,28.1,3.04,"stone")
    p.box(-183.1,10.11,z-.27,58,27,.59,"plaza")
    p.box(-186,28,z+20.32,105.7,60,1.04,"slate")
    p.box(-203,33,z+22.3,39,29,3.15,"clad")
    p.box(-203,33,z+23.98,39.75,29.63,.31,"stone")
    wing(c,key,-137.74,19.91,-2.76,16.33,26.32,2,"office",h=4.24,mat="clad",bay=3.42)
    p.block(-228.66,-204.2,-3.03,18.16,-2.92,z+16.86,"clad")
    for h in range(4):
        for j in range(5):
            xx=-226.24+j*4.85
            p.wall(xx,-3.092,z+1.64+h*4.04,3.17,2.72,"pane1")
            p.box(xx+1.92,-3.12,z+1.71+h*4.04,.37,.43,3.99,"stone")
            trim.wall(xx,-3.116,z+1.49+h*4.04,.094,2.7,"metal")
    # Deep entry, trio of circular columns and long lintel with narrow vertical slots.
    for x in (-191,-180,-169):
        p.cyl(x,-1,z,.92,16.7,"stone",28)
        p.cyl(x,-1,z,1.12,.48,"cool",28)
        p.cyl(x,-1,z+16.31,1.13,.34,"metal",28)
        c.obstacle(key,x,-1,1.87,1.87,z,16.7)
    gridded(p,-183,-3.1,z+18.96,91.4,5.55,4,58)
    p.block(-228.7,-137.3,-2.98,24,z+16.36,z+21.55,"cool")
    p.block(-158,-137.3,-3,22,z,z+16.48,"clad")
    gridded(p,-147.7,-3.19,z+8.25,20.83,16.5,12,13)
    sign(trim,"思源图书馆",-146.9,-3.31,z+12.18,1.76,"gold",spacing=1.98,vertical=True,serif=True)
    for j in range(24):
        x=-215+j*2.35
        p.wall(x,-3.15,z+18.53,.38,2.95,"pane0")
        trim.box(x-.24,-3.19,z+18.5,.094,.235,3.12,"stone")
    for j in range(18):trim.box(-180,-2+j*1.38,z+16.23,41,.14,.21,"metal")
    glass_wall(p,-181.4,22.38,z,38.7,15.62,4,14,"reflect")
    stairs(p,-181,-10.88,z-2.19,47.3,14,.385,.1564,base=z-2.72)
    p.box(-181,-3.61,z-1.097,47.31,4.04,2.17,"plaza")
    for s in (-1,1):p.tube((-181+22*s,-10.9,z-1.32),(-181+22*s,-5.6,z+.96),.07,"rail",7)
