"""The garden and temporary scale cues in the small courtyard.
Approximate centres transferred from 3-11. The lawn is occluded in 3.
"""
from math import pi,ceil,tau,cos,sin
from random import Random
import numpy as np
import shapely as sh

import sentry_site as q
import wood_pole
from arbor import topiary
from court_tree import small
from landscape import broadleaf
from materials import MAT
from motor import on_slope


KEY="xishanTrees"
FLEET="xishanCars"


def garden(c):
    # Keep a gap in the red planting around the smaller pruned trees.
    contour=[(-9.558,1.022),(-11.899,1.898),(-20.553,10.167),
             (-21.195,13.884),(-20.902,16.392),(-9.472,16.718)]
    ring=sh.Polygon(contour).buffer(-.52).buffer(.52,quad_segs=4)
    kerb=c.part(KEY,"edging")
    with kerb.at(q.X,q.Y,0.,q.YAW):
        kerb.prism(ring,-.183,.068,"soil")
        kerb.prism(ring.buffer(.139,quad_segs=3).difference(ring),-.116,.12,"sand")
        kerb.prism(ring.buffer(-.057),.064,.076,"grass")
    kerb.vertices[:]=[(x,y,z+q.patio(q.local(x,y)[1])) for x,y,z in kerb.vertices]
    # Long dark rectangle along the edge of the apron. Grating
    # interpretation uncertain. Keep it flush with the sloping concrete.
    grate=c.part(KEY,"drain")
    with grate.at(q.X,q.Y,0.,q.YAW):
        grate.block(-21.234,-20.889,2.121,6.303,-.049,.003,"tar")
        for u in (-21.236,-20.889):
            grate.box(u,4.212,.006,.026,4.208,.015,"membrane")
        for i in range(84):
            grate.box(-21.062,2.131+i*.05,.004,.34,.022,.012,"iron")
    grate.vertices[:]=[(x,y,z+q.patio(q.local(x,y)[1])) for x,y,z in grate.vertices]
    shrubs=[]
    r=Random(37110)
    for i,(tone,w,d,h) in enumerate([(7,.736,.769,.597),(2,.587,.588,.886),(0,.856,.786,1.208)]):
        p=c.part(KEY,"clipped"+str(i))
        topiary(p,Random(37112+i),tone)
        p.vertices[:]=[(x*w,y*d,z*h) for x,y,z in p.vertices]
        if i==0:
            accent={MAT[f"leaf7_{k}"]:MAT[f"leaf7_{max(0,k-2)}"] for k in range(5)}
            p.materials[:]=[accent.get(m,m) if j%7<6 else m for j,m in enumerate(p.materials)]
        shrubs.append(p)
    paths=[
        (0,[(-10.41,2.281),(-11.844,2.907),(-14.161,5.16),(-15.227,6.643),
            (-15.778,8.886),(-15.531,10.561)]),
        (0,[(-10.284,4.529),(-10.484,7.033),(-11.243,8.32),(-13.256,8.583),(-15.014,9.661)]),
        (0,[(-10.917,3.347),(-11.73,5.091),(-12.121,7.592),(-13.181,6.172),(-14.594,7.221)]),
        (0,[(-12.031,3.981),(-13.587,5.539),(-15.534,8.513),(-16.053,10.542)]),
        (1,[(-19.322,11.116),(-19.536,12.86),(-19.212,14.309)]),
        (1,[(-19.837,10.748),(-20.139,13.858),(-19.881,15.463)]),
        (1,[(-17.542,15.771),(-15.871,15.757),(-12.765,15.737),(-10.24,15.838)]),
        (2,[(-14.548,12.246),(-16.131,11.937),(-17.842,13.605)])]
    for k,pts in paths:
        path=sh.LineString(pts)
        for t in np.linspace(0.,path.length,ceil(path.length/(.601 if k<2 else 1.36))+1):
            u,v=np.asarray(path.interpolate(t).coords[0])+[r.uniform(-.063,.063),r.uniform(-.057,.054)]
            if not ring.contains(sh.Point(u,v)):raise ValueError(("Lost planting bed",u,v))
            x,y=q.world(u,v)
            z=q.patio(v)+.07
            size=r.uniform(.872,1.031)
            a=r.random()*tau
            c.instance(shrubs[k],x,y,z,a,size)
            c.obstacle(KEY,x,y,.821*size,.833*size,z-.121,(1.4 if k>0 else 1.063)*size,a)
    trees=[]
    for i,tone in enumerate((2,0)):
        p=c.part(KEY,"pruned"+str(i))
        small(p,Random(37168+i),tone)
        p.vertices[:]=[(x*.789,(y+.115*z)*.794,z*.806) for x,y,z in p.vertices]
        trees.append(p)
    for i,(u,v,size) in enumerate([(-16.597,14.008,1.126),(-14.254,13.043,1.05),
                                  (-11.836,13.192,.896),(-11.132,11.207,.948),(-13.3,10.6,.766)]):
        x,y=q.world(u,v)
        z=q.patio(v)+.071
        c.instance(trees[i%2],x,y,z,r.random()*tau,size)
        c.obstacle(KEY,x,y,.374,.374,z-.15,2.411*size,q.YAW)


def winter(c):
    """A break in the evergreen edge in the close-up from 3-11."""
    from ball_grove import bare
    stems=[]
    for i,(width,height) in enumerate(((.406,1.011),(.658,.862))):
        p=c.part(KEY,"groveWinter"+str(i))
        bare(p,56131+i,False)
        p.vertices[:]=[(x*width+.043*max(0.,z),y*width,z*height) for x,y,z in p.vertices]
        shade={MAT["whitewash"]:MAT["trunk_ash"],MAT["trunk_lime"]:MAT["bark"],
               MAT["trunk_chalk"]:MAT["trunk_brown"]}
        p.materials[:]=[shade.get(m,m) for m in p.materials]
        stems.append(p)
    return stems


def wood(c,s):
    # Dark edge behind the annex in S and G. No inventory between trees.
    kit=[]
    for i,shade in enumerate((2,0,4)):
        p=c.part(KEY,"grove"+str(i))
        broadleaf(p,Random(37183+i),shade,True,True)
        # Extend just the buried end rings of the trunk and spreading
        # roots. A horizontal foot can be exposed on the steeper bank.
        p.vertices[:]=[(x*1.411,y*1.303,z if z>0. else z-.821) for x,y,z in p.vertices]
        tint={MAT[f"leaf{shade}_{j}"]:MAT[f"leaf2_{max(0,j-1)}"] for j in range(5)}
        p.materials[:]=[tint.get(m,m) if j%17<13 else m for j,m in enumerate(p.materials)]
        p.materials[:]=[MAT["trunk_brown"] if m==MAT["whitewash"] else m for m in p.materials]
        kit.append(p)
    winter_kit=winter(c)
    r=Random(37157)
    for u,v,n,dx,dy in [(-36.126,-12.378,11,.0,4.862),
                        (-42.342,-14.531,11,.0,5.396),
                        (-48.024,-16.173,9,.0,5.921),
                        (-29.866,31.497,6,5.041,.0),
                        (-27.421,37.062,6,4.769,.0),
                        (-31.776,-12.335,5,4.413,0.)]:
        for j in range(n):
            x,y=q.world(u+j*dx+r.uniform(-1.,1.),v+j*dy+r.uniform(-1.,1.))
            z=s.z(x,y)
            size=r.uniform(.763,1.184)
            tree,t=r.choice(kit),r.uniform(-pi,pi)
            if -520.<x<-510. and 153.<y<166.:
                inner=(x-wood_pole.X)**2+(y-wood_pole.Y)**2<4.**2
                tree=winter_kit[0 if inner else 1]
                if inner:t=pi*.5 if y>wood_pole.Y else -pi*.5
            c.instance(tree,x,y,z,t,size)
            c.obstacle(KEY,x,y,.44*size,.44*size,z-.314,3.617*size)
            s.free(x,y,1.262,1.262)
    # Understory closes some of the gaps behind the carport. Break
    # the apparent wall of identical whitewashed roadside stems.
    r=Random(37159)
    low=[]
    for i,palette in enumerate([(2,2,0),(0,2,2)]):
        p=c.part(KEY,"under"+str(i))
        p.tube((0.,0.,-.244),(-.076,.093,1.532),.087,"bark",6,end=.049)
        for j in range(8):
            t=j*2.399
            a,b=cos(t),sin(t)
            x,y,z=a*r.uniform(.4,1.173),b*r.uniform(.44,1.053),r.uniform(.757,1.914)
            p.tube((-.037,.023,.496),(x,y,z),.042,"trunk_brown",5,end=.016)
            p.oval(x,y,z,1.091,1.14,.986,"leaf2_0",6,4,r,.534)
            for k in range(6):
                f=k*2.399
                u,v=x+cos(f)*.847,y+sin(f)*.792
                tone=r.choice(palette)
                p.oval(u,v,z+r.uniform(-.356,.592),.481,.417,.413,
                       f"leaf{tone}_{r.choice((0,0,1,2))}",5,3,r,.52)
        low.append(p)
    for u,v,n,dx,dy in [(-33.847,-9.367,15,.0,2.903),(-31.013,33.128,12,2.791,.0),
                        (-39.844,-10.976,14,.0,3.288),(-26.031,36.85,10,2.927,0.)]:
        for j in range(n):
            x,y=q.world(u+j*dx+r.uniform(-.354,.526),v+j*dy+r.uniform(-.395,.442))
            size=r.uniform(.828,1.288)
            z=s.z(x,y)
            c.instance(r.choice(low),x,y,z,r.uniform(-pi,pi),size)
            c.obstacle(KEY,x,y,1.579*size,1.444*size,z-.138,2.174*size)
            s.free(x,y,1.46,1.46)


# Keep the union of car places separate from the permanent envelope.
# The vehicles (including colours) are generic, without identifying marks.
CARS=[(-28.049,4.19,pi/2+.028,"silver"),(-28.202,7.321,pi/2-.027,"clad"),
      (-28.19,10.166,-pi/2+.057,"car_blue"),(-22.34,1.196,pi/2-.106,"dark"),
      (-13.825,-4.92,-pi/2+.029,"dark")]


def build(c,s):
    origin=q.world(-16.07,9.31)
    c.group(KEY,"西山路 · 修剪灌木与坡脚林","veg","VR 3-11 · 3",origin,
            "Bed outline and forest extent estimated. Seasonal mix, no species assignment.")
    garden(c)
    wood(c,s)
    c.group(FLEET,"西山路 · 院落配景车","life","VR 3-11 · 3",origin,
            "Illustrative parked cars on the sloping courtyard, not a fixed inventory.")
    class Yard:
        def z(self,x,y):
            return q.patio(q.local(x,y)[1])
    on_slope(c,FLEET,Yard(),[(*q.world(u,v),t+q.YAW,col) for u,v,t,col in CARS],0.)
    c.camera("XishanGarden","院里的红叶与方窗",q.world(-12.145,-1.994,5.77),q.world(-14.864,13.874,6.289),27.)
    c.camera("XishanRear","北侧林缘 · 背墙窗列",q.world(-20.798,30.336,5.723),q.world(-12.219,26.,5.916),24.)
