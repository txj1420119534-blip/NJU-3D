"""Tall open crowns and mixed evergreen cover behind the athletics field.

High stems use geometry with irregular forking and discontinuous terminal
sprays. The two rows are not intended as a census or a species survey.
"""
from math import cos,sin,sqrt,tau,hypot
from random import Random

import shapely as sh

from arbor import add,direction,spray
from court_tree import stem,blend
from landscape import distant
from track_bank import crest
from crest import local
from north_street import lanes
import fields as f
import lanshan
import lanshan_row as q
import poly_green as grove


def high(p,r,shade,leaves):
    # The whitewash is part of the stem, with flared ribs at its foot.
    fork=(r.uniform(-.27,.29),r.uniform(-.21,.21),4.36)
    stem(p,r,True,.286,fork)
    tips=Random(int(10000*fork[0]))
    limb=["trunk_ash","trunk_grey","trunk_chalk","trunk_olive"]
    choice=r.choice
    def shoot(a,az,up,reach,radius,level):
        shade0=choice(limb[:3])
        turn=choice((-1.,1.))
        n=(2,3,4)[level]
        for i in range(n):
            t=(i+1)/n
            az+=r.uniform(-.237,.238)
            up=min(.997,up+r.uniform(-.119,.24))
            b=add(a,direction(az,up),reach/n)
            ratio=.76 if level else .89
            p.tube(a,b,radius*(1.-(t-1/n)*ratio),shade0,6 if level==2 else 4,
                   end=radius*(1.-t*ratio))
            if level and i in (n-1,n-2):
                turn=-turn
                shoot(b,az+turn*r.uniform(.593,1.245),min(.95,up*r.uniform(.61,1.48)),
                      reach*r.uniform(.473,.738),radius*.416,level-1)
            elif not level and i==n-1:
                # Separate narrow tufts allow light between twigs even
                # where two tall crowns overlap in the end-on view.
                p.tube(a,add(a,direction(az-turn*1.221,.645),reach*.431),
                       radius*.529,"trunk_ash",4,end=.003)
                if r.random()<leaves:
                    tint=r.choice([1,1,2,3]) if b[2]<13.3 else r.choice([1,2,2,3])
                    scale=r.uniform(.382,.796)
                    p.oval(*b,1.113*scale,.918*scale,scale*1.243,
                           f"leaf{shade}_{tint}",6,3,r,.62)
                    v=add(b,direction(az+turn,.678),.86*scale)
                    p.oval(*v,.788*scale,.79*scale,1.122*scale,
                           f"leaf{shade}_{tint-1}",5,3,r,.81)
                    for j in (-1,1):
                        ang=az+j*1.428
                        w=add(b,direction(ang,tips.uniform(.21,.78)),.786*scale)
                        spray(p,tips,w,ang,tint,shade,scale*.81)
            a=b

    prev=fork
    for i in range(11):
        t=i/11
        k=1.-t
        b=add(prev,(r.uniform(-.29,.22),r.uniform(-.24,.27),1.152))
        p.tube(prev,b,.186*k+.018,choice(limb[:3]),9,end=.186*(k-1/11)+.018)
        for j in range(2 if i<9 else 1):
            az=(2*i+j)*2.39996+r.uniform(-.251,.25)
            reach=r.uniform(3.401,4.733)*sqrt(1.-.71*t*t)
            shoot(blend(prev,b,r.uniform(.01,.41)+j*.43),az,.277+.644*t,
                  reach,.0901-.049*t,2)
        prev=b
    shoot(prev,.155,.939,1.647,.032,1)


def small(p,r,shade):
    p.frustum(0,0,-.35,.149,.087,3.117,"trunk_grey",8)
    p.frustum(0,0,-.187,.158,.137,1.432,"whitewash",8)
    for j in range(7):
        a=j*2.39996+r.uniform(-.26,.26)
        v=(r.uniform(.75,1.05)*cos(a),r.uniform(.81,1.06)*sin(a),3.455+.89*r.random())
        p.tube((0,0,2.31),v,.048,"trunk_brown",5,end=.025)
        p.oval(*v,.684,.681,.936,f"leaf{shade}_{1+j%3}",7,4,r,.78)
        for i in range(4):
            angle=a+(i-1.5)*.89
            w=add(v,direction(angle,r.uniform(-.39,.93)),.568)
            t=r.choice((0,1,2,3))
            p.oval(*w,.43,.411,.483,f"leaf{shade}_{t}",5,3,r,.874)
            spray(p,r,add(w,direction(angle,.513),.269),angle,t,shade,.35)
    p.oval(0,0,4.17,1.24,1.182,1.314,f"leaf{shade}_3",7,5,r,.46)


def low(p,r,shade):
    p.frustum(0.,0.,-.594,.149,.081,1.751,"bark",6)
    for j in range(8):
        a=j*2.39996
        th=r.uniform(.28,.97)
        v=add((0.,0.,.735),direction(a,th),1.891)
        p.tube((0.,0.,.395),v,.061,"trunk_brown",5,end=.026)
        p.oval(*v,1.264,1.191,1.206,f"leaf{shade}_{r.choice((0,1,2))}",7,4,r,.57)
    p.oval(0.,0.,2.185,1.461,1.428,1.381,f"leaf{shade}_2",8,5,r,.61)


def plant_meshes(c):
    from arbor import topiary
    from court_tree import crown
    result={}
    for i in range(4):
        for label in ("high","young","deep","bush","broad","privet"):
            if label=="young" and i>=2:continue
            p=c.part(q.KEY,label+str(i))
            r=Random(353381+700*i+len(label))
            if label=="high":high(p,r,(2,4,1,2)[i],(.41,.52,.63,.38)[i])
            if label=="young":small(p,r,i)
            if label=="deep":distant(p,r,(2,0,2,1)[i],False)
            if label=="bush":low(p,r,(2,1,0,2)[i])
            if label=="broad":crown(p,357761+i,False,(1,2,0,2)[i])
            if label=="privet":
                topiary(p,r,(2,2,0,1)[i])
                p.vertices[:]=[(x*.674,y*.674,z) for x,y,z in p.vertices]
            result[label,i]=(p,max(z for x,y,z in p.vertices))
    return result


def positions(s):
    # One registered row. Follow the local grade, leaving the upper
    # crown at the same elevation for both terrain samplings.
    r=Random(350711)
    for x,y,z in q.high():
        yield "high",x,y,s.z(x,y),z-s.z(x,y)
    for t,h in [(119.,17.4),(124.,16.8),(128.4,14.39)]:
        x,y=sh.LineString(lanshan.LANE).offset_curve(q.SPAN).interpolate(t).coords[0]
        yield "high",x,y,s.z(x,y),h
    def row(line,lo,hi,step,kind,h0,dh=1.8,noise=.41):
        d=lo
        while d<hi:
            x,y=line.interpolate(d).coords[0]
            x+=r.uniform(-noise,noise)
            y+=r.uniform(-noise,noise)
            yield kind,x,y,s.z(x,y),h0+r.uniform(-dh,dh)
            d+=step+r.uniform(-.42,.42)
    # Keep the north edge clear of the bases opposite the research wing.
    line=sh.LineString(lanshan.LANE)
    yield from row(line.offset_curve(6.48),6.34,124.,5.76,"high",17.86,2.82)
    yield from row(line.offset_curve(-10.64),6.,120.,5.56,"deep",8.877,2.94)
    yield from row(line.offset_curve(-16.02),4.12,55.,4.876,"deep",7.945,2.447)
    # Guard the east-side maintenance walk, then follow the splayed wall.
    edge=sh.LineString(lanshan.SIDE[:6])
    yield from row(edge.offset_curve(3.291),2.491,107.,5.947,"high",17.392,3.14)
    yield from row(edge.offset_curve(6.322),1.,101.1,4.847,"deep",7.117,1.408,.269)
    for x,h in [(-221.094,15.12),(-212.527,16.74)]:
        y=138.121 if x<-220 else 131.429
        while y<(271.946 if x<-220 else 232.973):
            a=x+r.uniform(-.344,.34)
            if x<-220.:a-=.99*max(0.,min(1.,(222.-y)/31.))
            yield "high",a,y,s.z(a,y),h+r.uniform(-2.84,2.14)
            y+=r.uniform(5.12,7.436)
    # The nearest dark shrubs are set well behind the stonework. On the
    # crest use the constructed rear slope as the rooting surface.
    for j in range(14):
        a=.680+.0432*j
        rd=r.uniform(81.96,82.83)
        u,v,h=local(a,rd,crest(a,rd))
        x,y=f.oval(u,v)
        yield "bush",x,y,max(s.z(x,y),f.Z+h-.05),r.uniform(2.366,3.621)
    for j in range(10):
        a=.676+.0592*j
        rd=r.uniform(85.81,86.84)
        u,v,h=local(a,rd,crest(a,rd))
        x,y=f.oval(u,v)
        yield "deep",x,y,max(s.z(x,y),f.Z+h-.049),r.uniform(5.496,7.649)
    # Low border outside the thin wall on the west part of the north bend.
    for j in range(21):
        a=1.405+.0431*j
        u,v,h=local(a,70.83+r.uniform(-.61,.61),0.)
        x,y=f.oval(u,v)
        yield "bush",x,y,s.z(x,y),r.uniform(2.05,3.72)
    for j in range(14):
        a=1.402+.0681*j
        u,v,h=local(a,75.34+r.uniform(-.66,.66),0.)
        x,y=f.oval(u,v)
        yield "deep",x,y,s.z(x,y),r.uniform(5.177,9.07)
    # Short, pruned crowns in the red strip east of Lanshan Road.
    urban=lanes()[1].offset_curve(-4.066,join_style="mitre")
    for a,x,y,z,h in row(urban,3.2,urban.length,6.33,"young",4.876,.578,.071):
        if hypot(x-q.SIGN[0]-q.BRACKET,y-q.SIGN[1])>3.95:
            yield a,x,y,z+.17,h
    # The extra shoulder triangles beneath the last grandstand replace
    # two DEM chords. Sample that actual surface along the opening.
    import numpy as np
    from monument_check import profile
    roots=list(q.corner())
    ground=s.c.parts["land_terrain"][0]
    faces=np.asarray(ground.faces)
    vertices=np.asarray(ground.vertices)
    x,y,z=vertices[faces].transpose(2,0,1)
    near=(x.max(1)>-388.)&(x.min(1)<-330.)&(y.max(1)>284.)&(y.min(1)<324.)
    base=profile(vertices[faces[near]],np.array([r[1:3] for r in roots]),False)
    if not np.isfinite(base).all():raise ValueError("Missing west ground")
    for (label,x,y,h),z in zip(roots,base):
        yield label,x,y,float(z),h
    for label,u,v,h in grove.SIDE:
        x,y=grove.a.world(u,v)
        yield label,x,y,s.z(x,y),h


def build(c,s):
    c.group(q.KEY,"北门内外 · 行道树与弯道常绿林","veg",
            "VR 3-05 · 3-12 · 3-11",(-286.06,336.805),
            "One fitted row. Heights are crown envelopes. Other plantings estimated.")
    kinds=plant_meshes(c)
    from court_tree import crown
    for u,v,h,theta,i in grove.REAR:
        x,y=grove.a.world(u,v)
        z=s.z(x,y)
        p=c.part(q.KEY,"yard"+str(i))
        crown(p,369572+i,False,(1,2,0,2)[i])
        w=.492+.042*(i%3)
        p.vertices[:]=[(x*w,y*w,t) for x,y,t in p.vertices]
        c.instance(p,x,y,z,theta,h/max(t for x,y,t in p.vertices))
        c.obstacle(q.KEY,x,y,.386,.386,z-.26,h+.26)
        s.free(x,y,.79,.79)
    r=Random(736203)
    for j,(kind,x,y,z,h) in enumerate(positions(s)):
        p,H=kinds[kind,r.randrange(2 if kind=="young" else 4)]
        scale=h/H
        c.instance(p,x,y,z,r.uniform(-3.14,3.14),scale)
        w={"high":.577,"deep":.557,"bush":2.786,"young":.308,"broad":.475,"privet":1.626}[kind]*scale
        c.obstacle(q.KEY,x,y,w,w,z-.26,h+.26)
        s.free(x,y,max(.777,w),max(.777,w))
    c.camera("BankPoplar","金陵大道北段 · 林下向西",
             (-231.781,347.33,s.z(-231.781,347.33)+1.764),(-283.7,342.648,5.19),25.)
    c.camera("BankTower","东北角 · 灯盘与林线",
             (-241.146,260.663,f.Z+1.66),(-232.881,286.36,6.575),27.3)
