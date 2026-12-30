"""Retaining lips, hedge and grasses about the south porch of Lixing.

3-01 and the winter 3-12 oblique give different impressions of the
middle bed. Mix green blades with arching straw. Counts, plant species
and the season of growth are assumptions.
"""
from math import sin,cos,tau,ceil
from random import Random

from arbor import topiary,spray
from lixing_terrace import wedge
import lixing as a


def tuft(p,g,variant):
    for i in range(147):
        phi=i*2.39996+g.uniform(-.22,.22)
        u,v=cos(phi),sin(phi)
        rim=(i+.73)/147
        length=g.uniform(.69,1.19)
        height=(1.099-.617*rim)*length
        reach=(.21+.427*rim)*length
        curve=.767*rim**1.45
        w=g.uniform(.009,.028)
        shade=g.randrange(2,4)
        straw=variant==2 or g.random()<.21
        colour=3 if straw else (2 if variant==0 else 4)
        x,y=u*rim*.134,v*rim*.134
        old=None
        for j in range(6):
            t=j*.2
            r=reach*t**1.37
            h=-.068+height*(1.-(1.-t)**2.153)-curve*t**3
            k=max(.014,.885-.762*t*t)*w
            lo,hi=((x+r*u-s*v*k,y+r*v+s*u*k,h) for s in (1.,-1.))
            if old:
                left,right=old
                mat=f"leaf{colour}_{shade if j>=2 else shade-1}"
                p.panel((left,right,hi,lo),mat)
            old=lo,hi


def loose(p,g):
    # One plant rising above the middle bed, visible below the grille.
    p.tube((0.,.0,-.185),(.015,.019,1.205),.033,"bark",6,end=.013)
    for k in range(27):
        a=k*2.4
        r=g.uniform(.287,.774)
        z=.363+k*.046
        b=r*cos(a),r*sin(a),z+g.uniform(.216,.501)
        p.tube((0.,0.,z*.721),b,.017,"hedge",5,end=.008)
        for j in range(13):
            c=g.uniform(.51,1.)
            x=b[0]*c
            y=b[1]*c
            spray(p,g,(x,y,b[2]-(1.-c)*.57),a+j*1.284,2,0,.181)


def build(c,key):
    g=Random(39741)
    kit=[]
    for i,tone in enumerate([2,0,7]):
        p=c.part(key,"hedge_"+str(i),1)
        topiary(p,Random(271+i),tone)
        kit.append(p)
    grass=[]
    for j in range(3):
        p=c.part(key,"tussock_"+str(j),1)
        tuft(p,Random(398+j),j)
        grass.append(p)
    def add(part,x,y,z,size):
        c.instance(part,*a.world(x,y),z,g.uniform(0.,tau),size)
    p=c.part(key,"beds")
    # Soil rises with each stair. x0 and x1 are the insides of the
    # retaining walls. Leave the shallow, traversable strip open above.
    with p.at(a.X,a.Y,0.,a.ANGLE):
        for j,(l,r,lo,hi,h) in enumerate(((a.SEAM+.003,a.LEFT-.243,a.FOOT,a.HEAD,a.MAIN),
                   (a.RIGHT+.243,a.SIDE-.243,a.TOE,a.E_HEAD,a.SMALL),
                   (a.END+.243,a.BRINK-.003,a.TOE,a.E_HEAD,a.SMALL))):
            z=a.BASE+.469
            top=h+.276
            wedge(p,l,r,lo,hi,z,top,"peat")
            p.block(l+.004,r-.004,lo-.056,lo+.058,.805,z+.041,"flag0")
            if j!=1:
                x=l-.003 if j==0 else r-.144
                wedge(p,x,x+.147,lo+.004,hi,z+.038,top+.038,"flag_dusk")
            def soil(y):
                return z+(y-lo)/(hi-lo)*(top-z)
            if j==1:
                for k in range(7):
                    for i in range(20):
                        x=l+.191+i*(r-l-.392)/19.+g.uniform(-.097,.097)
                        y=lo+.109+k*(hi-lo-.193)/7+g.uniform(-.053,.053)
                        s=g.uniform(.771,1.008)
                        add(grass[g.choice((0,0,1,1,1,2,2))],x,y,soil(y),s)
                for i in range(8):
                    x=l+.268+.197*i
                    y=lo+.146+.093*i
                    add(kit[i%2],x,y,soil(y)-.041,.427)
                shoot=c.part(key,"sapling",1)
                loose(shoot,g)
                add(shoot,14.784,-4.148,soil(-4.148),1.158)
            else:
                count=ceil((r-l)/.807)
                for k in range(4):
                    for i in range(count):
                        x=l+.533+(r-l-1.066)*i/(count-1)+g.uniform(-.092,.092)
                        y=lo+.497+k*(hi-lo-.97)/3+g.uniform(-.092,.092)
                        s=g.uniform(.635,.858)-k*.061
                        tone=g.choice((0,0,0,2,2,0)) if j==0 else g.choice((0,0,1))
                        add(kit[tone],x,y,soil(y)-.046,s)
        # Stone above the last three steps, and a narrow planted edge
        # between the western road and the upper landing.
        l,r,b,t=-3.654,a.SEAM,a.Y1,a.FOOT
        z=a.WEST+.086
        wedge(p,l,r-.004,b+.004,t-.004,z,z+.075,"grass")
        p.block(r-.117,r,b,t,.821,z+.085,"flag0")
        p.block(l,r,b,b+.114,.821,z+.032,"flag_dusk")
        p.block(l,r,t-.12,t,.821,z+.1,"flag_dusk")
        def rock(x,y,w,h):
            p.oval(x,y,z+h*.417,w*.768,w,h*.592,"slate",9,5,g,.612)
            p.oval(x-.062,y+.18,z+h*.668,w*.594,w*.746,h*.453,"granite",8,5,g,.592)
        rock(-2.475,-9.857,.611,.985)
        rock(-2.693,-5.998,.417,.832)
        for k in range(55):
            x=g.uniform(l+.082,r-.128)
            y=g.uniform(b+.21,t-.271)
            add(grass[g.randrange(3)],x,y,z+(y-b)*.075/(t-b),g.uniform(.254,.487))
