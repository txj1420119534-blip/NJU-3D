"""Static human-scale details for the separate summer-lawn lighting test.

All walkers are original, fictional adults. Local +Y is forward, +X is
to the right. Articulate in local metres before dressing. No photographs,
likenesses, scans or external assets are needed to regenerate these meshes.
"""
import math
import numpy as np
from math import pi,sin,cos

UP=np.array([0.,0.,1.])
SIDE=np.array([1.,0.,0.])


def unit(v):
    n=np.linalg.norm(v)
    if n<1.e-10:raise ValueError('Degenerate axis')
    return v/n


def strip(n,rows):
    a=np.arange(n)[None,:]+n*np.arange(rows-1)[:,None]
    b=(a+1)%n+n*np.arange(rows-1)[:,None]
    return np.stack([a,b,b+n,a,b+n,a+n],axis=2).reshape(-1,3)


def cap(n,k,reverse):
    a=np.arange(1,n-1)
    q=np.stack([a*0,a,a+1],axis=1)+k*n
    return q[:,::-1] if reverse else q


class Mesh:
    def __init__(self,stage,name):
        self.stage=stage
        self.name=name
        self.p=[];self.t=[];self.m=[]
        self.n=0

    def add(self,v,t,c):
        points=np.asarray(v,float).reshape(-1,3)
        faces=np.asarray(t,dtype=int).reshape(-1,3)
        self.p.append(points)
        self.t.append(faces+self.n)
        if isinstance(c,str):
            self.m.append(np.full(len(faces),self.stage.material(c),'<u4'))
        else:self.m.append(np.asarray(c,dtype='<u4'))
        self.n+=len(points)

    def finish(self,rot=None,shift=None,conform=None):
        v=np.concatenate(self.p)
        t=np.concatenate(self.t)
        m=np.concatenate(self.m)
        if rot is not None:v=v@rot.T
        if shift is not None:v=v+shift
        if conform is not None:conform(v)
        if t.min()<0 or t.max()>=len(v) or len(t)!=len(m):raise ValueError(self.name)
        if not np.isfinite(v).all():raise ValueError('Missing points')
        return self.stage.mesh(self.name,v,t,m)

    def loop(self,points,c,caps=True):
        nrow,n,_=points.shape
        tri=strip(n,nrow)
        if caps:tri=np.vstack([tri,cap(n,0,True),cap(n,nrow-1,False)])
        self.add(points,tri,c)

    def loft(self,rows,c,n=14,power=1.,cloth=0.,turn=0.):
        # [x,y,z,width radius,depth radius]. Superellipse for a cloth edge.
        cx,cy,cz,w,d=np.asarray(rows,float)[:,:,None].transpose(1,0,2)
        phi=2*pi*(np.arange(n)/n)[None,:]
        amount=1+cloth*(.62*np.sin(phi*4+cz*16)+.38*np.sin(phi*7-cz*4))
        x=w*np.sign(np.cos(phi))*np.abs(np.cos(phi))**power*amount
        y=d*np.sign(np.sin(phi))*np.abs(np.sin(phi))**power*amount
        a=turn*(cz-cz[0,0])/max(1.e-6,cz[-1,0]-cz[0,0])
        v=np.stack([cx+x*np.cos(a)-y*np.sin(a),cy+y*np.cos(a)+x*np.sin(a),cz+0*x],axis=2)
        self.loop(v,c)

    def ball(self,center,radii,c,n=12,k=8):
        row=[]
        for i in range(k+1):
            a=-pi/2+.036+(pi-.072)*i/k
            row.append((*center[:2],center[2]+radii[2]*sin(a),radii[0]*cos(a),radii[1]*cos(a)))
        self.loft(row,c,n=n)

    def tube(self,path,radii,c,n=9,flat=1.):
        p=np.array(path,float)
        tangent=np.gradient(p,axis=0)
        frame=[]
        x=SIDE
        for center,d,r in zip(p,tangent,radii):
            z=unit(d)
            y=np.cross(z,x)
            if np.linalg.norm(y)<1.e-5:y=np.cross(z,UP)
            y=unit(y);x=unit(np.cross(y,z))
            a=(np.arange(n)*2*pi/n)[:,None]
            frame.append(center+r*x*np.cos(a)+r*flat*y*np.sin(a))
        self.loop(np.array(frame),c)


def student(stage,index,x,y,z,height,yaw,stride,style,floor):
    garment,jeans,shoe,hair,bag,skin=style['palette']
    half=style.get('short',False)
    long=style.get('coat',False)
    backpack=style.get('pack',False)
    loose=style.get('loose',False)
    bob=style.get('bob',False)
    sidebag=style.get('sidebag',False)
    mark=style.get('stripe',False)
    incline=style.get('lean',.015)
    turn=style.get('turn',.11)
    tailored=style.get('tailored',False)
    gesture=style.get('gesture',False)
    hand=-1 if gesture and index==3 else 1
    if tailored:
        from tailor6 import Cloth
        g=Cloth(stage,'summer_walk_%02d'%index,style['palette'])
    else:g=Mesh(stage,'summer_walk_%02d'%index)
    ankle=.095
    legs=[]
    for sign in (-1,1):
        first=g.n
        a=sign*stride
        # Front leg bears weight through heel, rear foot comes off the toe.
        back=max(0.,-a/.28)
        raised=.061*back
        heel=sign*.093
        a0=ankle+raised
        kx=sign*(.092+.013*back)
        ky=a*.47+.063+.036*back
        kz=.525+.041*back-.033*abs(a)/.29
        boot=[]
        for dz,run,rx,rz,lift in [(.001,.058,.051,.12,.37),(.022,.058,.054,.122,.42),
                                  (.036,.055,.052,.119,.46),(.057,.049,.051,.113,.55),
                                  (.078,.021,.046,.083,.81),(.105,-.006,.041,.062,.99)]:
            boot.append((heel,a+run,dz+lift*raised,rx,rz))
        # Shape the sole in a plane pivoted on the forward contact.
        def lace(base,material):
            circles=[]
            for cx,cy,cz,w,d in base:
                beta=np.arange(16)*pi/8
                xx=cx+w*np.cos(beta)
                yy=cy+d*np.sin(beta)
                zz=cz+raised*(cy-yy)/.24
                circles.append(np.stack([xx,yy,np.maximum(.001,zz)],axis=1))
            g.loop(np.stack(circles),material)
        lace(boot[:3],'dad8c8');sole=g.n
        lace(boot[2:],shoe)
        for j in range(3):
            g.tube([(heel+dx,a+.048+.011*j,.09+raised*.81-.004*j)
                    for dx in (-.029,.029)],[.0022]*2,'dfdfd4',5)
        g.loft([(heel,a,a0-.021,.039,.048),(heel,a,a0+.065,.042,.047),
                (heel,.9*a,a0+.084,.042,.054)],'d4d2be' if half else jeans)
        if half:
            g.loft([(heel,a,a0+.04,.035,.045),(heel,a*.81+.02,.27+raised,.039,.049),
                    (kx,.63*a+.052,.37+raised,.052,.061),(kx,ky,kz,.051,.058),
                    (kx,ky,kz+.081,.067,.074)],skin)
            pants=[(kx,ky,kz+.012,.079,.084),(kx,ky,kz+.025,.081,.086)]
        else:
            size=1.13 if loose else 1.
            pants=[(heel,a,a0+.009,.061*size,.067*size),
                   (heel,a,a0+.025,.062*size,.066*size),
                   (heel,a*.95,.17+raised,.056*size,.061*size),
                   (heel,a*.87+.027,.263+raised,.057*size,.063*size),
                   (kx,.63*a+.05,.37+raised,.064*size,.07*size),
                   (kx,ky-.006,kz-.032,.065*size,.069*size),(kx,ky,kz,.067*size,.067*size),
                   (kx,ky-.006,kz+.047,.068*size,.072*size)]
        pants.extend([(sign*.089,ky*.69,kz+.151,.075,.083),
                      (sign*.083,ky*.23,.79,.084,.101),(sign*.072,0,.886,.088,.102),
                      (sign*.070,0,.973,.086,.094)])
        g.loft(pants,jeans,16,.89,.039)
        if half or not long:
            g.tube([(x0+sign*w,yy,zz) for x0,yy,zz,w,d in pants],
                   [.0029]*len(pants),bag,4)
        legs.append((first,sole,g.n))
    g.loft([(0,0,.826,.107,.108),(0,0,.889,.153,.127),(0,0,.988,.145,.114)],jeans,20)
    torso=[(0,0,.827 if long else .902,.175,.138),(0,0,.932,.167,.129),
            (0,0,.965,.17,.133),(0,.001,.991,.168,.131),
            (0,0,1.017,.155,.121),(0,.005,1.103,.152,.111),
            (0,incline,1.23,.168,.122),(0,incline,1.347,.185,.119),
            (0,incline+.012,1.401,.172,.108),(0,incline+.012,1.437,.095,.085),
            (0,incline+.012,1.451,.078,.079)]
    g.loft(torso,garment,24,.876,.04,turn)
    if tailored:g.trim(torso,garment,jeans,bag,incline,turn,backpack,sidebag)
    neck=incline+.042
    g.tube([(0,incline,1.382),(0,neck,1.55)],[.062,.052],skin)
    g.loft([(0,incline+.016,1.404,.098,.091),(0,incline+.016,1.446,.081,.085),
            (0,incline+.019,1.461,.077,.082)],'d6d5ca' if mark else garment,n=22)
    for sign in (-1,1):
        ax=.184*sign
        ay=incline+.173*sign*turn
        a=-sign*stride*.62
        upper=np.array([ax,ay,1.359])
        elbow=np.array([sign*.225,ay+.51*a-.041,1.10])
        wrist=np.array([sign*.213,ay+a+.05,.89+.09*abs(a)])
        if sign==hand and style.get('carry',False):
            elbow+=np.array([.032*sign,.023,0.])
            wrist=np.array([sign*.169,ay+.223,1.283])
            if gesture and index==3:
                elbow+=np.array([.013,.057,.033])
                wrist+=np.array([-.027,.041,.027])
        if tailored:
            g.sleeve(upper,elbow,wrist,sign,garment,skin,long,mark,
                     sign==hand and style.get('carry',False),gesture)
        else:
            g.ball(upper,[.065,.068,.069],garment)
            g.tube([upper,upper*.85+elbow*.15,upper*.54+elbow*.46,upper*.33+elbow*.67],
                   [.064,.066,.064,.06],garment,n=14)
            g.tube([upper*.368+elbow*.632,elbow,.54*elbow+.46*wrist,wrist],
                   [.048,.044,.037,.026],garment if long else skin,n=12)
            if mark:
                g.tube([.384*upper+.616*elbow,.338*upper+.662*elbow],[.061,.061],'eeeae2')
            v=unit(wrist-elbow)
            g.tube([wrist,wrist+.057*v,wrist+.093*v,wrist+.109*v],
                   [.024,.033,.025,.013],skin,10,.817)
            g.ball(wrist+.054*v-sign*.023*SIDE,[.015,.017,.029],skin,n=7,k=5)
        if backpack:
            g.tube([(sign*.105,ay+.069,1.012),(sign*.163,ay+.083,1.165),
                    (sign*.147,ay+.098,1.318),(sign*.122,ay+.062,1.411),
                    (sign*.117,ay,1.432),(sign*.121,ay-.078,1.414),
                    (sign*.107,ay-.159,1.304)],
                    [.014,.021,.024,.026,.026,.022,.029],bag,n=10,flat=.56)
    if backpack:
        g.loft([(0,-.176,.935,.116,.054),(0,-.18,.964,.145,.081),
                (0,-.175,1.189,.148,.095),(0,-.175,1.29,.135,.088),
                (0,-.159,1.371,.084,.052)],bag,22,.741,.018)
        g.loft([(0,-.226,.974,.103,.051),(0,-.242,.992,.123,.041),
                (0,-.237,1.122,.108,.05),(0,-.22,1.147,.092,.046)],bag,18,.684,.024)
        g.tube([(-.101,-.256,1.151),(-.053,-.28,1.162),
                (0,-.282,1.165),(.058,-.273,1.162),(.106,-.243,1.148)],[.004]*5,'a49d83',6)
        g.ball((-.015,-.263,1.263),(.022,.006,.016),'e2dabe',8)
        for sign in [-1,1]:
            g.tube([(sign*.139,-.161,1.027),(sign*.155,-.161,.892),
                    (sign*.15,-.171,.818)],[.012,.012,.011],bag,5,.4)
        g.tube([(-.049,-.177,1.343),(-.039,-.17,1.401),(.023,-.17,1.405),
                (.045,-.17,1.373)],[.009]*4,bag)
    if sidebag:
        g.tube([(x0,y0,z0) for x0,y0,z0 in [(-.19,-.086,.85),(-.129,-.126,1.01),
                (.021,-.114,1.242),(.13,-.086,1.41),(.126,.016,1.433)]],[.013]*5,bag)
        g.loft([(-.175,-.1,.671,.092,.051),(-.174,-.1,.701,.112,.064),
                (-.174,-.1,.86,.108,.063),(-.175,-.078,.895,.095,.041)],bag,14,.71)
    start=len(g.p)
    if gesture:g.profile(neck,skin,hair,index)
    else:
        g.loft([(0,neck+.034,1.497,.037,.044),(0,neck+.028,1.53,.065,.074),
                (0,neck+.017,1.588,.082,.092),(0,neck+.007,1.65,.08,.095),
                (0,neck+.008,1.697,.057,.068),(0,neck,1.714,.027,.027)],skin,n=22)
        g.ball((0,neck+.108,1.579),(.012,.013,.019),skin,n=8)
    for f in (-1,1):g.ball((f*.081,neck,1.576),(.014,.019,.028),skin,n=10)
    g.loft([(0,neck-.049,1.547,.041,.033),(0,neck-.042,1.592,.086,.073),
            (0,neck-.008,1.63,.092,.098),(0,neck+.005,1.676,.09,.105),
            (0,neck+.009,1.711,.072,.082),(0,neck,1.735,.029,.037)],
            hair,23,1.,.059,-.43)
    if bob:
        g.loft([(0,neck-.104,1.338,.117,.07),(0,neck-.073,1.409,.109,.067),
                (0,neck-.049,1.558,.099,.091),(0,neck-.025,1.636,.092,.094)],hair,24,1.,.078,.427)
    elif style.get('tie',False):
        g.ball((0,neck-.113,1.652),(.048,.041,.049),hair)
        g.tube([(0,neck-.113,1.64),(-.014,neck-.164,1.57),
                (-.061,neck-.181,1.425)],[.032,.047,.021],hair,n=14)
    if tailored:g.head(index,neck,skin,hair,gesture)
    if gesture:g.sight(index,start,neck)
    a=math.radians(yaw)
    rot=height/1.735*np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
    def touch(vertices):
        # Fit each independent support to real local facets. In particular,
        # one student walks with one shoe on the kerb and one on the paving.
        for side,(first,sole,last) in zip(('left','right'),legs):
            shoe=vertices[first:sole]
            ring=shoe[:16]
            midpoints=(ring+np.roll(ring,1,axis=0))*.5
            probe=np.vstack([ring,midpoints,ring.mean(axis=0)])
            gaps=np.array([p[2]-floor(p[0],p[1]) for p in probe])
            lift=.0008-gaps.min()
            leg=vertices[first:last]
            f=np.clip(((leg[:,2]-z)/(height/1.735)-.24)/.572,0.,1.)
            leg[:,2]+=lift*(1.-f*f*(3.-2.*f))
            if abs(lift)>.157:raise ValueError(('Ground offset',index,lift))
            stage.feet.append(dict(index=index,side=side,adjusted_z=round(lift,5),
                        closest_m=round(float(gaps.min()+lift),5),heel_span=round(float(np.ptp(gaps)),5)))
    return g.finish(rot,np.array([x,y,z]),touch)
