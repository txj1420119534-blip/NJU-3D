"""Late autumn illustration of the tall screen, dark grove and mixed bank.

Paler stems and remaining leaves are geometry. Instance placement uses
the loaded terrain, not a precomputed grid-specific root elevation.
"""
from math import cos,sin,pi,tau
from random import Random

from court_tree import stem
from ball_grove import bare
from landscape import broadleaf
from avenue_plants import cedar
from yun_green import rooted
import yun_wood as w

TALL=22.


def screen(p,seed,thin):
    """Smooth taper to a narrow leader with staggered upward laterals."""
    r=Random(seed)
    z0=3.816
    foot=.222 if thin else .257
    trunk=(r.uniform(-.097,.111),r.uniform(-.109,.08),z0)
    stem(p,r,True,foot,trunk)
    tones=("trunk_ash","trunk_grey","trunk_grey","trunk_brown")
    def axis(h):
        bend=sin(pi*(h-z0)/(TALL-z0))
        return (trunk[0]+.174*bend+.064*sin(h*1.021)*bend,
                trunk[1]+.119*sin(h*.737)*bend,h)
    def radius(h):return .016+(foot*.828-.016)*(1.-(h-z0)/(TALL-z0))**.774
    count=19
    hues=r.choices(tones,k=11)
    prev=[]
    for j in range(count+1):
        h=z0-.111+(TALL-z0-.067)*j/count
        x,y,_=axis(h)
        row=[]
        for i in range(11):
            a=i*tau/11.+.011*j
            d=radius(h)*r.uniform(.92,1.045)
            row.append((x+d*cos(a),y+d*sin(a),h))
        if j:
            for k,t in enumerate(hues):p.panel((prev[k-1],prev[k],row[k],row[k-1]),t)
        prev=row
    p.add(prev,[tuple(range(len(prev)))],"trunk_grey")
    p.tube(axis(h-.086),(.0,.0,TALL-.004),.026,"trunk_grey",6,end=.006)
    # Taper the last fork more quickly than the lower branches. Build
    # two sets of open twigs with occasional retained clusters of leaves.
    for i in range(43):
        m=i/43
        angle=i*2.399963+r.uniform(-.203,.208)
        h0=4.04+m*16.986+r.uniform(-.121,.183)
        rise=min((TALL-h0)*r.uniform(.587,.901),r.uniform(2.54,4.828))
        reach=(.933+sin(m*pi)*1.178)*r.uniform(.776,1.103)*(1-.811*m**5)
        base=axis(h0)
        def offset(t,side=.0):
            return (base[0]+t*reach*cos(angle+side),base[1]+t*reach*sin(angle+side),
                    base[2]+rise*(.51*t+.49*t*t))
        radius0=radius(h0)*r.uniform(.241,.379)
        mid=offset(.468,r.uniform(-.107,.13))
        tip=offset(1.)
        p.tube(base,mid,radius0,r.choice(tones),6,end=radius0*.672)
        p.tube(mid,tip,radius0*.712,r.choice(tones),5,end=.009)
        for j in range(3):
            u=(j+.131)*.276+.144
            start=tuple(mid[k]*(1-u)+u*tip[k] for k in range(3))
            sign=1. if (j%2)==0 else -1.
            a=angle+sign*r.uniform(.728,1.81)
            dx=r.uniform(.294,.797)*min(1.,reach)
            dh=r.uniform(.79,1.68)
            high=min(start[2]+(TALL-start[2])*.68,start[2]+dh,TALL-.336)
            node=(start[0]+cos(a)*dx,start[1]+sin(a)*dx,high)
            p.tube(start,node,.022-.011*m,"trunk_brown",4,end=.005)
            t=angle-sign*.477
            near=tuple(x+(y-x)*.56 for x,y in zip(start,node))
            p.tube(near,(near[0]+cos(t)*dx*.59,near[1]+sin(t)*dx*.59,high+.133),
                   .011,"trunk_grey",4,end=.004)
            # Branch ends read as fine forks against the light. Long,
            # sparse sprays break up the silhouettes close to the lake.
            if high>TALL-.113:continue
            for k in range(2):
                v=a+(-1 if k else 1)*r.uniform(.492,1.806)
                uv=r.uniform(.204,.491)
                end=(node[0]+uv*cos(v),node[1]+uv*sin(v),min(high+(TALL-high)*.43,high+r.uniform(.173,.623)))
                p.tube(node,end,.0091,"trunk_grey",4,end=.0034)
                if r.random()<(.149 if thin else .38):
                    tone=r.choice(("leaf7_2","leaf5_1","leaf4_1","leaf5_2","leaf3_1"))
                    p.oval(*end,.127,.121,.143,tone,5,3,r,.841)
                    for m0 in (-1.,1.):
                        along=v+m0*.786
                        p.oval(end[0]+.093*cos(along),end[1]+.09*sin(along),end[2]-.071,
                               .119,.154,.146,tone,5,3,r,.955)


def build(c,s):
    key=c.group(w.KEY,"云湖 · 水岸林带","veg",
                "2-17 R / 3-05 L · 13 crown targets · autumn illustration",
                (-732.52,81.09),"estimate")
    parts={}
    for i,k in enumerate(("spire","sparse","bare","winter","green","ash","dark","gold","fir")):
        p=parts[k]=c.part(key,k)
        if k in ("spire","sparse"):
            screen(p,54801+i,k=="sparse")
        elif k in ("bare","winter"):
            bare(p,54393+i,k=="winter")
        elif k=="fir":
            cedar(p,54311)
        else:
            t=dict(ash=1,green=0,dark=2,gold=3)[k]
            broadleaf(p,Random(54356+i),t,False,True,True)
        if k in ("bare","winter","gold"):
            p.vertices[:]=[(x*.754,y*.754,z) for x,y,z in p.vertices]
    for x,y,k,h,az in w.stations():
        high=k in ("spire","sparse")
        scale=(h-s.z(x,y))/TALL if high else h
        rooted(c,s,key,parts[k],x,y,scale,az,.286 if high else .222)
    for name,label,eye,target,lens in (
        ("YunTwigs","南岸高枝",(-735.87,66.368,4.259),(-701.335,75.313,6.323),28.4),
        ("YunWillow","两岸宿舍",(-757.32,68.481,6.939),(-706.572,103.114,6.312),27.32),
        ("YunCanopy","南岸向北",(-748.776,33.975,44.94),(-696.083,127.178,9.628),26.45)):
        c.camera(name,"云湖 · "+label,eye,target,lens)
