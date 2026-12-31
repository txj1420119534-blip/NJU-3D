"""Unbranded four-door study. Wheels can be placed at separate heights."""
from math import sin,cos,pi,sqrt
import numpy as np

AXLE=1.356
TRACK=.798
R=.324


def wheel(p):
    # Axle positive X, tyre rests on z=0. Cap the rim slightly inward
    # from the sidewall. Black undercut for the brake drum.
    def revolve(profile,mat,n=24):
        for (u,r),(v,d) in zip(profile,profile[1:]):
            def ring(x,y):
                return [(x,y*cos(i*2*pi/n),R+y*sin(i*2*pi/n)) for i in range(n)]
            p.add(ring(u,r)+ring(v,d),[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat)
    revolve([(-.109,.184),(-.124,.272),(-.101,.31),(-.084,R),(.084,R),(.101,.31),
             (.122,.274),(.126,.235),(.109,.196)],"tread")
    revolve([(.108,.197),(.123,.218),(.126,.205),(.122,.186),(.113,.182)],"silver")
    p.tube((-.111,0,R),(.109,0,R),.203,"iron",24)
    for i in range(8):
        a=pi*.25*i
        p.tube((.127,0,R),(.114,.19*cos(a),R+.19*sin(a)),.019,"metal",6,end=.012)
    p.tube((.104,0,R),(.134,0,R),.063,"rail",12)
    p.tube((.132,0,R),(.136,0,R),.034,"silver",12)


def body(p,paint,*,tall=False):
    def loft(cuts,outline,face):
        last=None
        for spec in cuts:
            y=spec[0]
            ring=[(x,y,z) for x,z in outline(*spec)]
            if last:
                for j,point in enumerate(ring):
                    p.panel((last[j-1],ring[j-1],point,last[j]),face(j))
            else:p.panel(ring,face(-1))
            last=ring
        p.panel(ring[::-1],face(-2))
    # Curved rocker, wheel arch and bonnet all vary across the length.
    def sill(y):
        q=abs(abs(y)-AXLE)
        return .209 if q>=.385 else R+.027+sqrt(.385**2-q*q)
    def belt(y):
        return float(np.interp(y,[-2.272,-2.168,-1.981,-1.683,.95,1.516,1.974,2.198,2.286],
                   [.717,.897,.943,.984,.944,.931,.848,.738,.606]))
    def cross(y):
        base=sill(y)
        h=belt(y)
        w=float(np.interp(y,[-2.272,-2.144,-1.944,-1.528,1.356,1.942,2.134,2.286],
                                   [.656,.823,.896,.918,.929,.87,.813,.661]))
        r=[(w-.071,base),(w-.014,base+.039),(w+.008,base+(h-base)*.569),
           (w-.007,h-.103),(w-.039,h-.044),(w-.144,h-.009)]
        return r+[(0.,h+.024)]+[(-x,y) for x,y in r[::-1]]
    positions=[-2.272,-2.246,-2.171,-2.128,-2.03,-1.945,-1.886,-.46,.34,.863,1.927,
               2.034,2.131,2.193,2.241,2.286]
    for side in (-1,1):
        for d in (-.395,-.382,-.364,-.32,-.235,-.146,0.,.146,.235,.32,.364,.382,.395):
            positions.append(side*AXLE+d)
    loft([(q,) for q in sorted(positions)],cross,lambda j:paint if j else "dark")
    # The underside connects between the wells. The glasshouse is inset
    # below the painted roof rail and has separate screen pillars.
    p.box(0.,0.,.414,1.257,4.174,.327,"iron")
    p.box(0.,-.038,.238,1.672,1.953,.065,"dark")
    cuts=[(-1.847,.755,.964),(-1.726,.766,1.092),(-1.179,.697,1.403),
          (-.873,.692,1.469),(-.388,.699,1.507),(.239,.69,1.49),(.423,.706,1.423),
          (.896,.759,1.182),(1.209,.788,.985)]
    if tall:
        # Square tail and long roof of the utility vehicle. Keep the
        # same independent wheel placement as the standard car.
        cuts=[(-2.137,.792,.954),(-2.111,.777,1.322),(-2.021,.747,1.792),
              (-1.837,.752,1.845),(-.661,.749,1.856),(.146,.739,1.856),
              (.664,.736,1.796),(1.117,.789,1.446),(1.536,.803,.965)]
    def glass(y,w,z):
        return [(.832,.888),(.817,.946),(w,z-.058),(w-.071,z-.02),(0.,z),
                (.071-w,z-.02),(-w,z-.058),(-.817,.946),(-.832,.888)]
    def pane(j):
        if j in (-1,-2,0,1,8):return paint
        if j in (2,7):return "pane0"
        return "pane1"
    loft(cuts,glass,pane)
    loft(cuts[2:7],lambda y,w,z:[(w,z-.058),(w+.001,z-.018),(w-.065,z+.004),(0,z+.023),
                                   (.065-w,z+.004),(-w-.001,z-.018),(-w,z-.058)],lambda j:paint)
    for side in (-1,1):
        def at(x,y,z):return (side*x,y,z)
        for (y,w,h),(b,d,k) in zip(cuts,cuts[1:]):
            p.tube(at(w,y,h-.046),at(d,b,k-.046),.027,paint,8)
        if tall:
            p.tube(at(.668,-1.929,1.817),at(.642,.582,1.838),.036,"chrome",8)
            p.box(.68*side,-2.108,1.194,.104,.063,.452,"red")
            p.box(.833*side,-.95,1.04,.027,1.731,.046,"ink")
        for y in (-1.547,-.865,-.231,.934):
            w,h=(float(np.interp(y,*np.array(cuts).T[[0,i]])) for i in (1,2))
            p.tube(at(.817,y,.942),at(w,y,h-.036),.036 if y==-.231 else .019,"ink",7)
        for a,z in ((-.248,.736),(.819,.736)):
            p.tube(at(.928,a,.314),at(.922,a,z),.006,"dark",6)
            p.tube(at(.922,a,z),at(.892,a,.92),.006,"dark",6)
        for y in (-.879,.047):
            p.oval(*at(.922,y,.779),.019,.082,.026,"chrome",8,4)
        p.tube(at(.806,.792,.989),at(.991,.721,1.028),.035,"dark",8)
        p.oval(*at(1.003,.717,1.047),.104,.071,.053,paint,10)
        p.oval(*at(1.009,.681,1.041),.085,.039,.035,"mirror",9)
        # Lamp corners wrap around to the fenders.
        p.oval(*at(.641,2.182,.654),.184,.092,.068,"clerestory",12)
        p.oval(*at(.646,2.21,.666),.172,.074,.023,"metal",10)
        p.oval(*at(.621,-2.191,.697),.212,.088,.077,"red",12)
        p.oval(*at(.601,-2.223,.679),.123,.062,.014,"paper",10)
        p.box(.874*side,-.012,.242,.072,1.834,.077,paint)
    p.box(0.,2.258,.521,.958,.092,.287,"ink")
    for i in range(4):p.box(0.,2.304,.406+.071*i,.902,.019,.008,"rail")
    for i in (-1,1):
        p.box(0.,2.294*i,.517,.441,.049,.143,"blue")
        p.box(0.,2.237*i,.294,1.419,.119,.087,"iron")
        p.box(0.,2.284*i,.33,1.24,.068,.026,"chrome")


def standing(p,paint):
    body(p,paint)
    for side in (-1,1):
        for y in (-AXLE,AXLE):
            with p.at(side*TRACK,y,0.,0 if side>0 else pi):wheel(p)


def on_slope(c,key,s,poses,offset,*,tall=(),sizes=None):
    """Fit each rigid body to a plane through the four ground readings.

    Use separate wheel heights. The slight remaining departure from the
    fitted plane is taken up by the suspension. No remote height queries.
    """
    if sizes is not None and (len(sizes)!=len(poses) or min(sizes)<=0.):
        raise ValueError("One positive scale required per car")
    tyre=c.part(key,"tyre")
    wheel(tyre)
    for i,(x,y,a,colour) in enumerate(poses):
        scale=1. if sizes is None else sizes[i]
        place=[]
        for u in (-TRACK*scale,TRACK*scale):
            for v in (-AXLE*scale,AXLE*scale):
                xx=x+u*cos(a)-v*sin(a)
                yy=y+v*cos(a)+u*sin(a)
                h=s.z(xx,yy)+offset
                c.instance(tyre,xx,yy,h,a+(pi if u<0 else 0.),scale)
                place.append((u,v,h))
        u,v,z=np.array(place).T
        dx,dy=(t@z/(t@t) for t in [u,v])
        n=np.array([-dx,-dy,1.])
        n/=np.linalg.norm(n)
        right=np.array([1.,0.,dx])
        right/=np.linalg.norm(right)
        forward=np.cross(n,right)
        p=c.part(key,"vehicle_"+str(i))
        body(p,colour,tall=i in tall)
        # Keep the local axle centre at the centre of the wheel wells.
        points=(np.array(p.vertices)-[0,0,R])@np.stack([right,forward,n])+[0,0,R]
        p.vertices=list(map(tuple,points))
        c.instance(p,x,y,float(z.mean()),a,scale)
        width,depth=(1.971,4.624) if sizes is None else (2.244,4.641)
        c.obstacle(key,x,y,width*scale,depth*scale,float(z.min())-.047,
                   (1.974 if i in tall else 1.711)*scale,a)
