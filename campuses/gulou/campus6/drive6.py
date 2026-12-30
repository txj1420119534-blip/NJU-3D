"""Close-up kit for the 4K bicycle. Dimensions inside this module are mm.

Keep the original articulation at every frame centre. Replace four stationary
proxy pieces with a chain guided by the real axle line and the two original
rotations. The 100 additional link joints are editable in Blender. As with
the parent asset this is an imagined prop, not a survey of a specific bike.
"""
from pathlib import Path
import argparse,json,sys
from math import pi,tau,atan2
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig,sha
from profile6 import Skin,rgb

A=np.array([-535.,331.])
B=np.array([-94.,294.])
LINKS=100
PLANE=-63.
TEETH=(20,39)
OIL='52504c'
STEEL='b6b5a9'
SIDE='878887'
RUBBER='2f3435'
PIN='d8c6a6'
PIVOTS={1:[-535.,0,331.],2:[535.,0,331.],3:[-94.,0,294.]}


class Pathway:
    """Follow free tangents and circular wraps in the bicycle's XZ plane."""
    def __init__(self):
        distance=float(np.linalg.norm(B-A))
        u=(B-A)/distance
        up=np.array([-u[1],u[0]])
        def solve(p):
            rear,front=p*np.asarray(TEETH)/tau
            a=np.arcsin((front-rear)/distance)
            top=distance*np.cos(a)
            spans=np.array([top,(pi+2*a)*front,top,(pi-2*a)*rear])
            return rear,front,a,spans
        lo,hi=12.2,13.
        for _ in range(58):
            x=.5*(lo+hi)
            if solve(x)[-1].sum()>LINKS*x:lo=x
            else:hi=x
        self.pitch=x
        self.rear,self.front,a,self.spans=solve(x)
        self.length=float(self.spans.sum())
        if abs(self.length-LINKS*x)>1.e-8:raise ValueError('Closure')
        self.high=-np.sin(a)*u+np.cos(a)*up
        self.low=-np.sin(a)*u-np.cos(a)*up
        self.from_rear=atan2(self.high[1],self.high[0])
        self.from_front=atan2(self.low[1],self.low[0])
        self.phases=(self.from_rear,self.from_rear+self.spans[0]/self.front)
        self.edge=(B-A+(self.front-self.rear)*self.high)/self.spans[0]
        self.back=(A-B+(self.rear-self.front)*self.low)/self.spans[2]

    def at(self,s):
        u=s%self.length
        a,b,c,_=self.spans.cumsum()
        def circle(phi):return np.stack((np.cos(phi),np.sin(phi)),axis=-1)
        p=np.where((u<a)[...,None],A+self.high*self.rear+u[...,None]*self.edge,
           np.where((u<b)[...,None],B+self.front*circle(self.from_rear-(u-a)/self.front),
           np.where((u<c)[...,None],B+self.low*self.front+(u-b)[...,None]*self.back,
                                    A+self.rear*circle(self.from_front-(u-c)/self.rear))))
        return p

    def poses(self,poses,route):
        t=np.asarray(route['metres'])/.331
        # Joint 1 is the wheel, joint 3 the crank. Verify the selected
        # guide angles against both sets of evaluated 3D rotation matrices.
        base=poses[:,0,:,:3].astype(float)
        for k,theta in [(1,t),(3,t*20./39.)]:
            rot=base.transpose(0,2,1)@poses[:,k,:,:3]
            if np.max(abs(np.unwrap(np.arctan2(rot[:,0,2],rot[:,0,0]))-theta))>2.e-6:
                raise ValueError(('Gear ratio changed',k))
        s=t*self.rear
        p=self.at(s[:,None]+np.arange(LINKS)[None,:]*self.pitch)
        end=np.roll(p,-1,axis=1)
        diff=end-p
        chords=np.linalg.norm(diff,axis=2)
        q=diff/chords[:,:,None]
        # A single rigid plate bridges the two pins. The curved wrap
        # shortens its chord by less than 0.06 mm. Centre the difference.
        m=np.zeros((len(s),LINKS,3,4))
        m[:,:,0,0]=m[:,:,2,2]=q[:,:,0]
        m[:,:,1,1]=1.
        m[:,:,2,0]=q[:,:,1]
        m[:,:,0,2]=-q[:,:,1]
        m[:,:,1,3]=PLANE*.001
        m[:,:,[0,2],3]=.001*((p+end)*.5-q*self.pitch*.5)
        g=base[:,None,:,:]@m
        g[:,:,:,3]+=poses[:,None,0,:,3]
        h=g.astype('<f4').astype(float)
        next_pin=np.roll(h[:,:,:,3],-1,axis=1)
        gaps=np.linalg.norm((next_pin-h[:,:,:,3])*1000-self.pitch*h[:,:,:,0],axis=2)
        largest=float(gaps.max())
        if largest>.12:raise ValueError(('Pin error mm',largest))
        cosine=(np.sum(h[1:,:,:,:3]*h[:-1,:,:,:3],axis=(2,3))-1.)*.5
        biggest=float(np.arccos(cosine.clip(-1,1)).max())
        if biggest>.7:raise ValueError('Joint rotation too fast')
        self.stats=dict(pitch_mm=self.pitch,loop_mm=self.length,axle_separation_mm=float(np.linalg.norm(B-A)),
                        pin_gap_max_mm=largest,rotation_max_rad=biggest,frames=len(s),links=LINKS,
                        radii_mm=[self.rear,self.front],gear_teeth=list(TEETH),travel_mm=float(s[-1]))
        return g


def spindle(g,x,z,y1,y2,r,col,n=14):
    u=tau*np.arange(n)/n
    q=np.stack((x+r*np.cos(u),np.full(n,y1),z+r*np.sin(u)),axis=-1)
    r=q+[0,y2-y1,0]
    g.patch(np.stack((np.tile([x,y1,z],(n,1)),q,r,np.tile([x,y2,z],(n,1)))),col,True)


def plate(g,x1,x2,y1,y2,r,col):
    # Rounded cheek covering a pair of rivets.
    a=np.linspace(-pi*.5,pi*.5,7)
    x=np.r_[x2+r*np.cos(a),x1-r*np.cos(a)]
    z=np.r_[r*np.sin(a),-r*np.sin(a)]
    row=np.stack((x,np.full_like(x,y1),z),axis=1)
    end=row+[0,y2-y1,0]
    g.patch(np.stack((np.tile([.5*(x1+x2),y1,0.],(len(x),1)),
                      row,end,np.tile([.5*(x1+x2),y2,0.],(len(x),1)))),col,True)


def link(path,inner):
    g=Skin()
    for sign in [-1,1]:
        w=2.34 if inner else 3.42
        y=sign*w
        plate(g,0,path.pitch,y-.438,y+.438,3.76,SIDE if inner else 'b6b4a7')
    spindle(g,0,0,-1.89,1.89,3.21,OIL,10)
    spindle(g,0,0,-4.54,4.54,1.89,PIN,10)
    spindle(g,0,0,-4.78,-4.50,1.14,'64615a',8)
    return g.result()


def ring(g,x,z,inner,outer,y0,y1,a,col):
    pts=[]
    for r,y in [(inner,y0),(outer,y0),(outer,y1),(inner,y1),(inner,y0)]:
        pts.append(np.stack((x+np.cos(a)*r,np.full_like(a,y),z+np.sin(a)*r),-1))
    g.patch(np.array(pts),col,True)


def gear(path,k):
    g=Skin()
    rear=k==0
    x,z=A if rear else B
    teeth=TEETH[k]
    r=path.rear if rear else path.front
    t=np.arange(teeth*10)*tau/(teeth*10)
    a=t+path.phases[k]
    sizes=r+np.tile([-3.43,-3.27,-1.83,1.81,3.,3.24,3.,1.81,-1.83,-3.27],teeth)
    hole=12.4 if rear else r-13.1
    ring(g,x,z,hole,sizes,PLANE-1.24,PLANE+1.24,a,'8c887e')
    ring(g,x,z,hole-.76,hole+1.27,PLANE-2.1,PLANE+2.1,a,STEEL)
    if rear:
        ring(g,x,z,8.2,17.2,-66.,-45.,a,'726c64')
        ring(g,x,z,20.,21.31,-65.,-64.,a,STEEL)
    else:
        for j in range(10):
            u=tau*j/10+.0524
            spindle(g,x+70.1*np.cos(u),z+70.1*np.sin(u),-65.,-64.,2.36,OIL,10)
        ring(g,x,z,70.4,74.3,-70.,-68.3,a,STEEL)
        ring(g,x,z,73.4,75.,-70.8,-68.8,a,'85827f')
    return g.result()


def filter_frame(v,t,c):
    matrix=csr_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),(len(v),len(v)))
    _,comp=connected_components(matrix,directed=False)
    ids=comp[t[:,0]]
    omit=[]
    for idx in np.unique(ids):
        tr=t[ids==idx]
        if len(tr) not in (432,288,16):continue
        p=v[tr].reshape(-1,3)*1000.
        if -80<p[:,1].mean()<-42 and p[:,2].mean()<440 and p[:,0].mean()<40:
            omit.append((idx,len(tr)))
    if sorted(j for i,j in omit)!=[16,16,288,432]:raise ValueError('Changed proxy layout')
    keep=~np.isin(ids,[i for i,j in omit])
    index,remap=np.unique(t[keep],return_inverse=True)
    return v[index],remap.reshape(-1,3),c[keep]


def caps():
    # Tail reflector clipped into the helmet lip. A very small reflective
    # bead keeps the rear silhouette readable against the bright tree tops.
    g=Skin()
    g.oval((-142.,0,149.),(5.2,30.2,10.5),'363f41',n=26)
    g.oval((-145.,0,149.),(3.32,25.4,7.8),'97392c',n=22)
    for s in (-1,1):
        g.line([[-148.21,0,147.],[-147.81,s*10,147.7],[-146.52,s*20.5,150.6]],
               [1.76,2.2,1.39],'f17748',10)
        u=np.linspace(.0,.845,19)
        p=np.stack((-8.-136.94*np.cos(u),s*102.9*np.sin(u),139.-9.38*np.cos(u)),axis=1)
        g.line(p,1.41,'cdb995',7)
    return g.result()


def backpack():
    g=Skin()
    # Open front pocket zip, external keeper and two loops of cord.
    for s in [-1,1]:
        g.line([[-230.,s*111.,172.],[-231.,s*116.,204.],[-230.,s*114.,260.],
                [-227.,s*98.,278.],[-237.,s*68.,279.],[-239.,s*38.,280.],[-240.,0.,280.]],
               2.76,'4e5555',9)
        g.line([[-171.,s*83.,465.],[-206.,s*65.,442.],[-220.,s*49.,422.],
                [-225.,s*33.,416.]],2.04,'5e6062',8)
        for j in range(4):
            g.line([[-235.5,s*(5+4*j),397.8],[-235.5,s*(7+4*j),397.8]],.51,'f8dcc1',6)
            g.line([[-235.5,s*(5+4*j),384.7],[-235.5,s*(7+4*j),384.7]],.51,'f8dcc1',6)
    # Cloth binding and stitched arc rest on the pocket panel.
    g.line([[-239.,-99.,264.],[-246.,-80.,270.],[-248.,-51.,270.],[-248.,-4.,269.],
            [-247.,53.,268.],[-245.,85.,267.],[-239.,100.,261.]],2.7,'1c2327',11)
    g.oval((-248.,72.,265.),(5.1,7.6,6.2),'b7aba1',n=14)
    g.line([[-252.,72.,266.],[-256.,79.,249.],[-256.,73.,235.],[-255.,65.,247.],[-252.,72.,266.]],
           1.67,'c78149',9)
    # Ridges of a small enamel leaf pin. A stem joins the individual lobes.
    def coord(x,y,z):return np.array([-247.+x,-52.+y,225.+z])
    g.oval(tuple(coord(0,0,1)),(3.1,17.3,17.3),'ccaa62',n=24)
    g.oval(tuple(coord(-1.,0,1)),(3.02,15.55,15.43),'314941',n=24)
    g.line([coord(-4.,-3.,-9.),coord(-4.,0.,0.),coord(-4.,3.,10.)],.92,'eac57c',7)
    for i,(y,z) in enumerate([(-9,6),(3,11),(10,6),(9,-1),(-10,-2)]):
        g.line([coord(-4.,0,-.4),coord(-4.4,y*.7,z*.7),coord(-4.,y,z)],
               [1.75,2.98,.55],['ebad52','f6cd78'][i%2],9)
    for j in [0,1]:
        x,y,z=-178.,-138.,329.+j*6
        a=np.linspace(0,tau,26)
        g.line(np.array([x+22.4*np.cos(a),y+22.4*np.sin(a),np.full_like(a,z)]).T,
               1.65,'b4b1a3',6)
    return g.result()


def sneakers(v,t):
    # Obtain the side surface by intersecting the actual curved shoe mesh.
    # Stitch into it, rather than into a rectangular bounding box.
    g=Skin()
    faces=(v*1000)[t]
    p,q,r=faces.transpose(1,0,2)
    u=q-p
    w=r-p
    signed=u[:,0]*w[:,2]-u[:,2]*w[:,0]
    good=abs(signed)>1.e-6
    det=np.where(good,signed,1.)
    def touch(x,z,side,d=0.):
        a,b=x-p[:,0],z-p[:,2]
        i=(a*w[:,2]-b*w[:,0])/det
        j=(b*u[:,0]-a*u[:,2])/det
        valid=good&(i>=-1.e-6)&(j>=-1.e-6)&(i+j<1.000001)
        if not valid.any():raise ValueError(('Seam off shoe',x,z,side))
        y=side*(p[:,1]+i*u[:,1]+j*w[:,1])
        return np.array([x,side*(np.max(y[valid])+d),z])
    for s in [-1,1]:
        def trim(poly,size,color,dist=.23):
            x,z=np.array(poly).T
            q=np.arange(len(poly))
            order=np.linspace(0.,len(poly)-1,1+6*(len(poly)-1))
            pts=[touch(x,z,s,dist) for x,z in zip(np.interp(order,q,x),np.interp(order,q,z))]
            g.line(pts,size,color,7)
        trim([[-155,-65],[-115,-65],[-62,-65],[10,-65],[67,-65],[87,-65]],1.44,'868476')
        trim([[-152,-58],[-105,-57],[-51,-57],[16,-57],[62,-57],[78,-54]],1.41,'ede5d6')
        trim([[-142,-53],[-124,-47],[-112,-35],[-99,-13]],2.27,'c6b99e')
        trim([[-131,-53],[-111,-47],[-96,-26],[-90,-12]],1.01,'b79978')
        trim([[-47,-17],[-23,-21],[2,-28],[14,-42],[27,-53]],1.64,'c0b29c')
        trim([[-96,-42],[-70,-35],[-49,-34],[-28,-39]],2.19,'8a988e')
        for i in range(4):
            x,z=-61+18*i,-15.-i*3.8
            g.oval(tuple(touch(x,z,s,1.12)),(2.35,1.4,2.18),'8b7e6a',n=9)
        for x in range(-90,13,9):
            g.line([touch(x,-51,s),touch(x+4,-51,s)],.64,'faf0da',5)
    return g.result()


def wheel(back):
    g=Skin()
    x,z=A if back else (535.,331.)
    for s in (-1,1):
        spindle(g,x,z,s*55,s*67,13.21,'767572',6)
        spindle(g,x,z,s*67,s*72,9.9,'999891',10)
        spindle(g,x,z,s*72,s*73,5.6,'44403a',6)
        ring(g,x,z,286.4,288.21,s*12.2,s*12.9,tau*np.arange(80)/80,'c9ad74')
    return g.result()


def relocate(points,owners,keys,original):
    # The source wheels rotate around an axle offset from their authoring
    # origin. Linear interpolation of that origin detaches them during an
    # exposure. Change the local coordinate system once, for every consumer
    # (Embree, Blender and glTF). The original timeline stays untouched.
    shift=np.zeros((len(keys[0]),3))
    frame=original[:,0].astype(float)
    for bone,p in PIVOTS.items():
        shift[bone]=np.asarray(p)*.001
        keys[:,bone,:,3]=frame@np.r_[shift[bone],1.]
    rebased=(points-shift[owners]).astype('<f4')
    # The rotation is unchanged. Bound the change in any world point by
    # the translation residual plus the largest local rounding error.
    residual=0.
    for bone in PIVOTS:
        old=original[:,bone].astype(float)
        err=old@np.r_[shift[bone],1.]-keys[:,bone,:,3]
        rounded=(rebased[owners==bone].astype(float)+shift[bone]-points[owners==bone])
        bound=np.linalg.norm(err,axis=1).max()+1.00001*np.linalg.norm(rounded,axis=1).max()
        residual=max(residual,float(bound*1000))
    if residual>.05:raise ValueError(('Geometry moved',residual))
    return rebased,dict(origin_mm={str(k):v for k,v in PIVOTS.items()},centre_bound_mm=residual)


def build(o):
    m,v,b,t,c,poses=load_rig(o.source)
    route=json.loads(o.route.read_text())
    if (m['route']!=sha(o.route) or not m['portrait_head'] or not m['grips']
        or len(v)!=151033 or len(t)!=287172 or poses.shape!=(331,21,3,4)):
        raise ValueError('Expected the detailed F bicycle on its measured route')
    path=Pathway()
    moving=path.poses(poses,route)
    if o.tread:
        from tread6 import replace
        if o.control or not route.get('bearing'):raise ValueError('Need the finished road')
        path.stats['tyres']=dict(radius_mm=331,width_mm=42,stations=240,
                                 bearing=route['bearing'],removed_faces=2880)
    names=m['parts']+[f'chain_{i:03}' for i in range(LINKS)]
    all_poses=np.concatenate((poses,moving),axis=1)
    verts=[];idx=[];parts=[];tones=[];size=0
    def assign(i,p,tri,col):
        nonlocal size
        if tri.min()!=0 or tri.max()>=len(p) or len(tri)!=len(col):raise ValueError(('Primitive',i))
        verts.append(p)
        idx.append(tri+size)
        parts.append(np.full(len(p),i,'<u4'))
        tones.append(col)
        size+=len(p)
    for k,name in enumerate(m['parts']):
        ids=np.flatnonzero(b==k)
        mask=b[t[:,0]]==k
        if not np.all(np.diff(ids)==1):raise ValueError('Component order')
        a=v[ids]
        f=t[mask]-ids[0]
        colors=c[mask]
        if k==0:a,f,colors=filter_frame(a,f,colors)
        if k in [1,2] and o.tread:a,f,colors=replace(a,f,colors,k==1)
        assign(k,a,f,colors)
        if k in [1,2]:assign(k,*wheel(k==1))
        if k==1:assign(k,*gear(path,0))
        if k==3:assign(k,*gear(path,1))
        if name=='head':assign(k,*caps())
        if name=='torso':assign(k,*backpack())
        if name.startswith('shoe_'):assign(k,*sneakers(a,f))
    pair=[link(path,False),link(path,True)]
    for k in range(LINKS):assign(21+k,*pair[k%2])
    points,faces,owners,colors=map(np.concatenate,(verts,idx,parts,tones))
    if not o.control:
        points,path.stats['pivots']=relocate(points,owners,all_poses,poses)
    header=[len(points),len(faces),len(names),len(all_poses),m['rollin']]
    if not np.isfinite(points).all() or not np.isfinite(all_poses).all():raise ValueError('NaN')
    tri=points.astype('f').astype(float)[faces]
    a,d,e=tri.transpose((1,0,2))
    area=np.linalg.norm(np.cross(d-a,e-a),axis=1)
    if area.min()<=1.e-14:raise ValueError(('Collapsed',int(area.argmin()),float(area.min())))
    out=o.out
    out.parent.mkdir(exist_ok=True,parents=True)
    if out.exists() or out.with_suffix('.json').exists():raise FileExistsError(out)
    with out.open('xb') as file:
        file.write(b'RIDE0601')
        for data,dtype in [(header,'<u4'),(points,'<f4'),(owners,'<u4'),(faces,'<u4'),
                           (colors,'<f4'),(all_poses,'<f4')]:
            np.asarray(data,dtype=dtype).tofile(file)
    meta=dict(m,parts=names,portrait=m['rider'],rider=sha(out),triangles=len(faces),
              vertices=len(points),drive=path.stats,proxy_faces_removed=752)
    with out.with_suffix('.json').open('x') as file:json.dump(meta,file,indent=2,allow_nan=False)
    info,*_,check=load_rig(out)
    held=[k for k in range(21) if o.control or k not in PIVOTS]
    if (not np.array_equal(check[:,held],poses[:,held])
        or not np.array_equal(check[:,:21,:,:3],poses[:,:,:,:3])):raise ValueError('Joints changed')
    print('Measured transmission',path.stats)
    print('Geometry',header,info['rider'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--control',action='store_true',help='retain the offset wheel origin as a diagnostic')
    p.add_argument('--tread',action='store_true',help='Use the close-up tread on the measured top surface')
    for k in ('source','route','out'):p.add_argument(k,type=Path)
    build(p.parse_args())
