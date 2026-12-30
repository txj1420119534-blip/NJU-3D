"""Low planting and the forked tree at the east end of the parallel bays.

The right foreground fork and post are 2-01 landmarks. The bank and
understorey are inferred from visible volumes, not a botanical inventory.
"""
from math import cos,sin,tau
from random import Random
import numpy as np
import shapely as sh
import lion_site as t
import xingzhi as x
from arbor import add,direction,spray
from ribbons import cover


KEY="lionGarden"
RAISE=.144
TREE=(-163.956,-146.927)


def apron(s):
    a=x.bay(3.047,x.DEPTH+.094)
    b=x.bay(5.98,x.DEPTH+.094)
    shape=sh.Polygon([a,b,*t.BEND[:6],(-159.98,-142.698),(-162.27,-140.863),
                      (-168.662,-141.603),(-174.626,-141.508),(-179.137,-141.918),
                      (-182.6,-142.816)])
    cover(s,s.paths,shape,"turf2",RAISE)
    return shape


def bole(p,r):
    # Elliptical rings, basal buttresses, irregular light bark mottling.
    rings=[(-.003,-.007,-.286,.481),(.018,0.,.019,.351),(.04,.015,.277,.322),
           (.071,.036,.634,.296),(.077,.038,.962,.281),
           (-.013,.052,1.476,.278),(-.169,.119,2.107,.264),
           (-.242,.172,2.503,.245),(-.277,.19,2.818,.264),(-.348,.249,3.245,.194)]
    count=24
    for k,(x0,y0,z,w) in enumerate(rings):
        row=[]
        for j in range(count):
            a=tau*j/count
            d=w*(1.+r.uniform(-.038,.04)+(.243 if k<2 else .062)*sin(5*a+.11*z))
            row.append((x0+d*cos(a),y0+d*.853*sin(a),z))
        if k:
            for j in range(count):
                quad=[last[j-1],last[j],row[j],row[j-1]]
                p.panel(quad,r.choice(["trunk_ash","trunk_grey","trunk_grey","trunk_brown",
                                       "trunk_olive"] if k>4 else
                                      ["trunk_ash","trunk_ash","trunk_chalk","trunk_grey"]))
        last=row
    for j in range(7):
        a=j*tau/7.
        p.tube((0.,0.,.333),(.743*cos(a),.636*sin(a),-.077),.137,"trunk_grey",7,end=.042)


def fork(p):
    r=Random(2611)
    bole(p,r)
    arms=[
        ((-.217,.161,2.566),(-1.211,-.063,3.026),(-2.498,-.258,4.537),(-3.027,.581,6.218)),
        ((-.317,.203,2.832),(-.153,.372,3.936),(-.601,.851,5.468),(-.719,1.157,7.481)),
        ((-.244,.183,2.712),(.621,.597,3.776),(1.987,.316,5.405),(2.433,-.585,5.961)),
        ((-.277,.21,2.964),(-.56,-.735,4.377),(-.386,-2.1,5.26),(.12,-2.711,6.732)),
        ((-.309,.186,3.094),(-.493,1.12,4.014),(-.183,2.39,5.336),(-.18,3.64,6.189))]
    for j,arm in enumerate(arms):
        for k,(a,b) in enumerate(zip(arm,arm[1:])):
            p.tube(a,b,(.199,.139,.094)[k],("trunk_grey","trunk_brown","bark")[k],10,
                   end=(.151,.098,.051)[k])
        for i in range(6):
            az=i*2.399+j
            u=arm[2 if i==0 else 3]
            k=add(u,direction(az,r.uniform(.081,.9)),r.uniform(1.,2.101))
            p.tube(u,k,.043,"bark",6,end=.013)
            for h in range(4):
                az2=az+h*1.72
                tip=add(k,direction(az2,r.uniform(-.85,.94)),r.uniform(.283,1.08))
                dark=r.choice((0,1,1,2,3))
                p.tube(k,tip,.014,"bark",5,end=.006)
                p.oval(*tip,.856,.776,.651,f"leaf4_{dark}",7,4,r,.72)
                for n in range(12):
                    theta=az2+n*2.399
                    base=add(tip,direction(theta,r.uniform(-.93,1.)),r.uniform(.613,.814))
                    spray(p,r,base,theta,dark+1,4,r.uniform(.184,.319))


def blades(p,r,shade,flowers):
    # Outcurved individual leaves, each with a raised midrib and drooping tip.
    for j in range(19):
        a=j*2.39999
        dx,dy=cos(a),sin(a)
        w=r.uniform(.032,.066)
        reach=r.uniform(.173,.367)
        h=r.uniform(.228,.462)
        z0=r.uniform(.017,.173)
        def point(d,f,z):
            return (d*dx*reach-f*dy*w,d*dy*reach+f*dx*w,z)
        v=[point(.023,0,-.09),point(.063,.03,z0),point(.443,-1.,h*.913),
           point(.407,0,h),point(.444,.97,h*.902),point(.769,-.797,h*.847),
           point(.738,.034,h*.921),point(.742,.813,h*.814),point(1.02,0,h*.631)]
        p.add(v,[(0,2,1),(0,1,4),(1,2,3),(1,3,4),(2,5,6,3),(3,6,7,4),
                 (5,8,6),(6,8,7)],f"leaf{shade}_{r.choice((1,1,2,2,2,3))}")
    if flowers:
        for j in range(3):
            a=2.4*j
            b=add((0,0,.466),direction(a,.36),r.uniform(.106,.307))
            p.tube((0.,0.,.07),b,.006,"leaf0_1",5,end=.003)
            for i in range(5):
                q=add(b,direction(i*2.398,r.uniform(-.47,.816)),r.uniform(.011,.064))
                p.oval(*q,.029,.029,.023,r.choice(("rose","lilac","blush")),5,3)


def understorey(c,s,shape):
    r=Random(112)
    clumps=[c.part(KEY,"blade"+str(k),1) for k in range(5)]
    for k,p in enumerate(clumps):blades(p,r,[2,2,0,0,2][k],k in (3,4))
    for i in range(51):
        for j in range(6):
            a=-181.29+i*.321+r.uniform(-.048,.048)+.102*(j%2)
            b=-145.983+.373*j+.429*sin(i*.114)+r.uniform(-.128,.143)
            if sh.Point(a,b).distance(sh.Point(TREE))<1.221 or a>-165.307:continue
            if not shape.contains(sh.Point(a,b)):raise ValueError("Planting beyond raised bank")
            m=clumps[r.choice([0,0,1,1,2,2,2,4] if j>3 else [0,0,1,2])]
            c.instance(m,a,b,s.z(a,b)+RAISE-.029,r.uniform(0.,tau),r.uniform(.972,1.293))
    for _ in range(87):
        a=r.uniform(-180.114,-161.661)
        b=r.uniform(-147.616,-142.617)
        if not shape.buffer(-.473).contains(sh.Point(a,b)) or sh.Point(a,b).distance(sh.Point(TREE))<.661:
            continue
        c.instance(r.choice(clumps),a,b,s.z(a,b)+RAISE-.031,r.uniform(0.,tau),r.uniform(.336,.783))
    for _ in range(56):
        a=r.uniform(2.341,5.162)
        b=r.uniform(.745,3.36)
        if a<2.696 and b<2.294:continue
        c.instance(r.choice(clumps),t.X+a,t.Y+b,t.CUT-.143,r.uniform(0.,tau),r.uniform(.525,.977))
    for _ in range(23):
        a=r.uniform(-171.71,-163.668)
        b=r.uniform(-138.47,-137.275)
        c.instance(r.choice(clumps[2:]),a,b,s.z(a,b)-.029,r.uniform(0.,tau),r.uniform(.683,1.097))


def edge(c,s):
    # The back layer masks gaps between the taller trees in the
    # panorama. Keep the path and each camera survey line clear.
    import landscape
    from shapely import Point,LineString
    line=LineString(t.TRAIL)
    soil=line.buffer(t.PATH_WIDTH/2+1.08)
    side=LineString([(-176.595,-137.538),(-168.335,-135.1)])
    r=Random(10311)
    canopy=[]
    for i in range(4):
        p=c.part(KEY,"north"+str(i))
        landscape.broadleaf(p,r,(2,0,2,1)[i],i in (0,3),True)
        canopy.append(p)
    group=c.part(KEY,"dark")
    landscape.hedge(group,r,"hedge")
    for j in range(3):
        for i in range(8):
            a=-190.647+i*4.018+r.uniform(-.997,.816)+2.152*(j%2)
            b=-125.063+j*4.39+r.uniform(-.665,.865)
            if soil.contains(Point(a,b)) or a>-160.258:continue
            k=r.uniform(1.064,1.582)
            c.instance(r.choice(canopy),a,b,s.z(a,b)-.017,r.uniform(0.,tau),k)
            c.obstacle(KEY,a,b,.51*k,.51*k,s.z(a,b)-.102,3.464*k)
    for i in range(14):
        a=-188.302+(i//2)*1.976+r.uniform(-.628,.701)
        b=-139.921+5.271*(i%2)+r.uniform(-.696,.918)
        if soil.contains(Point(a,b)) or side.distance(Point(a,b))<1.17:continue
        k=r.uniform(.91,1.483)
        c.instance(r.choice(canopy),a,b,s.z(a,b)-.017,r.uniform(0.,tau),k)
        c.obstacle(KEY,a,b,.507*k,.507*k,s.z(a,b)-.102,3.45*k)
    for i in range(76):
        a=r.uniform(-190.14,-160.72)
        b=r.uniform(-127.07,-118.185) if i<51 else r.uniform(-139.146,-134.1)
        if i>=51 and a>-173.43:continue
        k=r.uniform(1.16,2.11)
        pt=Point(a,b)
        if line.distance(pt)<1.436+1.567*k or side.distance(pt)<1.393+1.636*k:continue
        c.instance(group,a,b,s.z(a,b)-.126,r.uniform(0.,tau),k)
        c.obstacle(KEY,a,b,1.822*k,1.822*k,s.z(a,b)-.206,1.644*k)
    # The library can be seen across the intersection, but in the
    # frontal close-up a second layer of undergrowth covers its lower
    # colonnade. Keep the close footpath clear of this deeper layer.
    for j in range(9):
        a=-181.921+j*2.523
        b=-118.923+r.uniform(-1.23,1.14)
        k=r.uniform(2.133,2.854)
        c.instance(group,a,b,s.z(a,b)-.233,r.uniform(0.,tau),k)
        c.obstacle(KEY,a,b,1.821*k,1.821*k,s.z(a,b)-.281,1.61*k)


def build(c,s):
    c.group(KEY,"桃花山 · 景石前林缘和地被","veg","VR 2-01 / 2-07",TREE,
            "front fork estimated, backdrop inferred")
    x0,y0=TREE
    z=s.z(x0,y0)+RAISE
    trunk=c.part(KEY,"fork")
    fork(trunk)
    c.instance(trunk,x0,y0,z-.037)
    c.obstacle(KEY,x0,y0,.96,.96,z-.169,3.41)
    understorey(c,s,apron(s))
    edge(c,s)
