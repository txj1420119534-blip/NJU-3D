"""Human-scale equipment in X, north of Dormitory 8. All unbranded."""
from math import atan2,cos,pi,sin
from random import Random
import numpy as np
import shapely as sh

import eight_lane as a
from bay_room import base
from bay_walk import contrast
from bike_street import bicycle

KEY="bayStops"


def stock(c,s):
    # The scarlet object in X has a yellow hood and a bright front.
    # Its internal shelving and contents are illustrative only.
    x,y=-345.731,61.357
    z=a.datum(x)+.026
    z=max(z,base(s,x,y)+.024)
    p=c.part(KEY,"case")
    q=c.part(KEY,"shelves",1)
    with p.at(x,y,z,-.031),q.at(x,y,z,-.031):
        p.box(0.,0.,-.095,1.407,.803,.224,"slate")
        p.box(0.,0.,1.018,1.417,.891,1.999,"red")
        p.box(0.,-.004,2.073,1.502,1.093,.131,"rig_yellow")
        p.box(-.68,0.,1.089,.114,.941,1.826,"car_red")
        p.box(.121,.453,1.307,1.108,.117,1.092,"iron")
        p.box(.121,.509,.647,1.131,.121,.263,"paint")
        p.box(.121,.569,.608,.931,.056,.146,"dark")
        p.box(.121,.601,.677,.939,.044,.026,"chrome")
        p.box(-.531,.458,1.127,.156,.056,.468,"slate")
        p.box(-.531,.492,1.231,.114,.017,.132,"glass")
        p.box(-.531,.492,.986,.101,.015,.05,"black")
        for t in np.linspace(-.68,.674,6):
            q.box(t,-.046,2.146,.013,.854,.014,"lemon")
        for u in (-.538,-.316,-.094,.128,.35,.572):
            for v in (-.284,.055):
                q.box(u,v,2.145,.198,.317,.012,"slate")
        r=Random(384694)
        for row in range(4):
            for j in range(10):
                u=-.365+.107*j
                v=.81+.247*row
                m=r.choice(("teal","porcelain","red","honey","beam","frost"))
                q.cyl(u,.533,v,.042,.139,m,8)
                q.cyl(u,.533,v+.139,.031,.026,"white",8)
                q.cyl(u,.533,v+.165,.024,.039,"iron",8)
            q.box(.121,.562,v-.02,1.102,.096,.036,"porcelain")
        p.box(.121,.607,1.079,1.115,.012,.036,"paint")
        for t in (.684,-.435):
            p.box(t,.534,1.308,.026,.112,1.081,"metal")
        for t in (.766,1.849):
            p.box(.121,.534,t,1.117,.112,.035,"metal")
    c.obstacle(KEY,x,y,1.456,1.13,z-.239,2.413,-.031)


def moped(p,angle):
    # Rigid wheels, open instep, swept stand, rear lamp and stem mirrors.
    for y in (-.552,.552):
        for i in range(20):
            def rim(j,R):return (0.,y+cos(j*pi*.1)*R,.261+sin(j*pi*.1)*R)
            p.tube(rim(i,.219),rim(i+1,.219),.042,"tread",8)
            p.tube(rim(i,.177),rim(i+1,.177),.021,"chrome",6)
            if i%3==1:p.tube(rim(i,0.),rim(i,.177),.017,"metal",5)
        p.tube((-.102,y,.261),(.102,y,.261),.067,"dark",9)
    for u in (-.113,.113):
        p.tube((u,.552,.258),(u*.602,.419,.717),.032,"chrome",7)
        p.tube((u,-.552,.258),(u,-.22,.282),.042,"rail",6)
    p.box(0.,-.056,.26,.374,.632,.089,"slate")
    p.oval(0.,-.38,.514,.253,.388,.234,"white",17,8)
    p.oval(0.,-.322,.745,.247,.377,.092,"ink",16,8)
    p.box(0.,-.691,.604,.382,.091,.122,"car_red")
    p.tube((0.,.322,.269),(0.,.487,.862),.09,"slate",9)
    p.oval(0.,.458,.672,.263,.183,.219,"ink",10,6)
    p.oval(0.,.604,.722,.201,.073,.121,"chrome",14,6)
    p.oval(0.,.621,.725,.169,.068,.108,"porcelain",12,6)
    for u in (-1.,1.):
        p.oval(.195*u,.591,.682,.037,.036,.043,"honey",7,4)
        p.tube((u*.083,-.046,.239),(u*.132,-.225,.008),.017,"iron",6)
        p.tube((u*.112,-.225,.013),(u*.152,-.225,.013),.018,"slate",6)
        p.tube((u*.168,-.431,.593),(u*.202,-.748,.781),.017,"silver",6)
    p.tube((-.202,-.748,.781),(.202,-.748,.781),.017,"silver",6)
    p.box(0.,-.214,.581,.325,.263,.238,"white")
    p.tube((0.,.485,.674),(0.,.406,1.023),.057,"dark",7)
    p.tube((-.301,.407,1.02),(.301,.407,1.02),.031,"rail",7)
    for u in (-1.,1.):
        p.tube((.154*u,.413,1.021),(.292*u,.469,1.223),.012,"silver",5)
        p.oval(.293*u,.475,1.236,.074,.029,.064,"chrome",8,4)
    p.vertices[:]=[(x,y*cos(angle)-z*sin(angle),z*cos(angle)+y*sin(angle)) for x,y,z in p.vertices]


def rides(c,s):
    fixtures=[(-347.863,62.085,-.065,"frost"),(-350.286,62.182,.237,"porcelain"),
              (-351.393,62.244,.192,None)]
    for j,(x,y,b,m) in enumerate(fixtures):
        p=c.part(KEY,"cycle"+str(j))
        d=.539 if m else .552
        l,h=[base(s,x-sin(b)*t,y+cos(b)*t) for t in (-d,d)]
        angle=atan2(h-l,2*d)
        if m:bicycle(p,m,angle)
        else:moped(p,angle)
        c.instance(p,x,y,.5*(l+h)+(-.00052 if not m else -.00224),b)
        c.obstacle(KEY,x,y,.572,1.627,min(l,h)-.063,1.351,b)


BORDER=[(-347.878,67.529),(-353.904,67.750),(-359.921,67.959),
        (-365.944,68.105),(-371.906,68.249)]
PAINT=[(-346.332,61.82),(-346.418,63.781),(-357.902,64.320),(-371.665,64.901)]
STUD=[(-348.084,62.537),(-356.368,63.074),(-367.003,63.611),(-372.446,63.888)]


def fence(c,s):
    # Five visible tips. Leave both ends of this short fence passable.
    p=c.part(KEY,"field")
    k=c.part(KEY,"wire",1)
    previous=None
    for x,y in BORDER:
        z=s.z(x,y)
        p.block(x-.152,x+.152,y-.154,y+.154,z-.46,z+.064,"stone")
        p.box(x,y,z+.735,.152,.186,1.581,"cool_tile")
        p.tube((x,y,z+1.431),(x-.368,y-.259,z+1.944),.114,"cap_cold",4,.088)
        c.obstacle(KEY,x,y,.217,.216,z-.468,2.509)
        s.free(x,y,1.268,1.257)
        if previous:
            u,v,h=previous
            k.tube((u,v,h+.143),(x,y,z+.143),.016,"iron",5)
            k.tube((u,v,h+1.411),(x,y,z+1.411),.017,"iron",5)
            for t in (.277,.428,.573,.735,.891,1.044,1.193,1.322):
                k.tube((u,v,h+t),(x,y,z+t),.006,"slate",4)
            for t in (.333,.667,1.):
                du,dv=-.367*t,-.259*t
                H=1.438+.51*t
                k.tube((u+du,v+dv,h+H),(x+du,y+dv,z+H),.009,"rig_dark",5)
            for t in np.linspace(.021,.979,37):
                i,j,r=(x+(u-x)*t,y+(v-y)*t,z+(h-z)*t)
                k.tube((i,j,r+.143),(i,j,r+1.412),.005,"slate",4)
            c.obstacle(KEY,.5*(x+u),.5*(y+v),u-x,.074,min(z,h)-.026,
                       abs(z-h)+1.8,atan2(v-y,u-x))
        previous=x,y,z
    # Lamp by the field. Hood overhang and colour remain uncertain.
    x,y=-349.743,66.422
    z=s.z(x,y)
    with p.at(x,y,z,-.227):
        p.cyl(0.,0.,-.46,.214,.633,"stone",8)
        p.cyl(0.,0.,.136,.111,.232,"rig_dark",10)
        p.frustum(0.,0.,.365,.069,.045,3.549,"iron",10)
        p.cyl(0.,0.,3.76,.071,.232,"slate",10)
        p.tube((0.,.162,3.892),(0.,-.512,4.113),.063,"rig_dark")
        p.oval(0.,-.463,4.136,.194,.514,.095,"iron",12)
        p.oval(0.,-.493,4.076,.154,.457,.063,"beam",12)
        p.box(0.,-.103,3.952,.984,.172,.081,"silver")
        for u in (-.483,.483):
            p.oval(u,-.142,3.951,.072,.139,.088,"metal",9)
    c.obstacle(KEY,x,y,.318,.318,z-.264,4.455)
    s.free(x,y,1.308,1.306)


def lines(c,s,deck):
    p=c.part(KEY,"lines")
    k=c.part(KEY,"studs",1)
    # The light strip in X interrupts the scored slabs. Backproject its
    # outline, then clip each colour to the triangles carrying the street.
    strip=sh.Polygon([(-339.27,65.27),(-341.34,65.34),(-341.02,61.74),
                      (-340.03,61.42),(-340.025,63.676)])
    contrast(p,strip,deck,"stone",.0036)
    stripe=sh.LineString(PAINT).buffer(.047,cap_style="flat",join_style="mitre")
    gap=sh.LineString([(-361.665,65.),(-365.181,63.177)]).buffer(2.718)
    contrast(p,stripe.difference(gap),deck,"court_yellow",.0036)
    contrast(p,stripe.intersection(gap),deck,"lemon",.0036)
    stud=sh.LineString(STUD)
    for t in np.linspace(0.,stud.length,46):
        j=stud.interpolate(t)
        x,y=j.x,j.y
        z=base(s,x,y)
        k.box(x,y,z+.008,.098,.089,.02,"chrome",-.043)
        k.box(x,y,z+.017,.068,.073,.013,"frost",-.043)
        for u in (-.038,.038):
            k.box(x+u,y,z+.022,.018,.056,.014,"sky_glass",-.043)
    for t in (-336.212,-333.917,-331.622,-329.327):
        seam=sh.LineString([(t,60.396),(t+.214,65.545)]).buffer(.008,cap_style="flat")
        contrast(k,seam,deck,"slate",.0042)


def build(c,s,deck):
    c.group(KEY,"八舍北 · 红色箱体与车位","life","VR 3",(-348.,62.),
            "Image-based positions. Contents, wire detail and parked vehicles provisional.")
    stock(c,s)
    rides(c,s)
    lines(c,s,deck)
    fence(c,s)
    c.camera("BankEightPark","八舍 · 路侧小景",
             (-344.464,64.143,2.697),(-348.742,61.659,2.041),22.)
    c.camera("BankEightStop","八舍 · 铁门与停车带",
             (-353.977,65.207,2.973),(-346.236,61.846,2.187),21.)
    c.camera("BankEightField","八舍 · 灯下与场边",
             (-354.882,63.974,3.004),(-349.632,66.246,3.575),21.)
