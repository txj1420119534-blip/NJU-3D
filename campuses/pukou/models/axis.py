"""Central Avenue, its split levels, science auditorium, gate and star."""
from math import sin,cos,pi,tau,radians
from details import stairs,handrail,canopy,sign,gridded,glass_wall

STAR=-71.
GATE=-394.
# 1-01_f: tower centre gap 112/432 px, island half-span 155/432 px.
# Perspective tangency puts a 6.8 m radius island 11.7 m in front of the eye.
STONE=GATE-34.5
LOW=-2.79
PARK=-3.18
ENTRY=-5.15


def axis_level(y):
    if y>=-35:return LOW
    if y>-58:return LOW+(y+35)*(PARK-LOW)/-23
    if y>=-150:return PARK
    if y>-182:return PARK+(y+150)*(-3.55-PARK)/-32
    if y>=-279:return -3.55
    if y>-368:return -3.55+(y+279)*(-5.15+3.55)/-89
    return ENTRY


def hall(c):
    """51 m silver-clad, offset glazed entry bay, two broad flights."""
    key=c.group("hall","科学会堂 · 周亦卿楼",ref="w89782174 · VR 1-18 · NJU 421611",xy=(8.4,40))
    p=c.part(key,"shell")
    # The foyer and auditorium have real openings. Backstage is a coarse estimate.
    p.block(-17.2,33.4,0,82.6,-3.32,-2.74,"slate")
    p.block(-17.2,33.4,0,16,-3.12,-.04,"slate")
    p.block(-17.2,-12.88,16,82.6,-3.12,-.04,"slate")
    p.block(27.86,33.4,16,82.6,-3.12,-.04,"slate")
    p.block(-17.2,33.4,74,82.6,-3.12,-.04,"slate")
    p.block(-17.2,-16.8,0,82.6,-.04,13.6,"clad")
    p.block(33,33.4,0,82.6,-.04,13.6,"clad")
    p.block(-17.2,33.4,82.2,82.6,-.04,13.6,"cool")
    p.block(-17.2,33.4,0,82.6,13.32,13.64,"cool")
    p.block(-17.36,33.56,-.12,82.78,13.63,13.88,"metal")
    p.block(-6.6,21.5,11,69,13.84,16.55,"slate")
    p.block(-6.8,21.7,10.8,69.2,16.52,16.77,"cool")
    gridded(p,7.45,10.77,15.22,28.1,2.87,4,20)
    for x in (-14,25):
        p.box(x,58,14.45,4,11,1.45,"metal")
        for j in range(6):p.box(x,53+j*1.8,15.23,3.7,.17,.18,"slate")
    p.block(-17.2,-7.84,-1.2,0,2.65,13.85,"cool")
    p.block(7.84,33.4,-1.2,0,2.65,13.85,"cool")
    fa=c.part(key,"panelwork")
    # The two flanks of the curtain wall are stone, with shallow inset
    # joints. The calibrated screen-left and screen-right widths differ.
    stone=c.part(key,"stonework",1)
    for x,w,n in ((-12.52,9.36,7),(20.62,25.56,21)):
        fa.box(x,-1.257,8.25,w,.119,11.2,"seam")
        for j in range(15):
            h=2.65+(j+.5)*11.2/15
            for i in range(n):
                u=x+((i+.5)/n-.5)*w
                color=("ash1","ash2","ash3","clad","ash3")[(i*7+j*3+j*i*11)%5]
                stone.box(u,-1.328,h,w/n-.018,.053,11.2/15-(.024 if j%3==0 else .014),color)
        fa.box(x,-1.261,13.898,w+.059,.311,.109,"metal")
        fa.box(x,-1.275,2.657,w+.078,.213,.072,"rail")
        for side in (-1,1):
            for j in range(15):
                stone.box(x+side*(w*.5-.022),-.71,2.65+(j+.5)*11.2/15,.076,1.248,
                          11.2/15-.021,"ash3" if j%3 else "ash2")
    # Roof panels and a raised central block visible in 1-07_l. Rear service
    # doors/vents are a plausible fit-out, isolated from the measured front.
    rear=c.part(key,"service")
    with rear.at(8.1,82.73,0,pi):
        gridded(rear,0,-.02,8.19,50.66,11.29,15,39,"clad",size=.026)
        rear.box(0,-.032,1.31,50.67,.47,2.58,"slate")
        for i in (-1,1):
            rear.box(i*18.95,-.31,1.29,4.06,.31,2.7,"iron")
            for j in (-1,1):
                rear.box(i*18.95+j*.884,-.51,1.22,1.722,.163,2.39,"metal")
                rear.box(i*18.95+j*.079,-.641,1.18,.044,.103,.614,"rail")
            canopy(rear,i*18.95,-1.48,2.74,5.44,2.62,"stone",6)
            for j in range(3):
                u=i*(7.32+j*3.62)
                rear.wall(u,-.064,10.32,2.49,1.36,"dark")
                for k in range(7):rear.box(u,-.136,9.69+.197*k,2.53,.13,.058,"rail")
            rear.box(i*22.09,-.127,7.6,.34,.26,10.4,"stone")
            rear.cyl(i*22.09,-.312,0,.111,12.34,"rail",10)
            rear.box(i*12.03,-.381,.93,1.24,.39,1.63,"cool")
        rear.box(0,-.452,1.93,8.17,.45,4.26,"iron")
        rear.box(0,-.72,1.95,7.77,.26,4.13,"slate")
        for k in range(19):rear.box(0,-.91,.136+k*.207,7.73,.08,.064,"rail")
        rear.box(0,-2.53,-1.38,10.23,5.52,2.72,"stone")
        for s in (-1,1):
            stairs(rear,s*18.91,-8.04,-2.71,4.67,17,.339,.1594,base=-3.17)
            rear.box(s*18.91,-1.24,-1.45,4.86,2.39,2.93,"plaza")
    for j in range(18):
        x=-15.12+j*2.64
        rear.box(x,5.8,13.933,2.44,9.02,.127,"cool" if j%4 else "slate")
        for k in range(8):rear.box(x,2.06+k*1.03,14.01,2.38,.026,.038,"metal")
    for side in (-1,1):
        rear.box(7.44+14.32*side,40.28,16.93,.19,58.52,.414,"clad")
        rear.box(7.44,40.26+29.26*side,16.95,28.61,.18,.394,"clad")
        for j in range(4):
            y=17.33+j*9.4
            rear.box(8.11+20.14*side,y,14.28,4.61,6.02,.83,"cool")
            rear.box(8.11+20.14*side,y,14.73,4.73,6.14,.159,"slate")
            for k in range(8):rear.box(8.11+20.14*side,y-2.59+k*.74,14.84,4.54,.067,.125,"rail")
    for side,x in [(-1,-17.28),(1,33.48)]:
        with fa.at(x,41.3,0,side*pi/2):
            fa.box(0,-.023,1.31,82.44,.34,2.6,"cool")
            for j in range(3):
                y=(j-1)*23.61
                fa.box(y,-.181,9.11,6.21,.31,2.34,"slate")
                for v in range(12):fa.box(y,-.387,8.09+v*.183,6.17,.13,.064,"metal")
                fa.box(y,-.34,10.32,6.32,.54,.154,"stone")
            gridded(fa,0,0,8.22,82.7,11.18,15,66,"cool")
            for a in (-34,-14,13,31):
                fa.box(a,-.14,1.36,4.5,.14,2.8,"dark")
                glass_wall(fa,a,-.24,0,4.15,2.58,1,4,"reflect")
                canopy(fa,a,-1.24,2.65,5.45,2.23,n=4)
    glass_wall(fa,-12.5,-.18,0,9.35,2.72,1,7,"frost")
    glass_wall(fa,20.6,-.18,0,25.6,2.72,1,17,"frost")
    glass_wall(fa,0,-.04,0,15.67,12.76,5,12,"glass","rail",True)
    for x in (-2.9,2.9):
        fa.box(x,.5,6.4,.42,.54,12.8,"pearl")
    for z in (2.57,5.14,7.68,10.22,12.75):
        fa.box(0,-.14,z,15.78,.26,.21,"metal")
    fa.box(0,-.28,11.47,15.5,.05,2.29,"sky_glass")
    for j in range(13):fa.box((j-6)*1.3,-.34,11.47,.051,.08,2.3,"rail")
    canopy(fa,0,-1.6,2.84,16,3.25,n=16)
    for x in (-6,-4.5,-3,3,4.5,6):
        fa.box(x,-.18,1.12,.032,.036,2.16,"chrome")
        fa.box(x+.12,-.21,1.05,.025,.07,.54,"metal")
    lettering=c.part(key,"lettering",1)
    sign(lettering,"科学会堂",20.1,-1.39,7.54,2.02,"metal",spacing=1.42,serif=True,thick=.085)
    sign(lettering,"周亦卿楼",-16.05,-1.39,11.29,.68,"logo",spacing=1.32,vertical=True,serif=True)
    f=c.part(key,"steps")
    # 18 risers, first 7 stop on the broad intermediate landing.
    stairs(f,0,-18,LOW,23,7,.39,.155,mat="stair",base=-2.96)
    f.block(-11.5,11.5,-15.27,-8.18,-2.95,-1.705,"plaza")
    stairs(f,0,-8.18,-1.705,21.7,11,.38,.155,mat="stair",base=-2.93)
    f.block(-13.2,31.6,-4,0,-2.92,0,"plaza")
    # Short retaining cheeks and embedded beds.
    for s in (-1,1):
        f.box(13.1*s,-6.1,-.87,3.9,4.1,1.77,"stone")
        f.box(13.1*s,-6.1,.09,3.72,3.95,.24,"hedge")
        f.box(13.38*s,-11.69,-2.19,3.1,6.88,1.42,"stone")
        f.box(13.38*s,-11.69,-1.35,2.97,6.6,.31,"hedge2")
    # Photo 421611 shows a planted bank terminating the east landing.
    f.box(23.2,-8.35,-1.39,15.2,8.7,2.77,"plaza2")
    f.box(23.2,-12.72,-.19,15.31,.34,.37,"stone")
    for i in range(15):f.top(16.1+i,-8.37,.011,.014,8.47,"slate")
    for j in range(9):f.top(23.2,-4.17-j,.012,15.18,.014,"slate")
    for k in range(21):
        x=15.6+k*.76
        z0=-.255
        z1=-2.619
        f.panel([(x,-17.63,z1),(x+.761,-17.63,z1),(x+.761,-12.76,z0),(x,-12.76,z0)],
                "turf0")
    f.girder((15.49,-17.67),(30.87,-17.67),-2.84,-2.56,.21,"stone")
    for x in (15.49,30.87):
        f.panel([(x,-17.63,-2.81),(x,-12.76,-2.81),(x,-12.76,-.17),(x,-17.63,-2.54)],"stone")
    for x in (-7.9,-3.91,3.91,7.9):f.top(x,-11.72,-1.692,.39,7.04,"slate")
    for i in range(-14,15):
        f.top(i*.8,-11.7,-1.698,.018,6.98,"smoke")
    for j in range(9):
        f.top(0,-14.8+j*.82,-1.697,23,.02,"smoke")
    f.top(0,-11.72,-1.693,.57,7.05,"slate")
    # Lay larger square joints towards the foot of the first step.
    f.top(0,-24.86,LOW+.118,.614,13.51,"shade")
    for i in range(22):
        y=-18.426-i*.613
        f.top(0,y,LOW+.125,.579,.579,("smoke","seam","slate","stone")[i%4])
        f.top(0,y,LOW+.128,.453,.473,("slate","seam","cool")[i%3])
    for sign0 in (-1,1):
        for i in range(7):
            y=-14.7+i*.913
            for j in (-1,1):
                u=13.38*sign0+j*.716
                f.oval(u,y,-1.199+.037*(i%3),.938,.619,.457,
                       ("leaf0_2","leaf1_2","leaf0_3")[(i+j)%3],8,4)
        for i in range(6):
            u=13.1*sign0+(i-2.5)*.635
            f.oval(u,-7.723,.323,.492,.513,.387,
                   "leaf1_2" if i%2 else "leaf0_2",8,4)
    # The upper landing has a low planted bank behind a grey coping.
    for j in range(15):
        u=16.116+j*.983
        f.oval(u,-12.399,.217,.831,.673,.623+(.17 if j%5 else .629),
               ("leaf1_1","leaf0_1","leaf2_2","leaf0_2")[(j*3)%4],9,4)
    for i in range(7):
        u=-15.89-i*.821
        f.oval(u,-15.057,-1.844,.711,.896,.629+(.117*(i%3)),
               "leaf0_2" if i%3 else "leaf1_3",9,4)
    for i in range(-21,22):
        if i:f.top(i,-24.76,LOW+.112,.017,13.4,"socle")
    for j in range(13):f.top(0,-18.63-j,LOW+.113,43,.022,"smoke")
    for x in [-8,-4,0,4,8]:f.box(x,-18.028,LOW+.24,.27,.06,.106,"beam")
    for x in (-17,33):c.obstacle(key,x,41,.8,82,-3,17)
    c.obstacle(key,8,82.4,50,.4,-3,17)
    c.obstacle(key,-9.2,-.4,15.5,1.1,0,13)
    c.obstacle(key,17.37,-.4,31.9,1.1,0,13)
    # A physically open central foyer and an inferred raked auditorium beyond.
    p=c.part(key,"interior",1)
    p.block(-16.8,33,0,16,-.05,0,"sandstone")
    for j in range(1,7):
        p.box(8,2.25*j,.006,48,.038,.012,"bronze")
    for x in (-14,-8,-4,4,8,14,20,26,31):
        for y in (5,13):
            p.cyl(x,y,0,.31,11.9,"pale",12)
            p.cyl(x,y,0,.345,.26,"socle",12)
            p.cyl(x,y,4.3,.34,.12,"brass",12)
    for z in (4.4,8.58):
        for x,w in [(-12.5,8.5),(20.5,24.6)]:
            p.box(x,8,z,w,15.75,.42,"stone")
            handrail(p,(x-w/2+.15,2),(x+w/2-.15,2),z+.21)
    p.box(8,8,11.93,49,16,.27,"wall")
    for x in range(-14,32,4):
        for y in (4,9,14):
            p.cyl(x,y,11.71,.34,.1,"beam",10)
    for x,w in [(-10.6,12.4),(16.25,33.5)]:
        p.box(x,15.88,6.5,w,.35,13,"timber")
    p.box(-2.5,15.88,8,4,.35,10,"wood")
    c.obstacle(key,-10.6,15.88,12.4,.35,0,13)
    c.obstacle(key,16.25,15.88,33.5,.35,0,13)
    # The previous 2.92 m platform hid the lecterns from the front rows.
    # Test a 1.20 m riser above the orchestra cross-aisle, with a continuous
    # plinth reaching the floor. The internal plan remains provisional.
    p.block(-13,28,59.59,76.51,-2.75,-.96,"timber")
    p.box(7.5,73,4.20,19,.22,9.2,"ivory")
    p.box(7.5,75,6,44,.8,11.9,"seat")
    for x in (-12.9,27.9):p.box(x,47,6,.45,59,12,"wood")
    for j in range(19):
        y=23.2+j*1.57
        zz=-j*.12
        p.block(-11.85,26.85,y-.786,y+.786,-2.749,zz,"rust")
        for i in range(-14,15):
            if abs(i) in [0,8]:continue
            x=7.5+i*1.13
            p.box(x,y,zz+.4,.91,.79,.29,"seat")
            p.box(x,y-.4,zz+.69,.92,.14,.98,"rust")
    p.box(7.5,19.21,-.04,39,6.42,.08,"dark")
    p.block(-12.05,27.05,52.241,59.74,-2.76,-2.16,"wood")
    for i in range(13):
        p.box(7.5,19+i*3.1,11.8,39,.31,.08,"beam")
    finish=c.part(key,"finish",1)
    for x in (-16.5,-12.08,-8.04,-4.71,-.32,4.13,9.41,14.23,19.92,25.18,29.95,32.46):
        finish.box(x,15.58,5.89,.078,.27,11.71,"mahogany")
    for j in range(31):
        x=-15.64+1.55*j
        finish.box(x,15.51,8.69,.061,.19,5.84,"wood")
    for x in (-4.41,-.48):finish.box(x,15.49,1.62,.21,.67,3.19,"bronze")
    finish.box(-2.47,15.54,3.16,4.18,.79,.26,"bronze")
    for x in (-3.4,-1.51):
        angle=pi/2 if x> -2.4 else -pi/2
        with finish.at(x+(1 if x>-2.4 else -1),14.21,0,angle):
            finish.box(0,0,1.37,1.76,.096,2.76,"mahogany")
            finish.wall(.13,-.066,1.73,.55,1.48,"glass")
            finish.box(.13,-.121,1.06,.85,.094,.097,"brass")
    finish.box(-2.45,15.52,3.58,1.84,.17,.52,"teal")
    sign(finish,"会场入口",-2.45,15.38,3.54,.266,"ivory",spacing=1.42)
    for i in range(2):
        x=9+i*4.1
        finish.box(x,12.84,.45,4.05,1.34,.9,"wood")
        finish.box(x,12.77,.99,4.19,1.57,.14,"stone")
        finish.box(x,12.01,.37,3.97,.052,.026,"beam")
        finish.box(x,12.69,1.42,.82,.104,.52,"ink")
        finish.cyl(x,12.71,1.07,.045,.32,"iron",6)
    for i in range(4):finish.box(8.52+i*1.19,12.042,.61,.041,.036,.54,"brass")
    sign(finish,"科学会堂",11.23,15.28,3.89,.87,"gold",spacing=1.52,serif=True)
    for x in (-7,3):
        for y in (4.1,8.2,12.3):
            finish.cyl(x,y,8.12,.027,3.71,"brass",6)
            finish.cyl(x,y,7.28,.26,.91,"beam",12)
            finish.cyl(x,y,8.21,.36,.107,"brass",10)
    for x in (-12.58,27.58):
        for i in range(21):
            y=18.65+i*2.41
            finish.box(x,y,6.08,.27,2.12,10.86,"timber" if i%3 else "seat")
            finish.box(x+(1 if x<0 else -1)*.15,y,5.9,.1,.169,5.4,"beam" if i%4==0 else "wood")
    for j in range(19):
        y=23.2+j*1.57; zz=-j*.12
        for i in (-16.55,-8,0,8,16.55):
            finish.box(7.5+i*1.13,y,zz+.01,1.13,1.46,.05,"seat")
            finish.box(7.5+i*1.13,y+.65,zz+.046,.83,.047,.012,"brass")
    for j in range(8):
        y=57.19+j*.30
        z=-2.16+.15*(j+1)
        p.block(3.91,11.09,y,y+.302,-2.317,z,"timber")
        finish.box(7.5,y+.137,z+.012,7.234,.317,.026,"wood")
        finish.box(7.5,y-.021,z-.002,7.217,.025,.061,"oak")
        finish.box(7.5,y+.011,z+.027,7.161,.023,.005,"brass")
        for side in (-1,1):
            x=7.5+side*3.641
            finish.block(x-.074,x+.074,y,y+.302,-2.253,z+.147,"mahogany")
            finish.box(x-side*.081,y+.092,z+.059,.018,.114,.052,"beam")
    for side in (-1,1):
        # Keep both edges of the approach and the lecterns in the walk mask.
        c.obstacle(key,7.5+side*11.73,59.573,16.003,.233,-2.19,1.35)
        for j in range(17):
            finish.box(7.5+side*(4.16+j*.976),59.552,-1.54,.943,.091,1.087,"mahogany")
        finish.box(7.5+side*11.85,59.506,-.979,16.31,.106,.087,"oak")
        finish.box(7.5+side*11.85,59.495,-1.038,16.31,.062,.018,"brass")
    for x in (-.93,8.86):c.obstacle(key,x,63.342,1.09,.824,-.952,1.43)
    with finish.at(z=-1.72):
        for a in (-1,1):
            finish.box(7.5+a*15,66.3,5.57,8.37,.42,9.9,"seat")
            for j in range(13):
                finish.cyl(7.5+a*(11.42+j*.58),65.91,.74,.35,9.65,"mahogany",8)
        finish.box(7.5,72.7,5.98,20.4,.46,10.13,"dark")
        finish.box(7.5,72.36,6,19.71,.31,9.66,"ivory")
        for x in (-.93,8.86):
            finish.box(x,63.42,1.27,.85,.57,1.08,"mahogany")
            finish.box(x,63.36,1.82,1.08,.76,.15,"wood")
    from seating import auditorium
    auditorium(c,key)
    for x in (-14,-8,-4,4,8,14,20,26,31):
        for y in (5,13):c.obstacle(key,x,y,.64,.64,0,11.9)
    c.obstacle(key,11.02,12.84,8.33,1.6,0,1.05)
    for x in (-12.91,27.95):c.obstacle(key,x,46,.68,58,-3,16)
    for width,mid in ((6.9,-5.09),(7.23,2.99),(7.23,12.01),(6.9,20.15)):
        c.obstacle(key,mid,37.34,width,30.21,-2.4,4)



def star(c):
    """Four curved fins meet the stacked 3901 pier. Every rib has thickness."""
    key=c.group("star","南京大学星 · 3901","prop","NJU 421451 · VR 1-03, 1-08",xy=(0,STAR))
    p=c.part(key,"marble")
    with p.at(0,STAR,PARK+.04):
        for z,r,h,m in [(0,7.3,.12,"stone"),(.12,6.42,.16,"pale"),(.28,5.96,.13,"ivory"),
                        (.41,2.6,.2,"pearl"),(.61,1.77,.25,"ivory"),(.86,1.12,.14,"pale")]:
            p.cyl(0,0,z,r,h,m,64)
        # Four inclined stone planes. Side profile is elliptical, not a flat icon.
        for n in range(4):
            with p.at(yaw=pi/4+n*pi/2):
                points=[];faces=[]
                for k in range(25):
                    a=k*pi/48
                    u,v=5.57*cos(a)+.01,4.63*cos(a)+.01
                    z=.405+6.28*sin(a)
                    h=.405+5.21*sin(a)
                    thick=.94-.248*sin(a)
                    points.extend([(u,-thick,z),(u,thick,z),(v,thick,h),(v,-thick,h)])
                    if k:
                        off=(k-1)*4
                        for j in range(4):
                            m=(j+1)%4
                            faces.append((off+j,off+m,off+m+4,off+j+4))
                faces.extend([(3,2,1,0),(96,97,98,99)])
                p.add(points,faces,"ivory")
                for j in (6,11,16,20):
                    a=j*pi/48;xx=5.57*cos(a)+.013;zz=.405+6.28*sin(a);t=.94-.248*sin(a)
                    p.tube((xx,-t,zz),(xx,t,zz),.009,"stone",5)
        p.box(0,0,3.6,1.13,1.13,5.2,"pearl")
        for j in range(7):
            p.box(0,0,1.44+.77*j,1.24,1.24,.755,"ivory",pi/4)
        p.box(0,0,6.52,2.86,2.86,1.39,"ivory",pi/4)
        for j in range(7):
            r=1.4-.105*j
            p.box(0,0,7.48+j*.58,r,r,.534,"pearl",pi/4)
        p.frustum(0,0,11.22,.29,.25,1.5,"metal",12)
        # An elongated four-point cross with bevelled ridges on the crown.
        for yaw in (0,pi/2):
            with p.at(yaw=yaw):
                tips=[(0,0,13.86),(-.135,0,12.42),(-.61,0,12.28),(-.135,0,12.15),
                      (0,0,11.48),(.135,0,12.15),(.61,0,12.28),(.135,0,12.42)]
                faces=[]
                for i in range(8):
                    faces.extend([(8,i,(i+1)%8),(9,(i+1)%8,i)])
                p.add(tips+[(0,-.145,12.28),(0,.145,12.28)],faces,"chrome")
        sign(p,"3901",0,-.882,3.1,.85,"cool",spacing=1.04,vertical=True,thick=.12)
        sign(p,"3901",0,.882,3.1,.85,"cool",yaw=pi,spacing=1.04,vertical=True,thick=.12)
        # Small flat insets provide grazing light to the relief numerals.
        for side in (-1,1):
            for j in range(5):
                p.box(0,.806*side,1.61+.778*j,1.23,.14,.733,"porcelain")
    joint=c.part(key,"apron",1)
    for i in range(-7,8):
        joint.top(i*.811,-87.09,PARK+.084,.021,15.59,"seam")
    for j in range(19):
        joint.top(0,-94.7+j*.814,PARK+.085,12.53,.016,"slate")
    for side in (-1,1):
        joint.box(side*6.39,-87.1,PARK+.06,.23,15.99,.115,"stone")
        for j in range(5):
            y=-94.4+j*3.24
            joint.box(6.39*side,y,PARK+.13,.27,.59,.025,"rail")
            for k in range(7):joint.top(6.39*side,y-.224+k*.071,PARK+.149,.207,.024,"dark")
    c.obstacle(key,0,STAR,2.2,2.2,PARK,14)
    for i in range(4):
        a=pi/4+i*pi/2
        c.obstacle(key,4.9*cos(a),STAR+4.9*sin(a),1.5,2.18,PARK,4,a)


def gate(c):
    key=c.group("south","南一门 · 学府路 8 号",ref="VR 1-01 / 1-12 / 1-13",xy=(0,GATE))
    p=c.part(key,"towers");q=c.part(key,"geometry",1)
    for side in (-1,1):
        x=side*12
        with p.at(x,GATE,ENTRY):
            # Four corner piers and four arch walls. Light passes through both axes.
            for j in range(4):
                with p.at(yaw=j*pi/2):
                    p.arch(0,-1.64,0,4.18,.9,8.95,6.1,1.7,"wall",20,rise=1.14)
                    for i in (-1,1):
                        p.box(i*1.48,-2.12,4.27,1.02,.12,7.88,"pearl")
                        for b in range(5):
                            p.cyl(i*1.48+(b-2)*.174,-2.19,.53,.058,7.5,"pale",7)
                        p.box(i*1.48,-2.2,8.1,1.2,.28,.24,"stone")
                        p.box(i*1.48,-2.2,.37,1.23,.26,.67,"stone")
                    for k in range(24):
                        a=pi*k/24;b=pi*(k+1)/24
                        p.tube((.88*cos(a),-2.118,6.1+1.18*sin(a)),(.88*cos(b),-2.118,6.1+1.18*sin(b)),.064,"sand",6)
            for z,w,h,m in [(.08,4.6,.16,"slate"),(8.4,4.42,.18,"stone"),(8.71,4.69,.25,"pale"),
                              (8.99,4.86,.13,"stone"),(10.49,4.21,2.94,"wall"),(12.0,4.55,.18,"stone"),
                              (12.2,4.78,.2,"pale"),(12.39,4.96,.13,"pearl"),(12.56,4.14,.2,"sand")]:
                p.box(0,0,z,w,w,h,m)
            for j in range(4):
                with p.at(yaw=j*pi/2):
                    # Simplified bronze shield mount. The official crest is not reproduced.
                    points=[(-.74,-2.139,11.23),(-.74,-2.139,10.23),(-.54,-2.139,9.89),(0,-2.139,9.52),
                            (.54,-2.139,9.89),(.74,-2.139,10.23),(.74,-2.139,11.23)]
                    p.panel(points,"bronze")
                    for a,b in zip(points,points[1:]+points[:1]):p.tube(a,b,.035,"brass",5)
                    for k in range(-2,3):
                        p.box(k*.21,-2.162,10.61-.076*abs(k),.056,.047,.54+.057*abs(k),"brass")
                    p.box(0,-2.17,10.9,1.16,.05,.057,"brass")
                    for k in (-1,1):
                        p.tube((0,-2.155,9.79),(.44*k,-2.155,10.092),.029,"brass",6)
        c.obstacle(key,x,GATE,4.5,4.5,ENTRY,12.8)
        with q.at(x,GATE,ENTRY):
            sign(q,"南京大学浦口校区" if side>0 else "南京大学",side*1.42,-2.31,3.71,.56,"logo",spacing=1.17,vertical=True,serif=True,thick=.022)
            for row in [-1,1]:
                # Partially parked sliding lattice gate on each side.
                y=row*.6
                for k in range(14):
                    a=side*(-2.27-.238*k)
                    q.tube((a,y,.16),(a+side*.22,y,1.44),.026,"rail",5)
                    q.tube((a,y,1.44),(a+side*.22,y,.16),.026,"rail",5)
                for h in (.16,.81,1.44):q.box(-3.88*side,y,h,3.5,.08,.075,"chrome")
            q.box(-5.59*side,0,.78,.53,1.47,1.53,"slate")
        # Gatehouses on the flanks.
        with p.at(side*29,GATE,ENTRY):
            p.box(0,0,.12,14,8,.28,"stone")
            p.box(0,1.36,1.82,8.65,4.52,3.35,"wall")
            glass_wall(p,0,-.93,.92,8.56,2.07,1,10,"reflect")
            for a in (-5.95,-2,2,5.95):
                for b in (-3.36,3.36):
                    p.box(a,b,2,.58,.58,4,"pale")
                    p.box(a,b,.38,.78,.78,.59,"stone")
            p.box(0,0,4.14,14.25,8,.8,"wall")
            for h,w in [(4.58,14.65),(4.8,14.97),(5.08,15.23)]:
                p.box(0,0,h,w,8+(w-14),.18,"pearl")
            p.box(0,0,5.19,13.8,8,.21,"slate")
            for b in (-1,1):
                with p.at(4.35*b,1.36,1.844,b*pi/2):
                    p.wall(0,-.04,0,3.72,1.821,"pane1")
                    for k in range(5):p.box(-1.79+.895*k,-.087,0,.048,.069,1.831,"metal")
                p.box(b*4.29,-.941,1.89,.088,.132,3.13,"metal")
                p.box(b*3.74,-1.34,2.75,.423,.811,.084,"metal")
                p.cyl(b*3.74,-1.65,2.61,.109,.145,"dark",9)
                p.box(b*2.31,-1.44,.469,2.29,.62,.534,"stone")
                for k in range(5):
                    p.oval(b*2.31+(k-2)*.412,-1.44,.797,.363,.296,.407,"hedge",8,4)
            p.box(0,-1.42,.251,3.45,.714,.112,"tread")
            for b in (-1,1):
                p.box(b*.547,-1.014,1.43,1.048,.061,2.37,"glass")
                p.cyl(b*.111,-1.132,1.01,.034,.73,"chrome",8)
        c.obstacle(key,side*29,GATE,14,8,ENTRY,5.3)
    # Triangular sign at the centre of the turning island.
    with p.at(0,STONE,ENTRY):
        p.cyl(0,0,-.09,6.8,.332,"stone",80)
        p.cyl(0,0,.211,6.57,.062,"turf1",80)
        for j in range(40):
            a=tau*j/40
            with p.at(yaw=a):p.top(0,-6.693,.244,.014,.19,"smoke")
        for j in range(3):
            with p.at(yaw=pi/3+j*tau/3):
                p.box(0,-2.44,1.096,7.94,.48,1.424,"pale")
                p.box(0,-2.44,1.804,7.96,.49,.028,"pearl")
                p.box(0,-2.44,.392,7.96,.49,.032,"stone")
                for t in (-3.65,3.65):
                    for z in (.65,1.53):p.wall(t,-2.684,z,.04,.046,"smoke")
                for x in (-3,3):p.box(x,-2.44,.28,.52,.58,.34,"stone")
                sign(p,"南京大学",0,-2.7,1.22,.736,"rust",spacing=2.48,serif=True,thick=.025)
                sign(p,"NANJING UNIVERSITY",0,-2.70,.624,.135,"bronze",spacing=1.35,thick=.018)
    c.obstacle(key,0,STONE,8.4,8.4,ENTRY,1.85)
    # Pavement joint, sliding gates, warning boards and lane separators.
    # Exact gate opening varies by year. Leave pedestrian approach clear.
    with q.at(0,GATE,ENTRY):
        q.top(0,-50.3,.098,75,.442,"paint")
        q.top(0,-48.87,.093,75,.323,"paint")
        for side in (-1,1):
            for j in range(5):
                q.box(side*(7.17+j*.532),-3.88,.421,.44,.338,.527,"stone")
                q.oval(side*(7.17+j*.532),-3.88,.778,.334,.302,.287,"hedge2",8,4)
            q.box(side*16.341,-.94,.927,.159,5.021,1.835,"slate")
            for j in range(10):q.box(side*16.444,-3.24+j*.506,.948,.078,.043,1.848,"metal")
        for t in (-1,1):
            for j in range(7):
                q.top(t*9.02,1.58*j+2.07,.099,.138,.851,"paint")
        for s in (-1,1):
            with q.at(s*5.87,-3.87,0,s*.074):
                for a in (-.34,.34):
                    for j in range(24):
                        y=.287*j-3.33
                        q.tube((a,y,.31),(a,y+.334,1.43),.022,"chrome",5)
                        q.tube((a,y,1.43),(a,y+.334,.31),.022,"chrome",5)
                        if j%4==0:q.tube((a,y,.12),(a,y,1.52),.038,"rail",6)
                    for h in (.22,.72,1.47):q.box(a,0,h,.091,7.14,.08,"metal")
                q.box(0,-3.56,.8,.87,.32,1.37,"metal")
                q.wall(0,-3.735,1.1,.57,.29,"red" if s<0 else "green_glass")
                for a in (-.34,.34):q.cyl(a,-3.56,.084,.11,.12,"tread",9)
            q.box(s*13.79,-2.52,.68,.83,.72,1.25,"stone")
            q.cyl(s*13.79,-2.52,1.31,.05,1.45,"rail",7)
            q.tube((s*13.79,-2.57,2.55),(s*13.79,-2.64,2.55),.31,"red",20)
            q.wall(s*13.79,-2.65,2.55,.41,.089,"white")
            q.top(s*4.69,-6.85,.113,.11,13.1,"paint")
        for j in range(5):
            u=-1.21-j*1.96
            q.cyl(0,u,.086,.099,.77,"iron",10)
            for h in (.26,.59):q.cyl(0,u,h,.102,.12,"yellow",10)
            q.cyl(0,u,.087,.234,.05,"dark",12)
        q.top(0,-5.16,.1,.12,9.51,"yellow")
