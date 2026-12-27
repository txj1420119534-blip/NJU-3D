"""Custom west-side and south-side university portals in local facade coordinates."""
from math import pi
from kit import lines
from facade import glazing, stair, rail, entrance, light_room, bay
from facades import FLOORS


def doors(g,width,z,h):
    for j in range(3):
        x=(j-1)*width/3
        glazing(g,x,.48,z+.01,width/3,h,'glass_shop',2,True)
        for d in (-.14,.14):
            g.box('aluminium',x+d,.31,z+.65,.06,.12,1.45)
        g.box('lamp_white',x,1.61,z+h-.2,width/3-.45,.23,.06)
    g.box('warmroom',0,5.4,z,width+.33,.12,h)
    g.box('oak',0,3.8,z,width*.51,.77,1.12)


def environment(g):
    # Elevated connection across the central circular drop-off.
    f=g.turn(-2.2,-19.52)
    h=FLOORS['environment']
    for level in range(2,len(h)-1):
        z,end=h[level:level+2]
        for side in (f, f.turn(0,2.51,pi)):
            glazing(side,0,.045,z,34.7,end-z,'glass_blue',28,True,'aluminium')
            side.box('steel',0,.03,z,34.6,.29,.39)
            side.box('ashlar',0,-.06,z+.31,34.6,.17,.12)
        for x in range(-16,17,4):
            f.box('lamp_white',x,1.3,end-.43,2.37,.28,.068)
    f.box('ashlar',0,1.26,h[-1],35.11,3.17,.9)
    f.box('limestone',0,-.19,h[-1]+.69,35.32,.42,.31)
    f.box('basalt',0,1.21,7.17,34.8,3.05,1.57)
    f.box('sandstone',0,-.49,7.43,34.95,.67,1.03)
    f.box('rhyolite',0,-.43,6.92,35.7,4,.37)
    for x in (-15.88,15.88):
        f.box('basalt',x,.73,-.82,.99,2.53,8.64)
    for x in range(-15,16,3):
        f.box('steel',x,.12,21.27,.068,.13,1.94)
    f.box('steel',0,.32,22.08,31.05,.12,.11)
    from lab_fronts import inscription
    inscription(f,'environment_roof','环境学院',
                [(x,22.59)for x in (-6.57,-2.24,2.18,6.7)],1.96,-.18,'oxide',.167,.96)
    for x in (-33.,24.):
        width=26 if x<0 else 15
        a=g.turn(x,-35.8)
        a.box('limestone',0,-.45,8.48,width,1.16,.47)
        a.box('limestone',0,-.45,20.56,width,1.16,.89)
        for sign in (-1,1):
            a.box('sandstone',sign*(width/2-.52),-.29,8.82,1.04,1.34,12.29)
        for j in range(4):
            a.box('graphite',(j-1.5)*(width-1)/3,-.33,-.32,.82,1.11,8.93)


def chemistry(g):
    f=g.turn(87.,-57.56)
    z=FLOORS['chemistry']
    for k in (0,1):
        h=z[k+1]-z[k]
        if k==0:
            doors(f,9.4,0.,4.58)
            for x in (-12.,12.):
                glazing(f,x,.32,.1,14.6,h-.12,'glass_shadow',8)
        else:
            glazing(f,0,.32,z[k],38.1,h,'glass_shadow',24)
        f.box('darkmetal',0,.025,z[k],38.17,.21,.4)
    for x in (-18.35,-14.3,-9.8,-5.47,5.47,9.8,14.3,18.35):
        f.box('basalt',x,-.19,-.91,1.01,1.66,10.12)
        lines(f,x,-1.03,.03,1.01,8.79,1,9,'slate')
    f.box('sandstone',0,-.84,8.42,38.85,2.06,.63)
    f.box('limestone',0,-1.11,8.98,39.12,1.95,.31)
    f.box('slate',0,-2.08,8.29,19.03,.19,1.43)
    f.letters('化学化工学院',0,-2.23,9.08,1.13,'limestone',1.91)
    for i in range(3):
        k=i+2
        glazing(f,0,.22,z[k],38.11,4.19,'glass_blue',30)
        f.box('graphite',0,.36,z[k],38.11,.09,.65)
        f.box('limestone',0,-.48,z[k+1]-.52,38.3,1.33,.52)
        rail(f,0,-.53,z[k]+.21,37.7,'steel',1.,3)
        for j in range(16):
            x=-18.57+j*2.48+(.32 if (j+i)%3==1 else -.27)
            f.box('oxide',x,-.49,z[k],.44,1.46,4.12)
            f.box('clay',x,-1.29,z[k],.63,.19,4.17)
    f.box('slate',0,.19,21.52,38.18,.64,2.81)
    for j in range(-6,7):
        f.box('black',j*2.88,-.15,22.27,.34,.09,1.64)
    for j in range(4):
        x=(j-1.5)*2.04
        f.rod('brass',(x,-.71,4.01),(x,-.71,5.27),.073)
        for lo,hi,d,t in [(4.27,4.57,.38,2.6),(4.57,4.93,.99,1),(4.93,5.23,.99,.39)]:
            f.rod('lacquer',(x,-.71,lo),(x,-.71,hi),d,12,t)
        f.rod('saffron',(x,-.71,3.73),(x,-.71,4.35),.095)
    # Narrow lift towers with a dark glass lantern below the open crown.
    for x,y in [(110.25,-34.7),(109.,39.6)]:
        tower=g.turn(x,y,pi/2)
        tower.box('ashlar',0,0,-.15,12.83,7.45,24.1)
        for face in (tower,tower.turn(0,0,pi)):
            lines(face,0,-3.748,.22,12.8,23.62,5,14,'sandstone')
        for side in (-1,1):
            for z0 in z[:-1]:
                tower.box('glass_blue',6.46*side,.0,z0+.59,.13,4.8,1.8)
        tower.box('ashlar',0,0,23.91,12.94,7.5,1.2)
        for side in (tower,tower.turn(0,0,pi)):
            glazing(side,0,-3.62,25.,11.95,4.9,'glass_sage',7,True,'steel')
            side.box('steel',0,-3.61,27.31,11.97,.15,.072)
        for dx in (-6.,6.):
            tower.box('limestone',dx,0,24.,1.05,7.87,9.56)
        tower.box('sandstone',0,0,33.35,13.2,7.99,1.09)
        for dx in range(-5,6):
            tower.box('steel',dx,0,33.18,.19,7.93,.29)


def atmosphere(g):
    f=g.turn(-17.87,.0,-pi/2)
    h=FLOORS['atmosphere']
    doors(f,10.88,.01,3.86)
    for dx in (-7.1,7.1):
        f.box('slate',dx,.19,0,3.24,.46,4.71)
    f.box('steel',0,-1.11,3.78,14.5,3.13,.31)
    f.box('darkmetal',0,.24,4.03,17.77,.25,.61)
    for k in (1,2,3):
        z=h[k]
        glazing(f,0,.11,z,17.81,h[k+1]-z,'glass_blue',13,True,'steel')
        f.box('darkmetal',0,.04,z,17.89,.38,.49)
        for j in range(-3,4):
            f.box('aluminium',j*2.75,-.081,z,.109,.3,h[k+1]-z)
    f.box('steel',0,-.15,11.97,17.95,.18,1.23)
    f.letters('大气科学学院',0,-.395,12.58,.81,'white',1.81)
    f.box('sandstone',0,.18,17.06,18.01,.57,.74)
    # The entrance tower carries a two-line department name on an opaque panel.
    t=g.turn(-44.93,-16.66,-pi/2)
    t.box('limestone',0,-.67,9.08,14.91,.92,8.12)
    lines(t,0,-1.15,9.15,14.91,7.98,10,6)
    t.letters('SCHOOL OF',0,-1.31,13.53,.52,'steel')
    t.letters('ATMOSPHERIC SCIENCES',0,-1.31,12.52,.52,'steel')


def big_stair(g,w,run,rise):
    steps=round(rise/.156)
    stair(g,0,-run-.52,-.11,w,run,rise+.08,steps)
    g.box('basalt',0,-.18,-.52,w+.56,1.74,rise+.52)
    for sign in (-1,1):
        x=sign*(w/2+.37)
        g.slope('sandstone',x,-run/2-.52,-.51,.64,run,rise+.12,1.45)
        g.slope('limestone',x,-run/2-.52,.93,.69,run,rise+.12,.13)
        g.box('ashlar',x,-.26,.01,.64,.69,rise+.95)


def biology(g,medical):
    f=g.turn(-23.0 if medical else -45.14,0. if medical else -35.8,-pi/2)
    h=FLOORS['medicine' if medical else 'life']
    span=36.2 if medical else 26.36
    rise=h[1]
    big_stair(f,13.82 if medical else 16.7,8.24,rise)
    for sign in (-1,1):
        width=(span-14.)*.5
        x=sign*(7.0+width*.5)
        for k in range(5):
            count=max(2,round(width/3.2))
            for j in range(count):
                bay(f, x+((.5+j)/count-.5)*width, h[k],width/count,h[k+1]-h[k],j+k,
                    'sandstone' if medical else 'brick',.59,.19,.17,glass='glass_blue')
    f.box('rhyolite',0,.72,-.54,14.47,1.63,rise+.57)
    doors(f,14.,rise,3.77)
    if medical:
        f.box('sandstone',0,-.39,h[2]-.52,21.7,1.87,13.58)
        for j in range(7):
            x=(j-3)*2.94
            for i in range(3):
                z=h[2]+i*3.74+.39
                f.box('ashlar',x,-1.42,z,2.41,.22,3.19)
                for s in range(11):
                    f.box('limestone',x+(s-5)*.206,-1.56,z,.137,.08,3.13)
        f.letters('基础医学中心',0,-1.48,20.84,.86,'white',1.42)
        for x in (-9.87,9.87):
            f.box('ashlar',x,-.31,rise,.84,1.46,4.13)
    else:
        for k in range(2,5):
            glazing(f,0,.22,h[k],14.,h[k+1]-h[k],'glass_blue',7)
            f.box('slate',0,.38,h[k],14.02,.08,.89)
        for x in (-7.04,-4.53,4.53,7.04):
            f.box('limestone',x,-.38,rise,.73,1.37,15.07)
        for z in (8.24,14.32,18.86):
            f.box('limestone',0,-.34,z,14.84,1.44,.91)
        f.box('ashlar',0,.19,19.49,14.13,.57,1.2)
        f.box('slate',0,-.28,20.68,9.43,.37,1.48)
        f.letters('生命科学学院',0,-.55,21.52,.88,'limestone',1.23)
    f.box('ashlar',0,.19,h[-1],span,.37,.78)


def engineering(g):
    f=g.turn(-70.25,-2.4,-pi/2)
    # Raised terrace over a broad plinth. The two stairs flank a dark cascade.
    for sign in (-1,1):
        big_stair(f.turn(sign*10.83,0),5.6,7.68,3.92)
    f.box('ashlar',0,-.44,-.77,15.68,1.11,4.77)
    f.box('limestone',0,-1.13,3.67,15.78,.34,.37)
    lines(f,0,-1.01,.1,15.4,3.65,9,5)
    f.letters('现代工程与应用科学学院',0,-1.18,3.25,.58,'steel',1.27)
    f.box('slate',0,-3.73,-.29,15.53,5.83,.43)
    f.box('water',0,-3.71,.1,15.04,5.46,.08)
    for j in range(4):
        z=2.68-.56*j
        x=(-1 if j%2 else 1)*.58
        y=-1.31-j*1.04
        w=5.37+j*1.85
        f.box('black',x,y,.03,w,1.24,z-.03)
        f.box('water',x,y,z,w,1.26,.05)
        for i in range(8):
            f.box('water',x+w*((i+.5)/8-.5),y-.64,z-.62,w*.094,.044,.66)
    for x in range(-14,15,7):
        f.box('basalt',x,7.,3.92,.59,.59,3.03)
        f.box('lamp',x,7.,6.94,.67,.67,.36)


def roof_screen(g,w,d,z,h=2.4):
    g.box('steel',0,0,z,w,d,h)
    for x,y,a,length in [(0,-d/2,0,w),(w/2,0,pi/2,d),(0,d/2,pi,w),(-w/2,0,-pi/2,d)]:
        f=g.turn(x,y,a)
        for j in range(14):
            f.box('aluminium',0,-.083,z+.08+(h-.19)*j/13,length+.1,.21,.061)
        for j in range(1,round(length/2)):
            f.box('steel',j*length/round(length/2)-length/2,-.179,z,.066,.19,h)


def lift(g,w,d,z):
    """Concrete vertical shaft with a glazed head and an open rectangular frame."""
    g.box('ashlar',0,0,z,w,d,5.58)
    for sign in (-1,1):
        f=g.turn(0,0,pi if sign<0 else 0)
        f.box('limestone',0,-d/2,z,w,.35,5.58)
        glazing(f,0,-d/2-.24,z+2.24,w-1.15,4.83,'glass_sage',8,True,'steel')
    for x in (-w/2+.45,w/2-.45):
        g.box('sandstone',x,0,z,.9,d+.42,9.69)
    g.box('ashlar',0,0,z+9.44,w+.12,d+.43,.97)
    for j in range(-5,6):
        g.box('steel',j*w/12,.0,z+9.33,.116,d,.18)


def equipment(frame,key):
    if key=='engineering':
        for x in (-39.,34.):
            for y in (-33.,32.):
                a=frame.turn(x,y)
                roof_screen(a,32.78,15.5,24.87,2.55)
                for j in range(-3,4):
                    for side in (-1,1):
                        a.rod('steel',(j*4.18,4.07*side,27.39),(j*4.18,4.07*side,27.62),2.55,14)
                        a.rod('shadow',(j*4.18,4.07*side,27.61),(j*4.18,4.07*side,27.77),2.18,14)
    elif key=='environment':
        h=FLOORS[key][-1]
        lift(frame.turn(81.,-20.,pi/2),11.9,7.81,h)
        for x in (-64.,-28.,6.,31.):
            roof_screen(frame.turn(x,24.),13.53,6.71,h)
        for x in range(-76,16,5):
            frame.repeat('sci_env_stack',exhaust,x,28.6,h)
    elif key=='atmosphere':
        # The air view shows rooftop screens and a single white dome.
        for x,y in [(-26.,26.5),(-26.,-27.),(27.,-27.)]:
            f=frame.turn(x,y)
            for u in (-13.6,13.6):
                roof_screen(f.turn(u,.0),5.4,18.,21.06,1.81)
            f.box('slate',0.,12.86,21.06,30.,2.88,1.02)
        f=frame.turn(27,-14.)
        f.rod('aluminium',(0,0,22.03),(0,0,23.59),2.46,16)
        for z,top,r,r2 in [(23.13,23.41,1.9,2.6),(23.41,23.98,2.6,3.21),
                            (23.98,24.72,3.21,3.31),(24.72,25.45,3.31,2.78),
                            (25.45,26.03,2.78,1.65),(26.03,26.18,1.65,.17)]:
            f.rod('white',(0,0,z),(0,0,top),r,20,r2/r)
    elif key=='chemistry':
        # Detailed equipment on the two west roofs belongs to lab_roofs.
        for x in (76.,):
            for y in range(-38,55,7):
                f=frame.turn(x,y)
                f.repeat('sci_env_stack',exhaust,0,0,24.1)
                f.box('aluminium',0.,-.1,24.51,.63,7.1,.6)
    elif key=='life':
        for x in (-67.,-13.,41.):
            roof_screen(frame.turn(x,.0),6.77,23.4,20.62,1.99)
        roof_screen(frame.turn(-54,-89.),19.,6.11,20.62,1.99)
    elif key=='medicine':
        roof_screen(frame.turn(16.3,.0),8.2,21.,20.73,2.71)


def exhaust(g):
    for sign in (-1,1):
        x=sign*1.86
        g.box('steel',x,0,.0,2.2,2.9,.58)
        g.box('aluminium',x,0,.55,1.94,2.42,1.56)
        for i in range(3):
            g.box('graphite',x,0,1.+i*.31,1.98,2.49,.04)
        g.rod('aluminium',(x,0,2.08),(x,0,3.17),.61,8)
        g.rod('aluminium',(x,0,3.17),(x-.83*sign,0,3.17),.61,8)
        g.rod('shadow',(x-.83*sign,0,3.17),(x-.88*sign,0,3.17),.53,8)
