"""Editable planting strips with a continuous curved kerb and low mixed shrubs."""
from math import sin,cos,pi,hypot
from random import Random
from geometry import lerp
from plants import bulb,spray

TONES=[('young','leaf','linden'),('fir','box','green'),('winery','claret','box'),
       ('grass_dark','gan','leaf'),('fir','gan','box')]


def strip(p,rails,seed,z=.075,tone=0,h=.37,seams=True):
    """Two sampled edges. Preserve the local change in width along the bed."""
    rng=Random(seed)
    for i,((a,b),(c,d)) in enumerate(zip(rails,rails[1:])):
        p.prism('earth',[a,b,d,c],z-.1,z+.052)
        if seams:
            for A,B in ((a,c),(b,d)):
                p.wall('stone',A,B,z-.094,z+.073,.094)
        n=max(1,round(hypot(c[0]-a[0],c[1]-a[1])/.411))
        m=max(1,round(hypot(a[0]-b[0],a[1]-b[1])/.429))
        for j in range(n):
            r=(j+.32+rng.random()*.33)/n
            e,f=lerp(a,c,r),lerp(b,d,r)
            for k in range(m):
                x,y=lerp(e,f,(k+.13+rng.random()*.74)/m)
                az=rng.random()*2*pi
                level=h*(.97+.143*sin(i*.213)+rng.uniform(-.076,.11)+.31*k/m)
                shade=TONES[tone] if rng.random()>.085 else TONES[3]
                bulb(p,shade,x,y,z+level*.5,.47,.431,.626*level,6,3,rng,.216)
                spray(p,(x,y,z+level*.86),az,shade,rng,7,.138)
                if j%2==0:spray(p,(x,y,z+level*.89),az+pi*.81,shade,rng,6,.194)
    if seams:
        for a,b in (rails[0],rails[-1]):p.wall('stone',a,b,z-.09,z+.074,.094)


def curve(p,x,y,a,b,v0,v1,w,h,seed,tone=0,z=.094,seams=True,n=24):
    rails=[]
    for j in range(n+1):
        v=v0+(v1-v0)*j/n
        c,s=cos(v),sin(v)
        r=w*(.91+.24*sin(v*4.16+.142*seed))
        rails.append(((x+a*c,y+b*s),(x+(a-r)*c,y+(b-r)*s)))
    strip(p,rails,seed,z,tone,h,seams)
