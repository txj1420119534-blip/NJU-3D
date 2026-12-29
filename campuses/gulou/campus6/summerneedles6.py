"""Near- and far-field plant layers for the optional summer hypothesis.

Two irregular arborvitae or pine-like silhouettes are visible in W47. Only
the overall silhouette and scale are constrained. The branching and species
are illustrative. Small twigs and needles are solid camera-facing-independent
geometry. The far planting stays clear of the central steps.
"""
import math
import numpy as np
from summerforms6 import Mesh,unit,UP


def basis(z,roll):
    z=unit(z)
    x=unit(np.cross(z,UP if abs(z[2])<.98 else np.array([1.,0.,0.])))
    y=np.cross(z,x)
    return np.stack((x*math.cos(roll)+y*math.sin(roll),y*math.cos(roll)-x*math.sin(roll),z),axis=1)


def plume(data,rng,idx,full):
    # Spiral phyllotaxis about the shoot. Different silhouettes along both
    # axes and some interleaved receding tips help at oblique incidence.
    n=239 if full else 142
    count=np.arange(n)
    angle=count*2.399963+rng.normal(0,.067,n)
    bent=np.column_stack([np.cos(angle),np.sin(angle),np.zeros(n)])
    horiz=np.column_stack([-np.sin(angle),np.cos(angle),np.zeros(n)])
    t=(count+rng.random(n))/n
    q=rng.uniform(.51,1.22,n)*(1.042-.55*t)
    size=rng.uniform(.095,.219,n)*(.87+.16*np.sin(t*math.pi))
    base=np.column_stack([.051*t*t,.01*np.sin(t*1.62),t*.279])
    out=bent*(q*size)[:,None]
    up=UP*(size*(.38+.43*t+.135*rng.random(n)))[:,None]
    tip=base+out+up-.029*UP*(1.-t[:,None])
    middle=base+.537*(out+up)+UP*.009
    w=horiz*(rng.uniform(.00155,.00246,n)*(1.28 if not full else 1.))[:,None]
    p=np.stack([base-w*.51,base+w*.51,middle+w,tip,middle-w],axis=1)
    f=(count[:,None,None]*5+np.array([[0,1,2],[0,2,4],[4,2,3]])[None,:,:])
    mats=[data.material(tag+'/37') for tag in ['142218','182c1c','1a331e','1c3122','2a4524','3b4f27','3a3923']]
    material=rng.choice(mats,n,p=[.11,.264,.169,.15,.151,.121,.035])
    return data.mesh('pine_brush_%02d'%idx,p.reshape(-1,3),f.reshape(-1,3),np.repeat(material,3),True)


def pines(data,height,full):
    rng=np.random.default_rng(95214)
    # Sampling more individual needles must not move the parent branches.
    templates=[plume(data,np.random.default_rng(17295+i),i,full) for i in range(6)]
    g=Mesh(data,'summer_twin_pines')
    # Control points are local metre coordinates estimated from the W47
    # frustum. They refer to the crown, not the camera plane.
    forms=[
        (-6.70,-68.39,[(-5.06,-68.86,1.14),(-4.83,-68.16,1.21),(-4.98,-68.4,2.45),
            (-4.03,-68.98,2.71),(-3.16,-69.31,2.19),(-2.56,-68.44,2.74),
            (-2.41,-68.69,3.51),(-2.25,-68.17,3.11),(-3.95,-68.02,3.39),
            (-3.73,-67.29,3.43),(-2.71,-67.51,3.76)]),
        (5.83,-67.93,[(4.21,-67.43,2.43),(3.03,-66.39,2.49),(2.32,-67.21,2.731),
            (2.57,-67.16,3.02),(2.09,-67.2,3.32),(1.58,-67.51,3.89),
            (1.38,-67.22,4.54),(.86,-67.55,4.40),(2.77,-68.38,3.56),
            (3.27,-67.79,3.53),(3.82,-67.38,3.85),(3.75,-66.15,4.41),
            (4.81,-66.74,2.64),(2.4,-67.8,4.16),(3.19,-66.57,2.91),
            (1.71,-67.45,4.29),(3.1,-67.54,2.5)])]
    total=0
    for side,(x,y,ends) in enumerate(forms):
        z=float(height(y))-.178
        bark='43382d/17'
        def trunk(a):return np.array([x-.18*math.sin(.6*a),y+.044*a+.093*math.sin(1.4*a),z+a])
        t=np.linspace(0.,12.,29)
        g.tube([trunk(q) for q in t],.247-.0174*t,bark,12)
        # Several off-axis branches remain present past both edges.
        tips=list(ends)
        for i in range(14):
            a=i*2.4+.7
            span=1.73+1.13*rng.random()
            tips.append((x+span*math.cos(a),y+span*math.sin(a),z+6.79+i*.364))
        for j,b in enumerate(tips):
            dest=np.array(b,float)
            if j<len(ends):
                if side:dest[0]-=.163
                elif dest[0]>-3.12:dest[0]-=.375
            z0=dest[2]-z-rng.uniform(.376,1.42)
            origin=trunk(z0)
            v=dest-origin
            s=unit(np.cross(v,UP))
            def lead(t):
                return (origin+v*t+s*(.172*math.sin(4*t+j)*math.sin(math.pi*t))+
                       UP*(.225*math.sin(5.36*t)*math.sin(math.pi*t)))
            width=min(.088,.0138*np.linalg.norm(v)+.011)
            r=np.linspace(0.,1.,11)
            g.tube([lead(t) for t in r],width*(1.-.92*r),bark,9)
            count=10 if j<len(ends) else 6
            for k in range(count):
                a=(.21 if side else .32)+(.779 if side else .669)*(k+rng.uniform(.27,.91))/count
                link=lead(a)
                lr=(-1.)**k
                offset=(lr*s*rng.uniform(.21,.68)+unit(v)*rng.uniform(.136,.473)+
                        UP*rng.uniform(-.33,.293))
                bend=link+offset*.476+UP*rng.uniform(-.062,.045)
                end=link+offset
                g.tube([link,bend,end],[.017,.0091,.0034],'4b3a29/17',5)
                num=13 if side else 6
                if j>=len(ends):num=4
                for m in range(num):
                    loc=(m+rng.uniform(.18,.86))/num
                    a0=2.4*m+rng.uniform(-.33,.33)
                    start=bend+(end-bend)*loc if loc>.71 else link+(end-link)*loc
                    branch=unit(offset)+s*.596*math.cos(a0)+UP*(.446+math.sin(a0))
                    tip=start+branch*rng.uniform(.057,.148)
                    g.tube([start,tip],[.00442,.00141],'43362a/17',4)
                    rot=basis(branch,rng.uniform(0,6.28))*rng.uniform(.69,1.284 if side else 1.123)
                    data.place('pine_spray_%04d'%total,int(rng.choice(templates)),rot,tip)
                    total+=1
    g.finish()


def hedge(data,grade):
    rng=np.random.default_rng(41859)
    mats=[data.material(x+'/1') for x in ['12291c','1d331f','234822','355523','40602a','496423']]
    models=[]
    for i in range(4):
        n=5300
        az=rng.uniform(0,2*np.pi,n)
        h=rng.uniform(-.93,1,n)
        t=np.sqrt(1.-h*h)
        r=rng.uniform(.73,1.03,n)+.054*np.sin(az*5)+.034*np.sin(h*13+az)
        v=np.stack([t*np.cos(az),t*np.sin(az),h],axis=1)
        base=v*r[:,None]
        u=np.stack([-np.sin(az),np.cos(az),h*0.],1)
        stem=base+v*rng.uniform(.051,.098,n)[:,None]+UP*rng.uniform(-.031,.08,n)[:,None]
        middle=.5*(base+stem)+UP*.011
        span=u*rng.uniform(.021,.058,n)[:,None]
        p=np.stack([base,middle-span,middle+UP*.013,stem,middle+span],1)
        f=(np.arange(n)[:,None,None]*5+np.array([[0,1,2],[0,2,4],[2,1,3],[4,2,3]])[None])
        c=rng.choice(mats,n,p=[.18,.23,.24,.20,.10,.05])
        models.append(data.mesh('shrub_tips_%d'%i,p.reshape(-1,3),f.reshape(-1,3),np.repeat(c,4),True))
    g=Mesh(data,'summer_far_garden')
    serial=0
    for sgn in (-1,1):
        for gidx in range(2):
            for x0 in np.arange(3.21 if sgn<0 else 3.56,32.,1.53):
                x=sgn*(x0+rng.uniform(-.33,.33))
                y=-28.83+gidx*2.303+rng.uniform(-.64,.65)
                floor=grade.point(x,y)
                h=rng.uniform(1.36,2.33) if not gidx else rng.uniform(2.0,3.04)
                size=np.array([rng.uniform(1.217,1.84),rng.uniform(1.01,1.72),h])
                z=floor+.624*h
                root=np.array([x,y,z])
                angle=rng.uniform(-np.pi,np.pi)
                rot=np.array([[math.cos(angle),-math.sin(angle),0.],[math.sin(angle),math.cos(angle),0.],[0.,0.,1.]])
                data.place('lawn_hedge_%03d'%serial,int(rng.choice(models)),rot*size[None,:],root)
                g.ball(root,size*.782,'1c2f19/1')
                serial+=1
    g.finish()
