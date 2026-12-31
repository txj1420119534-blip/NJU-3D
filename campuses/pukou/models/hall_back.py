"""North wall and stage return.

The recessed wings and stage projection are tied to the photographs.
Keep the earlier north doors, the central shutter and all apron uses
as separate inferred parts. The 2026 extension is not modelled here.
"""
from math import pi
from details import canopy,gridded
import crown as g


def vents(p,q,x,z,w,h):
    p.box(x,-.075,z,w+.13,.137,h+.133,"stone")
    p.box(x,-.142,z,w,.052,h,"dark")
    for j in range(11):
        q.box(x,-.159,z+h*(j*.09-.447),w-.041,.113,.038,"rail")
    for i in (-1,0,1):
        q.box(x+w*i*.487,-.205,z,.036,.048,h-.013,"brushed")


def leaf(p,q,x,w,h):
    p.box(x,-.114,h*.5,w+.169,.223,h+.131,"rail")
    p.box(x,-.236,h*.5,w,.145,h,"iron")
    for j in (-1,1):
        u=x+j*w*.248
        p.box(u,-.298,h*.487,.488*w,.068,h*.967,"metal")
        q.box(u,-.331,h*.683,w*.29,.042,h*.267,"silver")
        q.wall(u,-.361,h*.683,w*.265,h*.244,"pane1")
        q.box(x+j*.129,-.427,h*.499,.043,.043,.614,"brushed")
        for top in (.415,.592):
            q.box(x+j*.129,-.387,h*top,.036,.109,.039,"rail")
        q.box(u,-.368,.193,w*.463,.078,.281,"duct")
        for top in (.217,.77):
            q.cyl(x+j*w*.485,top*-.005-.343,h*top,.019,.112,"rail",7)


def build(c,key):
    p=c.part(key,"service")
    q=c.part(key,"north_trim",1)
    z=g.DECK
    u,v,_,y,h=g.HIGH
    for d,x,door in g.BAYS:
        shoulder=u if d<0 else v
        a,b=sorted((x,shoulder))
        p.block(a+.007,b-.007,g.NORTH-.471,g.NORTH-.092,-.122,g.CAP-.063,"cool")
        center=.5*(a+b)
        with p.at(center,g.NORTH,0,pi),q.at(center,g.NORTH,0,pi):
            gridded(p,0,-.006,6.666,b-a-.057,13.414,19,8,"ash1","weatherbar")
            dx=center-door
            leaf(p,q,dx,3.61,2.474)
            canopy(p,dx,-1.47,2.842,5.343,2.733,"stone",6)
            q.box(dx,-1.315,2.698,1.753,.242,.088,"beam")
            for k in (-1,1):
                q.box(dx+2.418*k,-.094,1.73,.123,.172,3.432,"silver")
            vents(p,q,d*.536,10.36,2.958,1.317)
            q.cyl(3.675*d,-.134,.074,.091,12.83,"chrome",10)
            for i in range(9):
                q.cyl(3.675*d,-.125,.49+1.34*i,.119,.063,"rail",10)
        # Narrow service return seen from the music platform. The layout
        # of the less visible east end is estimated by analogy.
        with p.at(shoulder,g.NORTH,0,d*pi/2),q.at(shoulder,g.NORTH,0,d*pi/2):
            p.box(d*(y-g.NORTH)*.48,.169,z*.5,y-g.NORTH+.083,.352,z+.08,"ash3")
            leaf(p,q,d*1.143,1.184,2.511)
            q.box(d*1.141,-.267,2.844,.98,.594,.109,"slate")
            q.box(d*1.141,-.317,2.788,.348,.178,.042,"beam")
            for j in range(1,16):
                q.wall(d*1.124,-.0125,2.998+j*.616,2.173,.019,"weatherbar")
        c.obstacle(key,shoulder+d*.162,g.NORTH+1.152,.471,2.469,-.191,9.438)
    p.block(u+.018,v-.018,g.NORTH-.154,y-.029,-3.08,z-.041,"cool")
    p.block(u+.09,v-.09,g.NORTH-.308,y-.154,-.057,z+.05,"clad")
    center=(u+v)*.5
    with p.at(center,y,0,pi),q.at(center,y,0,pi):
        p.box(0,-.034,-.24,v-u-.068,.14,4.919,"slate")
        gridded(p,0,-.037,7.445,v-u-.069,10.83,15,23,"stone","weatherbar")
        p.box(0,-.233,1.953,8.214,.452,4.251,"iron")
        p.box(0,-.489,1.963,7.832,.092,4.111,"slate")
        for j in range(21):
            q.box(0,-.567,.111+j*.189,7.762,.081,.051,"metal")
        p.box(0,-.409,4.202,8.453,.826,.216,"cool")
        for i in (-1,1):
            q.box(3.964*i,-.555,1.944,.087,.137,4.095,"brushed")
            p.box(4.206*i,-.336,1.613,.276,.298,.548,"silver")
            q.box(4.206*i,-.493,1.625,.172,.056,.27,"beam")
            vents(p,q,i*7.612,8.986,2.609,1.549)
            vents(p,q,i*11.678,8.986,2.609,1.549)
            q.cyl(i*13.712,-.174,-2.377,.123,15.267,"metal",8)
        p.box(0,-2.037,-1.348,10.23,4.145,2.696,"stone")
        for j in range(6):q.top(0,-.704-j*.57,.003,10.032,.023,"weatherbar")
        for i in (-1,1):
            for j in range(3):
                q.cyl(4.911*i,-.847-1.558*j,-.136,.057,1.215,"rail",8)
            for r,z in ((.036,1.077),(.026,.571)):
                q.tube((4.911*i,-.847,z),(4.911*i,-3.977,z),r,"brushed",8)
            for j in range(6):
                q.box((.36+.844*j)*i,-4.12,-.345,.422,.05,.179,"paint")
    c.obstacle(key,center,.5*(g.NORTH+y),v-u,y-g.NORTH+.353,-3.,14.271)
    c.obstacle(key,center,y+2.073,10.39,4.168,-2.73,4.122)
