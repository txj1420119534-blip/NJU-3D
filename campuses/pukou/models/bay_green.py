"""Shelter-side planting inferred from VR 3-11. No botanical inventory."""
from math import pi,cos,sin
from random import Random

import numpy as np
from arbor import topiary
from north_wood import high,small
from court_tree import spray_mass
from materials import MAT

KEY="bayGrove"


def foliage(p,r,salt):
    # The narrow strip behind the awning admits a high crown but not a
    # full round shrub. Make actual branch tips and cut at both jambs.
    outer=Random(41365+salt)
    p.tube((0.,0.,-.274),(.045,.046,4.896),.172,"trunk_brown",8,end=.039)
    for n in range(11):
        a=2.4*n+r.uniform(-.29,.24)
        h=r.uniform(.661,1.627)+n*.233
        s=(0.,.04,h)
        v=(1.189*cos(a),1.311*sin(a),h+r.uniform(1.049,1.744))
        p.tube(s,v,.058,"trunk_grey",6,end=.026)
        for j in range(3):
            f=a+(j-1)*.941
            d=r.uniform(.481,1.146)
            t=(v[0]+d*cos(f),v[1]+d*sin(f),v[2]+r.uniform(-.442,.721))
            spray_mass(p,r,outer,v,t,f,False,2,1+int(t[2]>4.01))
    p.oval(0.,0.,3.417,1.136,1.276,1.758,"leaf2_0",8,5,r,.229)
    # The margin at the handrail includes rigid rotations of the repeats.
    wide,deep,tall=np.abs(np.array(p.vertices)).max(axis=0)
    p.vertices[:]=[(x*1.601/wide,y*.924/deep,z*6.378/tall) for x,y,z in p.vertices]


def prepare(c,kind,j,*,washed=True):
    """Constrain the half-width under the dormitory sills at modelling time."""
    r=Random(383201+j)
    p=c.part(KEY,kind+str(j))
    if kind=="crown":
        small(p,r,2 if j%2 else 0)
        p.vertices[:]=[(x*1.037,y*.929,z*1.103) for x,y,z in p.vertices]
    elif kind=="bare":
        high(p,r,2,False)
    elif kind=="dense":
        foliage(p,r,j)
    elif kind=="tip":
        topiary(p,r,0 if j%2 else 2)
        p.vertices[:]=[(x*.826,y*.839,z*.941) for x,y,z in p.vertices]
    else:raise ValueError(kind)
    if not washed:
        p.materials[:]=[MAT["trunk_brown"] if m==MAT["whitewash"] else m for m in p.materials]
    # The darkest centres in this group belong to the trees seen in winter.
    tint={MAT[f"leaf{shade}_{i}"]:MAT[f"leaf2_{max(0,i-1)}"] for i in range(5) for shade in (0,2)}
    p.materials[:]=[tint.get(m,m) if k%17<10 else m for k,m in enumerate(p.materials)]
    return p


def plant(c,s,p,x,y,scale,yaw,radius):
    z=s.z(x,y)
    c.instance(p,x,y,z,yaw,scale)
    c.obstacle(KEY,x,y,radius*2,radius*2,z-.214,scale*3.14)
    s.free(x,y,max(radius*2,.43),max(radius*2,.43),margin=.548)


def upper(c,s):
    c.group(KEY,"坡地门房 · 常绿树、落叶乔木与草坡","veg","VR 3-11 · 3",(-457.12,118.94),
            "Some visible trunk feet. Intervening bushes and seasonal colours provisional.")
    tall=prepare(c,"bare",1)
    for x,y,q,t in ((-475.982,117.306,.876,.34),(-436.626,119.93,.821,-.782)):
        plant(c,s,tall,x,y,q,t,q*.334)
    plant(c,s,tall,-462.386,122.773,.274,1.377,.102)
    saplings=[prepare(c,"crown",i) for i in range(3)]
    for j,(x,y,q,t) in enumerate([
       (-466.896,124.272,1.181,2.651),
       (-471.413,123.219,.964,2.419),(-451.522,122.936,.847,3.062),
       (-455.032,122.751,.891,2.521),(-446.689,122.076,.631,-2.968)]):
        plant(c,s,saplings[j%3],x,y,q,t,.165*q)
    bank=[prepare(c,"dense",i,washed=False) for i in (0,1)]
    for j,x in enumerate([-455.557,-453.077,-450.862,-434.192,-431.849]):
        plant(c,s,bank[j%2],x,113.203,.946+.036*j,.048*(j%2-.5),.177)
    tips=[prepare(c,"tip",i) for i in (0,1)]
    r=Random(38151)
    # A low border along the curving nose, outside the lines of the gate.
    for j,(a,b,n,y,q) in enumerate([
       (-451.827,-453.673,3,122.197,.734),(-455.168,-455.485,2,123.413,.473),
       (-465.36,-468.251,5,123.76,.413),(-470.825,-472.274,3,122.868,.733),
       (-448.584,-446.481,5,122.162,.397),(-437.571,-436.371,3,118.68,.511)]):
        for k,x in enumerate(np.linspace(a,b,n)):
            scale=q*r.uniform(.614,1.148)
            plant(c,s,tips[k%2],float(x),y+r.uniform(-.253,.193),scale,r.uniform(-pi,pi),.729*scale)
