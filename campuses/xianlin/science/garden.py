"""Pond crossing on the chemistry group's north-east side. Position follows the OSM pond."""
from math import sin, cos, pi, tau
from kit import distance, edges
from facade import rail


def pagoda(g):
    # Six-sided swept eaves and courses of cover tiles. Vertices are one continuous
    # folded sheet with a second layer underneath, closed at the eave and crown.
    pts,faces=[],[]
    radius=[.13,.58,1.47,2.69,3.63,4.51,5.4]
    z=[6.53,5.82,5.21,4.65,4.42,4.23,4.24]
    count=84
    def point(i,j):
        a=tau*j/count
        eave=(abs(j%14-7)/7)**3
        r=radius[i]/cos(pi*(j%14-7)/42)
        return r*cos(a),r*sin(a),z[i]+.99*eave*(i/6)**2.9
    for layer in (0,-.17):
        for i in range(len(z)):
            for j in range(count):
                x,y,h=point(i,j)
                pts.append((x,y,h+layer))
    n=count*len(z)
    for i in range(len(z)-1):
        for j in range(count):
            r=i*count+j
            s=i*count+(j+1)%count
            f=(r,r+count,s+count,s)
            faces.extend([f,tuple(k+n for k in reversed(f))])
            if j%14==0:
                g.rod('slate',point(i,j),point(i+1,j),.24,8)
            else:
                g.rod('graphite',point(i,j),point(i+1,j),.067,5)
    for j in range(count):
        k=(j+1)%count
        a,b=j+n-count,k+n-count
        faces.extend([(j,k,n+k,n+j),(b,a,n+a,n+b)])
    g.add('darkmetal',pts,faces)
    g.rod('darkmetal',(0,0,6.54),(0,0,7.38),.59,10,.06)
    for i in range(6):
        a=i*tau/6
        x,y=3.57*cos(a),3.57*sin(a)
        g.rod('limestone',(x,y,.0),(x,y,.43),.61,10)
        g.rod('burgundy',(x,y,.4),(x,y,4.13),.37,10)
        g.rod('oxide',(x,y,3.62),(0,0,5.67),.27)
        g.rod('timber',(x,y,3.82),(3.57*cos(a+tau/6),3.57*sin(a+tau/6),3.82),.32)
    g.rod('ashlar',(0,0,-6.5),(0,0,.03),9.8,12)


def pond(g,level):
    # The water surface is part of the site mesh. A thin open gallery stands on piles.
    def at(angle):
        t=angle*pi/180
        return -648+25*cos(t),572.5+23*sin(t)
    points=[at(a) for a in range(28,169,10)]
    for a,b in edges(points):
        if b==points[0]:
            break
        w=distance(a,b)
        f=g.side(a,b)
        f.box('ashlar',w/2,0,level-.35,w+.35,2.98,.36)
        for sign in (-1,1):
            y=sign*1.19
            f.box('sandstone',0,y,level-6.47,.48,.48,6.62)
            f.box('burgundy',0,y,level+.12,.23,.23,3.27)
            f.box('oxide',w/2,y,level+2.96,w+.18,.21,.33)
            f.box('timber',w/2,y,level+.41,w+.2,.33,.15)
            if sign>0:
                rail(f,w/2,y,level,w,'burgundy',.98,2)
            side=f if sign<0 else f.turn(w,0,pi)
            side.slope('darkmetal',w/2,-1.07,level+3.07,w+.42,2.24,.89,.18)
            for j in range(16):
                x=w*j/16
                side.rod('slate',(x,-2.21,level+3.26),(x,.01,level+4.15),.10,5)
        f.rod('slate',(-.21,0,level+4.16),(w+.21,0,level+4.16),.28,7)
    g.repeat('sci_snow_pavilion',pagoda,*points[-1],level)
    walk=g.side(points[0],(-618.,592.))
    w=distance(points[0],(-618.,592.))
    walk.box('ashlar',w/2,0,level-.4,w,2.98,.43)
    for s in (-1,1):
        rail(walk,w/2,1.36*s,level,w,'oxide')
