"""Campus precincts west of the teaching spine. Dimensions from the guide
and mapped footprints, storeys and circulation reconstructed from photographs.
"""
from math import cos, sin, pi, tau, radians
from blocks import wing, pitch_roof
from details import canopy, sign, handrail, stairs, glass_wall, gridded

# The four northwestern buildings are located and numbered from the
# 2024 map alone. 29 and 27 lie west of 28 and 26, respectively.
RESIDENCE = (
    # no., x, y, width, depth, floors, source way, absolute plinth
    (1,-237,-58,38,11,5,89782125,2.54), (2,-282,-78,48,13,5,89782180,2.54),
    (3,-280,-37,43,13,5,89782145,2.54), (4,-359,-110,42,14,5,89782153,2.54),
    (5,-357,-79,42,11,5,89782172,2.54), (6,-348,-44,64,15,5,89782154,2.54),
    (7,-323,6,68,15,5,89782148,2.54), (8,-346,47,67,14,5,89782142,3.53),
    (9,-455,38,43,12,5,89782147,3.73), (10,-454,72,45,14,5,89782156,3.53),
    (11,-453,108,45,14,5,89782134,3.63),
    (12,-379,-295,53,16,6,89782166,2.16), (13,-452,-296,59,18,6,89782178,2.16),
    (14,-452,-252,59,18,6,89782150,2.16), (15,-451,-215,59,18,6,89782187,2.16),
    (16,-588,-300,59,17,6,89782181,2.74), (17,-588,-258,61,17,6,89782151,2.74),
    (18,-588,-217,61,17,6,89782136,2.74), (19,-587,-84,55,16,6,89782133,2.74),
    (20,-587,-40,53,16,6,89782179,2.74), (21,-587,3,55,16,6,89782155,2.74),
    (22,-710,-83,56,17,6,89782175,2.74), (23,-706,-39,52,17,6,89782169,2.74),
    (24,-708,6,60,17,6,89782159,2.74), (25,-704,50,64,16,6,89782171,2.74),
    (27,-738,166,48,11,5,0,2.92), (26,-676,166,48,11,5,0,2.92),
    (29,-738,202,48,11,5,0,2.92), (28,-676,202,48,11,5,0,2.92),
)


def dorms(c,s):
    keys={}
    for i,x,y,w,d,n,mapped,z in RESIDENCE:
        origin="w"+str(mapped) if mapped else "2024 guide · approximate location"
        if 16<=i<=25:origin+=" · VR 2-06 / 3-04"
        key=c.group(f"home{i:02}","学生公寓 · "+str(i)+" 幢",ref=origin,xy=(x,y),
                    confidence="estimate" if mapped else "provisional")
        keys[i]=key
        height=3.13 if n==6 else 3.22
        style=("dorm_round" if 16<=i<=25 else "dorm" if 12<=i<=15 else "neutral")
        # 22/23 face each other across the courtyard shown in 3-04_l.
        # 24/25 are the matching pair to the north, lower confidence.
        paired=22<=i<=25
        roof="tile" if 16<=i<=21 else "flat"
        a=.094 if i==7 else -.059 if i==8 else 0
        wing(c,key,x,y,z,w,d,n,style,h=height,mat="porcelain" if i>=12 else "wall",
             bay=3.65,roof=roof,sides=(0,2),angle=a,
             facades={2 if i%2==0 else 0:"dorm_band"} if paired else None)
        p=c.part(key,"stairwell")
        for side in (-1,1):
            with p.at(x,y,z,a),p.at(w*.5*side,0,0,side*pi/2):
                if i<16 or i>25:
                    p.box(0,-.2,height*n/2,4.2,.6,height*n+.39,"sand")
                    for k in range(n):
                        p.wall(0,-.525,.9+height*k,2.08,1.51,"pane2")
                        for t in (-1,1):p.wall(t*(d*.42),-.082,1.4+height*k,1.17,1.6,"pane3")
                else:
                    # Projecting semicircular stair tower and an open gallery at the end.
                    mirror=(-1 if i in (23,25) else 1)*side if paired else 1
                    stair=-4.5*mirror
                    gallery=1.91*mirror
                    p.cyl(stair,-.19,-.2,2.94,height*n+1.1,"porcelain",22)
                    p.box(gallery,-.065,9.32,4.8,.18,18.9,"smoke")
                    for k in range(n):
                        zz=height*k
                        p.cyl(stair,-.19,zz+height-.17,3.06,.29,"rust",22)
                        for j in range(-3,4):
                            angle=j*pi/11
                            with p.at(stair+2.955*sin(angle),-.19-2.955*cos(angle),zz+1.47,angle):
                                p.wall(0,-.016,0,.79,1.35,"reflect" if (j+k)%3 else "pane1")
                                p.wall(0,-.033,.337,.79,.055,"metal")
                                p.wall(.25,-.04,0,.043,1.34,"rail")
                        p.box(gallery,-1.3,zz+.08,5.84,2.67,.18,"brick")
                        p.box(gallery,-2.55,zz+.33,5.84,.18,.36,"stone")
                        p.box(gallery,-2.56,zz+1.079,5.9,.112,.067,"iron")
                        p.box(gallery,-2.56,zz+.65,5.9,.082,.036,"rail")
                        p.wall(gallery,-.217,zz+1.206,1.53,2.42,"pane0")
                        p.wall(gallery,-.241,zz+1.081,1.364,2.147,"wood")
                        for j in range(17):
                            u=gallery+(j-8)*.323
                            p.box(u,-2.58,zz+.773,.038,.052,.57,"iron")
                            if j%2:
                                for t in (-1,1):
                                    p.tube((u,-2.568,zz+.672),(u+t*.319,-2.568,zz+1.043),.016,"rail",4)
                    for u in (-.67,4.49):p.box(u*mirror,-2.38,n*height/2,.34,.39,n*height,"pale")
                    pitch_roof(p,p,gallery,-1.38,n*height,6.55,4.37,1.55,"terra")
                    if paired:
                        p.cyl(stair,-.19,height*n+.743,2.997,.147,"stone",22)
                        for j in range(3):
                            p.cyl(stair+j*.533,-.41,height*n+.91,.038,1.48+(j%2)*1.04,"rail",6)
                if side==(1 if x<-650 else -1):
                    offset=d*.374*(-1 if i in (23,25) else 1)
                    p.box(offset,-.3,10.87,1.71,.69,1.71,"tile")
                    sign(p,str(i),offset,-.69,10.85,.831,"white",spacing=.62)
        if i<=11:
            with p.at(x,y,z,a):
                for j in range(max(1,round(w/22))):
                    u=((j+.5)/max(1,round(w/22))-.5)*w
                    p.box(u,-d/2-.43,n*height/2,3.2,1.16,n*height+.86,"stone")
                    for k in range(n):p.wall(u,-d/2-1.03,k*height+1.33,1.97,1.48,"pane1")
                for j in range(round(w/11)):
                    p.box(-w/2+5+j*11,d*.29,height*n+1.31,2.19,.94,1.14,"metal")
        s.free(x,y,w+6,d+3,a)
    for x,y,facing,source in [(-676,-61,1,22),(-676,28,1,24),(-617,-62,-1,19),
                              (-617,-18,-1,20),(-619,-237,-1,17),(-619,-279,-1,16)]:
        p=c.part(keys[source],"round_lobby")
        with p.at(x,y,2.69,facing*pi/2):
            p.box(0,0,2.43,32,8.64,4.96,"wall")
            p.box(0,0,5.07,32.6,9.32,.43,"cool")
            p.box(0,0,5.33,31.94,8.93,.118,"slate")
            for j in range(-8,9):p.wall(j*1.74,-4.37,2.29,1.62,2.01,"pane2")
            for j in range(8):p.cyl(0,-3.61,j*.154,10.9-j*.38,.156,"stair",36)
            p.cyl(0,-3.61,1.24,7.77,.19,"plaza",36)
            p.cyl(0,-3.61,4.63,7.88,.61,"stone",36)
            p.cyl(0,-3.61,4.47,7.93,.21,"cool",36)
            for j in range(-5,6):
                a=j*pi/10;p.cyl(7.27*sin(a),-3.61-7.27*cos(a),1.39,.196,3.35,"porcelain",10)
            for side in (-1,1):
                for j in range(6):
                    u=side*(7.77+j*.57)
                    p.box(u,-4.871,1.349,.584,.972,.44,"stone")
                    p.oval(u,-4.85,1.787,.49,.463,.411,"hedge",8,4)
                for k in range(2):p.box(side*(1.91+.14*k),-9.27,2.54,.05,.069,.87,"metal")
            p.box(0,-6.17,2.95,9.87,5.73,3.34,"cool")
            glass_wall(p,0,-9.07,1.39,9.71,2.96,1,7,"reflect")
            p.box(0,-9.29,4.11,8.91,.21,.68,"red")
            for k in range(-7,8):
                u=k*pi/16
                with p.at(7.8*sin(u),-3.61-7.8*cos(u),0,u):
                    p.wall(0,-.086,4.22,1.52,.41,"red")
                    p.box(0,-.085,4.45,1.55,.12,.072,"metal")
            p.box(0,.04,5.46,31.93,8.85,.236,"cool")
            for xx in (-15,15):
                p.box(xx,-.02,5.67,.13,8.42,.39,"stone")
            for xx in (-10,10):
                p.box(xx,-4.47,2.72,10.27,.169,.19,"wall")
                for j in range(7):p.box(xx-4.55+j*1.5,-4.47,2.22,.083,.114,2.43,"metal")
            for j in range(23):p.top(-15.33+1.39*j,-.13,5.59,.031,8.41,"slate")
        s.free(x+facing*3,y,22,19)
        if source in (22,24):
            s.hard(x+facing*15.71,y,21.51,29.21,"concrete",.106)
            s.hard(x-34,y,59.2,26.14,"service",.086)
        c.obstacle(keys[source],x+facing*2.1,y,11.27,22.54,2.6,5.6)
    for x in (-426,-479):
        p=c.part(keys[14],"skybridge")
        p.box(x,-254,6.66,4.23,89,.41,"pale")
        for y in (-235,-275):
            for b in (-1,1):
                handrail(p,(x+2*b,y-11),(x+2*b,y+11),6.88)
            p.box(x,y,4.42,1.37,2,4.16,"stone")
    s.road("公寓内路",[(-643,-314),(-642,-91),(-644,63)],4.9,"concrete",False)
    s.road("公寓东口",[(-665,-109),(-665,71)],4.5,"concrete",False)
    s.road("公寓西口",[(-772,145),(-771,184),(-647,184)],4.7,"service")
    s.road("公寓南区",[(-608,-236),(-551,-236)],4.7,"service")
    s.road("公寓南区",[(-608,-279),(-551,-279)],4.7,"service")
    s.hard(-632,-149,31,82)
    s.hard(-442,-232,61,7)
    s.hard(-449,-273,61,11)
    s.road("西生活区",[(-407,-250),(-402,-269),(-402,-284)],3.7,"walk")


def food(c,s):
    # Two long side wings. The main facade is set back under a 3-storey portal.
    key=c.group("dining15","第十五食堂",ref="w89782173 · VR 2-03 / 2-06",xy=(-588,-147))
    p=c.part(key,"portal");d=c.part(key,"louvres",1)
    z=2.72
    for a in (-1,1):
        wing(c,key,-587,-147+a*25,z+1.17,51.2,11.2,3,"science",mat="sand",h=4.95,bay=5.31)
    wing(c,key,-569,-147,z+1.17,15,40,3,"science",mat="sand",h=4.95,bay=4.7,sides=(1,2,3))
    with p.at(-614,-147,z,-pi/2),d.at(-614,-147,z,-pi/2):
        p.box(0,24,1.04,40,51,1.83,"slate")
        p.box(0,23,8.55,40.1,44,13.55,"cool")
        p.box(0,24,16.11,56,50,.48,"slate")
        p.box(0,24.5,7.05,40.24,46,1.87,"dark")
        for a in (-1,1):
            gridded(d,a*24,.1,8.77,10,14.81,13,6,"sand")
            p.box(a*22,.88,8.77,14.99,1.47,14.86,"sand")
            glass_wall(p,a*18.3,-.025,1.53,9.2,14.1,6,5,"reflect")
            p.box(a*15,-.65,7.92,1.13,1.4,13.35,"brick")
            for j in range(9):p.box(a*18.55,-.26,2.37+j*1.57,7.6,.52,.21,"stone")
        glass_wall(p,0,.57,1.56,28.95,13.74,5,12,"frost")
        p.box(0,-.61,14.77,31.14,1.48,1.08,"brick")
        for t in (-1,1):
            for j in range(4):
                xx=t*(16.6+j*1.83)
                p.box(xx,-.42,8.48,.177,.69,13.65,"cool")
                for layer in range(4):
                    p.wall(xx-.16,-.87,3.23+3.41*layer,1.32,1.91,"pane1")
                    p.wall(xx-.16,-.88,3.32+3.41*layer,1.34,.115,"metal")
            for j in range(5):
                p.box(t*19.11,-.68,1.61+3.31*j,7.31,.58,.332,"clad")
        for j in range(3):
            p.box(0,-.224,6.2+3.39*j,29,.68,.51,"clad")
        for j in (-2,-1,0,1):
            d.box(2.8+j*5.6,.28,9.66,.11,.57,8.69,"metal")
        p.box(0,-6.05,6.85,21.47,.29,.72,"stone")
        p.box(0,-6.11,7.4,12.34,.44,1.01,"slate")
        sign(p,"第十五食堂",0,-6.35,7.45,.92,"gold",spacing=2.26,serif=True)
        for j in (-4,-2,0,2,4):p.box(4.32*j,22.61,16.38,.41,51,.73,"metal")
        p.box(0,-4.58,19.61,50.58,.72,.71,"clad")
        for j in range(-2,3):p.box(5*j,-.17,9.81,.28,1.14,9.14,"clad")
        canopy(d,0,-3.19,6.36,21.5,6.3,"reflect",15)
        p.box(0,.1,3.83,11,.96,4.3,"dark")
        glass_wall(p,0,-.43,1.6,10.8,3.43,1,6,"reflect")
        p.box(0,-.56,5.17,11.32,.32,.72,"red")
        for j in range(-7,8):
            p.wall(j*.612,-.731,5.17,.26,.29,"gold")
        for j in range(-10,11):
            p.box(2.49*j,3.49,19.61,.42,16,.66,"clad")
        for j in range(11):p.box(0,.42+4.82*j,18.86,51.21,.48,.69,"clad")
        for i in (-1,1):
            p.box(i*24.7,23.8,19.58,.6,55,.64,"stone")
            for j in range(-3,4):
                p.box(6.62*j,23.7+i*23,17.41,.42,.56,4.37,"clad")
        p.box(0,-2.1,.24,36,8,2.55,"plaza")
        for j in (-1,0,1):stairs(p,j*10.37,-9.87,.047,8.63,9,.431,.164)
        for j in (-1,1):p.box(5.19*j,-8.72,1.04,1.33,3.85,1.27,"hedge")
    c.obstacle(key,-595,-147,42,39,z,16.3)
    s.free(-588,-147,70,67)
    # Older dining and commercial blocks use approximate footprints. No current tenant inferred.
    key=c.group("diningOld","原七食堂地段 · 生活服务",ref="w89782127 · VR 2-18 · 2024 guide",xy=(-446,-139),confidence="historical")
    wing(c,key,-448,-124,4.28,39,24,2,"office",h=4.6,mat="sand")
    p=c.part(key,"drum")
    p.cyl(-444,-151,3.13,17.85,10.59,"wall",36)
    p.cyl(-444,-151,13.68,18.5,.72,"stone",36)
    p.cyl(-444,-151,14.4,17.98,.12,"slate",36)
    for j in range(-13,14):
        a=j*tau/36
        with p.at(-444+17.88*sin(a),-151-17.88*cos(a),4.14,a):
            p.wall(0,-.02,2.18,2.58,2.73,"pane2")
            p.wall(0,-.02,6.83,2.58,2.33,"pane3")
            p.box(1.53,-.08,4.69,.26,.27,9.16,"cool")
    for a in (-1,1):
        p.box(-444+a*13.05,-165,8.86,.5,3.69,9.17,"stone")
    p.box(-444,-166.81,10.79,39,5.1,6.31,"wall")
    p.box(-444,-166.85,13.83,39.2,5.34,.32,"terra")
    for j in range(15):p.wall(-462+2.57*j,-169.41,10.9,2.17,3.38,"pane3")
    for j in range(7):p.box(-462+6*j,-168.74,5.49,.41,.43,4.75,"wall")
    c.obstacle(key,-444,-151,34,35,3.13,11.24)
    s.hard(-445,-178,41,13)
    key=c.group("twin","双亭园 · 服务区",ref="w89782149 · VR 3-06",xy=(-310,-159))
    wing(c,key,-318,-148,1.93,51,14,2,"office",mat="pale",angle=-.05)
    wing(c,key,-291,-161,1.93,43,13,2,"neutral",mat="pale")
    wing(c,key,-301,-179,1.93,14,27,2,"office",mat="pale")
    wing(c,key,-313,-158,1.93,24,8,1,"office",mat="pale",lift=3.58,h=3.83)
    portal=c.part(key,"portal")
    stairs(portal,-313,-167,1.91,13.09,6,.39,.147)
    portal.box(-313,-162.64,2.19,13.74,4.13,1.18,"stair")
    stairs(portal,-313,-160.52,2.78,9.14,8,.37,.148,base=1.61)
    for a in (-1,1):
        portal.box(-313+a*5.95,-159.01,4.13,1.27,6.25,6.58,"porcelain")
    portal.box(-313,-162.16,6.06,10.9,.56,1.77,"pale")
    sign(portal,"双亭园",-313,-162.53,6.15,.91,"brass",spacing=1.68,serif=True)
    s.free(-313,-166,22,19)
    for x in (-336,-324):
        p=c.part(key,"pavilions")
        for i in range(6):p.cyl(x+3.7*cos(i*pi/3),-163+3.7*sin(i*pi/3),1.12,.24,4.64,"wall",8)
        p.frustum(x,-163,5.54,4.94,.16,2.16,"slate",6)
    s.hard(-319,-166,52,26)
    s.road("双亭园支路",[(-313,-174),(-310,-196),(-284,-191),(-245,-161)],3.2,"walk",False)


def clinic(c,s):
    key=c.group("clinic","南京大学医院 · 浦口分院",ref="w89782144",xy=(-598,82))
    wing(c,key,-598,93,2.8,42,14,3,"office",mat="pale",h=3.7)
    wing(c,key,-611,75,2.8,14,23,3,"office",mat="pale",h=3.7)
    wing(c,key,-597,65,2.8,38,11,2,"office",mat="pale",h=3.7)
    p=c.part(key,"entry")
    p.box(-621,85,6.5,6,9.5,.41,"wall")
    p.box(-619,84.7,12.35,.26,3.84,.91,"red")
    p.box(-619,84.7,12.35,.24,.91,3.84,"red")
    s.hard(-632,87,23,32)
    key=c.group("bagua","八角楼",ref="w89782183 · 2024 guide",xy=(-442,-17))
    for i in range(4):
        a=pi/4+i*pi/2
        wing(c,key,-442+21.37*cos(a),-17+21.37*sin(a),3.23,28.71,15.21,4,"office",
             mat="sand",h=3.63,angle=a,roof="tile")
    p=c.part(key,"hub")
    p.cyl(-442,-17,1.37,12.54,16.11,"porcelain",8)
    p.frustum(-442,-17,17.46,13.76,4.11,3.56,"terra",8)
    p.cyl(-442,-17,20.99,4.6,.4,"rust",8)
    for i in range(4):
        a=i*pi/2
        with p.at(-442+11.72*sin(a),-17-11.72*cos(a),3.22,a):
            glass_wall(p,0,-.91,.35,6.2,12.49,5,4,"reflect")
            canopy(p,0,-2.3,3.49,8.67,4)
    s.free(-442,-17,64,66)
    c.obstacle(key,-442,-17,23,23,3.18,14.2)
    s.road("八角楼东侧",[(-421,-17),(-393,-17)],4.41,"walk")
    key=c.group("services","西侧实训与后勤区",ref="w89782129 · 2024 guide",xy=(-714,-230),confidence="provisional")
    wing(c,key,-680,-155,2.4,33,17,2,"simple",roof="dark")
    for x in (-725,-685):wing(c,key,x,-239,2.02,16,46,4,"neutral",mat="sand",roof="tile")
    for y in (-199,-270):wing(c,key,-707,y,2.02,66,13,3,"neutral",mat="sand",roof="tile")
    wing(c,key,-706,-301,2.02,70,19,2,"science",mat="wall",roof="dark")
    s.hard(-708,-239,68,53)
    s.road("后勤支路",[(-766,-199),(-765,-315),(-663,-315)],4.62)


def atelier(c,s):
    key=c.group("atelier","艺术楼 · 院落",ref="w89782164 · VR 2-15",xy=(-278,-356))
    for x,y,w,d,n in [(-278,-337,58,10,2),(-315,-350,10,39,2),(-282,-371,62,12,2),
                      (-257,-356,9,29,1),(-299,-350,10,12,1)]:
        wing(c,key,x,y,-1.86,w,d,n,"neutral",mat="pearl",h=3.8,roof="dark",bay=4.2)
    p=c.part(key,"verandah")
    for y in (-365,-342):
        p.box(-279,y,-1.78,57,3.63,.24,"stone")
        for j in range(15):
            x=-307+j*4
            p.cyl(x,y,-1.72,.21,3.2,"rust",8)
            p.cyl(x,y,-1.86,.32,.57,"slate",8)
        pitch_roof(p,p,-279,y,1.4,59,3.81,.9,"slate")
    s.free(-280,-355,78,55)
    s.hard(-279,-354,50,17,"walk")
    key=c.group("porch","艺术区门楼",ref="w593198422 · VR 2-15",xy=(-241,-373))
    p=c.part(key,"posts")
    with p.at(-241,-373,-1.83):
        for a in (-1,1):
            p.box(2.81*a,0,1.84,.91,1.6,3.85,"pale")
            p.box(2.81*a,0,.14,1.27,1.92,.56,"dark")
        p.box(0,0,3.5,7.25,1.6,.51,"timber")
        pitch_roof(p,p,0,0,3.79,8.4,3.09,.8,"slate")
    s.road("艺术楼入口",[(-241,-389),(-241,-360),(-251,-356)],3,"walk",False)
    for token,label,x,y,w,d,n,way in [
        ("salon","艺术沙龙",-207,-370,25,16,2,473604010),
        ("kiln","陶艺工作室",-349,-367,26,25,2,593198423),
        ("power","配电附房",-349,-336,32,14,1,593198424)]:
        key=c.group(token,label,ref="w"+str(way),xy=(x,y))
        wing(c,key,x,y,-1.87,w,d,n,"neutral",mat="wall",roof="dark")
    key=c.group("nursery","实训大棚",ref="w593198425",xy=(-453,-350))
    p=c.part(key,"hotbeds")
    for j in range(6):
        x=-480+j*10.86
        p.box(x,-350,1.12,10.61,30.11,3.48,"frost")
        pitch_roof(p,p,x,-350,2.89,10.84,30.47,1.79,"sky_glass")
        for k in range(12):
            y=-365+2.69*k
            for i in (-1,1):
                p.tube((x+i*5.39,y,2.9),(x,y,4.7),.08,"metal",5)
                p.box(x+i*5.32,y,1.21,.085,.12,3.39,"metal")
    c.obstacle(key,-453,-350,66,31,-.3,5.1)
    s.hard(-453,-371,67,7)


def neighborhoods(c,s):
    dorms(c,s)
    food(c,s)
    clinic(c,s)
    atelier(c,s)
