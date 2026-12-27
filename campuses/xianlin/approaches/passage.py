"""Four open stair mouths and connected, sloping pedestrian undercrossing."""
from math import pi, cos, sin, tau
from random import Random

from kit import distance, unit



def shrub(g,r):
    # A clipped hedge broken up by slightly different crowns and heights.
    for n in range(4):
        count=7
        pts=[]
        faces=[]
        x,y=r.uniform(-.11,.11),r.uniform(-.11,.11)
        z=r.uniform(.33,.56)
        for j in range(4):
            for i in range(count):
                a=tau*i/count+.3*j
                b=(.14,.26,.257,.12)[j]*r.uniform(.85,1.15)
                pts.append((x+b*cos(a),y+b*sin(a),z*(j/3.-.43)))
                if j:
                    a,b=j*count+i,j*count+(i+1)%count
                    faces.append((a-count,b-count,b,a))
        faces.extend([tuple(reversed(range(count))),tuple(range(count*3,count*4))])
        g.add(r.choice(('vine_olive','vine_lime','vine_leaf','vine_dark')),pts,faces)


def flight(g,row):
    a,b=row['axis']
    t=g.turn(*a,unit(a,b)-pi/2)
    top,lo,far=row['top'],row['bottom'],row['far']
    count,w,d=row['count'],row['tread'],row['length']
    h=row['riser']
    n=count//2
    y=0.
    z=top
    rng=Random(int(row['id'][1:]))
    for j in range(count+1):
        depth=1.42 if j==n else w
        down=0 if j==n else h
        bottom=z-down
        t.box('ashlar',0,y+depth/2,bottom-.55,4.49,depth,.55)
        t.box('limestone',0,y+depth/2,bottom-.061,4.48,depth,.068)
        t.box('steel',0,y+depth-.068,bottom+.006,4.28,.049,.011)
        if j in (0,n,count):
            t.box('saffron',0,y+depth*.41,bottom+.007,4.28,.132,.01)
        for x in (-2.07,0.,2.07):
            t.rod('aluminium',(x,y,z+.91),(x,y+depth,bottom+.91),.064)
            t.rod('steel',(x,y,z+.53),(x,y+depth,bottom+.53),.039)
            if j%3==0 or j==n:
                t.box('steel',x,y+.07,bottom-.041,.064,.061,.98)
        for sign in (-1,1):
            grade=top+(far-top)*(y+depth/2)/d
            t.box('porcelain',2.36*sign,y+depth/2,bottom-.43,.28,depth+.009,grade+.94-bottom)
            t.box('sandstone',2.36*sign,y+depth/2,grade+.5,.367,depth+.013,.068)
            if j%5==3:
                t.box('lamp_white',2.214*sign,y+depth/2,bottom+.221,.022,.203,.093)
        z=bottom
        y+=depth
    for s in (-1,1):
        for i in range(round(d/.41)):
            along=i*.41+.14
            grade=top+(far-top)*along/d
            t.repeat('hedge_'+str(rng.randrange(9)),lambda q:shrub(q,rng),2.67*s,along,grade+.38)
        t.slope('vine_dark',2.68*s,d/2,top-.18,.51,d,far-top,.57)
        t.rod('nickel',(2.29*s,.12,top+1.03),(2.29*s,d,far+1.03),.059)
        for j in range(11):
            t.box('steel',2.29*s,d*j/10,top+(far-top)*j/10+.53,.04,.04,.52)
    # The raised rear cheek leaves 3.1 m of clear space under the sidewalk.
    t.box('porcelain',0,d+.129,lo+3.10,4.89,.31,far+.48-lo-3.10)
    t.box('sandstone',0,d+.128,far+.48,4.94,.373,.086)
    t.box('chalk',0,d-.046,lo+3.22,3.64,.072,.61)
    t.letters('地下通道',0,d-.108,lo+3.525,.38,'white')
    t.box('lamp_white',0,d+.19,lo+3.079,3.1,.37,.053)
    t.box('paver',0,-.19,top-.46,4.71,.385,.47)
    t.box('saffron',0,-.13,top+.01,4.03,.227,.014)
    for j in range(13):
        t.repeat('hedge_'+str(rng.randrange(9)),lambda q:shrub(q,rng),-2.63+j*.43,d+.53,far+.37)
    if abs(y-d)>.00001 or abs(z-lo)>.00001:
        raise ValueError(row['id'])


def tube(g,a,b,z0,z1,opening=0):
    d=distance(a,b)
    t=g.turn(*a,unit(a,b)-pi/2)
    t.slope('paver',0,d/2,z0-.388,4.82,d+.08,z1-z0,.389)
    t.slope('porcelain',0,d/2,z0+3.117,4.86,d+.08,z1-z0,.313)
    for s in (-1,1):
        # On a transverse leg the last section adjacent to the T is open.
        cut=2.46 if opening and s==opening else 0.
        depth=d-cut
        t.slope('limestone',2.348*s,depth/2,z0-.123,.253,depth,(z1-z0)*depth/d,3.38)
        t.slope('slate',2.21*s,depth/2,z0,.041,depth,(z1-z0)*depth/d,.26)
        t.slope('lagoon',2.212*s,depth/2,z0+2.021,.029,depth,(z1-z0)*depth/d,.161)
        count=max(1,round(depth/1.6))
        for j in range(1,count):
            t.box('mortar',2.219*s,depth*j/count,z0+(z1-z0)*(depth*j/count/d),.012,.018,3.12)
        t.slope('saffron',1.21*s,d/2,z0+.002,.182,d,z1-z0,.012)
    n=max(1,round(d/4.1))
    for j in range(n):
        y=(j+.5)*d/n
        z=z0+(z1-z0)*y/d
        t.box('steel',0,y,z+3.034,2.47,.33,.098)
        t.box('lamp_hid',0,y,z+3.008,2.38,.24,.046)


def passage(kit,data):
    u=data['under']
    g=kit.begin(dict(key='passage',name='仙林大道地下通道',ids=[],anchor=u['spine'][0],
                     collection='xl_approaches_passage'))
    kit.collection['ground_sha256']=data['ground_sha256']
    kit.collection['study']='纵坡、断面、分段踏步为推定'
    for row in u['stairs']:
        flight(g,row)
    for j,(a,b,c) in enumerate(u['branches']):
        z=u['stairs'][j*2]['bottom']
        sign=1 if j==0 else -1
        tube(g,a,b,z,z,sign)
        tube(g,c,b,z,z,-sign)
    a,b,c=u['spine']
    # Trim the spine to the inner wall of each branch.
    def trim(a,b):
        return [x+(y-x)*2.27/distance(a,b) for x,y in zip(a,b)]
    p,r=trim(a,b),trim(c,b)
    z0,z1=u['stairs'][0]['bottom'],u['stairs'][2]['bottom']
    zm=z0+(z1-z0)*distance(p,b)/(distance(p,b)+distance(b,r))
    tube(g,p,b,z0,zm)
    tube(g,b,r,zm,z1)
    g.emit('tunnel')
