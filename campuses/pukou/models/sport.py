"""Athletics, court markings, stand seating and ribbed arch sports hall."""
from math import cos,sin,pi,tau,radians,atan2,hypot
from blocks import wing

def arc(p,x,y,z,r,m="paint",a=0,b=tau,width=.091,n=48):
    pairs=[];faces=[]
    for i in range(n+1):
        t=a+(b-a)*i/n
        for k in (-1,1):pairs.append((x+cos(t)*(r+k*width/2),y+sin(t)*(r+k*width/2),z))
        if i:faces.append((2*i-2,2*i-1,2*i+1,2*i))
    p.add(pairs,faces,m)


def line(p,a,b,z,w=.091,m="paint"):
    x=b[0]-a[0];y=b[1]-a[1]
    with p.at(a[0],a[1],0,atan2(y,x)):
        length=hypot(x,y)
        p.top(length/2,0,z,length,w,m)


def athletics(c,s):
    from ovalfield import build
    build(c,s)


def gym(c,s):
    from gymnasium import build
    build(c,s)
    key=c.group("northCourt","北区 · 风雨体育馆及高分子工程材料研究中心",ref="2024 guide",xy=(-384,361),confidence="provisional")
    wing(c,key,-394,356,2.3,40,19,4,"office",mat="pale",angle=.339,roof="tile")
    wing(c,key,-404,386,2.3,49,13,3,"school",mat="sand",angle=.339)


def courts(c,s):
    key=c.group("ball","篮、网、排球与垒球场",ref="VR 3-11 / 3-12 · guide",xy=(-454,196))
    p=c.part(key,"surfaces");d=c.part(key,"fences",1)
    from fields import CX,CY,CZ,CA,PITCH,rotate
    from math import asin
    rig=c.part(key,"hoop")
    net=c.part(key,"chain",1)
    # Frame at the north end. Lift and backstay angles are estimates.
    rig.box(0,.14,1.02,.268,.344,2.086,"iron")
    rig.box(0,.17,.183,.59,.712,.371,"green_glass")
    rig.box(0,-.068,.845,.322,.117,1.31,"teal")
    for x in (-.115,.115):
        rig.tube((x,.16,1.45),(x,-1.12,3.37),.063,"teal",7)
        rig.tube((x,.16,2.),(x,-1.12,3.37),.048,"iron",6)
        rig.tube((x,.17,1.713),(x,.308,.433),.063,"teal",6)
        rig.tube((x,-1.12,3.37),(x*4.5,-1.23,3.83),.034,"iron",6)
    rig.box(0,-1.216,3.476,1.8,.091,1.05,"pale")
    for k in (-1,1):
        rig.box(.85*k,-1.272,3.476,.055,.023,.99,"teal")
        rig.box(0,-1.272,3.476+.47*k,1.754,.023,.055,"teal")
        rig.box(.288*k,-1.277,3.276,.039,.028,.446,"red")
        rig.box(0,-1.28,3.276+.203*k,.608,.04,.039,"red")
    rig.box(0,-1.374,3.012,.196,.27,.092,"red")
    def ring(t,h=0.):
        a=t*tau/18
        r=.231-.082*h
        return r*cos(a),-1.654+r*sin(a),3.05-.40*h
    for j in range(18):
        rig.tube(ring(j),ring(j+1),.016,"red",6)
        for k in (-1,1):
            for q in range(4):
                net.tube(ring(j+q*k,q/4),ring(j+(q+1)*k,(q+1)/4),.005,"white",3)
    def basketball(x,y,z,rot=0,span=17.19,west=False,number=None):
        with p.at(x,y,z,rot),d.at(x,y,z,rot):
            p.box(0,0,-.391,span,30.7,.776,"rubber")
            painted=west and number<4
            if painted:
                with film.at(x,y,z,rot):court_finish.paint(film,number,span)
            else:p.top(0,0,0,15,28,"surf_2" if west else "court_green")
            for i in (-1,1):
                if not painted:p.top(0,i*11.10,.002,4.9,5.8,"key_1" if west else "track_b")
                p.top(0,i*14,.006,15.14,.063,"paint")
                p.top(i*7.5,0,.006,.068,28,"paint")
                arc(p,0,i*8.2,.006,1.8,width=.067)
                angle=asin(.87/6.75)
                arc(p,0,i*12.425,.006,6.75,a=angle if i<0 else pi+angle,
                    b=pi-angle if i<0 else tau-angle,n=39,width=.068)
                for k in (-1,1):
                    d.top(k*2.45,11.1*i,.006,.068,5.8,"paint")
                    d.top(k*6.694,12.778*i,.006,.066,2.448,"paint")
                d.top(0,8.2*i,.006,4.931,.066,"paint")
                u,v,_=p.pos(0,(14.285 if west else 14.08)*i)
                a=rot+(0 if i>0 else pi)
                for obj in ((backstop,pane,net) if west else (rig,net)):c.instance(obj,u,v,z,a)
                if west:
                    r,t,_=p.pos(0.,14.671*i)
                    c.obstacle(key,r,t,.471,.789,z,2.443,rot)
                else:c.obstacle(key,u,v,.61,.93,z,2.15,rot)
            ink=["key_2","key_3","key_1","key_2"][number] if painted else "track_b"
            p.cyl(0,0,.0004,1.794,.002,ink,42)
            arc(p,0,0,.006,1.81,width=.069)
            p.top(0,0,.0064,15,.061,"paint")
        s.free(x,y,span,30.69,rot)
    # A different footprint on the far side of the broad crossing.
    # Keep the regulation lines separate from the estimated runoff.
    import banks
    import hoop_side
    hoop_side.wall(c,s)
    backstop,pane=hoop_side.frame(c)
    for j in range(18):backstop.tube(ring(j),ring(j+1),.013,"rim_red",9)
    import court_finish
    film=c.part(key,"finish")
    z=banks.COURT
    for a,b,l,r in banks.YARD:
        p.block(a,b,l,r,z-4.89,z-.014,"surf_rim")
        s.free((a+b)/2,(l+r)/2,b-a,r-l)
    for j,(x,y,angle) in enumerate(banks.rows()):
        basketball(x,y,z,angle,16.47 if j<4 else 17.19,west=True,number=j)
    p.box(CX,CY,CZ-.36,90.74,31.81,.692,"runoff",radians(CA))
    s.free(CX,CY,90.74,31.81,radians(CA))
    for i in range(-2,3):basketball(*rotate(CX,CY,CA,i*PITCH,0),CZ,radians(CA))
    court_finish.crossing(c,z)
    for i in range(3):
        for j in range(2):
            with p.at(-488,325,2.32,.34),p.at(21*i-31.5,35.5*j-17.75):
                p.box(0,0,-1.2,20.53,34.84,2.37,"clay")
                p.top(0,0,0,10.97,23.77,"rubber")
                for a in (-1,1):
                    p.top(5.485*a,0,.02,.1,23.77,"paint")
                    p.top(4.115*a,0,.02,.08,23.77,"paint")
                    p.top(0,a*11.885,.02,11,.1,"paint")
                    p.top(0,a*6.4,.02,8.23,.1,"paint")
                    p.box(a*6,0,.55,.12,.1,1.1,"iron")
                p.top(0,0,.02,.09,12.8,"paint")
                for k in range(4):p.box(0,0,.28*k+.08,12,.06,.06,"white" if k==3 else "iron")
    s.free(-498,322,64,74,.34)
    for i in range(4):
        with p.at(-445,341,2.32,.34),p.at(0,-29+i*18):
            p.box(0,0,-1.12,28.57,17.79,2.21,"clay")
            p.top(0,0,0,18,9,"rubber")
            for t in (-1,1):
                p.top(9*t,0,.02,.1,9,"paint")
                p.top(0,4.5*t,.02,18,.1,"paint")
                p.box(0,5*t,1.18,.08,.125,2.36,"iron")
            p.box(0,0,2.33,.071,10,.11,"paint")
            p.box(0,0,1.59,.065,10,.073,"iron")
    s.free(-445,341,31,74,.34)
    from ballpark import build as baseball_ground
    baseball_ground(c,s)


def stadium(c,s):
    import ball_grove
    import fieldwalk
    import field_garden
    import north_street
    import north_wood
    athletics(c,s)
    gym(c,s)
    courts(c,s)
    fieldwalk.build(c,s)
    ball_grove.build(c,s)
    field_garden.build(c,s)
    north_street.build(c,s)
    north_wood.build(c,s)
