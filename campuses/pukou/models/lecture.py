"""Room 109 interior study from the school's six 1-22 cube faces.

The room can be moved as a whole. Its parent in the teaching district,
orientation, heights and seat count are estimated independently of the
building survey. No room plan was available.
"""
from math import sin, cos, pi, tau


def room109(c,z):
    cx,cy=-160,-217
    key=c.group("room109","二区 · 109 报告厅",ref="VR 1-22 f,b,l,r,u,d · interior only",
                xy=(cx,cy),confidence="provisional")
    p=c.part(key,"octagon")
    w=c.part(key,"lining")
    d=c.part(key,"desk",1)
    t=c.part(key,"balcony",1)
    h=c.part(key,"ceiling",1)
    with p.at(cx,cy,z),w.at(cx,cy,z),d.at(cx,cy,z),t.at(cx,cy,z),h.at(cx,cy,z):
        # Local -Y points towards the lectern. Cut in a lateral exit at each side.
        p.cyl(0,0,-1.17,15.85,1.15,"slate",8)
        p.cyl(0,0,10.35,16.1,.56,"stone",8)
        p.cyl(0,0,10.92,15.72,.22,"slate",8)
        for i in range(8):
            a=pi/8+i*pi/4
            with p.at(0,0,0,a):
                for offset in (-4.56,-2.31,0,2.31,4.56):
                    p.wall(offset,-14.747,7.68,1.86,3.4,"pane1")
                    p.wall(offset,-14.76,7.43,1.89,.13,"metal")
                    p.wall(offset,-14.77,7.68,.069,3.4,"metal")
                p.box(0,-14.56,6.68,12.22,.34,7.54,"porcelain")
                if i in (1,6):
                    p.box(0,-14.56,2.72,12.22,.34,.55,"stone")
                    for v in (-1,1):p.box(v*3.61,-14.56,1.18,4.98,.34,2.54,"wall")
                    p.box(0,-15.3,2.67,3.2,1.73,.2,"stone")
                else:p.box(0,-14.56,1.38,12.22,.34,3.02,"wall")
                p.box(0,-14.63,5.73,12.31,.35,.24,"stone")
                p.box(0,-14.68,9.76,12.41,.48,.21,"stone")
                ax,ay,_=p.pos(0,-14.56,0)
                if i not in (1,6):c.obstacle(key,ax,ay,12.22,.33,z,10.4,a)

        # Vestibules. Angled entries narrow to straight double doors.
        for side in (-1,1):
            with w.at(side*10.32,0,0,side*pi/2):
                door=-4.72*side
                for a,b in ((-10.41,door-1.0),(door+1.0,10.41)):
                    w.box((a+b)*.5,0,1.32,b-a,.26,2.79,"wall")
                w.box(0,0,5.99,20.84,.29,6.78,"pearl")
                for j in (-1,1):
                    w.box(door+j*1.052,.01,1.25,.08,.39,2.55,"wood")
                w.box(door,.01,2.55,2.22,.41,.14,"wood")
                w.box(door,.161,2.78,.6,.12,.18,"teal")
                w.box(door+1.7,.211,1.19,.53,.21,.71,"red")
                for j in range(14):
                    u=-9.67+1.48*j
                    w.wall(u,.159,8.08,1.344,1.83,"frost")
                    w.box(u,.179,8.28,1.377,.089,.068,"metal")
                    if u<-.66:w.box(u,.221,8.94,1.46,.17,.109,"wood")
                w.box(0,.24,8.96,20.67,.31,.19,"wood")
                w.box(0,.22,7.06,20.67,.27,.25,"timber")
                w.box(side*(-8.11),.38,5.21,1.05,.44,1.98,"iron")
                w.box(side*(-8.1),.61,5.25,.84,.06,1.67,"dark")
            for a,b in ((-10.23,-5.81),(-3.56,10.32)):
                c.obstacle(key,cx+side*10.32,cy+(a+b)/2,.36,b-a,z,9.71)
            # Inferred side aisles and a pair of short wall landings.
            x=side*9.17
            t.box(x,-4.49,4.31,2.18,3.86,.25,"stone")
            for j in range(7):
                t.box(x+side*.02,-6.24+.58*j,4.95,2.16,.042,.99,"wood")
            t.box(x-side*1.01,-4.49,4.99,.12,3.81,.98,"wood")
            t.box(x-side*1.01,-4.49,5.51,.15,3.87,.083,"brass")
            for j in range(23):
                u=-1.73+j*.348
                h0=.194*(j+1)
                t.box(x,u,h0*.5,2.07,.35,h0,"wall")
                t.top(x,u,h0+.004,2.07,.348,"timber")
                if j%4==0:
                    t.box(x-side*.99,u+.576,h0+.37,.18,1.4,.81,"wood")
                    t.cyl(x-side*.99,u,h0+.66,.033,.347,"rail",6)
            t.tube((x-side*.99,-1.83,1.13),(x-side*.99,6.01,5.57),.045,"rail",8)
            c.obstacle(key,cx+x,cy+2.04,2.11,8,z,5.1)

        # A coherent oak-fronted balcony wrapping both sides of the hall.
        p.box(0,10.37,4.99,20.67,.32,10.1,"wall")
        p.box(0,-10.37,4.99,20.67,.32,10.1,"wood")
        p.box(0,0,-.093,20.68,20.8,.207,"shade")
        p.box(0,0,9.65,21.08,21.08,.49,"dark")
        c.obstacle(key,cx,cy+10.37,20.67,.32,z,10.1)
        c.obstacle(key,cx,cy-10.37,20.67,.32,z,10.1)
        t.box(0,8.11,4.18,20.34,4.36,.42,"stone")
        t.box(0,6.05,4.75,20.36,.37,1.53,"wood")
        t.box(0,6.04,5.61,20.4,.43,.14,"timber")
        t.box(0,5.84,5.53,20.47,.07,.093,"brass")
        for j in range(56):t.box(-9.98+j*.36,5.82,4.75,.038,.071,1.39,"timber")
        t.box(0,9.9,6.14,20.24,.53,3.72,"timber")
        for j in range(7):
            t.wall(-8.47+j*2.82,9.57,6.71,2.59,1.3,"pane0")
            t.wall(-8.47+j*2.82,9.54,6.84,.063,1.28,"stone")
        for i in range(10):
            w.box((i-4.5)*2.02,10.11,1.92,1.986,.28,3.74,"wood")
        for x in (-8.9,8.9):w.box(x,10.01,1.19,1.56,.26,2.41,"mahogany")

        # Stage, red side curtains, valance, projection screen and lectern.
        w.box(0,-8.65,.26,18.34,3.43,.51,"mahogany")
        w.box(0,-6.878,.342,18.39,.115,.27,"wood")
        c.obstacle(key,cx,cy-8.65,18.34,3.43,z,.526)
        for j in range(187):d.box((j-93)*.095,-6.897,.203,.043,.052,.289,"dark")
        for j in range(21):w.box((j-10)*.963,-10.07,4.95,.959,.33,9.55,"timber")
        w.box(0,-9.73,4.55,10.82,.24,6.32,"dark")
        w.box(0,-9.56,4.55,10.46,.105,6.08,"paper")
        for side in (-1,1):
            for j in range(9):
                d.cyl(side*(5.65+j*.191),-9.4+.082*(-1)**j,.547,.17,7.21,"poppy" if j%2 else "drape",9)
        d.box(0,-9.52,7.88,15.02,.56,.83,"red")
        for j in range(77):d.cyl(-7.21+j*.19,-9.23,7.51,.111,.72,"poppy" if j%3 else "drape",7)
        d.box(1.19,-7.75,1.04,1.77,.88,1.05,"clad")
        d.box(1.19,-7.75,1.61,1.93,.96,.13,"metal")
        d.box(1.19,-7.22,1.78,1.94,.076,.27,"smoke")
        for j in range(23):d.box(.48+j*.064,-7.29,.74,.016,.03,.153,"iron")
        d.tube((.88,-7.63,1.63),(.88,-7.53,1.97),.021,"iron")
        d.tube((.88,-7.53,1.97),(.88,-7.31,2.054),.027,"dark")

        # Individual fold-down seats and continuous conference desks.
        for row in range(13):
            y=-4.16+1.01*row
            for x in (-5.59,0,5.59):
                d.box(x,y-.36,.735,4.46,.331,.064,"oak")
                d.box(x,y-.49,.613,4.46,.071,.215,"oak")
                c.obstacle(key,cx+x,cy+y,4.56,.946,z,1.1)
                for i in range(7):
                    u=x+(i-3)*.626
                    d.box(u,y,.444,.53,.42,.084,"oak")
                    d.box(u,y+.199,.743,.535,.084,.579,"oak")
                    d.box(u,y+.19,.983,.508,.099,.085,"desk_edge")
                    for side in (-1,1):
                        v=u+side*.22
                        d.box(v,y-.057,.26,.057,.081,.47,"iron")
                        d.box(v,y-.052,.054,.083,.542,.079,"rail")
                        d.box(v,y-.331,.359,.056,.072,.64,"rail")

        # Offset diamond coffers, thin luminous seams and a projector bridge.
        for i in range(-4,5):
            for j in range(-4,5):
                x,y=(i-j)*1.826,(i+j)*1.826
                if abs(x)>8.77 or y>8.89 or y<-6.11:continue
                with h.at(x,y,9.29,pi/4):
                    h.box(0,0,0,2.32,2.32,.211,"wood")
                    h.box(0,0,-.11,2.24,2.24,.064,"beam")
                    h.box(0,0,-.165,2.124,2.124,.093,"timber")
                    h.cyl(0,0,-.226,.132,.029,"beam",12)
        for j in range(2):
            h.box(0,-7.87-j*1.21,9.21,19.7,1.23,.45,"timber")
            for i in range(9):h.cyl(-8+i*2,-7.9-j*1.21,8.94,.088,.083,"beam",10)
        h.box(0,-4.11,8.51,8.41,.44,.13,"iron")
        for j in (-3,0,3):h.box(j,-4.11,8.95,.08,.117,.87,"dark")
        for j in range(9):
            x=(j-4)*.92
            h.tube((x,-4.21,8.47),(x,-4.36,8.24),.138,"iron")
            h.tube((x,-4.363,8.24),(x,-4.417,8.21),.101,"beam")
        h.box(0,-4.24,8.18,.678,.57,.263,"stone")
