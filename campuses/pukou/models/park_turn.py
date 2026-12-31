"""Service turn under the south bar of Yuhui and the cycle apron.

1-05 shows the paving in front of the lawn. The eastern tie is less
certain. Avoid an invented drive through the trees on Central Avenue.
"""
from math import pi,cos,sin
from random import Random

import numpy as np
import shapely as sh
from shapely.affinity import affine_transform
from ribbons import cover
import yu
import yu_drive as d


def world(shape):
    a=cos(yu.ANGLE)
    b=sin(yu.ANGLE)
    return affine_transform(shape,[a,-b,b,a,yu.X,yu.Y])


def road(s):
    # The west approach already belongs to the arcade's stair object.
    # Keep a continuous edge there and run a short transition down to
    # the lower bicycle row. The ramp lives in the common road mesh.
    a,b=d.LEFT,d.RIGHT
    starts=[(part,len(part.faces)) for part in (s.p,s.paths)]
    ramp=sh.box(a,d.LOW,b,yu.EDGE)
    def ramp_height(xy,z):
        k=np.array([d.weight(yu.local(x,y)[1]) for x,y in xy])
        return (1-k)*z+k*d.LIP
    cover(s,s.p,world(ramp),"concrete",d.LEVEL,adjust=ramp_height)
    toe=sh.Polygon([(a,d.LOW),(b,d.LOW),(d.OUT,-19.394),
                    (d.OUT,-38.276),(d.OUT+.343,-39.574),
                    (d.OUT+1.322,d.NORTH),(d.FIRST+.981,d.NORTH),
                    (a,-40.041)])
    pad=sh.box(d.FIRST,d.SOUTH,d.LAST,d.NORTH)
    exit=sh.LineString(d.TAIL).buffer(d.PAVED*.5,cap_style="flat")
    # Trim the minute overlap at the end of the rectangular hardstand.
    apron=pad.union(exit)
    cover(s,s.paths,world(toe),"concrete",d.LEVEL)
    cover(s,s.paths,world(apron),"service",d.LEVEL)
    # The sand table uses the same clipped triangles, including the
    # ramp toe and the estimated link on the east slope.
    s.c.yu_floor=[]
    for part,start in starts:
        faces=np.asarray(part.faces[start:])
        xyz=np.asarray(part.vertices,dtype="f4")[faces].astype(float)
        up=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]>1.e-8
        s.c.yu_floor.extend(xyz[up].reshape(-1,9).round(6).tolist())
    # Bright triangular tarmac repairs and the darker patch in the
    # western corner. Each joint is clipped to the same grid as the road.
    q=s.c.part("land","cycleJoints",1)
    for patch,mat in ((sh.box(d.FIRST+.18,d.SOUTH+.198,d.FIRST+6.341,d.NORTH-.24),"service"),
                  (sh.Polygon([(131.3,-42.243),(135.875,-41.983),
                               (137.773,-43.862),(137.22,-46.876),(133.762,-45.952)]),"concrete"),
                  (sh.box(159.684,-46.87,160.341,-42.105),"concrete"),
                  (sh.box(165.912,-43.74,166.902,-42.11),"seam")):
        cover(s,q,world(patch),mat,d.LEVEL+.002,False)
    def seam(pts):
        r=sh.LineString(pts).buffer(.014,cap_style="flat")
        cover(s,q,world(r),"smoke",d.LEVEL+.004,False)
    for j in range(6):
        t=-18.-j*4.24
        seam([(a+.05,t),(d.OUT-.075 if j else b-.079,t)])
    for x in (133.624,136.739,141.958,146.943,151.377,155.973,160.016,164.208,168.616,172.471):
        seam([(x,d.NORTH),(x+.024,d.SOUTH)])
    seam([(d.FIRST+.144,-44.567),(d.LAST,-44.66)])
    x,y,u,v=d.WEST_BAY
    for l,r in (((x,u),(y,u)),((x,v),(y,v)),((x,u),(x,v))):
        s.strip(q,yu.world(*l),yu.world(*r),.073,"yellow")
    for y in (-45.47,-42.32):
        s.strip(q,yu.world(129.71,y),yu.world(130.452,y),.063,"yellow")
    s.strip(q,yu.world(133.75,-47.58),yu.world(133.75,-46.836),.112,"yellow")


def cycles(c,s):
    from life import bicycle
    rng=Random(14514)
    parts=[]
    for i,mat in enumerate(("rail","blue","teal")):
        p=c.part("yuhui","parkCycle"+str(i))
        bicycle(p,mat)
        parts.append(p)
    for i,(u,v,side) in enumerate(d.BICYCLES):
        # Lowest rim is 0.009 below the object origin.
        a=yu.ANGLE+pi/2*side+rng.uniform(-.048,.046)
        t=rng.uniform(.898,.965)
        x,y=yu.world(u+rng.uniform(-.038,.038),v+rng.uniform(-.042,.042))
        z=d.LEVEL+s.z(x,y)
        c.instance(parts[i%3],x,y,z+.009*t,a,t)
        c.obstacle("yuhui",x,y,.601*t,1.831*t,z-.002,1.169*t,a)


def lights(c,s):
    p=c.part("yuhui","parkLight")
    for u,v,twin in d.LIGHTS:
        x,y=yu.world(u,v)
        z=s.z(x,y)
        with p.at(x,y,z,yu.ANGLE):
            p.box(0.,0.,.083,.426,.462,.264,"concrete")
            mat="rail" if twin else "slate"
            p.cyl(0.,0.,.184,.123,.584,mat,12)
            p.frustum(0.,0.,.763,.092,.054,2.944,mat,12)
            if twin:
                for sign in (-1,1):
                    p.tube((0.,0.,3.277),(.341*sign,0.,3.825),.043,mat,7)
                    p.oval(.341*sign,0.,3.93,.172,.172,.171,"ivory",10,6)
                p.oval(0.,0.,3.804,.129,.129,.145,"ivory",10,6)
            else:
                p.tube((0.,0.,3.69),(-.629,0.,3.744),.037,"silver",8)
                p.oval(-.551,0.,3.763,.427,.129,.076,"chrome",12,6)
                p.oval(-.551,0.,3.707,.322,.093,.043,"porcelain",12,6)
        c.obstacle("yuhui",x,y,.407,.416,z-.031,3.957,yu.ANGLE)


def garden(c,s):
    from landscape import palm
    from arbor import topiary
    for i,(x,y) in enumerate(d.PALMS):
        q=c.part("yuhui","parkPalm"+str(i%2),1)
        if not q.vertices:palm(q,Random(7064+i),.73+i*.41)
        a,b=yu.world(x,y)
        c.instance(q,a,b,s.z(a,b),yu.ANGLE+1.788*i,(1.179,.945,1.047,1.131)[i])
        c.obstacle("yuhui",a,b,.447,.434,s.z(a,b)-.092,4.023)
    rng=Random(3501)
    p=c.part("yuhui","parkStone")
    x,y=yu.world(125.714,-27.226)
    z=s.z(x,y)
    with p.at(x,y,z,yu.ANGLE):
        # Separate leaning veins and the gap above the narrower foot.
        for i,(a,b,h,w,m) in enumerate((
              (-.595,.15,1.716,.623,"gneiss"),(.472,.13,1.898,.649,"granite"),
              (-.196,-.047,1.934,.377,"schist"),(-.547,-.486,.49,.633,"stone"),
              (.673,-.321,.714,.329,"schist"))):
            mark=len(p.vertices)
            p.oval(a,b,h*.83,w,w*.689,h*1.031,m,11,8,rng,.335)
            for j in range(mark,len(p.vertices)):
                ax,ay,az=p.vertices[j]
                p.vertices[j]=(ax-(ay-y)*.16+(az-z)*(.119 if i<2 else -.083),
                               ay+.059*sin(5.764*(az-z)),az)
        for i in range(11):
            p.oval(1.18*cos(i*.572),.84*sin(i*.572),.142,
                   .441,.355,.352,"schist" if i%3 else "rock",9,4,rng,.447)
    c.obstacle("yuhui",x,y,2.935,2.323,z-.23,3.942,yu.ANGLE)
    # Bushes by the ornament, the foot of the larger trees and two
    # isolated plantings in the lawn. Origins lie on the local DEM.
    clumps=[(126.65,-23.6,1.277),(124.04,-24.6,1.432),(128.48,-17.86,1.287),
            (128.926,-19.03,1.317),(125.73,-17.49,1.15),(157.18,-36.97,1.178),
            (166.728,-37.477,1.37),(168.12,-38.43,1.488),(169.651,-37.871,1.16)]
    clumps.extend((u+.856*j,v-.21+.67*sin(j),rng.uniform(.64,1.123))
                   for u,v in d.SHADE for j in (-2,-1,0,1,2))
    for i,(u,v,t) in enumerate(clumps):
        x,y=yu.world(u,v)
        q=c.part("yuhui","parkBelt"+str(i%2),1)
        if not q.vertices:topiary(q,Random(7722+i),i%2)
        c.instance(q,x,y,s.z(x,y),i*1.77,t)
        c.obstacle("yuhui",x,y,t*1.78,t*1.689,s.z(x,y)-.136,1.344*t,yu.ANGLE)


def build(c,s):
    # Restore the T junction only after the provisional road has served
    # as a spacing template for unrelated paths and plantings.
    lane=next(r for r in c.lanes if r["name"]=="孔子路")
    if lane["points"][-1][0]<110.:raise ValueError("Old east tie not found")
    import minghu
    lane["points"]=[*lane["points"][:-len(minghu.SEED_CROSS)],*minghu.CROSS]
    c.lanes.extend(d.lanes())
    road(s)
    cycles(c,s)
    lights(c,s)
    garden(c,s)
