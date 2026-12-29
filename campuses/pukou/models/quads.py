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
    wing(c,key,-164,-271.8,z,40,12,3,"school",h=3.72,angle=pi/2,mat="porcelain")
    wing(c,key,-105,-190,z,64,16,4,"school",h=3.72,mat="porcelain")
    wing(c,key,-154,-185,z,31,18,4,"school",h=3.72,mat="porcelain")
    wing(c,key,-68,-217,z,41,13,5,"school",angle=pi/2,mat="porcelain")
    # The many-sided 109 lecture room and its entrance.
    p=c.part(key,"cortile")
    q=c.part(key,"screens",1)
    from lecture import room109
    room109(c,z)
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
        # The first flight ends at y=-6.388. The old slab began at
        # -6.35, leaving an open 38 mm slot across the whole passage.
        p.box(0,0,2.88,45.2,12.81,.22,"plaza")
        p.box(0,0,10.8,45,13,.51,"pearl")
        p.box(0,0,14.381,45,13.2,6.843,"porcelain")
        p.box(0,0,17.921,45.5,13.5,.333,"stone")
        p.top(0,0,18.091,44.8,12.87,"slate")
        p.box(0,-6.139,6.481,44.56,.688,1.391,"porcelain")
        p.box(0,-6.486,7.201,44.72,.105,.083,"stone")
        p.box(0,5.762,9.793,44.886,.713,2.496,"stone")
        for j in range(6):
            q.box(-22.15+j*8.86,5.71,7.483,.656,.661,6.65,"stone")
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
        for i in range(15):q.box((i-7)*2.93,-6.618,14.37,.012,.023,6.8,"stone")
        stairs(p,0,-12.4,0,22.2,18,.334,.165,base=-.5)
        p.box(0,-31.8,-.134,42,39,.30,"plaza")
        for i in range(12):p.top((i-5.5)*3.52,-31.85,.026,.17,38.91,"smoke")
        for i in range(11):p.top(0,-12.66-3.54*i,.028,41.95,.17,"smoke")
        for s in (-1,1):p.box(s*20.58,-27.08,.25,.88,29.3,.68,"stone")
        # Narrow stair facing the avenue and matching side planting boxes.
        stairs(p,0,-52,-.16,39,2,.35,.087,curbs=False)
        for j in range(44):
            q.top((j-21)*.88,-31.86,.019,.011,38.92,"seam")
        for j in range(44):
            q.top(0,-12.65-j*.885,.021,41.98,.012,"seam")
        for i in range(5):
            # Through-view from the lower plaza into the court.
            y=2.81
            u=(i-2)*8.86
            if abs(i-2)>1:
                p.box(u,y,7.17,8.84,.39,1.43,"porcelain")
                p.box(u,y,6.61,8.86,3.61,.22,"sand")
                q.box(u,-5.93,8.22,8.83,.048,.06,"rail")
            p.box(u,0,18.168,8.88,13.1,.11,"smoke")
            for s in (-1,1):p.box(u,s*6.38,18.412,8.87,.19,.54,"stone")
        # The intermediate balcony behind the five open bays leaves the
        # platform and the central sight line usable from the stairs.
        p.box(0,2.96,6.392,44.61,3.81,.328,"sand")
        p.box(0,1.121,6.954,44.67,.247,1.142,"porcelain")
        p.box(0,1.047,7.54,44.84,.314,.074,"stone")
        for j in range(6):
            q.box((j-2.5)*8.84,0,18.206,.086,12.21,.077,"dark")
        p.box(-20.15,-13.48,.26,4.1,8,.65,"stone")
        p.oval(-20.07,-13.61,1.49,3.65,3.3,2.48,"leaf0_2",19,8)
        for j in range(14):
            a=pi*j/7
            p.oval(-20.15+2.55*cos(a),-13.47+2.21*sin(a),.82+.18*(j%3),
                   1.42,1.29,1.42,"leaf0_"+str(1+j%3),9,5)
        for x in (-14,14):
            p.box(x,-47,.15,5.5,3.2,.67,"stone")
            p.box(x,-47,.68,5.32,3.15,.69,"hedge")
        # Look south from the hall's upper gallery (1-11_b). A flagpole
        # stands in a recessed garden south of the square, not on its axis.
        with p.at(-30.94,-27,-.08):
            p.box(0,0,-.16,11.83,34.5,.43,"turf1")
            p.box(0,0,.24,1.88,2.22,.41,"stone")
            p.cyl(0,0,.32,.47,.34,"stone",12)
            p.cyl(0,0,.61,.22,.37,"metal",12)
            p.cyl(0,0,.97,.098,14.35,"chrome",12)
            p.oval(0,0,15.33,.117,.117,.121,"gold")
            for j in range(14):
                def pos(i,h):
                    d=i/14
                    return (.14*sin(5.5*d),3.72*d,15.09-h-.27*d+.14*sin(7.46*d))
                p.panel([pos(j,0),pos(j+1,0),pos(j+1,2.33),pos(j,2.33)],"red")
            for t in (-1,1):
                p.box(1.24,t*8.9,.45,1.01,13.82,.79,"hedge")
                p.box(-1.24,t*8.9,.45,1.06,13.82,.79,"hedge")
                p.box(0,t*15.67,.45,5.31,.91,.79,"hedge2")
            for j in range(12):
                p.oval(-4.72,-14.88+j*2.68,.54,.91,.97,.78,"leaf0_2",10,5)
                p.oval(4.72,-14.88+j*2.68,.54,.91,.97,.78,"leaf1_1",10,5)
    # Raised passage, stairs down to the quad and to the lower forecourt.
    stairs(p,-88.9,cy,z,15,18,.32,.165,yaw=-pi/2,base=z-.43)
    p.block(-93.24,-88.88,cy-7.51,cy+7.51,z-.29,z+.009,"light_walk")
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
        # 1-02_f shows turf between the east stair and the cross path,
        # then a worn narrow strip through grass leading to the sculpture.
        p.box(5.84,0,-.15,68.25,37,.382,"turf1")
        p.box(-1.73,0,.029,52.22,1.51,.062,"cinder")
        p.box(0,0,.035,2.23,38,.064,"cinder")
        p.box(23.74,0,.033,2.76,38,.066,"cinder")
        p.box(5.81,0,.057,24.44,.108,.012,"turf0")
        for j in range(28):
            u=-26.84+j*1.848
            p.top(u,0,.069,.029,1.48,"smoke")
            if j%3==1:p.top(u+.32,.56,.071,.61,.21,"turf0")
        for j in range(21):p.top(23.732,-18.67+j*1.86,.071,2.738,.029,"smoke")
        for t in (-1,1):
            p.box(5.84,18.43*t,.071,68.25,.22,.194,"stone")
            p.box(5.84,17.644*t,.031,68.25,1.496,.067,"walk")
        # Only the profile and scale of this bronze monument are studied.
        # Avoid attributing the sculpture or inventing an inscription.
        with p.at(yaw=pi/2):
            p.box(0,0,.155,4.25,3.11,.18,"stone")
            p.box(0,0,.32,3.74,2.84,.176,"iron")
            p.box(0,0,.523,2.9,2.45,.24,"bronze")
            p.box(0,0,1.58,1.92,1.99,2.1,"iron")
            p.box(0,0,2.76,2.24,2.23,.32,"bronze")
            p.box(0,0,2.99,2.12,2.06,.21,"iron")
            p.wall(0,-1.004,1.64,.57,1.51,"bronze")
            for j in range(6):p.wall(.013,-1.012,.98+.26*j,.148,.11,"brass")
            p.frustum(0,.08,3.06,(.84,.63),(.56,.44),2.21,"bronze",14)
            p.oval(0,.03,5.34,.76,.491,.632,"bronze",13,7)
            p.oval(0,.028,6.07,.359,.398,.577,"bronze",12,6)
            p.cyl(0,.017,6.44,.342,.24,"bronze",13)
            for t in (-1,1):
                p.tube((t*.48,0,5.48),(t*.54,-.3,4.66),.239,"bronze",9,end=.337)
                p.tube((t*.54,-.3,4.76),(.24*t,-.64,5.03),.331,"bronze",8,end=.248)
                p.oval(.13*t,-.56,5.1,.135,.217,.19,"bronze")
    c.obstacle(key,-129,-272,2.64,3.74,z,6.7)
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


def library(c):
    key=c.group("siyuan","思源图书馆",ref="w89782158 · VR 1-09 / 1-19",xy=(-186,28))
    p=c.part(key,"portico");trim=c.part(key,"relief",1);z=-.64
    # Northeast slab, inner court and diagonal west lecture wing.
    # 1-19_f and the oblique view 1-09_f show a much deeper shadow than
    # the old, solid north slab allowed. Recess the centre while preserving
    # the east and west extents. The interior depth is an estimate.
    wing(c,key,-219.56,40,z,30.88,35,5,"office",h=4.03,mat="clad",bay=4.63)
    wing(c,key,-149.48,40,z,24.96,35,5,"office",h=4.03,mat="clad",bay=4.63)
    wing(c,key,-183.04,46.62,z,42.16,21.76,5,"office",h=4.03,mat="clad",bay=4.63,sides=(1,2,3))
    p.block(-204.12,-161.96,22.41,35.81,z+12.31,z+19.88,"slate")
    p.block(-202.66,-161.74,19.48,36.4,z-.389,z+.017,"plaza")
    wing(c,key,-149.1,12.4,z,21.4,21,4,"office",h=4.15,mat="clad")
    wing(c,key,-220.1,13.5,z,49,18,4,"office",h=4.15,angle=-.64,mat="clad")
    p.box(-147.7,11,z-1.51,20.81,28.1,3.04,"stone")
    p.box(-183.1,10.11,z-.27,58,27,.59,"plaza")
    # Leave an actual slot through both upper slabs at the light well.
    for u,v,lo,hi in [(-238.85,-133.15,-2,3.32),(-238.85,-133.15,9.16,58),
                      (-238.85,-200.4,3.32,9.16),(-161.8,-133.15,3.32,9.16)]:
        p.block(u,v,lo,hi,z+19.8,z+20.84,"slate")
    p.box(-203,33,z+22.3,39,29,3.15,"clad")
    p.box(-203,33,z+23.98,39.75,29.63,.31,"stone")
    # The east annex is lower, recessed, and faced in a darker material.
    # A narrow parking court and two-storey vertical lights are visible in 1-09_f.
    wing(c,key,-132.74,23.31,-2.76,16.33,26.32,2,"office",h=4.24,mat="cool",bay=3.42)
    with p.at(-132.74,10.15,-2.76),trim.at(-132.74,10.15,-2.76):
        p.box(0,-.17,4.16,16.39,.33,8.52,"cool")
        for j in range(6):
            u=(j-2.5)*2.54
            p.wall(u,-.356,4.2,1.77,7.12,"pane1")
            trim.box(u,-.393,4.16,.059,.079,7.15,"metal")
            for qj in range(5):trim.box(u,-.393,1.34+qj*1.39,1.75,.097,.085,"metal")
            p.box(u,-.534,4.21,1.93,.39,.86,"slate")
            p.box(u-1.08,-.38,4.18,.18,.44,7.78,"stone")
            if j in (2,4):
                for h in (.99,5.12):
                    p.box(u,-.74,h,.88,.51,.74,"clad")
                    p.tube((u,-1.004,h),(u,-1.061,h),.26,"rail",14)
        p.box(0,-.37,8.15,16.58,.66,.53,"stone")
        p.box(-5.03,-1.04,3.38,4.96,2.12,.241,"cool")
        for j in range(12):p.box((j-5.5)*1.33,13.09,8.99,.061,25.9,.112,"rail")
    for h in (-2.71,1.3,5.31,9.34):
        for j in range(7):
            y=5.2+j*6.8
            p.box(-136.58,y,h+1.73,.49,1.04,.82,"cool")
            p.tube((-136.31,y,h+1.73),(-136.25,y,h+1.73),.316,"rail",12)
    for i in range(13):
        p.box(-136.75,1.91+4.18*i,8.92,.45,.17,19.82,"stone")
    p.box(-128.9,-1.63,-2.926,16.71,22.28,.22,"plaza")
    for i in range(5):p.top(-127.74,-11.6+i*2.57,-2.789,5.32,.094,"paint")
    for j in (-1,1):p.girder((-133,1+3.42*j),(-125,1-3.42*j),-2.807,-2.783,.125,"yellow")
    p.block(-228.66,-204.2,-3.03,18.16,-2.92,z+16.86,"clad")
    for h in range(4):
        for j in range(5):
            xx=-226.24+j*4.85
            p.wall(xx,-3.092,z+1.64+h*4.04,3.17,2.72,"pane1")
            p.box(xx+1.92,-3.12,z+1.71+h*4.04,.37,.43,3.99,"stone")
            trim.wall(xx,-3.116,z+1.49+h*4.04,.094,2.7,"metal")
    # Deep entry, trio of circular columns and long lintel with narrow vertical slots.
    for x in (-191.5,-180.5,-169.5):
        p.cyl(x,-1.25,z,1.08,16.7,"stone",28)
        p.cyl(x,-1.25,z,1.16,.48,"cool",28)
        p.cyl(x,-1.25,z+16.31,1.26,.34,"metal",28)
        c.obstacle(key,x,-1.25,2.14,2.14,z,16.7)
    gridded(p,-183,-3.1,z+18.96,91.4,5.55,4,58)
    for u,v,lo,hi in [(-228.7,-137.3,-2.98,3.32),(-228.7,-137.3,9.16,24),
                      (-228.7,-200.4,3.32,9.16),(-161.8,-137.3,3.32,9.16)]:
        p.block(u,v,lo,hi,z+16.36,z+21.55,"cool")
    for x in (-200.44,-161.76):
        p.box(x,6.24,z+21.697,.347,6.43,.521,"stone")
    for y in (3.33,9.17):p.box(-181.1,y,z+21.697,38.93,.327,.521,"stone")
    p.block(-161.76,-137.3,-3,22,z,z+16.48,"clad")
    gridded(p,-149.53,-3.19,z+8.25,24.42,16.5,12,13)
    sign(trim,"思源图书馆",-155.21,-3.31,z+13.44,1.43,"gold",spacing=2.01,vertical=True,serif=True)
    for j in range(24):
        x=-215+j*2.35
        p.wall(x,-3.15,z+18.53,.38,2.95,"pane0")
        trim.box(x-.24,-3.19,z+18.5,.094,.235,3.12,"stone")
    for j in range(18):trim.box(-180,-2+j*1.38,z+16.23,41,.14,.21,"metal")
    # Deep soffit, framed passage and high threshold beneath the three columns.
    p.block(-202.62,-200.02,-3.13,21.72,z,z+16.61,"clad")
    for side,x in ((1,-199.99),(-1,-161.8)):
        with p.at(x,9.75,z,side*pi/2),trim.at(x,9.75,z,side*pi/2):
            for i in range(5):
                xx=(i-2)*4.81
                for j in range(4):
                    p.wall(xx,-.034,1.81+4.03*j,3.21,2.6,"pane1")
                    trim.wall(xx,-.042,1.81+4.03*j,.086,2.59,"metal")
                    trim.wall(xx,-.054,2.34+4.03*j,3.22,.096,"metal")
                    p.box(xx+1.92,-.16,1.96+4.03*j,.34,.42,4.01,"stone")
    # Lateral columns and deep lintel seen through the first row. Keep
    # the sight lines from the elevated walk and west door unobstructed.
    for x in (-191.5,-180.5,-169.5):
        p.cyl(x,10.47,z,1.016,16.31,"cool",24)
        p.cyl(x,10.47,z,1.118,.357,"stone",24)
        p.cyl(x,10.47,z+15.944,1.172,.361,"seam",24)
        c.obstacle(key,x,10.47,2.045,2.045,z,16.3)
    p.box(-181.1,10.48,z+15.711,38.51,1.92,1.238,"stone")
    # Light well slots cast actual shadows into the intercolumniation.
    for i in range(15):
        u=-198.78+2.53*i
        for j in range(2):
            trim.box(u,4.77+2.89*j,z+16.261,2.294,2.47,.146,"sky_glass")
            trim.box(u+1.248,4.77+2.89*j,z+16.219,.097,2.964,.224,"slate")
            trim.box(u,4.77+2.89*j,z+16.119,2.491,.057,.061,"metal")
    for i in range(3):trim.box(-181,3.32+2.893*i,z+16.179,38.12,.106,.221,"slate")
    for y in (2.61,11.98,16.92,20.76):
        for i in (-2,-1,0,1,2):
            trim.cyl(-181+i*7.27,y,z+16.031,.128,.126,"beam",10)
    # Recess the smaller doors well behind the last pair of beams.
    p.block(-200.01,-161.799,21.96,23.61,z+8.19,z+16.37,"slate")
    for j in range(8):
        x=-197.651+j*4.766
        for y in (22.36,29.53):
            p.box(x-2.19,y,z+4.164,.566,.849,8.27,"shade")
            c.obstacle(key,x-2.19,y,.565,.847,z,8.27)
        p.box(x,22.34,z+4.461,4.78,1.046,.514,"slate")
        p.box(x,29.51,z+7.897,4.78,.849,.711,"shade")
        p.box(x,34.84,z+6.38,4.759,1.066,12.73,"iron")
        for k in range(3):
            v=x-1.528+1.528*k
            trim.box(v,34.22,z+3.24,.108,.241,6.41,"slate")
            for u,h,tone in ((1.844,2.517,"pane1"),(3.455,.48,"frost"),(5.811,1.936,"pane2")):
                trim.wall(v+.027,34.293,z+u,1.297,h,tone)
        for u in (.31,1.21,3.131,3.787,4.464,6.883):
            trim.box(x,34.179,z+u,4.727,.216,.077,"rail")
        for k in (-1,1):
            trim.cyl(x+k*.163,34.123,z+.728,.035,.861,"rail",7)
            for h in (.742,1.576):
                trim.tube((x+k*.163,34.094,z+h),(x+k*.163,34.231,z+h),.033,"rail",7)
    c.obstacle(key,-181.1,34.66,38.51,.81,z,8.64)
    p.box(-181.3,21.2,z+.075,38.41,.283,.106,"slate")
    for i in range(6):
        p.box(-181.03,21.84+i*1.9,z+.018,38.149,.034,.019,"seam")
    for j in range(4):
        trim.box(-181.36,20.81,z+.023+j*.011,10.83-2.64*j,.11,.026,"seam")
    for j in range(12):
        trim.box(-200.11+3.47*j,9.34,z+.043,.014,23.67,.01,"seam")
    for j in range(9):
        trim.box(-181,20.99-j*2.72,z+.046,38.23,.014,.01,"seam")
    for h in (-32.54,-32.13,-21.32,-20.95,-12.64,-12.351):
        p.top(-180,h,z-2.153,73,.127,"slate")
    for x in (-191.77,-191.19,-169.58,-169.1):
        p.top(x,-23,z-2.154,.19,24,"smoke")
    for s in (-1,1):
        u=-181+s*19.22
        p.box(u,-3.12,z+5.51,.53,.18,11.25,"clad")
    stairs(p,-181,-10.88,z-2.19,47.3,14,.385,.1564,base=z-2.72)
    p.box(-181,-3.61,z-1.097,47.31,4.04,2.17,"plaza")
    for s in (-1,1):p.tube((-181+22*s,-10.9,z-1.32),(-181+22*s,-5.6,z+.96),.07,"rail",7)
