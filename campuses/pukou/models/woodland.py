"""Bamboo, pale high branches and the shaded layer of the north trail."""
from math import cos,sin,tau
from random import Random

import numpy as np

from materials import MAT
from yun_woodland import screen
from ball_grove import bare
from landscape import broadleaf
import hillwood as a
import wood_stands


def blade(p,b,az,length,drop,tone):
    x,y,z=b
    u,v=length*cos(az),length*sin(az)
    p.panel([b,(x+.391*u+.099*v,y+.391*v-.099*u,z+.043),
             (x+u,y+v,z-drop),(x+.437*u-.078*v,y+.437*v+.078*u,z+.018)],tone)


def brake(p,r,kind):
    """A few culms share an origin. The outer sprays remain individual."""
    detailed=kind!="brake"
    warm=kind=="straw"
    count=5 if detailed else 4
    for j in range(count):
        az=tau*j/count+r.uniform(-.47,.32)
        d=r.uniform(.426,.742) if j else .03
        x,y=d*cos(az),d*sin(az)
        theta=az+r.uniform(-.972,1.582)
        radius=r.uniform(.034,.055)
        height=10.89 if not j else r.uniform(8.04,10.976)
        flare=r.uniform(.25,1.353)
        def axis(z):
            t=z/height
            m=flare*(.69*t+.31*t*t)
            return x+m*cos(theta),y+m*sin(theta),z
        hue=r.choice(("culm","bamboo","culm","culm_dark"))
        rings=[-.89,2.91,5.721,7.927,height]
        def width(h):
            return radius*(1.-.856*h/height)
        for lo,hi in zip(rings,rings[1:]):
            p.tube(axis(lo-.023),axis(hi),width(lo),hue,7 if detailed else 5,end=width(hi))
        if detailed:
            h=r.uniform(.112,.344)
            while h<height*.665:
                p.tube(axis(h),axis(h+.018),width(h)+.0045,"joint_culm",7)
                h+=r.uniform(.397,.513)
        n=10 if detailed else 7
        for k in range(n):
            angle=k*2.399+az+r.uniform(-.46,.54)
            f=k/(n-1.)
            h=height*(.521+.44*f)
            v=axis(h)
            length=(1.32-f**4*.47)*r.uniform(.72,1.15)
            x1,y1,z1=v
            u,w=length*cos(angle),length*sin(angle)
            dz=.728-.351*f
            tip=(x1+u,y1+w,z1+dz)
            knee=(x1+.566*u,y1+.566*w,z1+dz*.802)
            if detailed:
                p.tube(v,knee,.018,hue,5,end=.011)
                p.tube(knee,tip,.011,hue,4,end=.005)
            else:p.tube(v,tip,.018,hue,4,end=.006)
            palette=4 if warm or (f>.53 and r.random()<.7) else r.choice((0,1,1,4))
            shade=min(4,round(.669+f*1.754+r.uniform(-.57,.6)))
            tone=f"leaf{palette}_{shade}"
            # Sparse internal leaf masses at the branch ends. They do
            # not run down the stems or close the view at eye level.
            p.oval(*tip,.691,.647,.381 if detailed else .493,tone,5,3,r,1.132)
            nside=5 if detailed else 3
            for l in range(nside):
                t=(l+.4)/nside
                b=(knee[0]+(tip[0]-knee[0])*t,knee[1]+(tip[1]-knee[1])*t,knee[2]+dz*.21*t)
                v=angle+(-1 if l%2 else 1)*r.uniform(.818,1.41)
                w=r.uniform(.257,.563)
                end=(b[0]+w*cos(v),b[1]+w*sin(v),b[2]+r.uniform(-.248,.349))
                if detailed:p.tube(b,end,.008,hue,3,end=.003)
                fall=r.uniform(.006,.227)
                for m in range(6 if detailed else 4):
                    th=v+(m-2.38)*.671+r.uniform(-.211,.248)
                    bright=max(0,min(4,shade+r.choice((-1,0,0,1,1))))
                    blade(p,end,th,r.uniform(.263,.543),fall+r.uniform(-.076,.092),
                          f"leaf{palette}_{bright}")


def under(p,r,warm):
    # Slender shoots spread from a small stool. Leave gaps through
    # the base and show the arching tips against the brighter leaves.
    for j in range(9):
        a=j*2.399+r.uniform(-.152,.112)
        t=j/8.
        length=r.uniform(.19,.523)+.831*t
        h=2.42-.761*t+r.uniform(-.119,.151)
        tone=r.choice((0,2,2,4,7) if warm else (0,2,2,1))
        def pos(u):
            d=.13+length*(.53*u+.47*u*u)
            return d*cos(a),d*sin(a),h*u
        p.tube((.067*cos(a),.067*sin(a),-.54),pos(.466),.026,"trunk_brown",5,end=.017)
        p.tube(pos(.466),pos(.848),.017,"trunk_olive",4,end=.009)
        p.tube(pos(.848),pos(1.),.009,"trunk_olive",4,end=.005)
        for k in range(6):
            u=.415+.111*k
            x,y,z=pos(u)
            b=a+(-1 if k%2 else 1)*r.uniform(.6,1.65)
            d=r.uniform(.363,.603)
            v=r.uniform(.069,.344)
            tip=x+d*cos(b),y+d*sin(b),z+v
            p.tube((x,y,z),tip,.01,"trunk_brown",3,end=.004)
            p.oval(x+.57*d*cos(b),y+.57*d*sin(b),z+.423*v,
                   .331,.292,.232,f"leaf{tone}_0",5,3,r,.929)
            for i in range(9):
                g=(i+1)/9.
                m=b+r.uniform(.563,1.471)*(-1 if i%2 else 1)
                node=(x+d*cos(b)*g,y+d*sin(b)*g,z+g*v)
                seed=r.choice((0,0,1,1,1,2))+(1 if k==5 else 0)
                blade(p,node,m,r.uniform(.193,.343),r.uniform(-.183,.128),f"leaf{tone}_{seed}")
                blade(p,node,m+.351,r.uniform(.163,.314),r.uniform(-.163,.176),f"leaf{tone}_{seed}")


def bark(p,high=False):
    tint={MAT["whitewash"]:MAT["trunk_grey"],MAT["trunk_lime"]:MAT["trunk_brown"]}
    if high:
        tint.update({MAT["whitewash"]:MAT["trunk_chalk"],MAT["trunk_lime"]:MAT["trunk_ash"],
                     MAT["trunk_grey"]:MAT["trunk_lime"],MAT["trunk_ash"]:MAT["trunk_chalk"],
                     MAT["trunk_brown"]:MAT["trunk_chalk"]})
    p.materials[:]=[tint.get(t,t) for t in p.materials]


def sapling(c,key,name):
    p=c.part(key,name)
    seed=57201+("bramble","shade","spire","sparse","winter","lean",
               "ash","green","brown","jade","straw","brake").index(name)
    rng=Random(seed)
    if name in ("jade","straw","brake"):brake(p,rng,name)
    elif name in ("bramble","shade"):under(p,rng,name=="bramble")
    elif name in ("spire","sparse"):
        screen(p,seed,name=="sparse")
        p.vertices[:]=[(x*(.778 if z<3.2 else 1.518),
                        y*(.778 if z<3.2 else 1.57),z) for x,y,z in p.vertices]
        bark(p,True)
    elif name in ("lean","winter"):
        bare(p,seed,True)
        k=.55 if name=="lean" else .98
        p.vertices[:]=[(x*k+.054*max(0.,z),y*k,z) for x,y,z in p.vertices]
        bark(p)
    else:
        palette=dict(ash=4,green=2,brown=7)[name]
        broadleaf(p,rng,palette,name=="ash",True,True)
        # Avoid whitewash in the inner forest. Keep the remaining russet
        # leaves in scattered patches inside a darker green canopy.
        bark(p)
        tint={MAT[f"leaf{palette}_{i}"]:MAT[f"leaf2_{max(0,i-1)}"] for i in range(5)}
        p.materials[:]=[tint.get(t,t) if j%11<8 else t for j,t in enumerate(p.materials)]
    p.vertices[:]=[(x,y,z-.45 if z<-.2 else z) for x,y,z in p.vertices]
    return p,float(np.max(np.asarray(p.vertices)[:,2]))


def build(c,s):
    k=c.group(a.KEY,"竹山 · 北径乔木与竹丛","veg","VR 2-17 B / 3-13 F / 3-11 L / 3-05 L",
              (-558.417,128.837),"Forest extent estimated, mixed late-season illustration")
    models={}
    for family,x,y,h,angle in wood_stands.specimens():
        if family not in models:models[family]=sapling(c,k,family)
        p,height=models[family]
        scale=h/height
        z=s.z(x,y)
        c.instance(p,x,y,z,angle,scale)
        radius={"jade":.927,"straw":.927,"brake":.927,
                "bramble":.816,"shade":.816,"lean":.119,"winter":.164,
                "spire":.248,"sparse":.213}.get(family,.239)
        c.obstacle(k,x,y,radius*scale*2.,radius*scale*2.,z-.27,min(h+.27,3.918),angle)
