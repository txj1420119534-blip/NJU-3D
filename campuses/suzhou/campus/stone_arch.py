"""Masonry bridge over the narrow cut to the western pond, and the lake walk."""
from itertools import pairwise
from math import degrees,pi,sin,cos
import numpy as np
import shapely as sh
from geometry import rect
from three_frame import BASE,T
from arch_frame import (
    ANGLE,BORE,SPRING,LIFT,HALF,FLAT,STEP,STEPS,WIDTH,LEVEL,RISE,
    H,BEAM,LINE,at,cameras,ramp,spline)


def arch(p):
    # Coordinates follow the smaller crossing. Stone barrel and individual
    # voussoirs are built below the stair treads, without a horizontal soffit.
    w=WIDTH*.5
    def vault(x,y,z):return at(x,y,z)
    def cell(mat,x,X,y,Y,a,b,c,d):
        assert min(c-a,d-b)>.001
        p.solid(mat,[vault(u,v,h) for r,t in [(a,b),(c,d)]
                      for u,v,h in [(x,y,r),(X,y,t),(X,Y,t),(x,Y,r)]])
    def barrel(t,r=0.):
        return -(BORE+r)*cos(t),SPRING+(LIFT+r)*sin(t)
    def seat(x):
        return ramp(x)-.147
    for i in range(52):
        x,z=barrel(pi*i/52.)
        u,h=barrel(pi*(i+1)/52.)
        cell('limestone',x,u,-w,w,z,h,seat(x),seat(u))
    for k in (-1,1):
        x,u=sorted((k*BORE,k*HALF))
        cell('stone',x,u,-w,w,-1.32,-1.32,seat(x),seat(u))
        for i in range(STEPS):
            x=k*(HALF-i*STEP)
            u=x-k*STEP
            a,b=sorted((x,u))
            z=LEVEL+(i+1)*RISE/STEPS
            cell('step',a,b,-w+.012,w-.012,seat(a)-.026,seat(b)-.026,z,z)
            p.box('alabaster',*at(x-.04*k,0.,z),.068,WIDTH-.342,.009,ANGLE)
        # Abutment lip, offset from the waterside tread edge.
        p.box('stone',*at(4.88*k,0.,-.872),1.886,WIDTH+.309,.327,ANGLE)
    p.box('step',*at(0.,0.,LEVEL+RISE-.095),FLAT*2,WIDTH-.024,.19,ANGLE)
    for sign in (-1,1):
        # Upright cuts through the stone ring at the flanks of the arch.
        for i in range(27):
            a=pi*(i+.013)/27.
            b=pi*(i+.987)/27.
            def quoin(t,r,y):
                x,z=barrel(t,r)
                return vault(x,y,z)
            y,Y=sorted((sign*(w-.028),sign*(w+.081)))
            p.solid('ivory' if i%3 else 'alabaster',
                 [quoin(t,r,v) for r in (.006,.289) for t,v in [(a,y),(b,y),(b,Y),(a,Y)]])
        y=(w-.105)*sign
        # Open stone rails. Keep the deck crown level between the two flights.
        rail=[-HALF+STEP*i*2 for i in range(7)]+[FLAT+STEP*i*2 for i in range(7)]
        for i,u in enumerate(rail):
            z=ramp(u)
            p.box('ivory',*at(u,y,z+.54),.183,.205,1.268,ANGLE)
            p.box('limestone',*at(u,y,z+1.172),.235,.23,.091,ANGLE)
            p.box('alabaster',*at(u,y,z+1.226),.191,.192,.036,ANGLE)
            p.box('stone',*at(u,y,z+.192),.219,.237,.266,ANGLE)
        for a,b in pairwise(rail):
            for z,width,d,mat in [(.083,.236,.361,'ivory'),(.338,.139,.118,'cloud'),
                                  (.539,.076,.062,'ivory'),(.994,.171,.127,'alabaster')]:
                p.beam(mat,at(a,y,ramp(a)+z),at(b,y,ramp(b)+z),width,d)
            for t in (.325,.675):
                x=a*(1.-t)+b*t
                p.box('cloud',*at(x,y,ramp(x)+.709),.078,.079,.602,ANGLE)
    p.scene.avoid(p,[at(x,y)[:2] for x,y in rect(0.,0.,HALF*2+.7,WIDTH+.94)])


def path(m):
    # One continuous centreline, two bands of coping and low edge strips.
    # No tall fence is visible on this path in either reference.
    q,n=spline(LINE)
    w=BEAM*.5
    def strip(i,a,b,z0,z1,mat):
        def v(j,u):return tuple(q[j]+n[j]*u)
        m.prism(mat,[v(i,a),v(i+1,a),v(i+1,b),v(i,b)],z0,z1)
    dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    for i in range(len(q)-1):
        strip(i,-w+.129,w-.129,H-.45,H-.069,'base')
        strip(i,-w+.122,w-.122,H-.084,H,'step' if (i//5)%4 else 'cloud')
        for k in (-1,1):
            a,b=sorted((k*(w-.134),k*w))
            edge=min(1.,max(0.,(min(dist[i],dist[-1]-dist[i+1])-2.75)/1.47))
            strip(i,a,b,H-.25,H+.032*edge,'alabaster')
        if i%5==4:
            m.wall('limestone',q[i]+n[i]*(w-.137),q[i]-n[i]*(w-.137),H-.005,H+.002,.015)
        if i%13==2 and 6.<dist[i]<dist[-1]-5.8:
            for k in (-1,1):
                m.cylinder('base',*(q[i]+.682*k*n[i]),-1.284,H-.423,.129,10)
    shape=sh.LineString(q).buffer(w+.313,quad_segs=6)
    m.scene.avoid(m,list(shape.exterior.coords)[:-1])
    return float(dist[-1])


def landings(m):
    from terrain import fill
    # One apron folds north into the promenade. The second links the lake
    # walk to the public footway at the corner of the ring road.
    fore=sh.union_all([sh.LineString(xy).buffer(w,quad_segs=5) for xy,w in [
        ([at(-7.369)[:2],(91.47,203.117)],2.475),
        ([at(7.536)[:2],(107.873,219.043)],2.773),
        ([(107.315,213.452),(109.418,214.791),(119.415,214.418)],2.479),
        ([(106.926,218.631),(104.145,223.71),(103.538,229.643),
          (106.121,235.632),(106.741,247.36)],1.952),
        ([(205.069,193.82),(205.872,180.612),(205.119,180.432)],1.822),
        ([(191.154,247.809),(205.438,247.743)],2.113),
        ([(157.589,205.85),(157.612,214.639)],2.326),
        ([(179.861,207.128),(180.364,213.563)],1.919)]]).buffer(.995).buffer(-.995)
    fill(m,'walk',fore,.048)
    for shape in sh.get_parts(fore):
        xy=list(shape.exterior.coords)
        for a,b in pairwise(xy):
            if np.linalg.norm(np.subtract(a,b))>.021:m.wall('stone',a,b,-.177,.047,.088)
        m.scene.avoid(m,xy[:-1])


def young(m,park):
    from auditorium import support
    for j,(x,y) in enumerate([(117.1,211.428),(123.4,209.887),(130.44,207.725),
            (137.62,205.778),(145.238,203.821),(152.248,202.726),(159.96,201.957),
            (166.83,202.279),(173.98,202.945),(181.064,202.647),(188.33,202.08),
            (195.45,200.802)]):
        park.local(m,'tree',x,y,-.086,1.337*j,k=.877+.094*cos(4.*j),conf=(2,4,1,3)[j%4],mode='shore')
        support(m,x,y)


def build(s,park):
    def part(k,key):
        return s.site('10_places',k,'丽泽湖 | '+key,*BASE,deg=degrees(T),tags=(52,))
    arch(part('lize_bridge','北汊石拱桥'))
    length=path(part('lize_bridge_curve','临水曲径'))
    apron=part('lize_bridge_apron','北岸接坡')
    landings(apron)
    young(apron,park)
    cameras(s)
    s.meta['stone_arch']=dict(deck=length,width=BEAM,crown=RISE+LEVEL,span=BORE*2,
                              ends=[at(-HALF),at(HALF)],risers=STEPS,origin='research_3')
