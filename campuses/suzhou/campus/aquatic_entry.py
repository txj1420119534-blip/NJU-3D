"""Inferred pool forecourt and reversible dry-side fittings."""
from math import sin,cos,pi
import shapely as sh

from aquatic_frame import HALL,FAN,FLOOR,NORTH,HATCH,part
from geometry import arc
from contour import extrude


def paths(s,park):
    from aquatic import footprint
    p=part(s,'pool_court','南弧步道、北院及两侧连接')
    x,y,r=FAN
    edge=sh.Polygon(footprint(.388))
    bank=edge.buffer(3.467,quad_segs=9).difference(edge)
    strip=bank.intersection(sh.box(-56.,-37.311,51.,8.74))
    side=sh.box(-66.59,HATCH-2.21,53.153,HATCH+2.21).difference(edge)
    rear=sh.box(-35.773,NORTH-.167,38.721,23.008)
    east=sh.box(32.327,7.,38.721,23.004)
    west=sh.box(-36.872,7.,-32.376,21.278)
    link=sh.box(36.066,17.721,50.58,22.12)
    paths=sh.union_all([strip,side,rear,east,west,link]).difference(
        sh.box(-HALL-.311,-21.,HALL+.311,NORTH-.011))
    for poly in sh.get_parts(paths):
        s.avoid(p,list(poly.exterior.coords)[:-1])
    extrude(p,'step',paths,-.138,.011)
    # Match the raised walk beside the road as it curves past the pool.
    p.inclined('step',[(-65.8,HATCH-2.08),(-63.,HATCH-2.08),
               (-63.,HATCH+2.08),(-65.8,HATCH+2.08)],[.042,.012,.012,.042],.09)
    # Flush drainage strips stop short of all four entrances.
    for sign in (-1,1):
        for z in (.816,.952):
            path=arc(0.,y,x+z,r+z,pi,pi*1.445,32)
            p.path('base',[(sign*a,b) for a,b in path],.077,.012,.016)
        for k in range(19):
            t=pi+.458*pi*(k+.5)/19
            a=((x+.423)*sign*cos(t),y+(r+.423)*sin(t))
            b=((x+3.756)*sign*cos(t),y+(r+3.756)*sin(t))
            p.wall('mist',a,b,.003,.013,.046)
    for i in range(34):
        v=-30.324+i*2.024
        p.box('base',v,21.151,.013,.025,3.661,.005)
    for j in range(2):
        u=-8.446+j*24.775
        bed=sh.box(u-6.1,24.481,u+6.1,26.712).buffer(.917,quad_segs=6)
        s.avoid(p,list(bed.exterior.coords)[:-1])
        extrude(p,'base',bed,-.14,.307)
        p2=bed.buffer(-.235)
        extrude(p,'grass_dark',p2,.299,.341)
        for i in range(13):
            X=u-5.994+i
            v=25.632+.65*sin(.26+i*2.719)
            park.local(p,'shrub',X,v,.311,.442*i,k=.517+.21*sin(1.49*i),conf=i%5,mode='spec')
        for i in (-1,1):
            park.local(p,'tree',u+3.71*i,25.356,.317,.424*i,k=.87,conf=1+j,mode='sapling')
        p.box('cedar',u,23.77,.337,4.39,.507,.101)
        for i in (-1,1):p.box('steel',u+i*1.762,23.77,.151,.153,.431,.389)
    for j in range(2):
        for k in range(8):
            u=(j-.5)*12.816+.201*cos(.71*k)
            p.box('steel',u,-36.81+.257*k,.021,.691,.038,.015)


def flags(p):
    # A neutral swimmer pictogram assembled from beams above the opening.
    p.box('pool_cyan',0.,-35.864,4.392,4.26,.154,1.57)
    p.box('steel',0.,-35.769,4.392,4.457,.073,1.703)
    for x in (-1.886,1.886):
        p.box('steel',x,-35.777,4.366,.071,.164,1.421)
    for k in range(2):
        path=[(-1.278+i*.106,-35.952,4.083-k*.184+.049*sin(i*.903)) for i in range(25)]
        for a,b in zip(path,path[1:]):p.beam('pearl',a,b,.036,.067)
    for a,b in [((-.674,4.236),(.26,4.608)),((-.049,4.447),(-.523,4.934)),
                ((-.523,4.934),(-1.074,4.76))]:
        p.beam('pearl',(a[0],-35.962,a[1]),(b[0],-35.962,b[1]),.074,.163)
    p.tube('pearl',(.627,-35.922,4.661),(.627,-35.994,4.661),.226,n=22)


def fit(s):
    p=part(s,'pool_desk','入口标识与两侧更衣柜')
    flags(p)
    for sign in (-1,1):
        for j in range(2):
            x=sign*(5.471+j*.43)
            p.box('cedar',x,-25.178,.582,.303,.041,.797)
        for j in range(2):
            x=sign*(5.262+.761*j)
            p.box('steel',x,-27.237,1.157,.064,.354,.379)
            p.box('shadow',x-.074*sign,-27.237,1.416,.081,.611,.396)
            p.box('slate',x-.121*sign,-27.237,1.416,.022,.563,.356)
        # Dry side. Leave the east-west lobby and perimeter wall free.
        for row in range(2):
            x=sign*(34.199+8.202*row)
            for y0,n in ((-13.414,13),(-1.311,12)):
                p.box('steel',x,y0+(n-1)*.239,1.171,.734,n*.478,2.331)
                for k in range(n):
                    v=y0+k*.478
                    for side in (-1,1):
                        for i in (0,1):
                            tone=('pool_cyan','mist','mist','cloud','ivory')[(i*3+k)%5]
                            h=.643+1.128*i
                            p.box(tone,x+side*.392,v,h,.043,.451,1.101)
                            p.box('steel',x+side*.427,v+.118*side,h,.043,.073,.174)
        # Stainless benches along the poolside, clear of the deck loop.
        for k in range(-2,3):
            x=k*9.24
            y=sign*17.451
            if k==0 and sign<0:continue
            for j in (-1,0,1):
                p.box('cedar',x,y+j*.168,FLOOR+.456,4.021,.146,.062)
            for j in (-1,1):
                p.box('alum',x+1.611*j,y,.247,.129,.413,.442)
        for y in (-11.,11.):
            u=sign*30.893
            p.box('alum',u,y,1.058,.091,.273,2.072)
            p.box('pearl',u-.073*sign,y,1.353,.107,.804,.81)
            for k in range(24):
                def xy(i):
                    a=i*pi/12
                    return (u-.163*sign,y+.311*cos(a),1.37+.311*sin(a))
                p.tube('ivory' if k%6<2 else 'cherry',xy(k),xy(k+1),.066,n=8)
