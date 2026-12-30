"""Registered pair of windmill palms near the gym.

Work directly in the adjusted avenue frame after fieldhouse.register().
The visible rim is above the old plinth on the south side and above the
paving on the north side. Keep the existing exercise palms independent.
"""
from math import cos,sin,pi,hypot
from random import Random

import fieldgarden as f


def tree(p):
    from training import fan
    fan(p)
    # The two compact fans on 3-03_f have a skirt of folded leaves.
    # Outer blades hang down in narrow strips. Short dry bases wrap
    # the stem below the live leaf crown.
    r=Random(335011)
    for i in range(37):
        a=2.39996*i+.43
        b=cos(a)
        d=sin(a)
        reach=r.uniform(.64,.94)
        z=3.12+r.uniform(-.17,.17)
        p.tube((b*.099,d*.099,z),(reach*b,reach*d,z+.129),.025,"reed",5,end=.013)
        def at(t,w,h):
            v=reach+t
            return v*b-w*d,v*d+w*b,z+h
        mat=("hedge2","leaf1_2","leaf2_2","leaf1_3","leaf0_3")[i%5]
        if i%6==0:mat="reed"
        a0=at(0,0,.129)
        for j in range(-5,6):
            h=r.uniform(.592,1.04)
            u=.082*j
            q=r.uniform(.475,.791)*(1.-.012*j*j)
            p.panel([a0,at(q*.59,u*.71-.066,.074),at(q,u*1.29,-h),at(q*.59,u*.71+.066,.074)],mat)
        p.tube((.176*b,.176*d,z-.108),(.345*b,.345*d,z-.218),.042,
               "soil" if i%2 else "wood",5,end=.061)
    def scale(x,y,z):
        # Keep both slender trunks visible in the approach view.
        r=.54+.27*max(0.,min(1.,(hypot(x,y)-.236)/.559))
        return x*r,y*r,z
    p.vertices[:]=[scale(*pt) for pt in p.vertices]


def build(c,s):
    a,b,u,v=f.FLOWER
    x,y,w,d=(a+u)*.5,(b+v)*.5,u-a,v-b
    p=c.part("gym","planter")
    q=c.part("gym","planter_top",1)
    p.box(x,y,f.SOIL-.212,w-.214,d-.214,.424,"turf3")
    for side in (-1,1):
        xx=x+side*(w/2-.078)
        yy=y+side*(d/2-.078)
        for X,Y,W,D,n in ((xx,y,.156,d,8),(x,yy,w-.312,.156,4)):
            p.box(X,Y,f.RIM-.267,W,D,.461,"stone")
            for j in range(n):
                rx,ry=(1/n,1.) if W>D else (1.,1/n)
                t=(j+.5)/n-.5
                q.box(X+W*t*(ry==1.),Y+D*t*(rx==1.),f.RIM-.033,
                      W*rx-.006,D*ry-.006,.066,"granite")
    c.obstacle("gym",x,y,w,d,3.311,.51)
    palm=c.part("gym","palm")
    tree(palm)
    for i,(x,y,size) in enumerate(f.PAIR):
        c.instance(palm,x,y,f.SOIL,.81*i,size)
    # Low tufts among patches of bare soil. They end inside the stone lip.
    r=Random(1903)
    for i in range(191):
        x,y=r.uniform(a+.31,u-.31),r.uniform(b+.31,v-.31)
        if any((x-x0)**2+(y-y0)**2<.092 for x0,y0,_ in f.PAIR):continue
        t=r.random()*pi
        for k in range(4):
            t+=1.593
            h=r.uniform(.071,.253)
            dx,dy=cos(t),sin(t)
            q.panel([(x-dy*.037,y+dx*.037,f.SOIL-.012),
                     (x+dy*.037,y-dx*.037,f.SOIL-.012),
                     (x+dx*.124,y+dy*.124,f.SOIL+h)],
                    ("leaf1_2","leaf1_3","grass","hedge2")[(i+k)%4])
    s.free((a+u)/2,(b+v)/2,w,d)
    c.camera("BankPalms","运动馆 · 从绿岛望向两株棕榈",
             (-369.696,185.353,5.316),(-370.259,202.413,6.587),32)
    c.camera("BankRearBend","运动馆 · 东翼和西看台",
             (-365.013,212.974,5.085),(-366.407,198.491,5.138),21)
