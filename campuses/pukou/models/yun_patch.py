"""Small planted beds at the fenced corner, estimated from 2-17 R.

Low green strips and light patches are visible. Bed boundaries, species,
staggering and crop covers are illustrative. The eastern reed patch is
seasonal. No ownership or use of the plot is implied.
"""
from math import sin,cos,tau
from random import Random
import shapely as sh

from ribbons import cover
import yun_edge as e

KEY="yunPlot"
# Western limit, southern and northern ends, number of parallel strips.
BEDS=[(-791.873,135.71,143.442,3),(-791.764,145.161,157.857,3),
      (-791.613,159.311,171.81,3),(-787.648,140.363,151.891,2),
      (-787.763,153.127,166.3,2),(-784.635,153.317,165.746,5),
      (-777.081,146.439,155.831,4),(-776.79,157.651,164.456,3)]
SPACE=1.191
WIDTH=.916


def rows():
    rand=Random(54241)
    for i,(x,b,t,count) in enumerate(BEDS):
        for j in range(count):
            l=x+j*SPACE
            v=b+rand.uniform(-.072,.471)
            a=t-rand.uniform(.022,.462)
            k=(i+j*7)%11
            soil=sh.box(l,v,l+WIDTH,a)
            yield i,j,soil,k


def leaves(p,seed):
    r=Random(seed)
    p.cyl(0.,0.,-.127,.015,.245,"reed",5)
    for j in range(12):
        a=j*2.4
        w=r.uniform(.125,.218)
        h=r.uniform(.124,.223)+.014*j
        tint=r.choice(("leaf1_1","leaf0_3","leaf4_3","leaf4_2"))
        def pt(f,side,z):
            return (f*w*cos(a)-side*sin(a),f*w*sin(a)+side*cos(a),z)
        p.panel([pt(0.,0.,.024),pt(.66,-.041,h*.664),pt(.74,.0,h*.82)],tint)
        p.panel([pt(0.,0.,.024),pt(.74,.0,h*.82),pt(.66,.041,h*.664)],tint)
        p.panel([pt(.66,-.041,h*.664),pt(1.,0.,h),pt(.74,0.,h*.82)],tint)
        p.panel([pt(.74,0.,h*.82),pt(1.,0.,h),pt(.66,.041,h*.664)],tint)


def clump(p,seed):
    r=Random(seed)
    for j in range(84):
        a=j*2.4
        h=r.uniform(.633,1.58)
        d=r.uniform(.079,.72)
        tint=r.choice(("leaf3_4","turf_straw","turf_pale","reed","leaf3_3"))
        base=(d*.52*cos(a),d*.52*sin(a),-.236)
        s0=base
        for k in range(1,5):
            v=k/4.
            s1=((.52+v*v)*d*cos(a),(.52+v*v)*d*sin(a),h*(.98*v-.326*d*v*v))
            p.tube(s0,s1,.0126-.0018*k,tint,4,end=.011-.0018*k)
            s0=s1
        if j%3==0:
            tip=(s1[0]+.132*cos(a),s1[1]+.132*sin(a),s1[2]+.245)
            p.tube(s1,tip,.038,"turf_straw",5,end=.006)


def shore(c,s):
    key=c.group(KEY,"云湖 · 西北角小畦和岸草","veg",
                "VR 2-17 R · soil bands and foliage approximate",(-782.4,151.726),"illustration")
    soil=c.part(key,"beds")
    coverlets=c.part(key,"cloth",1)
    crop=c.part(key,"sprout",1)
    leaves(crop,54283)
    r=Random(54291)
    for i,j,bed,k in rows():
        x0,y0,x1,y1=bed.bounds
        cover(s,soil,bed,"dirt" if k in (2,4,9) else "soil",.066)
        centre=(x0+x1)*.5
        if (i,j) in ((1,0),(1,1),(3,1),(5,3)):
            end=y0+(y1-y0)*(.69 if i==1 else .39)
            # A strip of low shade cloth fitted over bent, thin ribs.
            first=len(coverlets.vertices)
            rings=round((end-y0)/.63)
            prev=None
            for it in range(rings+1):
                y=y0+(end-y0)*it/rings
                pts=[]
                for n in range(7):
                    a=n*tau/12.
                    x=centre-.453*cos(a)
                    pts.append((x,y,s.z(x,y)+.099+.309*sin(a)))
                if prev:
                    for n in range(6):
                        face=[prev[n],prev[n+1],pts[n+1],pts[n]]
                        coverlets.panel(face,"pond_foliage" if i!=1 else "canopy_bay")
                for g,h in zip(pts,pts[1:]):coverlets.tube(g,h,.014,"bark",5)
                for x,_,z in pts[::6]:
                    coverlets.tube((x,y,z-.196),(x,y,z),.016,"bark",5)
                prev=pts
            # Include the low ends of all ribs even across a grade break.
            heights=[z for _,_,z in coverlets.vertices[first:]]
            c.obstacle(key,centre,(end+y0)*.5,WIDTH+.041,end-y0+.041,
                       min(heights)-.042,max(heights)-min(heights)+.084)
            y0=end
        if k in (1,5,9,10):continue
        m=round((y1-y0)/.512)
        for n in range(m):
            for side in (-1,1):
                x=centre+side*.223+r.uniform(-.031,.031)
                y=y0+(n+.5)*(y1-y0)/m+r.uniform(-.079,.072)
                if (n%5+k)%11==0:continue
                c.instance(crop,x,y,s.z(x,y)+.066,r.random()*tau,r.uniform(.641,1.11))
    # Follow real coping curvature. Grow grass on the damp soil 1.4 m
    # back from the water and leave the stone lip visible.
    grass=c.part(key,"stems")
    clump(grass,54327)
    rim=e.bank().buffer(1.414).exterior
    for x,y,count in [(-693.5,95.83,8),(-705.182,87.33,4),(-778.287,138.1,3),
                      (-747.431,141.75,3),(-692.,128.33,4)]:
        start=rim.project(sh.Point(x,y))
        for idx in range(count):
            pos=rim.interpolate(start+.707*(idx-(count-1)*.5))
            u,v=pos.x,pos.y
            c.instance(grass,u,v,s.z(u,v),r.random()*tau,r.uniform(.551,1.159))
    c.camera("YunSoil","云湖 · 西北小畦",(-773.033,144.068,8.214),(-786.51,151.78,3.428),25.)
    c.camera("YunReed","云湖 · 岸草",(-689.937,94.044,3.956),(-708.075,107.516,3.142),31.)
