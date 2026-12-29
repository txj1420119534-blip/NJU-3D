"""Athletics, court markings, stand seating and ribbed arch sports hall."""
from math import cos,sin,pi,tau,radians,atan2,hypot
from blocks import wing
from details import sign, stairs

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
    key=c.group("lixing","力行馆",ref="2024 guide",xy=(-407,72))
    wing(c,key,-414,72,4.94,23.7,35.2,2,"school",h=3.91,roof="flat",mat="sand")
    f=c.part(key,"porch")
    stairs(f,-414,48.62,3.42,9.42,10,.36,.152,base=2.84)
    f.box(-414,54,4.41,9.89,4,.98,"sandstone")
    for i in (-1,1):
        f.box(-414+4.41*i,52.54,6.61,.63,.72,4.47,"pale")
    f.box(-414,53.32,8.86,11.53,4.91,.51,"clad")
    f.box(-414,54.14,12.87,6.95,1.27,2.36,"stone")
    sign(f,"力行馆",-414,53.44,12.82,1.13,"brass",spacing=1.4,serif=True)
    s.free(-414,50,20,9)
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
    def basketball(x,y,z,rot=0):
        with p.at(x,y,z,rot),d.at(x,y,z,rot):
            p.box(0,0,-.391,17.19,30.7,.776,"rubber")
            p.top(0,0,0,15,28,"court_green")
            for i in (-1,1):
                p.top(0,i*11.10,.002,4.9,5.8,"track_b")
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
                u,v,_=p.pos(0,14.08*i)
                a=rot+(0 if i>0 else pi)
                for obj in (rig,net):c.instance(obj,u,v,z,a)
                c.obstacle(key,u,v,.61,.93,z,2.15,rot)
            p.cyl(0,0,.0004,1.794,.002,"track_b",42)
            arc(p,0,0,.006,1.81,width=.069)
            p.top(0,0,.0064,15,.061,"paint")
        s.free(x,y,17.17,30.69,rot)
    # 2024 guide and 3-11_d. Two full columns plus a single western
    # extension by the north end. The three southern bays are not courts.
    p.box(-445.345,203.95,1.053,34.93,124.51,.692,"runoff")
    for i in range(3):
        for j in range(3 if i==0 else 0,4):basketball(-471.4+i*17.37,157.3+j*31.1,1.413)
    p.box(CX,CY,CZ-.36,90.74,31.81,.692,"runoff",radians(CA))
    s.free(CX,CY,90.74,31.81,radians(CA))
    for i in range(-2,3):basketball(*rotate(CX,CY,CA,i*PITCH,0),CZ,radians(CA))
    for xx,y,h in ((-464.14,187.5,93),(-427.5,204.,126)):
        for i in range(round(h/4)+1):d.box(xx,y-h/2+h*i/round(h/4),2.87,.07,.08,3.2,"iron")
        for j in range(7):d.box(xx,y,1.61+j*.49,.032,h,.035,"rail")
        c.obstacle(key,xx,y,.11,h,1.36,3.15)
    for j in range(10):
        d.box(-480.5,234.+j*3.645,2.87,.077,.082,3.19,"iron")
    for j in range(7):d.box(-480.5,250.43,1.592+j*.49,.032,32.87,.035,"rail")
    c.obstacle(key,-480.5,250.43,.11,32.87,1.36,3.15)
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
    with p.at(-681,-344,2.08):
        p.box(-30,-29,-.65,75,68,1.28,"turf")
        v=[(5,5,0)]+[(5+66*cos(pi+j*pi/56),5+66*sin(pi+j*pi/56),0) for j in range(29)]
        p.panel(v,"dirt")
        p.top(-10,-10,.013,20,20,"turf")
        for i in (0,1):
            for j in (0,1):p.top(-20*i,-20*j,.026,1.3,1.3,"paint")
        arc(p,0,0,.039,27,a=pi,b=1.5*pi)
        p.top(-30,0,.024,60,.15,"paint")
        p.top(0,-30,.024,.15,60,"paint")
    s.free(-711,-373,78,71)


def stadium(c,s):
    athletics(c,s)
    gym(c,s)
    courts(c,s)
