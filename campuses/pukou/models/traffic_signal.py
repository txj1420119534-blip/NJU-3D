"""Roadside apparatus seen in the paired southern panoramas.

Undated model of one static signal phase, no live traffic system.
Both arms are modelled to their joints. Heads look along local +Y.
"""
from math import sin,cos,pi
from stations import ENTRY
from xuefu import SOUTH

KEY="xuefuSignals"
# x and y of the shaft, rotation of the boom, optical centre z relative
# to the gate's grade, cantilever and the face visible from within.
HEADS=(("east",47.18,-463.05,pi/2,7.343,10.11,"19"),
       ("west",-49.01,-442.263,-pi/2,7.788,10.06,"10"),
       ("south",-13.724,-462.11,0.,5.704,5.92,None))
LIGHTS=(-68.115,-27.58,10.319,53.608,86.152)


def foot(p,height,radius):
    p.cyl(0.,0.,-.148,.343,.24,"slate",10)
    p.cyl(0.,0.,.092,.266,.061,"brushed",12)
    p.frustum(0.,0.,.131,radius+.082,radius,.416,"gunmetal",12)
    p.frustum(0.,0.,.506,radius,radius*.641,height-.506,"brushed",12)
    for i in range(8):
        p.cyl(.228*cos(i*pi/4),.228*sin(i*pi/4),.133,.022,.055,"chrome",6)


def visor(p,x,y,z,active):
    p.tube((x,y-.012,z),(x,y+.042,z),.189,"gunmetal",16)
    p.tube((x,y+.039,z),(x,y+.048,z),.158,active,16)
    # Cut-away visor, upper rim projects further, open at the bottom.
    last=None
    for j in range(13):
        a=(j/12-.5)*pi*1.12
        xx=x+.18*sin(a)
        h=z+.18*cos(a)
        lo=(xx,y+.029,h)
        hi=(xx,y+.087+.174*max(0.,cos(a)),h)
        if last:
            u,v=last
            p.panel([u,v,hi,lo],"black")
        last=lo,hi


def signal(p,x,z,green):
    p.box(x,.19,z,.517,.207,1.487,"gunmetal")
    p.box(x,.306,z,.563,.067,1.528,"black")
    p.box(x,.344,z,.501,.033,1.464,"tread")
    for j in (-1,0,1):
        color="signal_idle"
        if green and j==-1:color="signal_go"
        if not green and j==1:color="signal_stop"
        visor(p,x,.361,z+j*.464,color)
    for d in (-1,1):
        p.box(x,.091,z+d*.246,.087,.264,.103,"rail")


def counter(p,x,z,number):
    p.box(x,.127,z,1.145,.228,.982,"gunmetal")
    p.box(x,.248,z,1.073,.045,.883,"black")
    p.box(x,.341,z+.49,1.237,.514,.069,"iron")
    if not number:return
    # Observed digits on the independently acquired cube faces.
    for j,digit in enumerate(number):
        mid=x+(j-.5)*.481
        for tag,v in zip("agd",(.331,0.,-.331)):
            if tag in {"0":"ad","9":"agd","1":""}[digit]:
                p.box(mid,.276,z+v,.258,.029,.064,"signal_go")
        for tag,(side,row) in zip("fbec",((-1,1),(1,1),(-1,-1),(1,-1))):
            if tag in {"0":"fbec","9":"fbc","1":"bc"}[digit]:
                p.box(mid+.161*side,.276,z+.165*row,.064,.029,.247,"signal_go")


def build(c,s):
    c.group(KEY,"学府路 · 交通灯、双臂路灯","prop","VR 1-01 / 1-12",(0.,SOUTH),
            "Indicative street furniture. Timing, installation date and labels unverified")
    for name,u,v,yaw,z,length,digits in HEADS:
        p=c.part(KEY,name)
        base=s.z(u,v)+.181
        with p.at(u,v,base,yaw):
            h=ENTRY+z-base
            road=bool(digits)
            centre=h if road else h+.991
            foot(p,centre+.556,.148)
            p.cyl(0.,0.,centre-.271,.165,.642,"chrome",12)
            p.cyl(0.,0.,centre+.55,.123,.075,"chrome",12)
            p.tube((0.,0.,centre),(length+.234,0.,centre),.109,"brushed",12,.064)
            p.box(.253,0.,centre,.407,.297,.305,"brushed")
            p.tube((.101,0.,centre-.61),(1.371,0.,centre-.043),.061,"chrome",8)
            for t in (.491,length*.53,length-.144):
                p.tube((t-.041,0.,centre),(t+.025,0.,centre),.117,"chrome",10)
            signal(p,length if road else .005,h,road)
            counter(p,length*.529,centre,digits)
        c.obstacle(KEY,u,v,.688,.688,base-.13,4.35)
    lighting(c,s)


def lighting(c,s):
    # Planted side of the highway. The longer of two curved arms faces
    # over the carriageway. Leave posters blank and do not infer slogans.
    p=c.part(KEY,"armature")
    foot(p,9.113,.137)
    p.cyl(0.,0.,.492,.14,2.49,"iron",10)
    for side in (-1,1):
        h,w,r=(8.621,1.49,.059) if side<0 else (12.153,2.15,.075)
        last=(0.,0.,h-2.382)
        for k in range(1,10):
            t=k/9
            point=(0.,side*w*t*t,h-2.382*(1-t)**2.32)
            p.tube(last,point,r,"brushed",8,end=r*.93)
            last=point
        p.oval(0.,side*(w+.271),h,.218,.562,.079,"iron",10)
        p.box(0.,side*(w+.336),h-.055,.339,.719,.047,"beam")
    p.cyl(0.,0.,8.942,.091,.941,"brushed",10)
    for side in (-1,1):
        p.box(side*.432,0.,3.35,.617,.038,1.589,
              "white" if side==1 else "lacquer_shadow")
        for h in (2.562,4.138):
            p.box(side*.397,.004,h,.804,.069,.049,"rail")
        p.box(side*.433,.035,2.711,.573,.034,.097,
              "lacquer_shadow" if side==1 else "ivory")
    for u in LIGHTS:
        v=-462.981
        base=s.z(u,v)+.167
        c.instance(p,u,v,base)
        c.obstacle(KEY,u,v,.69,.69,base-.11,4.55)
    p=c.part(KEY,"streetControl")
    for i,(u,v,h,yaw) in enumerate(((-6.251,-463.83,6.75,pi),
                                   (-56.4,-463.183,6.507,pi/2),
                                   (-70.33,-463.226,6.67,pi/2),
                                   (-31.36,-430.84,5.176,pi))):
        base=s.z(u,v)+(.071 if i==3 else .181)
        with p.at(u,v,base,yaw):
            foot(p,h,.098)
            p.cyl(0.,0.,.483,.106,1.11,"blue",10)
            p.box(0.,0.,2.549,.441,.346,.714,"metal")
            p.box(.009,-.179,2.549,.42,.026,.686,"brushed")
            span=3.622 if i in (1,2) else .627
            p.tube((0.,.0,h-.339),(span,.0,h-.339),.061,"chrome",8)
            p.tube((span,0.,h-.349),(span,0.,h-.61),.048,"chrome",8)
            p.cyl(span,0.,h-.793,.151,.203,"brushed",10)
            p.oval(span,.0,h-.779,.138,.138,.167,"tread",9)
        c.obstacle(KEY,u,v,.67,.67,base-.104,4.117)
