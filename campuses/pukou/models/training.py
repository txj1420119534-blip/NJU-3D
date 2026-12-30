"""The outdoor training surface, southern island and vehicle forecourt.

3_d supplies the black rectangle and agility ladders. 3_f and 3-03_f
supply the south parking edge, fan palm, curved verge and two garden rocks.
"""
from math import sin,cos,pi,tau,hypot,atan2
from random import Random

from vault import X,Y,Z,OUTSIDE,DEPTH


def square(c,s):
    from shapely import Polygon
    from ribbons import cover
    import banks
    import lixing
    x,y,w,h,a=banks.PAD
    key=c.group("sportAnnex","运动器材区 · 训练场",
                ref="2024-09 guide · 3_d / 3-11_r",xy=(x,y))
    p=c.part(key,"pad")
    d=c.part(key,"agility",1)
    s.free(x,y,w+4.16,h+4.16,a)
    # Set the mat independently from the fieldhouse scale. Leave the
    # actual equipment in metres, and keep the clear eastern crossing.
    with p.at(x,y,banks.TREAD,a),d.at(x,y,banks.TREAD,a):
        p.box(0,0,-.284,w,h,.568,"tread")
        for j in range(8):
            p.top(0,(-3.5+j)*h/8.,.002,w-.043,h/8.-.032,("ink","black","ink","ink")[j%4])
        def dash(x,y,w,l):
            d.top(x,y,.007,w,l,"yellow")
        def ladder(x,y,w,l,n,turn=0.):
            with d.at(x,y,0.,turn):
                for side in (-1,1):dash(0,side*w*.5,l,.046)
                for i in range(n+1):dash(l*(i/n-.5),0,.046,w)
        for j in range(10):
            x0=-14.11+j*3.028
            for u in (-.263,.263):
                dash(x0+u,6.77,.046,3.05)
                dash(x0+u,.22,.046,2.77)
            for k in range(2):
                dash(x0-.42+k*.84,.22,.035,1.691)
                dash(x0,.22-.62+1.24*k,1.026,.046)
        for j in range(5):ladder(-9.88+j*5.637,-4.91,.314,4.45,8)
        for j in range(2):
            ladder(-15.412+4.21*j,-10.121,.7,4.11,10,pi/2)
            dash(3.23,-12.08+j*3.75,23.11,.05)
        ladder(12.12,12.44,.62,4.3,10)
        dash(-5.07,12.46,18.41,.045)
        for u in (-14.23,4.079):dash(u,12.24,.047,.48)
    mat=Polygon([banks.world(w*i/2,h*j/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])
    apron=mat.buffer(2.11,join_style="mitre")
    cover(s,s.paths,apron.difference(mat),"concrete",.097)
    south=lixing.crossing(lixing.LINKS["器材区南步道"][1])
    s.road("器材区南步道",[(-401.893,131.38),south],3.106,"walk",False,offset=.085)
    s.road("器材区东步道",[(-383.5,131.793),(-383.289,160.89)],2.103,"walk",False)
    s.road("器材区北步道",[(-419.942,161.699),(-383.372,161.282)],2.041,"walk",False)
    s.road("器材区西步道",[(-419.789,132.383),(-419.526,161.623)],2.095,"walk",False)
    s.road("器材区横道",[(-383.717,137.33),(-372.397,137.156),(-367.36,133.265)],3.021,
           "walk",False,offset=.089)


def fan(p):
    """Folded palmate leaves on individual arched petioles."""
    r=Random(30317)
    p.frustum(0,0,-.32,.244,.185,3.65,"bark",11)
    for i in range(26):
        p.frustum(0,0,.16+.119*i,.196,.246,.134,"wood" if i%4 else "soil",11)
    p.oval(0,0,3.34,.412,.352,.432,"bark",9,5,r,.16)
    for j in range(32):
        az=j*2.399
        u,v=cos(az),sin(az)
        a=1.02-1.43*j/32.
        length=r.uniform(.906,1.35)
        reach=cos(a)*length
        x,y,h=reach*u,reach*v,3.32+sin(a)*length
        p.tube((0,0,3.18),(x,y,h),.046,"reed",5,end=.024)
        mat=("hedge2","leaf1_2","leaf2_2","leaf1_3","leaf0_3")[j%5]
        def pt(b,t,lift=0):
            dr=cos(a)*cos(b)*t
            dx=dr*u-sin(b)*v*t
            dy=dr*v+sin(b)*u*t
            return x+dx,y+dy,h+sin(a)*cos(b)*t-.485*t*t+lift
        for i in range(13):
            b=(i-6)*.173
            l=r.uniform(.65,.986)
            p.panel([(x,y,h),pt(b-.089,.45),pt(b,l,.016),pt(b+.089,.45)],mat)
            p.panel([pt(b-.089,.45),pt(b-.028,l),pt(b,l,.016)],mat)
            p.panel([pt(b,l,.016),pt(b+.028,l),pt(b+.089,.45)],mat)


def island(c,s,key):
    from arbor import spray
    s.free(-394.23,178.41,61,46)
    f=c.part(key,"verge")
    d=c.part(key,"island",1)
    r=Random(303)
    # Set out the bend from its southern tangent, two 90 degree fillets.
    for side,x0,rad in ((-1,-379.76,2.47),(1,-367.31,2.64)):
        y0=160.82+rad
        for j in range(17):
            a=pi*j/34.;b=pi*(j+1)/34.
            x,y=x0+side*rad*sin(a),y0-rad*cos(a)
            u,v=x0+side*rad*sin(b),y0-rad*cos(b)
            f.box((x+u)*.5,(y+v)*.5,Z-.063,hypot(u-x,v-y)+.01,.186,.356,"stone",atan2(v-y,u-x))
        f.box(x0+side*rad,(y0+194.56)*.5,Z-.063,.186,194.56-y0,.356,"stone")
    f.box(-373.535,160.82,Z-.063,12.45,.186,.356,"stone")
    # Grass strip meets the kerb 40 mm below its lip. Low profile plantings
    # leave the upper part of the gold lettering visible from street level.
    f.box(-373.51,179.094,Z-.052,17.25,33.21,.254,"turf3")
    f.box(-373.511,161.685,Z-.047,12.435,1.57,.239,"turf3")
    for j in range(6):
        a=(j+.5)*.264
        w=12.44+2*(2*2.47*a-a*a)**.5
        f.box(-373.556,160.96+a,Z-.056,w,.266,.261,"turf3")
    # Reuse clipped foliage with separate side and upper sprays rather
    # than changing the number of faces with every bend in the kerb.
    foliage=[]
    for k in range(3):
        tuft=c.part(key,"boxwood"+str(k),1)
        g=Random(3061+k)
        for j in range(33):
            a=tau*j*.382
            height=g.uniform(-.178,.145)
            pt=(.239*cos(a),.214*sin(a),height)
            spray(tuft,g,pt,a,g.choice((1,2,3)),k%2,g.uniform(.078,.139))
        for j in range(16):
            a=tau*j*.382
            pt=(g.uniform(-.23,.23),g.uniform(-.19,.19),.174)
            spray(tuft,g,pt,a,g.choice((2,3)),k%2,g.uniform(.081,.136))
        foliage.append(tuft)
    def hedge(x,y,w,h,n):
        f.box(x,y,Z+.263,w-.14,h-.14,.368,"leaf0_1")
        for i in range(n):
            u=x+(i/(n-1)-.5)*max(0,w-.736)
            v=y+(i/(n-1)-.5)*max(0,h-.736)
            for side in (-1,1):
                a,b=(0,.25*side) if w>h else (.25*side,0)
                d.oval(u+a+r.uniform(-.061,.061),v+b+r.uniform(-.077,.077),Z+.406,
                       .346,.37,r.uniform(.14,.22),
                       r.choice(("leaf0_2","leaf1_2","leaf1_3","hedge","hedge2")),7,4,r,.19)
                c.instance(foliage[(i+side)%3],u+a*1.31,v+b*1.31,Z+.384,i*2.399,.97)
        c.obstacle(key,x,y,w,h,Z+.068,.48)
    hedge(-369.79,161.681,5.2,1.049,18)
    hedge(-367.63,166.671,1.062,9.63,29)
    hedge(-371.91,171.05,9.63,1.09,29)
    hedge(-374.67,178.39,6.81,1.19,22)
    for x,y,sc in ((-375.374,162.711,.91),(-377.02,165.47,1.17),(-381.4,185.13,1.05)):
        d.oval(x,y,Z+.435*sc,.856*sc,.503*sc,.628*sc,"sandstone",11,6,r,.315)
        d.oval(x-.394,y-.046,Z+.166,.487*sc,.331*sc,.336*sc,"granite",9,5,r,.175)
        c.obstacle(key,x,y,1.61*sc,1.014*sc,Z,.92*sc)
    for j in range(224):
        x=r.uniform(-381.42,-365.29);y=r.uniform(163.47,190.81)
        d.frustum(x,y,Z+.067,.086,.018,r.uniform(.035,.109),"grass",4)
        if j%12==0:d.oval(x,y,Z+.171,.059,.046,.052,"honey",5,3)
    f.box(-366.24,198.136,Z-.008,2.376,7.27,.361,"stone")
    f.box(-366.24,198.136,Z+.164,2.123,7.021,.065,"soil")
    c.obstacle(key,-366.24,198.136,2.38,7.263,Z,.39)
    palm=c.part(key,"palm")
    fan(palm)
    for j,y in enumerate((195.91,200.09)):
        c.instance(palm,-366.24,y,Z+.186,.81*j,1-.14*j)


def routes(c,s,key):
    # The east road in 3_d and 3_f is one lane. Avoid stacking a second
    # curb through the middle of the junction as in the earlier layout.
    s.hard(X,209.74,59.01,15.553,"concrete",.074)
    s.hard(-373.43,160.4,21.66,6.87,"concrete",.066)
    s.hard(-364.34,178.91,1.79,31.09,"concrete",.062)
    s.hard(X,282.22,49.21,7.01,"concrete",.074)
    s.free(X,249,59.51,83)
    s.road("运动馆南通道",[(-424.72,156.76),(-394.67,157.41),(-370.76,157.64),(-361.45,158.76)],5.7,
           "concrete",False)
    s.road("运动馆绿岛西侧",[(-386.18,157.52),(-386.45,188.3),(-401.11,197.05),(-419.25,206.88)],
           4.52,"walk",False)
    s.road("运动馆西侧",[(-425.46,104.96),(-425.59,183.64),(-425.56,215.25),
                           (-421.69,224.86),(-421.91,284.47),(-408.4,306.11)],3.454,"walk")
    s.road("运动馆东入口",[(-361.64,207.22),(-373.13,207.25)],7.39,"concrete",False,offset=.092)
    s.road("馆后横道",[(-421.99,284.56),(-412.21,284.35),(-376.39,284.04),(-362.4,283.59)],4.68,
           "concrete",False)
    # The parking paint sits on the actual apron. No painted steps.
    f=c.part(key,"parking",1)
    for j in range(16):
        x=-412.93+j*2.74
        if j not in (6,7):
            s.strip(f,(x,202.32),(x,207.19),.08,"paint")
            s.strip(f,(x-.53,207.19),(x+.53,207.19),.08,"paint")
    for side in (-1,1):
        x=X+side*(OUTSIDE-.23)
        s.strip(f,(x,210.71),(x,Y-DEPTH-.145),.075,"paint")
        s.strip(f,(x,210.71),(X+side*10.18,210.71),.075,"paint")
    island(c,s,key)


def plants(n):
    # Whitewashed tree trunks in the road view, sparse young trees by the lawn.
    n.r=Random(3303)
    # Dense line east of the agility ladders in 3_d. Shade also
    # separates the court boundary from the athletics service path.
    for k in range(7):
        n.tree(-376.+(k%3-1)*1.09,119.71+5.61*k,1.44+k%3*.097,k%3,True,False,True)
    for k in range(6):
        n.tree(-368.62,125.4+k*5.6,1.36,k%3,True,False,True)
    for k in range(10):
        n.tree(-342.+k*5.52,108.72+(k%3)*.684,1.24,k%3,True,False,True)
    for k in range(12):
        n.tree(-285.+k*8.254,99.05+.166*k,.91,k%3,True,False,True)
    for k in range(13):
        n.tree(-187.52,65.21+k*2.72,1.38,k%3,True,False,True)
    for k in range(9):
        n.tree(-359.9-k*4.711,94.38+(k%4)*.72,1.49,k%3,True,False,True)
    for i in range(12):
        n.tree(-356.76,142.85+8.12*i,n.r.uniform(.91,1.14),i%3,True,False,True)
    for j in range(8):
        n.tree(-394.87,161.38+4.65*j,n.r.uniform(.61,.88),j%3,True,False,True)
    for j in range(5):
        n.tree(-400.1-j*4.77,162.71+j*4.72,n.r.uniform(.93,1.14),j%3,True,False,True)
    for x,y,scale in ((-390.71,177.89,.546),(-393.77,184.67,.772),(-397.68,183.03,.903)):
        n.tree(x,y,scale,3,True,False,True)
    for j in range(7):
        n.shrub(-376.92-j*1.14,189.01,.962,rounded=True)
    for j in range(7):
        n.shrub(-370.337,179.42+j*2.51,.93,rounded=True)
