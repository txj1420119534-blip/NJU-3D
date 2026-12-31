"""Central Avenue, its split levels, science auditorium, gate and star."""
from math import sin,cos,pi,tau,radians
from details import handrail,sign

from aster import Y as STAR, Z as STAR_Z
from monument import star
from stations import GATE, ENTRY
from forecourt import GROUND
LOW=GROUND
PARK=-3.18


def axis_level(y):
    if y>=-35:return LOW
    base=STAR_Z-.084
    if y>-62:return LOW+(y+35)*(base-LOW)/-27
    if y>=-100:return base
    if y>-115:return base+(y+100)*(PARK-base)/-15
    if y>=-150:return PARK
    if y>-182:return PARK+(y+150)*(-3.55-PARK)/-32
    if y>=-279:return -3.55
    if y>-368:return -3.55+(y+279)*(-5.15+3.55)/-89
    return ENTRY


def hall(c):
    """51 m silver-clad, offset glazed entry bay, two broad flights."""
    key=c.group("hall","科学会堂 · 周亦卿楼",ref="w89782174 · VR 1-18/1-07/1-09/3-05/3-12/3-13 · NJU 421611",xy=(8.4,40))
    p=c.part(key,"shell")
    # The foyer and auditorium have real openings. Backstage is a coarse estimate.
    p.block(-17.2,33.4,0,82.6,-3.32,-2.74,"slate")
    p.block(-17.2,33.4,0,16,-3.12,-.04,"slate")
    p.block(-17.2,-12.88,16,82.596,-3.12,-.04,"slate")
    p.block(27.86,33.4,16,82.596,-3.12,-.04,"slate")
    p.block(-17.2,33.4,74,82.596,-3.12,-.04,"slate")
    from auditorium import cladding,foyer,terrace,service
    import hall_roof,hall_wings,hall_back
    cladding(c,key)
    hall_roof.cap(c,key)
    hall_roof.plant(c,key)
    hall_wings.build(c,key)
    hall_back.build(c,key)
    foyer(c,key)
    terrace(c,key)
    service(c,key)
    for x in (-17,33):c.obstacle(key,x,41,.8,82,-3,17)
    c.obstacle(key,8,82.4,50,.4,-3,17)
    c.obstacle(key,-9.2,-.4,15.5,1.1,0,13)
    c.obstacle(key,17.37,-.4,31.9,1.1,0,13)
    # A physically open central foyer and an inferred raked auditorium beyond.
    p=c.part(key,"interior",1)
    p.block(-16.8,33,0,16,-.04,0,"sandstone")
    for j in range(1,7):
        p.box(8,2.25*j,.007,48,.038,.01,"bronze")
    for x in (-14,-8,-4,4,8,14,20,26,31):
        for y in (5,13):
            p.cyl(x,y,.026,.31,11.874,"pale",12)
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
    p.box(-2.45,15.88,8,3.9,.35,10,"wood")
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
    p.block(-12,27,16.,22.414,-.08,0.,"dark")
    p.block(-12.05,27.05,52.246,59.74,-2.76,-2.16,"wood")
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
    # Keep both terminals inside the clear width between columns.
    for x in (9.768,12.232):
        finish.box(x,12.84,.456,2.402,1.34,.888,"wood")
        finish.box(x,12.77,.968,2.461,1.57,.14,"stone")
        finish.box(x,12.155,.37,2.323,.043,.026,"beam")
        finish.box(x,12.69,1.42,.82,.104,.52,"ink")
        finish.cyl(x,12.71,1.027,.045,.32,"iron",8)
        for j in (-1,0,1):
            finish.box(x+j*.758,12.16,.621,.034,.036,.537,"brass")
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
            finish.block(x-.074,x+.074,y-.003,y+.3,-2.253,z+.147,"mahogany")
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
    c.obstacle(key,11.,12.77,4.93,1.57,0,1.68)
    for x in (-12.91,27.95):c.obstacle(key,x,46,.68,58,-3,16)
    for width,mid in ((6.9,-5.09),(7.23,2.99),(7.23,12.01),(6.9,20.15)):
        c.obstacle(key,mid,37.34,width,30.21,-2.4,4)



def gate(c):
    import gate_house
    gate_house.cameras(c)
    c.porters=gate_house.guide()
    key=c.group("south","南一门 · 学府路 8 号",ref="VR 1-01 / 1-12 / 1-13",xy=(0,GATE))
    from gateway import portal, island, stela, controls
    island(c, key)
    stela(c, key)
    controls(c, key)
    from gate_portico import build as portico
    q=c.part(key,"geometry",1)
    for side in (-1,1):
        x=side*12
        portal(c,key,side,c.gate_era=="vr")
        with q.at(x,GATE,ENTRY):
            for row in [-1,1]:
                # Partially parked sliding lattice gate on each side.
                y=row*.6
                for k in range(14):
                    a=side*(-2.27-.238*k)
                    q.tube((a,y,.16),(a+side*.22,y,1.44),.026,"rail",5)
                    q.tube((a,y,1.44),(a+side*.22,y,.16),.026,"rail",5)
                for h in (.16,.81,1.44):q.box(-3.88*side,y,h,3.5,.08,.075,"chrome")
            q.box(-5.59*side,0,.78,.53,1.47,1.53,"slate")
        portico(c,side)
    # Pavement joint, sliding gates, warning boards and lane separators.
    # Exact gate opening varies by year. Leave pedestrian approach clear.
    with q.at(0,GATE,ENTRY):
        # White street edge at 1-01, about 3.08 m in front of the camera.
        q.top(0,-44.77,.097,75.8,.568,"paint")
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
            q.top(s*4.69,-4.65,.113,.079,8.91,"edge")
            for j in range(14):
                q.box(s*(6.57+j*.245),0,.112,.078,1.073,.057,"dark")
                q.box(s*(6.57+j*.245),0,1.53,.091,1.34,.044,"chrome")
        for j in range(5):
            u=-1.21-j*1.96
            q.cyl(0,u,.086,.099,.77,"iron",10)
            for h in (.26,.59):q.cyl(0,u,h,.102,.12,"yellow",10)
            q.cyl(0,u,.087,.234,.05,"dark",12)
        q.top(0,-5.16,.1,.12,9.51,"yellow")
