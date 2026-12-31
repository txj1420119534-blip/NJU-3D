"""Two parked medium shuttles alongside the hospital bend.

Anonymous scale and colour studies from 3-04 and 2-17. The service is
not simulated. The four wheel contacts follow the local paved slope.
"""
from math import cos,sin,pi,sqrt

import numpy as np

import motor
import yun_lane as a

KEY="yunShuttle"
R=.372
TRACK=.975
AXLES=(-1.783,2.014)
POST="coach_post"
GLASS="coach_pane"
TRIM="coach_step"


def shell(p,paint):
    def ring(x,l,r,z,f):
        return [(j,k,z) for j,k in [
            (-x+f,l),(x-f,l),(x-.072*f,l+.561*f),(x,l+f),(x,r-f),
            (x-.176*f,r-.29*f),(x-f,r),(-x+f,r),(-x+.176*f,r-.29*f),
            (-x,r-f),(-x,l+f),(-x+.072*f,l+.561*f)]]
    def belt(rows):
        sections=[ring(*v[:-1]) for v in rows]
        for i,(bottom,top) in enumerate(zip(sections,sections[1:])):
            for j in range(len(bottom)):
                m=rows[i+1][-1]
                if m==GLASS and j==7:m="coach_wind"
                p.panel([bottom[j-1],bottom[j],top[j],top[j-1]],m)
        p.panel(sections[0][::-1],rows[0][-1])
        p.panel(sections[-1],rows[-1][-1])

    # High waist and rolled roof corners. The upper windscreen recedes.
    edge="coach_ribbon" if paint=="coach_green" else "stone"
    crown="coach_crown" if paint=="coach_green" else "pearl"
    belt([
        (1.146,-3.34,3.298,.81,.257,paint),
        (1.146,-3.34,3.298,1.267,.257,paint),
        (1.155,-3.348,3.323,1.31,.262,edge),
        (1.147,-3.343,3.339,1.37,.251,POST),
        (1.103,-3.294,3.119,2.427,.263,GLASS),
        (1.104,-3.283,3.117,2.487,.264,POST),
        (1.123,-3.297,3.12,2.512,.26,edge),
        (1.093,-3.267,3.092,2.587,.237,paint),
        (.985,-3.204,3.032,2.704,.226,crown),
        (.814,-3.08,2.923,2.754,.202,crown)])
    p.box(.0,.0,.608,1.602,6.27,.589,"dark")
    # Lower side panels curve around the two wheel arches.
    cuts=[-3.079,3.019]+[k+t*.436 for k in AXLES for t in (-1,1)]
    for a0 in AXLES:
        cuts.extend(a0+.421*cos(pi*j/14) for j in range(15))
    cuts.sort()
    for side in (-1.,1.):
        def point(y):
            v=min(abs(y-k) for k in AXLES)
            return (side*1.14,y,.298 if v>.423 else R+.021+sqrt(max(0.,.421**2-v*v)))
        for y0,y1 in zip(cuts,cuts[1:]):
            a0,b0=point(y0),point(y1)
            a1,b1=(a0[0],y0,.829),(b0[0],y1,.829)
            loop=[a0,b0,b1,a1] if side>0 else [b0,a0,a1,b1]
            p.panel(loop,paint)
            p.tube(a0,b0,.025,TRIM,6)
        for y in (-3.034,-1.979,-.881,.219,1.347,2.857):
            p.tube((side*1.152,y,1.342),(side*1.112,y,2.466),.043,POST,6)
        for y in (-2.522,-1.422,-.32,.78):
            p.box(1.127*side,y,2.168,1.e-2,1.041,.034,"rail")
            p.box(1.119*side,y,2.313,.022,.042,.282,POST)
            p.box(1.156*side,y,.958,.021,.689,.039,"silver")
        # Front cab mirrors and stalks.
        p.tube((side*1.052,2.828,2.314),(side*1.294,3.014,2.271),.026,POST,6)
        p.box(side*1.294,3.047,2.132,.179,.097,.327,POST)
        p.box(side*1.294,2.99,2.132,.121,.035,.269,"rail")
    for x in (.553,-.553):
        p.tube((x-.312,3.349,1.405),(x+.226,3.307,1.609),.019,POST,6)
    p.box(0.,-.55,2.787,1.31,1.866,.163,crown)
    for j in range(14):
        p.box(0.,-1.253+j*.107,2.869,.873,.047,.021,TRIM)
    for y in (-2.421,1.611):
        p.box(.0,y,2.772,.84,.621,.098,crown)
        p.box(.0,y,2.819,.702,.48,.037,"smoke")

    # The curb-side glazed door, illustrated closed.
    p.box(1.145,.711,1.357,.036,1.011,2.086,POST)
    for sign in (-1,1):
        p.box(1.173,.709+.245*sign,1.4,.031,.418,1.856,"coach_wind")
        p.box(1.193,.711+.245*sign,.974,.024,.412,.067,POST)
    p.box(1.14,.709,.319,.258,1.07,.061,TRIM)
    # Blank yellow plates. No identifiable number, badge or route.
    for front in (False,True):
        with p.at(.0,3.292 if front else -3.328,.0,pi if front else 0.):
            p.box(.0,.104,.544,2.158,.259,.548,paint)
            p.box(.0,-.014,.368,2.202,.117,.123,edge)
            p.box(.0,-.043,.624,.419,.10,.167,"coach_gold")
            for side in (-1.,1.):
                p.box(side*.927,-.034,.765,.235,.139,.342,
                      "coach_light" if front else "coach_stop")
                p.box(side*.917,-.092,.734,.209,.045,.079,"coach_light")
                p.box(side*.805,.016,2.522,.171,.092,.034,"coach_stop")
            if front:
                p.box(.0,-.026,.951,1.147,.095,.336,"ink")
                for j in range(4):
                    p.box(.0,-.084,.827+.079*j,1.124,.048,.031,"silver")
            else:
                for j in range(3):
                    p.box(.0,-.018,.957+.065*j,.899,.036,.024,TRIM)
                p.box(0.,-.032,1.49,1.832,.054,.073,"silver")
                p.box(.0,.042,2.381,.682,.046,.039,"coach_stop")


def build(c,s):
    key=c.group(KEY,"金陵大道 · 全景中的两辆客车示意","prop",
                "3-04 F · 2-17 R · 2-06 F · position provisional",(-646.7,122.07),"illustration")
    tyre=c.part(key,"wheel")
    motor.wheel(tyre)
    for j,(station,right,paint) in enumerate(a.COACHES):
        x,y,angle=a.side(station,right,3.15)
        samples=[]
        for i in (-1,1):
            u=i*TRACK
            for v in AXLES:
                r=x+u*cos(angle)-v*sin(angle)
                t=y+u*sin(angle)+v*cos(angle)
                z=s.z(r,t)+a.OFFSET
                c.instance(tyre,r,t,z,angle+(pi if i<0 else 0.),R/motor.R)
                samples.append((u,v,z))
        data=np.array(samples)
        dx,dy,z=np.linalg.lstsq(np.c_[data[:,:2],np.ones(4)],data[:,2],rcond=None)[0]
        up=np.array([-dx,-dy,1.])
        up/=np.linalg.norm(up)
        axis=np.array([1.,0.,dx])
        axis/=np.linalg.norm(axis)
        along=np.cross(up,axis)
        p=c.part(key,"coach_"+str(j))
        shell(p,paint)
        q=np.array(p.vertices)
        q=(q-[0.,0.,R])@np.stack((axis,along,up))+[0.,0.,R]
        p.vertices=q.tolist()
        c.instance(p,x,y,float(z),angle)
        c.obstacle(key,x,y,2.43,6.85,float(data[:,2].min())-.06,2.98,angle)
    for cam,label,x,y,u,v,h,lens in [
        ("YunBus","医院路口北向",-654.521,105.554,-650.508,127.749,5.757,32),
        ("YunPickUp","弯道内侧",-652.747,114.662,-646.218,121.621,4.29,28),
        ("YunReturn","支路回望",-640.172,133.114,-647.127,122.102,4.136,29)]:
        c.camera(cam,"金陵大道 · "+label,(x,y,s.z(x,y)+a.OFFSET+1.66),(u,v,h),lens)
