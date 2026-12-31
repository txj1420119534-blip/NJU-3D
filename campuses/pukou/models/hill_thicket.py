"""The western Bamboo Hill plantings, rooted on the actual bank meshes.

Keep the leaf blades, separate sprays, node spacing and stem sizes under
direct control. The outer, fine-leaved margin and background have different
costs. No cutout texture or camera-facing plane is needed.
"""
from math import sin,cos,tau
from random import Random

import numpy as np

import dining as d
import glade as g
import woodland
from ball_grove import bare
from materials import MAT


def blade(p,root,a,length,rise,drop,color):
    x,y,z=root
    u,v=length*cos(a),length*sin(a)
    # Fold about the midrib with the widest part behind the midpoint.
    left=(x+.407*u-.068*v,y+.407*v+.068*u,z+.486*rise-.093*drop)
    right=(x+.403*u+.081*v,y+.403*v-.081*u,z+.486*rise-.17*drop)
    back=(x+.412*u,y+.412*v,z+.548*rise-.12*drop+.026*length)
    tip=(x+u,y+v,z+rise-drop)
    p.add([root,right,tip,left,back],[(j,(j+1)%4,4) for j in range(4)],color)


def spray(p,r,start,hue,az,reach,up,warm,detail):
    x,y,z=start
    u,v=cos(az)*reach,sin(az)*reach
    def at(t):
        return x+t*u,y+t*v,z+up*t+.883*reach*t*(1.-t)
    total=6 if detail else 4
    p.tube(start,at(.494),.018,hue,5,end=.009)
    p.tube(at(.494),at(1.),.011,hue,4,end=.005)
    for k in range(total):
        t=(k+1)/total
        # Stem to leaf tuft. Successive lateral sprays alternate sides.
        a=az+(-1 if k%2 else 1)*r.uniform(.779,1.46)*(1.-.68*t**3)
        w=reach*r.uniform(.34,.529)*(1.05-.35*t)
        bx,by,bz=at(t)
        pos=(bx+w*cos(a),by+w*sin(a),bz+r.uniform(-.185,.19))
        p.tube(at(t),pos,.007,hue,4,end=.0031)
        group=r.choice((0,4,4,1) if warm else (2,0,0,1))
        base=r.randint(1,3)
        target=8 if detail else 6
        vertical=r.uniform(-.12,.116)
        for j in range(target):
            offset=(j-(target-1.)*.5)/target
            angle=a+2.928*offset+r.uniform(-.174,.17)
            length=r.uniform(.273,.517)*(1.-.648*abs(offset))
            tone=max(0,min(4,base+r.choice((-1,0,0,0,1))))
            blade(p,pos,angle,length,vertical+r.uniform(.037,.218),r.uniform(.121,.296),
                  f"leaf{group}_{tone}")


def stem(p,r,x,y,az,h,radius,hue,kind):
    lean=r.uniform(.28,1.352)
    def pole(z):
        t=z/h
        shift=lean*(.72*t+.28*t*t)
        return x+shift*cos(az),y+shift*sin(az),z
    def width(z):
        return radius*(1.-.875*(max(0.,z)/h)**1.74)
    # Weathered stem. Show the rim and a narrow darker groove on large nodes.
    z=-.876
    rings=[]
    height=r.uniform(.17,.38)
    while height<h-.18:
        rings.append(height)
        height+=r.uniform(.323,.52)
    for t in rings+[h]:
        mat=hue
        if t<2.75 and kind in ("jade","old"):mat=r.choice(("bamboo","culm","culm"))
        p.tube(pole(z-.009),pole(t),width(z),mat,8,end=width(t))
        if t<=6.7:
            p.tube(pole(t-.018),pole(t+.009),width(t)+.0057,"joint_culm",8)
            if t<3.85:p.tube(pole(t+.009),pole(t+.019),width(t)+.003,"culm_dark",7)
        z=t
    return pole,rings


def tuft(p,r,kind):
    low=kind in ("gold","hedge")
    old=kind in ("ash","old")
    for i in range(8 if low else 5):
        a=i*2.4+r.uniform(-.268,.254)
        lateral=0 if not i else r.uniform(.177,.379) if low else r.uniform(.292,.582)
        x,y=lateral*cos(a),lateral*sin(a)
        angle=a+r.uniform(-1.132,1.235)
        height=r.uniform(3.39,4.847) if low else r.uniform(8.62,11.986)
        radius=r.uniform(.013,.021) if low else r.uniform(.035,.059)
        hue=(r.choice(("lemon","bamboo","honey")) if kind=="gold" else
             r.choice(("culm","culm_ash","culm_ash")) if old else
             r.choice(("culm_dark","culm","culm","bamboo")))
        pole,marks=stem(p,r,x,y,angle,height,radius,hue,kind)
        bottom=(r.uniform(.259,.413) if low else
                r.uniform(.249,.531) if i%3 else r.uniform(.491,.672))
        count=8 if low else 12
        for j,index in enumerate(np.linspace(len(marks)*bottom,len(marks)-1,count,dtype=int)):
            z=marks[index]
            az=j*2.3984+a+r.uniform(-.271,.265)
            part=(j+.1)/count
            reach=r.uniform(.92,1.54)*(.782 if low else 1.)*(1.-.36*part**3)
            spray(p,r,pole(z),hue,az,reach,r.uniform(.225,.839),
                  kind in ("gold","jade") or (part>.81 and kind!="cold"),not low)
        if not low:
            for j in range(r.randint(3,8)):
                z=marks[r.randrange(1,9)]
                az=2.4*j+a
                # Short cut side shoots, only a few keep green leaves.
                v=pole(z)
                length=r.uniform(.153,.369)
                w=(v[0]+length*cos(az),v[1]+length*sin(az),z+length*.85)
                p.tube(v,w,.012,"joint_culm",5,end=.005)
                if j%3:continue
                for b in range(5):
                    blade(p,w,az+(b-2)*.663,r.uniform(.14,.311),.075,.114,"leaf0_3")


def flower(p,seed):
    """A mass of open pink flowers and buds along the newest twigs."""
    from court_tree import blend
    from forms import Part

    r=Random(seed)
    class Plum(Part):
        def tube(self,a,b,radius,mat,n=8,end=None):
            super().tube(a,b,radius,mat,n,end)
            if n>4 or min(a[2],b[2])<2.741:return
            for j in range(7):
                x,y,z=blend(a,b,(j+.493)/7.)
                t=j*2.4+r.uniform(-.43,.43)
                dx,dy=.05*cos(t),.05*sin(t)
                reach=r.uniform(.042,.111)
                hue=r.choice(("bud_deep","bud_sun","bud_warm"))
                self.oval(x+dx,y+dy,z,reach,reach*.87,reach*.81,hue,4,2)
                if j==2:
                    self.oval(x+2*dx,y+2*dy,z+.009,.033,.034,.038,"bud_core",4,2)

    tree=Plum(p.group,p.name,0)
    bare(tree,seed,True)
    p.vertices[:]=[(x*1.477+.099*z,y*1.38,z) for x,y,z in tree.vertices]
    p.faces[:]=tree.faces
    p.materials[:]=tree.materials


def middle(p,r,warm):
    """Finer, irregular edges even in the second row behind the main culms."""
    for j in range(5):
        a=j*2.4+r.uniform(-.278,.229)
        x,y=(.519*cos(a),.519*sin(a)) if j else (0.,0.)
        lean=r.uniform(.341,1.236)
        radius=r.uniform(.029,.051)
        lower=j in (1,4)
        height=r.uniform(4.414,7.969) if lower else r.uniform(9.174,11.993)
        mat=r.choice(("culm","culm_dark","bamboo","culm_ash"))
        def at(h):
            t=h/height
            d=lean*(.817*t+.183*t*t)
            return x+d*cos(a),y+d*sin(a),h
        for k in range(3):
            v=height*k/3.
            end=at(v+height/3.)
            p.tube(at(v-(.012 if k else .86)),end,radius*(1.-.283*k),
                   mat,6,end=radius*(1.-.283*(k+1)))
        # Thin fan of leaves on each lateral, no opaque filled canopy.
        start=r.uniform(.67,1.437) if lower else r.uniform(2.143,4.667)
        for k in range(10):
            az=a+2.387*k+r.uniform(-.26,.289)
            v=at(start+(height-start)*k/10.)
            u,w,z=v
            width=r.uniform(.81,1.631)*(1.-.21*(k/9.)**4)
            rise=r.uniform(.316,.869)
            def twig(f):
                return (u+f*width*cos(az),w+f*width*sin(az),z+rise*f)
            p.tube(v,twig(1.),.015,mat,4,end=.007)
            group=r.choice((0,1,1,4,4) if warm else (0,2,1,0,2))
            tint=r.choice((0,1,2) if lower else (1,2,3))
            for q in range(4):
                b=twig(.347+q*.215)
                angle=az+(-1 if q%2 else 1)*r.uniform(.82,1.524)
                length=r.uniform(.29,.54)
                pos=(b[0]+length*cos(angle),b[1]+length*sin(angle),b[2]+r.uniform(-.218,.128))
                p.tube(b,pos,.007,mat,3,end=.002)
                fall=r.uniform(.075,.256)
                for n in range(7):
                    h=angle+(n-3)*.716+r.uniform(-.233,.233)
                    i=max(0,tint+r.choice((-1,0,0,1,1)))
                    woodland.blade(p,pos,h,r.uniform(.287,.554),fall+r.uniform(-.122,.081),
                                   f"leaf{group}_{i}")


def scrub(p,r):
    """Pale, many-stemmed shrub with an open centre at the bend."""
    for i in range(16):
        a=i*2.399
        d=r.uniform(.9,2.33)
        h=r.uniform(2.941,4.165)+.628*(2.28-d)
        tone=r.choice(("trunk_grey","trunk_brown","trunk_olive"))
        def bend(t):
            b=a+.164*sin(3.32*t)
            reach=.139+d*(.469*t+.531*t*t)
            return reach*cos(b),reach*sin(b),t*h
        for j in range(8):
            u=1.-.119*j
            k=j*.125
            p.tube(bend(k-.01 if j else -.153),bend(k+.125),.029*u,tone,5,end=.028*(u-.119))
            if j<2:continue
            for side in (-1.,1.):
                angle=a+side*r.uniform(.584,1.121)
                x,y,z=bend(k+r.uniform(.018,.101))
                dx=r.uniform(.316,.871)
                tx,ty,tz=(x+dx*cos(angle),y+dx*sin(angle),z+r.uniform(.294,.828))
                p.tube((x,y,z),(tx,ty,tz),.013*u,"trunk_ash",4,end=.004)
                for l in range(5):
                    t=(l+1.)/5.
                    b=angle+(-1 if l%2 else 1)*r.uniform(.614,1.393)
                    base=(x*(1.-t)+tx*t,y*(1.-t)+ty*t,z*(1.-t)+tz*t)
                    cx,cy,cz=base
                    w=r.uniform(.101,.334)
                    tip=(cx+w*cos(b),cy+w*sin(b),cz+r.uniform(.134,.459))
                    p.tube(base,tip,.006,"trunk_brown",3,end=.0026)
                    if r.random()<.19:
                        blade(p,tip,b,.114,.057,.12,"leaf2_1")


def botanical(c,key,kind):
    p=c.part(key,kind)
    seed=66121+("jade","old","ash","cold","deep","screen","fern","frost",
                "gold","hedge","young","plum","lean","winter","spire","scrub",
                "sunlit","inclined","upright").index(kind)
    r=Random(seed)
    if kind in ("jade","old","ash","cold","gold","hedge"):
        tuft(p,r,kind)
        if kind in ("gold","hedge"):
            # The edge screen is trimmed, especially near torso height.
            # Limit the horizontal envelope at 1 m nominal scale.
            a=np.array(p.vertices)
            a[:,:2]*=1.228/np.hypot(*a[:,:2].T).max()
            p.vertices[:]=list(map(tuple,a))
    elif kind in ("sunlit","inclined"):
        # At the road edge the culms reach out, toward the light,
        # strongest at the southern end. Preserve their rooted feet.
        tuft(p,r,"jade" if kind=="sunlit" else "ash")
        lean=.347 if kind=="sunlit" else .284
        p.vertices[:]=[(x+lean*max(0.,z)*(1.-.019*z),y,z) for x,y,z in p.vertices]
    elif kind=="upright":
        middle(p,r,False)
        p.vertices[:]=[(.479*x,.479*y,z) for x,y,z in p.vertices]
    elif kind in ("deep","screen"):
        middle(p,r,kind=="screen")
    elif kind in ("fern","frost"):
        woodland.under(p,r,kind=="frost")
    elif kind=="spire":
        woodland.screen(p,seed,True)
        woodland.bark(p)
        # A few small yellow leaves remain on the long branches.
        tint={MAT[n]:MAT['leaf4_2'] for n in ('leaf7_2','leaf5_1','leaf5_2','leaf3_1')}
        p.materials[:]=[tint.get(t,t) for t in p.materials]
        p.vertices[:]=[(x*1.419,y*1.483,z) for x,y,z in p.vertices]
    elif kind=="scrub":
        scrub(p,r)
    elif kind=="plum":
        flower(p,seed)
    else:
        bare(p,seed,kind!="winter")
        if kind!="winter":
            k=1.361 if kind=="lean" else 1.521
            p.vertices[:]=[(x*k+(.118 if kind=="lean" else 0.)*z,
                            y*k,z) for x,y,z in p.vertices]
    if kind in ("screen","deep","upright","fern","frost","young","winter","lean","spire","plum"):
        p.vertices[:]=[(x,y,z-.457 if z<-.2 else z) for x,y,z in p.vertices]
    return p,max(float(z) for x,y,z in p.vertices)


def build(c,s):
    grade=g.Grade(s)
    trees=c.group(g.YARD,"公寓东路 · 冬枝、花树与行道树","veg","VR 2-11 / 2-12 / 3-10",
                  d.world(71.4,44.),"image period, estimated")
    canes=c.group(g.WOOD,"竹山西坡 · 竹林与灌丛","veg","VR 2-11 / 2-12 / 3-10 / 2-17",
                  d.world(86.35,49.71),"estimated stand limits and density")
    data=[(k,x,y,h,a,.19 if k in ("spire","winter") else .111)
          for k,x,y,h,a in g.TREES]
    data+=g.stands()
    tags={}
    for j,(k,x,y,h,a,radius) in enumerate(data):
        group=trees if j<len(g.TREES) else canes
        if k not in tags:tags[k]=botanical(c,group,k)
        p,height=tags[k]
        u,v,z=d.world(x,y,grade(x,y))
        scale=h/height
        c.instance(p,u,v,z,a+d.ANGLE,scale)
        size=radius*(2.11 if group==trees else 1.899)
        c.obstacle(group,u,v,size,size,z-.28,min(3.682,h+.26),a+d.ANGLE)
