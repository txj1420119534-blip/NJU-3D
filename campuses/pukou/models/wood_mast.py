"""Exterior silhouette between the ring road and the Xishan courtyard.

No equipment specification. The pierced collars, sparse brackets and
pale rectangular panels are visible geometry at estimated intervals.
"""
from math import tau,sin,cos
import wood_pole as m


def polar(r,t,z):
    return (r*cos(t),r*sin(t),z)


def rim(p,z,diam,count):
    r=diam*.5-.046
    # Two tubular rings separated by a shallow radial web.
    for reach,tube,tint in ((r,.046,"brushed"),(r*.61,.027,"chrome")):
        for j in range(48):
            a,b=tau*j/48.,tau*(j+1)/48.
            p.tube(polar(reach,a,z),polar(reach,b,z),tube,tint,6)
    p.cyl(0.,0.,z-.076,.387,.152,"silver")
    for j in range(count):
        a=j*tau/count
        start=polar(.265,a,z)
        end=polar(r,a,z)
        p.tube(start,end,.031,"chrome",5)
        p.tube(polar(.272,a,z-.273),polar(r*.793,a,z),.024,"slate",5)
        if j%3==0 and count>12:
            p.oval(*polar(r-.018,a,z+.024),.083,.083,.068,"porcelain",8,4)


def shaft(p):
    def taper(z0,z1,d0,d1,tone,n=24):
        p.frustum(0.,0.,z0,d0*.5,d1*.5,z1-z0,tone,n)
    taper(m.FOOT,m.BAND,1.12,.797,"brushed")
    taper(m.BAND,m.LOWER,.797,.714,"clad")
    taper(m.LOWER,m.UPPER,.714,.599,"brushed")
    taper(m.UPPER,52.268,.599,.571,"brushed")
    taper(52.268,52.689,.462,.379,"chrome")
    taper(52.689,m.TIP,.276,.044,"brushed",16)
    for z,r in ((m.FOOT,.639),(25.24,.554),(32.591,.493),(36.15,.489),
                (40.117,.41),(42.346,.437),(47.664,.368),(52.303,.454)):
        p.cyl(0.,0.,z-.031,r,.074,"chrome",24)
    for z in (25.391,32.716,36.286,43.268,46.389):
        p.cyl(0.,0.,z,.625-.005*z,.056,"silver",24)


def panels(p):
    for j,(z,count,h,width,phase,tint) in enumerate([
            (m.BAND,4,1.311,.35,.32,"clad"),
            (40.196,5,1.317,.217,.693,"white_tile"),
            (43.991,6,1.684,.167,.129,"brushed"),
            (48.923,5,1.316,.266,.43,"brushed")]):
        for i in range(count):
            a=tau*i/count+phase
            r=.684 if j<3 else .572
            if (i+j)%3==0:r-=.086
            high=z+(.15 if j and i%2 else 0.)
            tilt=.086 if j==0 else .027
            for sign in (-1.,1.):
                offset=sign*.39*h
                p.tube(polar(.281,a,high+offset),
                       polar(r+sign*tilt,a,high+offset),.038,"silver",6)
            low=polar(r-tilt,a,high-h*.5)
            top=polar(r+tilt,a,high+h*.5)
            # Slanted boxed faces with visible dark return and pale cap.
            side=(-.5*width*sin(a),.5*width*cos(a),0.)
            corners=[(x+u*side[0]+v*cos(a),y+u*side[1]+v*sin(a),hh)
                     for x,y,hh in (low,top) for u,v in ((-1.,-.071),(-1.,.071),(1.,.071),(1.,-.071))]
            p.add(corners,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5)],tint)
            p.panel([corners[k] for k in (3,0,4,7)],"slate")
            if j%2:
                p.box(*polar(r-.153,a,high-.774),.211,width*.976,.387,"chrome",a)
    for j in range(4):
        a=j*tau/4+.267
        p.tube(polar(.532,a,36.147),polar(.437,a,45.52),.019,"silver",6)
        p.tube(polar(.439,a,46.051),polar(.433,a,49.94),.017,"silver",5)
        for z,r in ((36.21,.532),(40.143,.492),(45.46,.437),(46.091,.439),(49.91,.433)):
            p.tube(polar(.273,a,z),polar(r,a,z),.025,"slate",5)


def hanging(p):
    """The dark diagonal group seen between the shaft and the west
    parapet on 3-11. Combined silhouette only. Sag is illustrative.
    """
    from sentry_site import HUTS,world
    x,y,z=world(HUTS[0]+.045,-5.24,8.931)
    p.box(m.X+.454,m.Y+.24,15.813,.319,.536,.221,"rail")
    for j in range(5):
        u=(j-2)*.099
        def point(i):
            t=i/16.
            return ((m.X+.527)*(1.-t)+x*t,
                    (m.Y+.245)*(1.-t)+y*t+u,
                    15.806*(1.-t)+z*t-(1.81+.039*j)*t*(1.-t))
        for i in range(16):
            p.tube(point(i),point(i+1),.028,"ink" if j%2 else "iron",6)


def build(c,s):
    key=c.group(m.KEY,"西山路 · 林中白杆","prop","VR 2-17 B / 3-13 F / 3-11 L",
                (m.X,m.Y),"Estimated exterior. Terrain and base inferred.")
    plinth=c.part(key,"plinth")
    with plinth.at(m.X,m.Y):
        plinth.cyl(0.,0.,9.12,m.HALF,m.FOOT-9.12,"concrete",32)
        plinth.cyl(0.,0.,m.FOOT-.046,.787,.116,"silver",24)
        for i in range(16):
            plinth.cyl(*polar(.698,i*tau/16.,m.FOOT+.057),.037,.073,"brushed",6)
    c.obstacle(key,m.X,m.Y,2.*m.HALF,2.*m.HALF,9.1,m.TIP-9.1)
    main=c.part(key,"mast")
    with main.at(m.X,m.Y):shaft(main)
    for label,z,span,n in zip(("upper","lower"),(m.UPPER,m.LOWER),m.DIAMETERS,(12,18)):
        collar=c.part(key,label)
        with collar.at(m.X,m.Y):rim(collar,z,span,n)
    heads=c.part(key,"panels")
    with heads.at(m.X,m.Y):panels(heads)
    hanging(c.part(key,"lines"))
    c.camera("PoleTop","西山路 · 双环",(-504.6,172.74,54.428),(-519.53,156.97,48.462),33.)
    c.camera("PoleHill","西山路 · 林中白杆",(-564.74,202.74,43.02),(-518.1,156.5,26.99),22.)
    c.camera("PoleLower","西山路 · 疏枝与白杆",(-503.865,161.141,14.931),(-521.13,156.462,14.43),29.)
