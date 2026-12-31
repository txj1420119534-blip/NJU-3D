"""Paved link between Jinling Avenue and Xishan Road.

West road and paths clip to the terrain mesh. A taper ends in the
inclined forest, followed by separate stone treads and a small fan.
"""
from math import cos,sin,atan2,hypot
from random import Random
import numpy as np
import shapely as sh

import banks
import ridge_steps as r
from ribbons import cover,lane


def shift(q,d):
    x,y,_,a=q
    return x-sin(a)*d,y+cos(a)*d


def approach():
    """The upper land narrows from 2.74 m to the clear stair width."""
    axis=r.TRAIL+[r.start()]
    a,b=[],[]
    for i,(x,y) in enumerate(axis):
        x1,y1=axis[max(0,i-1)]
        x2,y2=axis[min(len(axis)-1,i+1)]
        yaw=atan2(y2-y1,x2-x1)
        f=max(0.,min(1.,(-522.-x)/10.))
        d=.5*(r.WIDTH+(r.PATH-r.WIDTH)*f)
        row=x,y,0.,yaw
        if i==len(axis)-1:row=x,y,0.,r.flight()[0][3]
        a.append(shift(row,-d))
        b.append(shift(row,d))
    return sh.Polygon(a+b[::-1])


def end_row():
    x,y=banks.LINE[0]
    u,v=banks.LINE[1]
    return x,y,r.BASE,atan2(v-y,u-x)


def toe():
    row=r.flight()[-1]
    stop=end_row()
    def edge(t):
        return [shift(row,t*r.WIDTH*.5),(-489.60,131.551+t*.892),
                (-488.862,131.499+t*1.156),(-488.231,131.439+t*1.635),
                shift(stop,t*banks.WIDTH*.5)]
    return sh.Polygon(edge(-1)+edge(1)[::-1])


def fork(s,entry,avenue):
    import yun_drive
    bend=entry.buffer(3.05,cap_style="flat").union(sh.Point(r.TRAIL[0]).buffer(3.05))
    bend=bend.difference(avenue)
    ramp=sh.LineString(r.LINK)
    spur=ramp.buffer(1.26,cap_style="flat").intersection(sh.box(-646.,113.33,-620.,140.))
    lane(s,"西环道",entry,6.1)
    lane(s,"竹山西岔",ramp,2.52)
    lane(s,"竹山北径",sh.LineString([*r.TRAIL,r.start()]),r.PATH)
    road=approach()
    path=road.union(spur).difference(bend)
    rim=bend.difference(bend.buffer(-.184))
    rim=rim.difference(sh.union_all([avenue.buffer(.08),spur.buffer(.32),road.buffer(.28)]))
    cover(s,s.p,bend,"service",.067,adjust=yun_drive.tie)
    cover(s,s.grades,rim,"edge",.091,adjust=yun_drive.tie)

    def high(xy,h):
        x,y=xy.T
        # Match the square cut across the fork and the northern edge of
        # the clinic lane. Flatten the short land near the stair.
        lift=np.where(x<-623.,yun_drive.tie(xy,h-.01),h)
        lift-=.016*np.clip((117.-y)/3.67,0.,1.)
        f=np.clip((x+535.)/5.1,0.,1.)
        return lift+(r.TOP-lift)*f*f*(3.-2.*f)

    # Deep skirt at the head, where the grid passes below the first step.
    cover(s,s.paths,path,"walk",.568,adjust=lambda xy,h:high(xy,h-.568+r.OFFSET))
    return road


def turnout(s,key):
    p=s.c.part(key,"landing")
    q=toe()
    box=r.flight()[-1]
    x,y,_,a=end_row()
    lane(s,"竹山东阶",sh.LineString([r.start(),*[v[:2] for v in r.flight()],(x,y)]),r.WIDTH)

    def height(xy,h):
        x0,y0,_,u=box
        dx=(xy[:,0]-x0)*cos(u)+(xy[:,1]-y0)*sin(u)
        dy=(x-xy[:,0])*cos(a)+(y-xy[:,1])*sin(a)
        return r.BASE+np.clip(dx/(dx+dy),0.,1.)*(h-r.BASE)

    cover(s,p,q,"light_walk",.088,adjust=height)
    return q


def flight(c,k):
    body=c.part(k,"risers")
    caps=c.part(k,"flags")
    lip=c.part(k,"nosing")
    ribs=c.part(k,"grooves",1)
    w=.5*r.WIDTH
    rows=r.flight()
    a=(*r.start(),r.TOP,rows[0][3])
    rng=Random(5701)
    for i,b in enumerate(rows):
        z=b[2]
        depth=hypot(b[0]-a[0],b[1]-a[1])

        def xy(t,d):
            x,y=shift(a,d)
            u,v=shift(b,d)
            return u+(x-u)*t/depth,v+(y-v)*t/depth

        def rim(s,t,d=w):
            return [xy(t,-d),xy(s,-d),xy(s,d),xy(t,d)]

        # Small joint reveals above a buried stone plinth. A single
        # closed plinth per riser, independent of the visible flat slabs.
        # Lap the next lower block under its predecessor's 9 mm setback.
        # Keep the heel clear of the preceding exposed vertical face.
        body.prism(rim(.009,depth+(.014 if i else 0.),w-.013),z-1.16,z-.047,"socle")
        caps.prism(rim(.027,depth,w-.002),z-.049,z-.009,"smoke")
        caps.prism(rim(.129,depth if i==0 else depth-.009),z-.009,z,rng.choice(
            ("light_walk","light_walk","stone","sandbed","plaza")))
        # A 12 mm vertical bevel carried over 18 mm in plan. Allow
        # for the shorter run on the inside of each bend.
        profile=[(.0,-.055),(.0,-.012),(.018,0.),(.124,0.),(.124,-.055)]
        pts=[(*xy(t,d),z+h) for d in (-w,w) for t,h in profile]
        joins=[(k,k+5,(k+1)%5+5,(k+1)%5) for k in range(5)]
        lip.add(pts,[(0,1,2,3,4),(9,8,7,6,5),*joins],rng.choice(
            ("schist","slate","gneiss","rock")))
        for u in (.027,.054,.081):
            ribs.panel([(*v,z+.0012) for v in rim(u,u+.005,w-.046)],"shadowline")
        a=b


def throat(s,sign):
    """Bring the upper soil from below grade to the first step.

    The cross-section follows the same variable width and heading
    as the walkway. Keep the inner 23 mm under the vertical skirt.
    """
    axis=r.TRAIL+[r.start()]
    for i in range(-6,-1):
        x,y=axis[i]
        x0,y0=axis[i-1]
        x1,y1=axis[i+1]
        a=atan2(y1-y0,x1-x0)
        row=x,y,r.TOP,a
        f=max(0.,min(1.,(-522.-x)/10.))
        width=.5*(r.WIDTH+(r.PATH-r.WIDTH)*f)
        w=width+(.804 if i< -3 else .859)
        ring=[]
        for j,d in enumerate((width-.023,width+.215,w-.42,w)):
            u,v=shift(row,sign*d)
            ground=s.z(u,v)
            h=(r.TOP-.089,r.TOP-.128,ground+.023,ground-.103)[j]
            if i==-6:h=ground-.084
            if i==-5 and j<2:h=min(h,ground+.049)
            ring.append((u,v,h))
        yield ring


def shoulders(c,k,s):
    """Backfill each cheek and let the feathered far edge enter the soil."""
    p=c.part(k,"verge")
    rows=r.flight()
    last=len(rows)
    rng=Random(5702)
    for sign in (-1,1):
        def extend(last,span):
            if last:
                for j,mat in enumerate(("dirt","terrain5","terrain3")):
                    poly=[last[j],span[j],span[j+1],last[j+1]]
                    p.panel(poly if sign==1 else poly[::-1],mat)
            return span

        previous=None
        for cross in throat(s,sign):
            previous=extend(previous,cross)
        for n,q in enumerate([(*r.start(),r.TOP,rows[0][3]),*rows]):
            x,y,z,angle=q
            t=r.WIDTH*.5
            high=z-(.096 if n==0 else .216)
            w=1.847+.612*(s.step/8.)+rng.uniform(-.187,.184)
            if n in (0,last):w=1.59
            def tie(d,lift):
                a,b=shift(q,sign*d)
                return a,b,s.z(a,b)+lift
            span=[(*shift(q,sign*(t-.023)),high),
                  (*shift(q,sign*(t+.215)),high+rng.uniform(-.058,.042)),
                  tie(w-.42,.024),tie(w,-.082)]
            previous=extend(previous,span)
        # The lower lip turns under the widening fan. Bury this last
        # transverse edge too, even in the 8 m preview terrain.
        span=[]
        for a,b,h in previous:
            u,v=a+.502*cos(angle),b+.502*sin(angle)
            span.append((u,v,s.z(u,v)-.119))
        extend(previous,span)


def lantern(c,k,s):
    x,y=r.LAMP
    z=r.TOP-.068
    p=c.part(k,"pathLamp")
    p.cyl(x,y,z-.724,.2,.821,"rock",10)
    p.frustum(x,y,z+.092,.148,.091,.211,"jade_shadow",12)
    p.cyl(x,y,z+.281,.065,1.766,"jade_roof",12)
    for h in (.344,.504,1.864,1.985):
        p.cyl(x,y,z+h,.074,.034,"jade_lite",12)
    p.frustum(x,y,z+2.018,.081,.197,.089,"jade_roof",16)
    p.frustum(x,y,z+2.103,.161,.247,.229,"frost",16)
    for a in (0.,1.571,3.142,4.712):
        p.tube((x+.174*cos(a),y+.174*sin(a),z+2.103),
               (x+.268*cos(a),y+.268*sin(a),z+2.362),.014,"jade_shadow",5)
    p.frustum(x,y,z+2.328,.434,.424,.064,"jade_ridge",24)
    p.frustum(x,y,z+2.391,.424,.142,.117,"jade_roof",24)
    p.cyl(x,y,z+2.502,.135,.034,"jade_lite",16)
    c.obstacle(k,x,y,.387,.387,s.z(x,y)-.12,2.667)


def cameras(c):
    def view(k,name,eye,aim,f):
        c.camera("Wood"+k,"竹山 · "+name,eye,aim,f)
    view("Plan","林间横径",(-547.821,75.73,98.54),(-557.77,135.18,5.74),24.)
    view("Plan2","石阶全段",(-502.821,108.73,40.54),(-503.4,130.88,7.34),32.)
    view("Low","西山路望山",(-489.551,131.387,6.322),(-503.821,131.41,7.597),26.)
    view("Mid","弯阶",(-499.46,131.55,8.074),(-518.516,125.57,9.803),22.)
    view("High","坡顶望东",(-517.927,123.834,11.597),(-503.721,131.432,6.383),21.)
    view("Side","踏面与坡脚",(-508.138,136.41,11.135),(-504.272,130.541,7.221),26.)
    view("Back","林下望球场",(-490.238,131.476,6.427),(-467.557,131.281,4.471),24.)
    view("Bend","入林",(-536.89,123.361,11.92),(-515.721,122.583,9.152),21.)
    view("Crown","林间灯",(-530.511,121.228,11.981),(-521.583,122.754,11.609),23.5)
    view("Shade","竹影",(-552.475,134.391,10.955),(-568.738,130.327,9.32),21.)


def guide(s,first,second,key):
    """Walking surface. Omit vertical boundaries and engraved joints.
    Keep the exported sloping triangles intact.
    """
    tiles=[]
    a=(*r.start(),r.TOP,r.flight()[0][-1])
    for b in r.flight():
        # The eroded nose bevel, bedding joints and individual stone
        # surface details stay within the level walking envelope.
        pts=[(*shift(row,w*r.WIDTH*.5),b[2]) for row,w in
             ((a,-1),(b,-1),(b,1),(a,1))]
        tiles.extend([[pts[0],pts[1],pts[2]],[pts[0],pts[2],pts[3]]])
        a=b
    for p,start in ((s.p,first),(s.paths,second),(s.c.part(key,"landing"),0),
                    (s.c.part(key,"verge"),0)):
        faces=np.asarray(p.faces[start:])
        points=np.asarray(p.vertices)[faces].astype("f4").astype(float)
        x,y,z=points.transpose(1,0,2)
        tiles.extend(points[np.cross(y-x,z-x)[:,2]>1.e-7])
    return np.asarray(tiles).reshape(-1,9).round(6).tolist()


def build(s,entry,avenue):
    c=s.c
    key=c.group(r.KEY,"竹山北径 · 弧形石阶","road","VR 3-11 left",(-506.87,129.48))
    idx=len(s.reserve)
    before=len(s.p.faces),len(s.paths.faces)
    fork(s,entry,avenue)
    turnout(s,key)
    flight(c,key)
    shoulders(c,key,s)
    lantern(c,key,s)
    cameras(c)
    c.wood_steps=guide(s,*before,key)
    # Reserve the original corridor only for the legacy nursery. Siting
    # and paths still use the new lane outlines and the hillside survey.
    s.reserve[idx:]=[sh.LineString(r.old_axis()).buffer(4.2)]
