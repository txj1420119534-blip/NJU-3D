"""Room, parapet, barred windows and the two roofs in Y (VR 3-11).

Local axes for each room point east and north. X and Y are different
dormitories. Their two matching windows use the same cut-and-frame code.
"""
from math import pi,radians
from random import Random

import bays as b
import student_entries as e
from masonry import SchoolWalls,roof
from sentry import leaf
from sentry_sheds import sheet


def room(c,s,i):
    key="bay"+str(i)
    x,y,degrees,z=b.ROOMS[i]
    a=radians(degrees)
    w,d,h,n=b.WIDTH,b.DEPTH,b.HEIGHT,b.NOTCH
    c.group(key,f"{i} 舍北 · 平顶小屋与门棚","bld","VR 3-11" if i==11 else "VR 3",
            b.world(i,-w*.5,-d*.5),"Paired façades. Entry, side and back inferred.")
    kit=SchoolWalls(c,key)
    p=c.part(key,"shell")
    u=c.part(key,"coping")
    k=c.part(key,"pipe",1)
    right=h-.594
    wall="pale" if i==8 else "cool_tile"
    # The inset eastern jamb is hard to see in the shadow of the awning.
    # Model a closed door behind the return and a raised internal sill.
    rise=.231 if i==11 else .191
    holes=[(b.FIRST+b.SPAN*.5+t,b.SPAN,2) for t in (0.,b.PITCH)]
    with p.at(x,y,z,a):
        p.block(-w,0.,-d,0.,-1.036,.104,"foundation")
        p.block(-w,-n,-.357,0.,.104,.234,"cap_cold")
        kit.face(p,0.,0.,pi,n,w,.234,right,[(b.SILL,b.LINTEL)],holes,
                 colour=wall,guard=True,sash="rail",seed=i,depth=.357,crown=False)
        p.block(-w,0.,-d,-d+.316,.104,right,wall)
        p.block(-w,-w+.36,-d+.316,-.357,.104,right,wall)
        p.block(-.302,0.,-d+.316,-.893,.104,right,wall)
        p.block(-n-.11,-n,-.893,-.357,.104,right,wall)
        p.block(-n,0.,-.91,-.567,rise+2.232,2.638,wall)
        p.block(-n,0.,-.96,.027,.104,rise,"stone")
        for start,end in ((-n,-n+.073),(-.073,0.)):
            p.block(start,end,-.921,-.565,rise,rise+2.232,wall)
        kit.repeat(p,"leaf",(-n*.5,-.565,rise,pi),leaf,n-.146,detail=0)
        p.block(-n,.018,-.91,.013,2.638,right,wall)
        p.block(-w,0.,-d,0.,right,right+.191,wall)
    with u.at(x,y,z,a):
        roof(u,-w,0.,-d,0.,h-.295,"membrane")
        for t in (-.085,-w+.085):
            u.box(t,-d*.5,h-.233,.17,d,.35,wall)
            u.box(t,-d*.5,h-.029,.207,d+.037,.058,"slate")
        for t in (-.085,-d+.085):
            u.box(-w*.5,t,h-.233,w-.34,.17,.35,wall)
            u.box(-w*.5,t,h-.029,w-.377,.207,.058,"stone")
        # Give the inner parapet a dark flashing above the membrane.
        for t in (-.233,-d+.233):
            u.box(-w*.5,t,h-.248,w-.34,.164,.141,"tar")
    with k.at(x,y,z,a):
        pipe=-4.283
        k.cyl(pipe,.09,.22,.056,h-.514,"pearl",12)
        k.tube((pipe,.09,h-.339),(pipe,-.266,h-.211),.063,"pearl")
        k.cyl(pipe,.089,.151,.078,.333,"slate",12)
        for t in (.449,1.585,2.845,h-.379):
            k.box(pipe,.072,t,.146,.199,.022,"metal")
        k.box(pipe,.139,2.928,.232,.117,.181,"porcelain")
        # Thin service cable dropping to the façade. End at the roof.
        k.tube((pipe,.142,3.005),(pipe-.093,-.882,h+.045),.012,"iron")
        k.tube((pipe-.093,-.882,h+.045),(pipe-.014,-d+.091,h+.012),.012,"iron")
        rng=Random(i+485)
        for j in range(29 if i==11 else 11):
            t=rng.uniform(-w+.18,-.176)
            extent=rng.uniform(.059,.442)
            k.box(t,.0018,h-.063-extent*.5,rng.uniform(.012,.068),.005,extent,
                  rng.choice(("cool","cap_cold","stone")) if i==11 else "stone")
        for t in (-.286,-w+.259):
            k.cyl(t,-.094,h,.026,.165,"rail")
    # The primary doorway remains closed. Keep simulated walkers outside.
    xx,yy=b.world(i,-w*.5,-d*.5)
    c.obstacle(key,xx,yy,w,d,z-.34,h+.34,a)
    s.free(xx,yy,w,d,a,margin=.618)
    return key


def base(s,x,y):
    h=e.height(s.student_walk,x,y)
    return h if h is not None else s.z(x,y)


def pier(c,s,key,p,x,y,top,width=.303):
    h=base(s,x,y)
    p.box(x,y,(h+top)*.5-.165,width,width,top-h+.33,"cool_tile")
    p.box(x,y,h-.055,width+.049,width+.049,.3,"cap_cold")
    p.box(x,y,top-.051,width+.034,width+.034,.102,"stone")
    c.obstacle(key,x,y,width+.02,width+.02,h-.31,top-h+.31)


def truss(k,x,lo,apex,hi):
    # The centre tie sits below the ridge, above a 2.3 m clear corridor.
    a=(x,lo[0],lo[1]-.125)
    b=(x,apex[0],apex[1]-.099)
    f=(x,hi[0],hi[1]-.136)
    k.tube(a,b,.041,"rig_dark",6)
    k.tube(b,f,.041,"rig_dark",6)
    k.tube(a,f,.036,"teal",6)
    for j in range(1,6):
        v=j/6
        t=(x,a[1]+v*(f[1]-a[1]),a[2]+v*(f[2]-a[2]))
        l,r=(a,b) if t[1]<b[1] else (b,f)
        z=l[2]+(r[2]-l[2])*(t[1]-l[1])/(r[1]-l[1])
        if z>t[2]+.081:k.tube(t,(x,t[1],z),.018,"rig_green",6)


def gable(u,k,start,end,lo,apex,hi,posts,tint,rib):
    with u.at(end,0.,0.,pi*.5):
        for (v,z),(v2,z2) in ((lo,apex),(apex,hi)):
            sheet(u,v,v2,0.,end-start,z,z2,tint,rib)
            for t in (.063,.5,.932):
                u.box(v+(v2-v)*t,(end-start)*.5,z+(z2-z)*t-.072,.061,end-start,.093,"rig_dark")
        u.box(apex[0],(end-start)*.5,apex[1]+.027,.242,end-start+.082,.061,rib)
    for x in posts:truss(k,x,lo,apex,hi)
    for y,z in (lo,hi):
        k.box((start+end)*.5,y,z-.143,end-start,.086,.137,"rig_grey")


def screens(c,s,key,p,k,posts,y):
    # Solid base, tubular upright rails and two continuous horizontal runs.
    for a,z in zip(posts,posts[1:]):
        a+=.126
        z-=.126
        left,right=base(s,a,y),base(s,z,y)
        edge=lambda t:left+(right-left)*(t-a)/(z-a)
        q=[(a,y-.108,left+.532),(z,y-.108,right+.532),
           (z,y+.108,right+.532),(a,y+.108,left+.532)]
        p.add([(x,y,h-1.318) for x,y,h in q]+q,
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"cap_cold")
        for v in (.53,.709,1.421,1.704):
            k.tube((a,y,left+v),(z,y,right+v),.022 if v!=.53 else .052,
                   "rail" if v==1.421 else "rig_dark",6)
        n=round((z-a)/.136)
        for j in range(n):
            x=a+(z-a)*(j+.5)/n
            k.box(x,y,edge(x)+1.112,.021,.024,1.177,"iron")
        c.obstacle(key,.5*(a+z),y,z-a,.207,min(left,right)-.335,2.157)


def upper(c,s):
    key=room(c,s,11)
    posts=[-456.669,-453.493,-448.313,-445.477,-443.569,-438.618]
    start,end=-460.056,-438.442
    p=c.part(key,"piers")
    k=c.part(key,"iron",1)
    u=c.part(key,"roof")
    # Shallow asymmetrical sheet roof. Use a sliding rear line of posts
    # to leave the longitudinal circulation strip free beside all steps.
    lo,apex,hi=(115.774,7.705),(118.414,7.954),(121.509,7.085)
    gable(u,k,start,end,lo,apex,hi,[-459.918,*posts],"canopy_bay","canopy_fold")
    for x in posts:
        pier(c,s,key,p,x,121.141,7.004)
        pier(c,s,key,p,x,117.572,7.535,.183)
        k.tube((x,117.572,7.046),(x,116.65,7.524),.038,"rig_dark",6)
    pier(c,s,key,p,-459.957,121.086,7.011,.233)
    # The final frame is supported off the return wall, so the access
    # aisle runs uninterrupted from the gate to the eastern dorm steps.
    for y,h in ((117.694,7.365),(119.823,7.136)):
        k.box(-460.116,y,h,.472,.146,.173,"rig_dark")
    screens(c,s,key,p,k,posts,121.114)
    # The west return is visible against the gatehouse wall.
    q=[-474.446,-470.975,-468.198]
    lo,apex,hi=(116.755,7.979),(119.172,8.269),(122.289,7.406)
    gable(u,k,-474.664,-467.891,lo,apex,hi,q,"canopy_straw","canopy_zinc")
    for x in q:
        for y,z in ((117.263,7.866),(121.565,7.501)):
            pier(c,s,key,p,x,y,z,.222)
    s.free(-456.684,118.45,37.382,7.349)
    c.camera("BankElevenRoof","十一舍 · 门棚、双窗与黄顶",(-459.119,141.4,18.565),
             (-456.712,117.577,6.147),23.)
    c.camera("BankElevenFace","十一舍 · 平顶小屋与落水管",
             (-465.211,128.718,6.083),(-463.717,120.091,6.182),26.)
    c.camera("BankElevenEave","十一舍 · 青棚下看车道",
             (-451.336,118.271,6.339),(-442.931,121.815,5.972),22.)
