"""Small plants and curled leaves on the cheeks of the stone trail.

One illustrative season. Use actual triangulated verge heights and bury
each tuft in the uppermost soil surface. Keep the tread polygons clear.
"""
from math import cos,sin,tau
from random import Random

import numpy as np

import ridge_steps as r
from monument_check import profile


def root(p,index):
    rng=Random(57307+index)
    if index==4:
        for j in range(6):
            u=rng.uniform(.047,.157)
            p.oval(u*.8*cos(j*2.398),u*.8*sin(j*2.398),-.026,u*.77,u*.67,u*.66,
                   rng.choice(("schist","rock","slate","gneiss","stone")),5,3,rng,.591)
        return
    if index<2:
        for j in range(26):
            a=j*2.398+rng.uniform(-.141,.192)
            d=rng.uniform(.055,.172)
            h=rng.uniform(.086,.342)-.19*d
            tone=rng.choice(("leaf0_0","leaf1_1","leaf2_2","leaf2_1","leaf4_2") if index
                            else ("leaf3_1","leaf5_1","leaf3_3","leaf5_3","leaf7_2","leaf4_1"))
            u,v=d*cos(a),d*sin(a)
            w=rng.uniform(.028,.102)
            p.panel([(u*.14-w*v,v*.14+w*u,-.079),(u*.14+w*v,v*.14-w*u,-.083),
                     (u*.7+w*v,v*.7-w*u,h*.847),(u*1.276,v*1.276,h),
                     (u*.7-w*v,v*.7+w*u,h*.843)],tone)
        return
    # Curved fronds with paired, stepped leaflets. The outer ones
    # are shorter and turn down towards the shaded floor.
    for j in range(8):
        t=j/8.
        a=j*2.399+rng.uniform(-.181,.262)
        z=.346-.129*t+rng.uniform(-.038,.037)
        d=.163+.176*t
        def out(q,w=0.,h=0.):
            x=d*q
            return x*cos(a)-w*sin(a),x*sin(a)+w*cos(a),z*(1.-(1.-q*1.314)**2)+h-.021
        tone=("leaf1_1","leaf2_1","leaf0_0","leaf1_2") if index==2 else (
            "leaf4_1","leaf4_2","leaf3_1","leaf1_0")
        for i in range(5):
            u,v=i/5.,(i+1)/5.
            p.panel([out(u,-.004),out(v,-.004),out(v,.004),out(u,.004)],"leaf2_1")
            q=.235+.158*i
            for sign in (-1,1):
                w=sign*(.102-.059*q)*rng.uniform(.74,1.09)
                b=q+sign*.014
                blade=[out(b),out(b+.049,w*.61,.019),out(b+.174,w,-.01),out(b+.146,w*.423)]
                p.panel(blade[::-1] if sign>0 else blade,rng.choice(tone))


def sites():
    rng=Random(57311)
    rows=r.flight()
    a=(*r.start(),r.TOP,rows[0][3])
    for i,b in enumerate(rows):
        for sign in (-1,1):
            density=rng.uniform(.54,1.45)
            side=sign*(.21+.17*sin(i*.467))
            def xy(t,u):
                return ((a[0]-u*sin(a[3]))*(1.-t)+(b[0]-u*sin(b[3]))*t,
                        (a[1]+u*cos(a[3]))*(1.-t)+(b[1]+u*cos(b[3]))*t)
            # Dappled leaf bands gradually fade away from the path.
            for j in range(round(56*density)):
                t=rng.uniform(.067,.923)
                d=.911+2.86*rng.random()**2.123
                x,y=xy(t,sign*d)
                yield -1,x,y,rng.uniform(0.,tau),rng.uniform(.052,.161)
            for j in range(round(12*density)):
                t=rng.uniform(.285,.751) if i in (0,len(rows)-1) else rng.random()
                d=rng.uniform(1.084,2.103) if j<4 else rng.uniform(1.452,5.72)
                x,y=xy(t,sign*d)
                if i<3 and -529.<x< -520. and y<122.:continue
                k=rng.choices(range(5),(.89,1.12+side,.66+side,.789,.48))[0]
                size=rng.uniform(.317,1.04)
                reach=(.25,.25,.406,.406,.367)[k]
                if d-size*reach<.855:continue
                yield k,x,y,rng.uniform(0.,tau),size
        a=b


def build(c,s,key):
    rng=Random(57313)
    f=c.part(key,"fall",1)
    seeds=list(sites())
    fragments=[c.part(key,"bank"+str(i),1) for i in range(5)]
    for i,p in enumerate(fragments):root(p,i)
    verge=c.part(key,"verge")
    tri=np.asarray(verge.vertices)[np.asarray(verge.faces)]
    xy=np.array([q[1:3] for q in seeds])
    z=np.maximum(profile(tri,xy,False),[s.z(x,y) for x,y in xy])
    for (i,x,y,a,d),h in zip(seeds,z):
        if i>=0:
            c.instance(fragments[i],x,y,float(h)-.007,a,d)
            continue
        u,v=d*cos(a),d*sin(a)
        w=rng.uniform(.143,.436)
        tone=rng.choice(("leaf7_1","leaf5_2","leaf5_0","leaf3_3","leaf4_2","leaf7_3","leaf5_3"))
        f.add([(x-.496*u,y-.496*v,h+.013),(x+v*w,y-u*w,h+.006),
               (x+.57*u,y+.57*v,h+.018),(x-v*w,y+u*w,h+.007),(x,y,h-.004)],
              [(j,(j+1)%4,4) for j in range(4)],tone)
