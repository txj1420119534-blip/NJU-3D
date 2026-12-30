"""Intermediate crown, about 17k evaluated triangles per tree.

Reuse the same tapered trunk and folded leaf components as the avenue.
Branch heights and sizes are photographic estimates. Relocatable in XY.
"""
from math import sin,cos,tau,sqrt
from arbor import bole,spray,direction,add


def tree(p,r,shade,round_leaf=True):
    origin=(0.,0.,0.)
    lean=(r.uniform(-.26,.347),r.uniform(-.331,.315),0.)
    trunk=r.uniform(.178,.241)
    neck=r.uniform(2.348,2.991)
    wash=add(origin,lean,.988/neck)[:2]+(.988,)
    fork=(*lean[:2],neck)
    top=add(fork,direction(r.uniform(0,tau),.985),4.097)
    # A single loft from the lime wash up through the swelling at the
    # fork. Butt-jointed tubes open a visible wedge at the change of axis.
    ring=bole(p,wash,trunk)
    n=len(ring)
    faces=[]
    for (x,y,z),rad in [
        ((*lean[:2],neck-.187),trunk*.892),(fork,trunk*.957),
        (tuple(x+.079*(y-x) for x,y in zip(fork,top)),trunk*.821),(top,.044)
    ]:
        k=len(ring)
        ring.extend((x+rad*cos(tau*i/n),y+rad*sin(tau*i/n),z) for i in range(n))
        for i in range(n):
            j=(i+1)%n
            faces.append((k+i-n,k+j-n,k+j,k+i))
    faces.append(tuple(range(k,k+n)))
    p.add(ring,faces,"bark")
    # Long primary limbs. Each rises to several leaf-bearing sprays.
    for j in range(9):
        a=j*2.399+r.uniform(-.32,.21)
        k=j/8.
        f=k*.902+.008
        root=tuple(x+(y-x)*f for x,y in zip(fork,top))
        reach=r.uniform(2.931,3.713)*sqrt(1.-k*.842)
        end=add(root,direction(a,r.uniform(.478,.628)),reach)
        bend=add(root,direction(a+.256,.722),reach*.582)
        p.tube(root,bend,(.549-.26*k)*trunk,"bark",7,end=.078-.039*k)
        p.tube(bend,end,.081-.036*k,"bark",6,end=.035)
        dark=1 if k<.6 else 2
        p.oval(*end,1.236,1.184,1.388,f"leaf{shade}_{dark}",7,4,r,.641)
        for i in range(7):
            b=a+i*2.4+r.uniform(-.21,.26)
            radius=r.uniform(.95,1.54)
            tip=add(end,direction(b,(i+.58)/4.32-.692),radius)
            p.tube(end,tip,.034,"bark",5,end=.012)
            level=max(0,min(4,round((tip[2]-3.421)*.683+r.uniform(-.32,.559))))
            p.oval(*tip,.603,.639,.674,f"leaf{shade}_{level}",6,3,r,.784)
            for m in range(3):
                d=b+2.094*m+r.uniform(-.272,.286)
                twig=add(tip,direction(d,r.uniform(-.663,.928)),r.uniform(.381,.531))
                tint=max(0,min(4,level+r.choice((-1,0,0,1))))
                if m%2==0:p.oval(*twig,.331,.393,.415,f"leaf{shade}_{tint}",5,3,r,.814)
                for n in range(5):
                    az=d+n*2.399
                    leaf=add(twig,direction(az,(n+.51)/2.5-1.),r.uniform(.238,.383))
                    spray(p,r,leaf,az,tint,shade,r.uniform(.141,.258))
    if not round_leaf:
        p.vertices[:]=[(x*.853,y*.853,z*1.143) for x,y,z in p.vertices]


def screen(p,r,shade):
    """Cluster of thin straight stems with a continuous, clipped lower edge."""
    for j in range(9):
        bearing=j*2.4
        root=(*direction(bearing,0.)[:2],-.258)
        d=.222+.469*j/8
        root=root[0]*d,root[1]*d,root[2]
        h=r.uniform(5.12,6.042)
        x,y,z=root
        tip=(x+r.uniform(-.362,.339),y+r.uniform(-.341,.411),h)
        thick=r.uniform(.033,.046)
        mat=r.choice(("culm","culm_dark","bark"))
        p.tube(root,tip,thick,mat,7,end=.014)
        def at(z):
            t=(z-root[2])/(tip[2]-root[2])
            return x+t*(tip[0]-x),y+t*(tip[1]-y),z
        z=.168
        while z<h*.48:
            p.tube(at(z),at(z+.022),thick+.003,"joint_culm",6)
            z+=r.uniform(.32,.448)
        for i in range(8):
            z=1.562+i*(h-1.69)/7.+r.uniform(-.188,.156)
            u=bearing+i*2.4
            a=at(z)
            b=add(a,direction(u,r.uniform(.14,.49)),r.uniform(.514,.781))
            p.tube(a,b,.018,mat,5,end=.009)
            light=max(0,min(4,int((z-1.271)*.53)+r.choice((0,0,1))))
            p.oval(*b,.425,.394,.548,f"leaf{shade}_{light}",7,4,r,.714)
            for k in range(14):
                angle=2.4*k+u
                leaf=add(b,direction(angle,(k+.5)/7.-1.),r.uniform(.356,.56))
                tint=max(0,min(4,light+r.choice((-1,0,0,0,1))))
                spray(p,r,leaf,angle,tint,shade,r.uniform(.215,.309))
