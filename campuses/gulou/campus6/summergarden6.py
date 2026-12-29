"""Additional planting and a worn patch in the summer alternative.

The W47 photograph constrains the silhouette and the position in the view.
The depth of the cedar and the extent of wear behind the camera are assumed.
"""
import numpy as np
from math import sin,cos,pi
from summerforms6 import Mesh,unit
from summerneedles6 import basis,UP


def radius(x,y):
    a=x+4.945-.176*(y+69.135)
    b=y+69.135
    edge=np.sqrt((a/2.38)**2+(b/2.059)**2)
    n=.053*np.sin(4.3*a+.43)*np.sin(3*b)+.029*np.cos(7.3*a-6*b)
    return edge+n


def trim(data,tag,index,rot,p):
    if not (-9.2<p[0]<-2.01 and -73.11<p[1]<-65.78):return index
    # One-off tiles around the trampled verge. Cull by the blade root in
    # world space, preserving the random sequence in the neighbouring tiles.
    _,v,t,m=data.meshes[index]
    count=len(v)//5
    w=v.reshape(count,5,3)
    c=(w[:,0]+w[:,1])*.5
    xy=c@rot.T+p
    r=radius(*xy[:,:2].T)
    if r.min()>1.158:return index
    rng=np.random.default_rng(1234+int(-83*p[0]-1097*p[1]))
    keep=(r-1.)*3.261+.5>rng.uniform(-.019,1.,count)
    if not keep.any():return None
    points=w[keep].copy()
    pts=points[:,:,2]
    pts[:]=pts[:,:1]+(pts-pts[:,:1])*np.clip(.43+2.*(r[keep,None]-.97),.36,1.)
    # Early grass tufts use the same three folded faces on each blade.
    faces=(np.arange(len(points))[:,None,None]*5+t[:3][None])
    return data.mesh(tag+'_roots',points.reshape(-1,3),faces.reshape(-1,3),
                     m.reshape(-1,3)[keep].reshape(-1),True)


def soil(data,height,centre):
    def floor(x,y):
        dx=np.abs(x-centre(y))
        return height(y)+.072+np.maximum(0.,dx-2.15)*(.00072+.0013*np.sin(x*2+y))
    g=Mesh(data,'summer_verge')
    x,y=np.meshgrid(np.linspace(-8.29,-2.484,79),np.linspace(-71.85,-66.26,74))
    r=radius(x,y)
    z=floor(x,y)+np.clip(.032*(1.092-r),-.018,.005)+.0017*np.sin(25.5*x)*np.cos(43.54*y)
    v=np.stack([x,y,z],axis=2)
    n=x.shape[1]
    a=(np.arange(x.shape[0]-1)[:,None]*n+np.arange(n-1)[None])
    t=np.stack([a,a+1,a+n+1,a,a+n+1,a+n],axis=2).reshape(-1,3)
    g.add(v,t,'8a775e/38')
    rng=np.random.default_rng(14051)
    # Eroded topsoil and small pieces of bark below the western pine.
    for _ in range(248):
        x,y=rng.uniform([-7.5,-71.4],[-2.48,-66.61])
        if radius(x,y)>1.03:continue
        z=floor(x,y)+.0045
        if rng.random()<.14:
            a=rng.uniform(0,2*pi)
            p=np.array([x,y,z])
            b=np.array([cos(a),sin(a),0.])*rng.uniform(.08,.164)
            g.tube([p,p+.45*b+UP*.004,p+b],[.0054,.0046,.0024],'625541',5)
        else:
            siz=rng.uniform(.0035,.017)
            g.ball((x,y,z),(siz,.726*siz,.38*siz),rng.choice(['604734','786144','524536','927961']),n=5,k=3)
    g.finish()


def larch(data,height):
    # Irregular drooping upper branches on the eastern margin. The exact
    # species is uncertain. No tree in the surveyed scene is removed.
    rng=np.random.default_rng(712835)
    brushes=[i for i,(k,*_) in enumerate(data.meshes) if k.startswith('pine_brush_')]
    g=Mesh(data,'summer_eastern_evergreen')
    x,y=13.495,-54.326
    base=float(height(y))-.463
    def origin(a):
        return np.array([x-.108*a+.081*cos(2*a),y+.035*a+.192*sin(1.256*a),base+a])
    u=np.linspace(0.,12.1,39)
    g.tube([origin(t) for t in u],.191-.0148*u,'534639/17',11)
    # The lowest branch overhangs the distant hedge. The uppermost leader
    # reaches the right edge under the foreground crown.
    serial=0
    for j in range(30):
        a=j*2.4+.33
        h=4.15+j*.234
        start=origin(h)
        d=np.array([cos(a),sin(a),0.])
        side=np.array([-d[1],d[0],0.])
        dest=start+d*rng.uniform(1.6,3.82)*(1.-max(0.,h-8.)*.168)
        dest+=UP*rng.uniform(-1.4,.61)
        if j in (12,17,20):
            dest=np.array({12:[9.536,-53.987,3.92],17:[8.712,-53.773,4.258],
                           20:[10.268,-54.321,5.846]}[j])
            d=unit(dest-start)
            side=unit(np.cross(UP,d))
        def limb(u):
            return start+(dest-start)*u+UP*(.465*sin(u*pi)-.41*u**7)+side*.073*sin(u*3*pi)
        u=np.linspace(0,1.,15)
        g.tube([limb(t) for t in u],.058*(1.-.954*u),'5d503b/17',7)
        for k in range(16):
            s=(k+.11+rng.uniform(.153,.844))/16.
            p=limb(s)
            tip=p+side*(-1)**k*rng.uniform(.2,.65)+d*rng.uniform(.057,.488)-UP*rng.uniform(.38,.932)
            b=p*.371+tip*.629+UP*rng.uniform(.081,.344)
            g.tube([p,b,tip],[.013,.0067,.0026],'5b4c35/17',5)
            for j1 in range(4):
                t=(j1+rng.uniform(.131,.892))*.25
                v=(p*(1-2*t)+b*(2*t)) if t<.5 else b*(2-2*t)+tip*(2*t-1)
                q=-UP+d*rng.uniform(-.4,.674)+side*rng.uniform(-.48,.731)
                rot=basis(q,rng.uniform(0.,2*pi))*rng.uniform(.51,.882)
                data.place('fern_%04d'%serial,int(rng.choice(brushes)),rot,v)
                serial+=1
    g.finish()
