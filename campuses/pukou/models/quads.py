"""Yuhui bridges and humanities forecourts. Teaching is in academy.py."""
from math import pi,sin,cos
from blocks import wing
from details import stairs,handrail,canopy,glass_wall,sign

PLATFORM=-3.55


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
    # West entrance to the lab block in 1-23_f. The pair of upper glazed
    # bands spans a walk-through portico between two narrow stair towers.
    with p.at(32.1,-229.5,z,-pi/2),q.at(32.1,-229.5,z,-pi/2):
        for side in (-1,1):
            u=side*8.03
            p.box(u,-.204,8.44,11.37,.41,7.16,"porcelain")
            for j in range(2):
                h=5.53+j*3.51
                glass_wall(p,u,-.441,h,9.13,2.15,1,8,"pane1")
                q.box(u,-.636,h-.14,9.33,.34,.19,"stone")
                q.box(side*13.19,-.459,h+.91,.79,.08,2.34,"pane1")
                for k in (-1,1):
                    q.box(u+k*2.68,-.529,h+1.01,.18,.27,2.49,"clad")
                for k in range(9):
                    q.box(side*13.19,-.541,h-.023+k*.236,.83,.17,.083,"metal")
            p.box(side*14.08,-.29,7.94,.41,.74,9.62,"wall")
            p.box(side*15.84,.82,8.37,2.69,3.41,16.62,"porcelain")
            for j in range(4):
                p.wall(side*15.89,-.91,2.12+j*3.83,1.31,2.08,"pane1")
                for k in range(5):q.box(side*15.89,-.966,1.35+j*3.83+.356*k,1.35,.11,.085,"metal")
        p.box(0,-.241,8.52,4.1,.59,7.47,"porcelain")
        sign(q,"实验大楼",0,-.562,8.56,1.032,"gold",spacing=1.55,vertical=True,serif=True)
        p.box(0,-.17,12.31,28.62,.69,.47,"stone")
        # Temporary red cloth visible in the 1-23 photograph. No conjectural
        # slogans, logos or permanent signs on the parapet.
        q.box(-.94,-.59,12.05,20.62,.049,1.087,"red")
        q.box(-.94,-.622,12.603,20.68,.062,.045,"rail")
        q.box(-.94,-.619,11.493,20.68,.072,.043,"leather")
        for i in range(4):q.tube((-11.16+i*6.81,-.611,12.6),(-11.16+i*6.81,.38,12.75),.031,"rail",5)
        stairs(p,0,-4.43,-.08,26.85,6,.394,.143,base=-.79)
        for side in (-1,1):
            for x in (side*3.83,side*11.94):
                q.tube((x,-4.52,.914),(x,-2.09,1.764),.048,"rail",7)
                q.tube((x,-4.44,.164),(x,-2.11,1.03),.031,"metal",7)
                for k in range(3):
                    q.cyl(x,-4.36+1.11*k,.058+.395*k,.038,.91,"rail",7)
        p.box(0,3.91,.217,26.9,11.94,1.129,"plaza")
        for k in range(-4,5):p.top(k*3.21,3.91,.789,.133,11.93,"smoke")
        for side in (-1,1):
            handrail(q,(side*12.4,-2.03),(side*12.4,9.31),.821)
        for j in (-1,0,1):q.box(j*5.8,3.94,4.49,.19,8.11,.091,"beam")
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
