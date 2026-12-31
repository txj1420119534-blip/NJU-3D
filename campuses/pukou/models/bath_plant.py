"""Terraced east bank between the dormitories and 3-09."""
from math import pi,cos,sin
from random import Random
import bath as b

G=b.GARDEN
V="bathShade"


def seat(s,y):
    return s.z(b.centre(y),y)+.047


def skin(c,s):
    p=c.part(G,"bank")
    from shapely import box,LineString
    from ribbons import cover
    import numpy as np
    # The old terrain continues below the raised forecourt. A second
    # front edge follows the cement beside the narrow pedestrian pass.
    lo=b.PIERS[0][0]
    hi=b.PIERS[-1][0]
    face=LineString(b.TRACE).buffer(b.WIDTH*.5-.024)
    apron=box(b.X+.146,lo,b.TOE+.065,hi).difference(face)
    def lip(xy,z):
        return np.array([seat(s,y) for x,y in xy])
    cover(s,p,apron,"soil",.047,adjust=lip)
    # The standard buried skirt is intentionally shallow. Build the
    # sustained vertical drop to the dormitory garden on all three ends.
    walk=b.TOE+.04
    for y,sign in ((lo,-1.),(hi,1.)):
        x=b.centre(y)+b.WIDTH*.5+.108
        z=seat(s,y)
        p.block(x,walk,y-.046,y+.046,1.304,z-.006,"cool")
    for i in range(len(b.PIERS)-1):
        y,h=b.PIERS[i]
        v,t=b.PIERS[i+1]
        d=v-y
        bottom=min(s.z(walk,u) for u in (y,v,(y+v)*.5))-.853
        top=max(seat(s,y),seat(s,v))+.203
        p.box(b.TOE,(y+v)*.5,(top+bottom)*.5,.385,d,top-bottom,"retaining_sand")
        p.box(b.TOE,(y+v)*.5,top,.417,d,.083,"stone")
        for k in range(7):
            p.box(b.TOE+.196,(y+v)/2.,top-.174*k-.097,.011,d,.009,"retaining_mortar")


def grille(c,s):
    p=c.part(G,"fence")
    f=c.part(G,"fence_staves",1)
    x=b.TOE
    for i,(y,high) in enumerate(b.PIERS):
        start=min(s.z(x+.257,y),seat(s,y))-.678
        p.box(x,y,(high+start)*.5,.539,.553,high-start,"sandstone")
        p.box(x,y,high-.015,.573,.573,.035,"pale")
        for k in range(1,26):
            z=high-.093*k
            for side in (-1,1):
                f.box(x+side*.268,y,z,.013,.552,.006,"bath_shade")
                f.box(x+side*.271,y+(k%2-.5)*.176,z-.046,.007,.009,.093,"bath_shade")
        c.obstacle(G,x,y,.573,.573,start,high-start)
        if not i:continue
        yy,hh=b.PIERS[i-1]
        gap=y-yy
        toe=max(seat(s,y),seat(s,yy))+.191
        def approach(t):return hh+(high-hh)*t
        for down,r in ((.183,.041),(.501,.031)):
            p.tube((x,yy,hh-down),(x,y,high-down),r,"bath_fence",6)
        p.box(x,(y+yy)/2.,toe+.099,.061,gap,.066,"bath_fence")
        count=round((gap-.511)/.161)
        for j in range(count):
            u=.257+(gap-.514)*(j+.5)/count
            h=approach(u/gap)-.036
            f.box(x,yy+u,(toe+h)/2.,.031,.039,h-toe,"bath_fence")
            f.frustum(x,yy+u,h,.037,.006,.104,"teal",5)
        mid=(high+hh)*.5
        p.box(x,(y+yy)/2.,(toe+mid)*.5,.091,.09,mid-toe,"bath_fence")
        c.obstacle(G,x,(y+yy)/2.,.389,gap,1.377,max(high,hh)-1.34)

def beds(c,s):
    """Individual level rims, soil below the coping and live clipped growth."""
    from xuefu_green import clipped
    p=c.part(G,"raised_beds")
    hedge=c.part(V,"clipped")
    clipped(hedge,Random(492037))
    rng=Random(491302)
    for y0,y1,n,side,rise in (
            (-95.915,-70.076,13,1,.312),(-101.523,-95.921,4,1,.283),
            (-104.721,-94.619,6,-1,.29),(-64.881,-41.741,13,1,.137),
            (-62.917,-39.007,13,-1,.114),(-79.513,-74.9,3,-1,.144),
            (-70.353,-68.245,1,-1,.111)):
        w=1.069 if y0< -90. else .972
        h=(y1-y0)/n
        for k in range(n):
            y=y0+(k+.5)*h
            x=b.centre(y)+side*(b.WIDTH*.5+w*.54+.027)
            top=max(seat(s,y-h*.5),seat(s,y+h*.5))+rise
            foot=min(s.z(x+side*w*.481,v) for v in (y-h*.5,y,y+h*.5))-.259
            p.box(x,y,(top+foot)/2.,w,h,top-foot,"cool")
            p.box(x,y,top-.009,w+.027,h-.002,.071,"stone")
            p.box(x,y,top+.026,w-.186,h-.06,.032,"soil")
            for j in (-1,1):
                p.box(x-side*(w*.5+.003),y+h*j/4.,top-.185,.017,.014,.246,"seam")
            for t in ([-.215,.215] if h>1.98 else [0.]):
                sc=min((.677 if t else 1.019)*h/1.971,1.019)
                c.instance(hedge,x,y+h*t,top+.114,pi*.5+rng.uniform(-.04,.04),sc)
            c.obstacle(G,x,y,w,h,foot,top+.624-foot)


def lights(c,s):
    p=c.part(G,"lantern")
    p.cyl(0.,0.,-.091,.147,.248,"rail",10)
    p.cyl(0.,0.,.063,.063,3.906,"slate",10)
    p.frustum(0.,0.,3.848,.057,.118,.135,"iron",10)
    p.frustum(0.,0.,3.919,.083,.291,.398,"cloth",10)
    p.frustum(0.,0.,4.317,.323,.108,.078,"rail",12)
    p.cyl(0.,0.,4.391,.109,.056,"metal",12)
    for i in range(4):
        x=cos(i*pi*.5)
        y=sin(i*pi*.5)
        p.tube((.066*x,.066*y,3.833),(.296*x,.296*y,4.326),.021,"rail",6)
    for x,y in [(-387.874,-83.249),(-388.256,-97.159),
                (-388.163,-54.542),(-388.531,-39.196)]:
        z=seat(s,y) if b.PIERS[0][0]<y<b.PIERS[-1][0] else s.z(x,y)
        c.instance(p,x,y,z,.347,1.)
        c.obstacle(G,x,y,.245,.245,z-.091,4.484)


def crowns(c,s):
    from rowtree import tree
    rng=Random(499732)
    west=c.part(V,"inclined")
    tree(west,Random(490429),0,False)
    # Keep the lower trunk upright and train the crown away from the
    # building. No instanced branch through the salon or its fascia.
    west.vertices[:]=[((x if x>=-.31 else -.31+.16*(x+.31))+max(0.,z-1.127)*.321,y,z) for x,y,z in west.vertices]
    open_tree=c.part(V,"laurel")
    trunks={}
    for x,y,scale in [
        (-395.412,-67.889,1.214),(-395.956,-60.167,1.297),(-396.301,-53.65,1.287),
        (-396.997,-44.914,1.396),
        (-387.543,-65.942,1.184),(-386.957,-71.115,1.271),(-387.229,-59.403,1.226),
        (-387.209,-53.064,1.257),(-387.433,-46.57,1.328),(-387.486,-40.411,1.279),
        (-387.539,-34.812,1.039),(-387.388,-28.802,1.122),(-387.112,-89.297,1.392),
        (-387.741,-99.67,1.263),(-394.839,-95.991,1.205),(-414.669,-69.527,1.155)]:
        far=y>b.PIERS[-1][0] or y<b.PIERS[0][0] or x<b.X
        z=s.z(x,y) if far else seat(s,y)
        fixed=x<b.X and (x> -399. and y< -55. or y< -94.)
        part,yaw=(west,0.) if fixed else (open_tree,rng.uniform(-pi,pi))
        c.instance(part,x,y,z-.077,yaw,scale)
        trunks[x,y]=(part,yaw,scale,z-.077)
        c.obstacle(V,x,y,.55*scale,.55*scale,z-.106,3.866)
    shoots(c,s,trunks)


def build(c,s):
    skin(c,s)
    lids(c,s)
    grille(c,s)
    beds(c,s)
    lights(c,s)
    crowns(c,s)

def lids(c,s):
    from ribbons import cover
    import shapely as sh
    p=c.part(G,"drainage",1)
    for x,y in ((-393.326,-69.113),(-389.842,-60.047)):
        z=s.z(x,y)+.094
        p.cyl(x,y,z-.059,.357,.058,"slate",24)
        p.cyl(x,y,z-.018,.329,.022,"rail",28)
        for j in range(-5,6):
            for k in range(-5,6):
                if (k*k+j*j)<=29:p.box(x+.053*j,y+.053*k,z+.004,.033,.029,.006,"gunmetal",pi*.25)
    # Slab cuts vary slightly. Each follows the real grade triangle,
    # including the shade under tree crowns either side of the station.
    for y in (-65.18,-67.045,-70.471,-74.336,-77.712,-81.894,-85.553,
              -89.219,-93.266,-97.048,-100.182,-103.113):
        x=b.centre(y)
        line=sh.LineString([(x-1.769,y),(x+1.764,y+.021)])
        cover(s,p,line.buffer(.009,cap_style="flat"),"seam",b.LEVEL+.004,skirt=False)
    for y in (-62.077,-73.811,-99.11):
        x=b.centre(y)+1.592
        z=s.z(x,y)+b.LEVEL+.011
        p.box(x,y,z-.021,.247,.685,.035,"gunmetal")
        for j in range(12):
            p.box(x,y-.314+j*.057,z+.002,.263,.021,.008,"rail")


def shoots(c,s,trunks):
    """Fine branches rising above the cream wall. One shared whorl."""
    from arbor import add,direction,spray
    rng=Random(493235)
    p=c.part(V,"outreach",1)
    origin=(0.,0.,0.)
    # Whitewash ends below the first limb, matching the low split at
    # the northern service cut. Narrow sprays leave gaps in the crowns.
    for j in range(5):
        alpha=(j-2)*.31
        bend=add(origin,direction(alpha-.13,.762),.887+j*.065)
        v=direction(alpha,.554+rng.uniform(-.104,.079))
        tip=add(bend,v,rng.uniform(1.621,2.293))
        p.tube(origin,bend,.065,"bark",6,end=.044)
        p.tube(bend,tip,.044,"bark",6,end=.017)
        for k in range(7):
            side=1 if k%2==0 else -1
            a=alpha+side*rng.uniform(.582,1.216)
            start=add(bend,v,.25+k*.24)
            end=add(start,direction(a,.44),rng.uniform(.571,1.364))
            p.tube(start,end,.023,"bark",5,end=.009)
            for f in range(11):
                az=a+f*2.39996
                head=add(end,direction(az,(f-.04)/5.5-.91),rng.uniform(.19,.536))
                p.tube(end,head,.009,"bark",4,end=.003)
                spray(p,rng,head,az,rng.choice((1,1,2,3,4)),1,.193)
    for x,y,heading,size,ht in [
            (-395.412,-67.889,.266,1.307,2.117),(-395.412,-67.889,.643,1.051,2.748),
            (-395.956,-60.167,.367,1.269,2.352),(-396.301,-53.65,-.596,1.246,2.642),
            (-387.543,-65.942,2.789,1.115,2.073),(-387.543,-65.942,3.524,1.182,2.861),
            (-386.957,-71.115,3.799,1.084,2.735),(-387.229,-59.403,3.366,1.16,2.991),
            (-387.112,-89.297,2.908,1.379,3.154)]:
        part,yaw,scale,z=trunks[x,y]
        # Match the interpolated centre of the lower bole on this
        # instance. Mimic its local lean, then apply the instance yaw.
        leaned=part is c.part(V,"inclined")
        seed=Random(490429 if leaned else 490465)
        dx,dy=seed.uniform(-.26,.347),seed.uniform(-.331,.315)
        seed.uniform(.178,.241)
        neck=seed.uniform(2.348,2.991)
        q=ht/scale
        t=min(1.,(q/1.143-.988)/(neck-.187-.988))
        w=scale*.853*(.988/neck*(1.-t)+t)
        a=dx*w+(.321*scale*max(0.,q-1.127) if leaned else 0.)
        d=dy*w
        u=x+a*cos(yaw)-d*sin(yaw)
        v=y+d*cos(yaw)+a*sin(yaw)
        c.instance(p,u,v,z+ht,heading,size)
