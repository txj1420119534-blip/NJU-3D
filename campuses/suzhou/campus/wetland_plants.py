"""Linked marginal vegetation. Species, growth and spacing are inferred."""
from math import cos,sin,pi
import random
import numpy as np
from plants import bulb,spray


def rush(m,kind):
    rng=random.Random(86175+kind*211)
    n=49 if kind else 35
    for j in range(n):
        a=j*2.39996
        u,v=cos(a),sin(a)
        r=rng.random()**.53*.881
        x,y=u*r,v*r
        d=rng.uniform(-1.21,1.21)+a
        dx,dy=cos(d),sin(d)
        h=(1.323-r*.363)*rng.uniform(.83,1.272)
        if kind==2:h*=1.263
        if j%8==0 and kind:
            top=(x+dx*.11,y+dy*.11,h+.28)
            m.beam('gan',(x,y,-.21),top,.019)
            m.tube('bark' if kind==1 else 'reed',top,
                   (x+dx*.179,y+dy*.179,h+.545),.036,.011,4,False)
        L=rng.uniform(.113,.512)
        w=rng.uniform(.032,.072)
        def side(t,b):
            s=L*t*t
            return (x+dx*s-dy*w*b,y+dy*s+dx*w*b,
                    h*(1.-(1.-t)**1.34) - L*.361*t*t-.218*(1.-t))
        shade=rng.choice(('gan','flax','grass_dark','green') if kind<2 else
                         ('reed','flax','linden','lime'))
        m.poly(shade,[side(0.,-.376),side(0.,.376),side(.61,1.),side(.61,-1.)])
        m.poly(shade,[side(.61,-1.),side(.61,1.),side(1.,0.)])


def willow(m,c):
    """Forked bole, sweeping lateral branches and pendulous leafy sprays."""
    rng=random.Random(6421+c*97)
    crown=('gan','box','green') if c else ('linden','green','flax')
    leaf=random.Random(997+c*79)
    root=(.217,-.09,2.6)
    m.tube('bark',(0.,0.,-.65),(.021,-.03,1.17),.286,.193,9,False)
    m.tube('bark',(.021,-.03,1.14),root,.191,.151,8,False)
    for j in range(6):
        t=j*pi/3.
        m.tube('bark',(0.,0.,.41),(.73*cos(t),.73*sin(t),-.093),.124,.052,6,False)
    for j in range(14):
        t=j*2.4+rng.uniform(-.211,.248)
        u,v=cos(t),sin(t)
        g=j/14.
        r=(3.805-2.417*g*g)*rng.uniform(.866,1.091)
        q=np.array(root)+[0.,0.,j*.003]
        b=q+[u*r*.411,v*r*.411,1.63+g*2.324]
        a=b+[u*r*.38,v*r*.38,rng.uniform(.549,1.097)]
        end=a+[u*r*.283,v*r*.283,rng.uniform(-.556,.338)]
        for p,k,x,y in [(q,b,.104,.059),(b,a,.061,.043),(a,end,.045,.012)]:
            m.tube('bark',p,k,x,y,6,False)
        bulb(m,crown,*a,1.526,1.432,1.514,7,4,rng,.215)
        bulb(m,crown,*end,1.428,1.37,1.11,7,4,rng,.267)
        for ii in range(8):
            phi=ii*2.4+leaf.uniform(-.38,.38)
            where=end+[1.12*cos(phi),1.13*sin(phi),leaf.uniform(-.82,.76)]
            bulb(m,crown,*where,.61,.663,.71,6,3,leaf,.287)
            for k in range(6):
                t0=phi+leaf.uniform(-1.432,1.432)
                spray(m,where+[.542*cos(t0),.562*sin(t0),leaf.uniform(-.67,.476)],
                      t0,crown,leaf,6,.457)
        for k in range(23):
            theta=t+2.4*k
            i,h=cos(theta),sin(theta)
            q=end+[i*rng.uniform(.662,1.391),h*rng.uniform(.615,1.382),rng.uniform(-.6,.33)]
            length=min(q[2]-rng.uniform(.712,1.651),rng.uniform(1.964,4.151))
            sway=rng.uniform(.283,.819)
            def point(s,w=0.):
                breadth=(1.-s**1.36)*w
                return (q[0]+sway*u*s+.108*sin(8*s+theta)-v*breadth,
                        q[1]+sway*v*s+.081*cos(7*s+theta)+u*breadth,
                        q[2]-s*length)
            shade=rng.choice(crown)
            for ii in range(6):
                x=ii/6; y=(ii+1)/6
                p=point(x)
                z=point(y)
                m.beam('gan',p,z,.014,.026)
                for sign in (-1,1):
                    a0=sign*rng.uniform(.069,.189)
                    m.poly(shade,[point(x),point(x+.043,a0*.263),point(x+.128,a0)])
                    if ii<5:
                        m.poly(shade,[point(x+.068),point(x+.137,a0*.27),
                                      point(y+.094,a0*.927)])
    bulb(m,crown,0.,0.,6.814,1.863,1.916,1.48,8,5,rng,.211)
