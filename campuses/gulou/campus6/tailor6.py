"""Summer clothing and adult passers-by. The ground-contact solution stays
with summerforms6.student. Keep each component as separate control rings in
the source and evaluate curved fabric in local coordinates before posing.
"""
from math import pi,cos,sin
import numpy as np
from summerforms6 import Mesh,unit,cap,strip,UP,SIDE


def midpoints(x,axis):
    y=np.moveaxis(x,axis,0)
    u,v=y[:-1],y[1:]
    a=np.concatenate((y[:1],y[:-2]))
    b=np.concatenate((y[2:],y[-1:]))
    # Limit tangent overshoot at cuffs and shoulders with short hems.
    length=np.linalg.norm(v-u,axis=2,keepdims=True)
    control=(u+v-a-b)/16.
    m=(u+v)*.5+np.clip(control,-.081*length,.081*length)
    out=np.empty((len(y)*2-1,*y.shape[1:]),dtype=float)
    out[::2]=y
    out[1::2]=m
    return np.moveaxis(out,0,axis)


def circular(q):
    a=np.roll(q,1,axis=1)
    b=np.roll(q,-1,axis=1)
    after=np.roll(q,-2,axis=1)
    mid=(q+b)*.5625-(a+after)*.0625
    return np.stack((q,mid),axis=2).reshape(len(q),-1,3)


class Cloth(Mesh):
    def __init__(self,book,name,look):
        super().__init__(book,name)
        shirt,trousers,shoe,hair,bag,skin=look
        self.finish_id={shirt:41,trousers:41,hair:43,skin:42,bag:44,shoe:44}

    def loop(self,points,c,caps=True):
        # The two outsole rings are also support probes. They retain their
        # original pitch, vertex order and contact with the triangulated path.
        category=self.finish_id.get(c,44)
        if '/' not in c:c+='/'+str(category)
        q=points
        if q[:,:,2].max()>.185 and q.shape[1]>=8:
            q=circular(q)
            if len(q)>2:q=midpoints(q,0)
        nrow,n,_=q.shape
        self.add(q,strip(n,nrow),c)
        # Split only the end faces. Angle-weighted shading on the side must
        # never be bent towards a flat cap on a shirt or shoe.
        if caps:
            self.add(q[0],cap(n,0,True),c)
            self.add(q[-1],cap(n,0,False),c)

    def sleeve(self,shoulder,elbow,wrist,s,shirt,skin,long,band,prop,gesture):
        u=shoulder
        mid=elbow
        p=lambda a:u*(1.-a)+mid*a
        v=lambda a:mid*(1.-a)+wrist*a
        end=p(.69)
        self.tube([u+[0.,0.,.058],u+[0.,0.,.04],p(.013),p(.13),p(.33),p(.56),p(.6),end],
                  [.022,.053,.068,.073,.066,.061,.064,.062],shirt,n=20)
        self.tube([p(.615),p(.689)],[.065,.064],'efeddf' if band else shirt,n=22)
        self.tube([p(.62),p(.775),p(.947),mid,v(.13),v(.27),v(.49),v(.72),v(.943),wrist],
                  [.049,.047,.041,.042,.046,.045,.039,.032,.027,.026],shirt if long else skin,n=20)
        if long:self.tube([v(.91),v(.933),wrist],[.029,.031,.03],shirt,n=17)

        axis=unit(wrist-elbow)
        across=unit(np.cross(axis,SIDE))
        side=unit(np.cross(across,axis))*s
        def at(distance,spread=0.,bend=0.):return wrist+axis*distance+across*spread-side*bend
        self.tube([at(-.012),wrist,at(.034),at(.062),at(.081)],
                  [.026,.025,.029,.03,.021],skin,n=16,flat=1.13)
        for i,(shift,r,length) in enumerate(zip((-.024,-.008,.008,.024),
                                                (.0097,.0102,.0096,.0081),
                                                (.061,.069,.063,.051))):
            root=.061-.005*(i==3)
            bend=.022+i*.003
            path=[at(root+length*t,shift*(1.-t*.124),bend*t*t) for t in (0.,.34,.61,.89,1.)]
            self.tube(path,[r*1.07,r,r*.94,r*.81,r*.48],skin,n=9)
        self.tube([at(.021,-.018),at(.042,-.034,.006),at(.061,-.037,.012),
                   at(.078,-.032,.019)],[.014,.014,.011,.0072],skin,n=12)
        if prop:
            # A small dark telephone between thumb and fingers. The prop
            # follows the wrist and has a shallow case, bevel and glass.
            x=np.array([.9975,-.0706,0.])
            z=unit(np.array([.012,.166,1.]))
            y=unit(np.cross(z,x))
            x=unit(np.cross(y,z))
            center=at(.081,-.006,.019)+[0.,.004,.037]
            if gesture:
                # Let the screen, normal -Y, face its holder.
                normal=unit(np.array([-.61*center[0],.05-center[1],.194]))
                y=-normal
                x=unit(np.cross(y,UP))
                z=np.cross(x,y)
                self.phone=center.copy()
            def bezel(width,height,depth,r):
                a=[]
                for j in range(4):
                    ux=(width-r)*(1 if j in (0,3) else -1)
                    uz=(height-r)*(1 if j<2 else -1)
                    for b in np.linspace(j*pi/2,(j+1)*pi/2,5):
                        a.append(center+(ux+r*cos(b))*x+(uz+r*sin(b))*z+depth*y)
                return a[::-1]
            self.loop(np.stack([bezel(.034,.069,-.006,.006),
                      bezel(.036,.071,-.004,.007),bezel(.036,.071,.004,.007),
                      bezel(.034,.069,.006,.006)]),'292f35')
            self.loop(np.stack([bezel(.032,.066,t,.006) for t in (-.0069,-.0058)]),'557082')

    def trim(self,torso,garment,jeans,bag,incline,turn,pack,sidebag):
        # Evaluate folds in shirt space. Seam, raglan stitching, yoke and
        # strap then follow the actual uneven back rather than a billboard.
        rows=np.array(torso)
        z=rows[:,2]
        def sample(phi,h,offset):
            x,y,_,w,d=[np.interp(h,z,a) for a in rows.T]
            a=turn*(h-z[0])/(z[-1]-z[0])
            r=1+.04*(.62*sin(phi*4+h*16)+.38*sin(phi*7-h*11))
            dx=(w*r+offset)*np.sign(cos(phi))*abs(cos(phi))**.876
            dy=(d*r+offset)*np.sign(sin(phi))*abs(sin(phi))**.876
            return [x+dx*cos(a)-dy*sin(a),y+dy*cos(a)+dx*sin(a),h]
        def path(points,r,mat):
            self.tube(points,[r]*len(points),mat,n=7)
        for shift in (.013,.018):
            path([sample(p,z[0]+shift,.0005) for p in np.linspace(0,2*pi,48)],.00154,garment)
        path([sample(p,1.316+.013*cos(2*p),.0027)
              for p in np.linspace(pi,2*pi,33)],.00238,garment)
        for k in (-1.,1.):
            path([sample(1.5*pi+k*(.205-.077*t),1.294-.096*t,.0038*sin(t*pi))
                  for t in np.linspace(0,1,23)],.0031,garment)
        if sidebag:
            points=[sample(p,.895+.495*t,.008) for p,t in
                    zip(np.linspace(pi*1.044,pi*1.73,19),np.linspace(0.,1.,19))]
            route=np.array(points)
            self.tube(route,[.015]*len(route),bag,n=12,flat=.555)
            for i in (8,10):
                path([route[i]+[a,-.009,-a*.612] for a in (-.019,.019)],.0036,'b9ab94')
            path([(-.175+.096*cos(q),-.167,.772+.074*sin(q))
                  for q in np.linspace(0.,2*pi,32)],.0032,'786247')
            self.loft([(-.175,-.152,.771,.085,.017),(-.175,-.152,.797,.082,.019),
                       (-.175,-.146,.826,.067,.016)],bag,18,.682)
            self.ball((-.175,-.172,.78),(.013,.005,.011),'ae9b7c',10,6)
        if pack:
            for s in (-1,1):
                self.tube([(s*.087,-.268,1.126),(s*.091,-.281,1.10),
                        (s*.089,-.283,1.065)],[.0051,.0056,.0036],'b3a699',n=8)
            path([(.118*t,-.254-.029*(1-t*t),1.052+.009*t*t)
                         for t in np.linspace(-1,1,19)],.0027,'868990')

    def head(self,index,neck,skin,hair,gesture):
        # Graduated hair at the nape. The backlight should pick up individual
        # bent tips, with no external face scan and no real person implied.
        rng=np.random.default_rng(index*731+460)
        for i in range(118):
            a=rng.uniform(-pi,pi)
            back=max(0.,-sin(a))
            t=np.linspace(0.,1.,7)
            z=1.715-.112*t*t-.025*t-.047*t*back
            orient=a+.424*(1.-t)+rng.uniform(-.037,.037)*t
            w=np.interp(z,[1.54,1.575,1.63,1.676,1.711,1.723],
                        [.044,.079,.093,.091,.072,.051])+rng.uniform(.0,.0037)
            d=np.interp(z,[1.54,1.575,1.63,1.676,1.711,1.723],
                        [.037,.068,.096,.105,.083,.052])
            y0=np.interp(z,[1.54,1.59,1.63,1.69],[neck-.049,neck-.042,neck-.008,neck+.005])
            strand=np.stack([w*np.cos(orient),y0+(d+.0016)*np.sin(orient),z],1)
            self.tube(strand,np.linspace(.0043,.00076,len(t)),hair,n=5,flat=.64)
        for s in (-1.,1.):
            ear=(.082*s,neck+.006,1.575)
            self.ball(ear,(.011,.016,.025),'ab694e/42',n=12,k=7)
            arc=[(.09*s,neck+.004+.013*cos(a),1.576+.022*sin(a))
                 for a in np.linspace(-1.1,3.7,13)]
            self.tube(arc,[.0038]*len(arc),skin,n=6)
            if gesture:continue
            self.ball((s*.034,neck+.10,1.588),(.015,.004,.006),'5e3e33/42',n=9,k=5)
            self.tube([(s*.021,neck+.105,1.604),(s*.035,neck+.101,1.607),
                       (s*.05,neck+.092,1.603)],[.0021,.0031,.0015],hair,n=6)
        if not gesture:
            self.tube([(-.018,neck+.096,1.55),(0,neck+.1,1.548),(.018,neck+.096,1.55)],
                      [.001,.0023,.001],'8b5041/42',n=8)


    def profile(self,neck,skin,hair,index):
        # One continuous set of rings from jaw to crown. Evaluate the fine
        # relief and attached details on that same surface to avoid seams.
        zkey,offset,width,depth=np.array([
            (1.492,.068,.012,.012),(1.496,.057,.026,.033),(1.506,.047,.041,.051),
            (1.518,.034,.054,.065),(1.531,.026,.064,.075),(1.546,.021,.071,.083),
            (1.570,.018,.079,.090),(1.588,.017,.081,.092),(1.612,.013,.082,.094),
            (1.65,.007,.080,.095),(1.697,.008,.057,.068),(1.714,.001,.026,.031)]).T
        width*=1.+.035*cos(index*2.274)
        def values(z):
            return [np.interp(z,zkey,k) for k in (offset,width,depth)]
        def delta(x,z):
            u=abs(x)
            def lobe(a,b,w,h):return np.exp(-((u-a)/w)**2-((z-b)/h)**2)
            cheek=.0056*lobe(.043,1.571,.021,.019)
            brow=.0037*lobe(.033,1.605,.023,.008)
            orbit=-.0047*lobe(.033,1.588,.019,.009)
            bridge=.0092*lobe(.0,1.586,.009,.02)
            nose=.0162*lobe(.0,1.572,.0095,.0082)+.0065*lobe(.011,1.570,.0063,.006)
            lips=.0054*lobe(.005,1.547,.015,.006)+.0034*lobe(.0,1.540,.013,.005)
            chin=.0038*lobe(.0,1.510,.018,.01)
            return cheek+brow+orbit+bridge+nose+lips+chin
        def front(x,z):
            cy,w,d=values(z)
            return neck+cy+d*np.sqrt(np.maximum(0.,1-(x/w)**2))+delta(x,z)
        phi=np.arange(72)[None,:]*pi/36
        z=np.array([1.492,1.496,1.501,1.506,1.511,1.518,1.526,
                    *np.arange(1.531,1.62,.0028),1.629,1.640,1.65,1.678,1.697,1.714])[:,None]
        cy,w,d=values(z)
        x=w*np.cos(phi)
        y=neck+cy+d*np.sin(phi)+np.where(np.sin(phi)>0,delta(x,z),0.)
        self.loop(np.stack((x,y,z+0.*x),2),skin)
        for i in (-1.,1.):
            x=i*.0103
            self.ball((x,front(x,1.566),1.566),(.0037,.00075,.00152),'613d32/42',10,5)
            lid=[(i*x,front(x,v)+.0012,v) for x,v in
                 ((.019,1.585),(.024,1.587),(.032,1.5878),(.041,1.587),(.047,1.586))]
            self.tube(lid,[.00046,.00107,.00119,.0012,.00058],'462c26/42',n=7)
            self.tube([(a,b-.0014,c-.00058) for a,b,c in lid],
                      [.00025,.0015,.002,.0014,.00023],'c9b8a5/42',n=8)
            self.ball((.032*i,front(.032,1.586)+.00138,1.586),(.00372,.0017,.00261),'322621/42',11,6)
            self.tube([(i*x,front(x,v)+.00133,v) for x,v in
                       ((.018,1.601),(.026,1.603),(.035,1.605),(.045,1.605),(.055,1.601))],
                      [.00136,.0023,.0023,.0019,.0005],hair,n=8)
            for j in range(10):
                d=.002*j
                self.tube([(.071*i,neck+.062-d,1.657),(.080*i,neck+.045-d,1.634),
                           (.081*i,neck+.037-d,1.615),(.078*i,neck+.028-d,1.588+.002*j)],
                          [.004,.0047,.0034,.00073],hair,6)
        self.tube([(x,front(x,h)+.00065,h) for x,h in
                   ((-.019,1.547),(-.012,1.546),(-.006,1.546),(0,1.545),(.006,1.546),(.012,1.546),(.019,1.547))],
                  [.00058,.00148,.00195,.00146,.00195,.00148,.00058],'8c4f42/42',n=8)
        self.tube([(x,front(x,1.542),1.542) for x in (-.014,-.007,0.,.007,.014)],
                  [.0007,.0021,.0027,.0021,.0007],'bc7967/42',n=8)

    def sight(self,index,start,neck):
        # Work entirely in the figure's frame. Gravity continues to affect
        # the ponytail, while the face and ears rotate about the upper neck.
        centre=np.array([0.,neck,1.552])
        target=getattr(self,'phone',None)
        if target is not None:
            x,y,z=target-centre
            yaw=np.arctan2(-x,y)
            pitch=np.arctan2(z,np.hypot(x,y))-np.arcsin(.036/np.linalg.norm(target-centre))
            pitch+=np.radians(7.5)
        else:
            yaw,pitch=np.radians({2:(9.,4.),4:(12.5,1.),5:(-7.,-2.),
                                  7:(4.,5.),8:(-11.,1.)}[index])
        if abs(pitch)>.63 or abs(yaw)>.918:raise ValueError('Neck reach')
        ry=np.array([[cos(yaw),-sin(yaw),0.],[sin(yaw),cos(yaw),0.],[0.,0.,1.]])
        rp=np.array([[1.,0.,0.],[0.,cos(pitch),-sin(pitch)],[0.,sin(pitch),cos(pitch)]])
        r=ry@rp
        original=np.concatenate(self.p[start:])-centre
        # Cap rings are views of each loft's first and last row. Do not
        # rotate either twice by mutating the shared control array.
        for i in range(start,len(self.p)):
            pts=self.p[i]
            q=pts-centre
            out=q@r.T
            if index==3:
                tail=np.clip((-q[:,1]-.112)/.079,0.,1.)*np.clip((-q[:,2]+.035)/.14,0.,1.)
                out+=np.outer(tail,ry@np.array([.005,.042,-.058]))
            self.p[i]=out+centre
        # Independently compare every rigid vertex with the inverse pose.
        # Include the loose caps. Only long hair below the tie is flexible.
        fixed=np.ones(len(original),bool)
        if index==3:fixed&=~((original[:,1]<-.112)&(original[:,2]<.035))
        after=np.concatenate(self.p[start:])-centre
        err=abs(after[fixed]@r-original[fixed]).max()
        if err>1.e-8:raise ValueError(('Rigid head changed',index,err))
        report=dict(yaw=float(np.degrees(yaw)),pitch=float(np.degrees(pitch)))
        if target is not None:
            sight=target-(centre+r@np.array([0.,.105, .036]))
            report['eye_to_device_m']=float(np.linalg.norm(sight))
            report['down_deg']=float(np.degrees(np.arccos(np.clip(unit(sight)@r[:,1],-1.,1.))))
            if report['down_deg']>16:raise ValueError(('Screen gaze',index,report))
        if not hasattr(self.stage,'gestures'):self.stage.gestures={}
        self.stage.gestures[index]=report
