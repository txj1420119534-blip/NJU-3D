"""Monument to minor planet 3901, estimated from NJU 421451 and VR.

The stepped base, bowed ribs, stone joints, numerals and metal crown are
independent meshes. Positions, relief style and finishes are approximate.
"""
from math import cos,sin,pi,tau,acos,hypot
from random import Random

from aster import X,Y,Z,TIP,COLLAR,RINGS
from details import sign
from forms import Part
from materials import MAT


def drum(p,radius,z,h,inner,count,salt):
    """Closed stone course with a narrow arris and a warmer slab surface.

    Generate the tread directly on the solid. Two coplanar material
    bands meet on shared vertices, with no floating paving overlay.
    """
    n=192
    edge=.161 if salt==0 else .047
    profile=((radius-.009,z-.002),(radius,z+.017),(radius,h-.007),
             (radius-.014,h),(radius-edge,h),(inner,h))
    rings=[(cos(tau*j/n),sin(tau*j/n)) for j in range(n)]
    v=[(u*r,v*r,t) for r,t in profile for u,v in rings]
    faces=[tuple(reversed(range(n)))]
    # Face order is also used for the small block-to-block tonal change.
    colors=[]
    for row in range(len(profile)-1):
        for i in range(n):
            a=row*n
            b=(i+1)%n
            faces.append((a+i,a+b,a+b+n,a+i+n))
            course=i*count//n
            if row==0:mat="star_seat"
            elif row==1:mat=("star_rim","star_rim","star_lip")[(course+salt)%3]
            elif row in (2,3):mat="star_lip"
            else:mat="star_tile"+str((7*course+salt+course//5)%4)
            colors.extend([MAT[mat]]*2)
    faces.append(tuple(range(5*n,6*n)))
    first=len(p.materials)
    p.add(v,faces,"star_tile0")
    start=first+n-2
    p.materials[start:start+len(colors)]=colors


def base(c,key):
    p=c.part(key,"plinth")
    detail=c.part(key,"base_joints",1)
    last=-.123
    with p.at(X,Y,Z),detail.at(X,Y,Z):
        for j,(r,h) in enumerate(RINGS):
            inner=RINGS[j+1][0] if j<len(RINGS)-1 else .653
            count=(48,32,24,16)[j]
            drum(p,r,last,h,inner-.029,count,j)
            for i in range(count):
                with detail.at(yaw=tau*i/count):
                    detail.top((r+inner-.012)*.5,0,h+.0018,r-inner-.021,.0051,"dryjoint")
                    detail.tube((r+.001,0,last+.014),(r+.001,0,h-.009),.0037,"dryjoint",4)
            last=h


def ashlar(p,z,h,width,material,yaw=0,depth=None):
    """Solid square blocks with small bevels and a recessed continuous bed."""
    a=width*.5
    b=(depth or width)*.5
    levels=((z-.002,.014),(z+.019,0),(h-.022,0),(h,.014))
    rings=[]
    for t,d in levels:
        x,y=a-d,b-d
        f=.019
        rings.extend([(x-f,-y,t),(x,-y+f,t),(x,y-f,t),(x-f,y,t),
                      (-x+f,y,t),(-x,y-f,t),(-x,-y+f,t),(-x+f,-y,t)])
    faces=[tuple(reversed(range(8))),tuple(range(24,32))]
    for i in range(3):
        for j in range(8):
            u,v=i*8+j,i*8+(j+1)%8
            faces.append((u,v,v+8,u+8))
    with p.at(yaw=yaw):
        p.add(rings,faces,material)


def spindle(c,key):
    p=c.part(key,"axis")
    detail=c.part(key,"relief",1)
    with p.at(X,Y,Z),detail.at(X,Y,Z):
        ashlar(p,RINGS[-1][1],1.063,1.384,"alabaster")
        ashlar(p,1.063,2.09,1.299,"marble_warm")
        for i in range(4):
            z=2.09+i*.75
            ashlar(p,z,z+.75,1.288,"alabaster" if i%2 else "porcelain")
        # South is the inscribed face. VR 1-18_b shows plain courses on the
        # back. The very light shapes are ambiguous. Keep the relief separate.
        for i,ch in enumerate("3901"):
            z=4.614-i*.681
            if i<3:
                detail.tube((0,-.639,z),(0,-.701,z),.278,"alabaster",40,end=.263)
            else:
                detail.box(0,-.672,z,.316,.066,.549,"alabaster")
            sign(detail,ch,0,-.699,z,.546,"pearl",thick=.019)
        ashlar(p,5.09,5.919,1.428,"alabaster",pi/4)
        ashlar(p,5.919,6.812,1.38,"porcelain",pi/4)
        ashlar(p,6.812,COLLAR,1.253,"alabaster",pi/4)
        z=COLLAR
        # Stepped octagonal silhouette; the waist switches from the corner
        # facing the avenue to a flat and back to a corner.
        for h,w,a in ((8.016,1.051,pi/4),(8.886,1.032,pi/4),(9.658,.991,0),
                      (10.47,.936,pi/4),(11.147,.895,pi/4),
                      (11.69,.736,pi/4),(12.172,.627,pi/4)):
            ashlar(p,z,h,w,"alabaster",a)
            z=h
        p.frustum(0,0,z-.012,.263,.234,.121,"brushed",12)
        p.cyl(0,0,12.223,.125,TIP-12.223,"brushed",16)
        for j in range(4):
            with p.at(yaw=j*pi/2+pi/4):
                p.box(.153,0,12.948,.127,.128,1.504,"brushed")
                p.box(.218,0,12.916,.024,.031,1.398,"rail")
                # Solid tapering arms and a folded ridge at the cross.
                p.add([(.032,-.087,13.215),(.032,.087,13.215),
                       (.614,.041,13.753),(.614,-.041,13.753),
                       (.039,-.05,13.848),(.039,.05,13.848)],
                      [(0,1,2,3),(3,2,5,4),(0,4,5,1),(0,3,4),(2,1,5)],"brushed")
                p.tube((.095,0,13.60),(.074,0,TIP-.026),.05,"chrome",6,end=.031)
    c.obstacle(key,X,Y,1.43,1.49,Z,TIP)


def arc(c,key):
    p=c.part(key,"arches")
    parts=c.part(key,"courses",1)
    # The arches have a broad radial face with a much narrower reveal.
    # The side-profile course edges rise from the plinth then shoulder
    # into the keystone below the stack. Both edges are continuous.
    foot=RINGS[1][1]-.001
    def outer(a):
        return 5.991*cos(a),foot+(6.566-foot)*sin(a)
    def inner(a):
        return 3.837*cos(a),foot+(5.899-foot)*sin(a)
    def half(z):
        return .414+.087*z/6.3
    edge=acos(1.985/5.991)
    hole=acos(.273/3.837)
    shape=[outer(edge*j/44) for j in range(45)]
    shape.extend([(1.985,7.007),(1.632,7.063),(1.242,7.168),(.77,7.334),
                  (.316,COLLAR),(.273,COLLAR)])
    shape.extend([inner(hole*j/42) for j in range(42,-1,-1)])
    section=Part("section","flank",0)
    section.prism(shape,-1.,1.,"alabaster")
    for j in range(4):
        angle=pi*.25+j*pi*.5
        with p.at(X,Y,Z,angle),parts.at(X,Y,Z,angle):
            p.add([(x,-u*half(z),z) for x,z,u in section.vertices],
                  section.faces,"alabaster")
            for a in (.19,.405,.613,.812,1.004,1.177):
                x,z=outer(a)
                u,h=inner(a)
                parts.tube((x,-half(z),z),(x,half(z),z),.009,"dryjoint",5)
                for side in (-1,1):
                    parts.tube((x,side*half(z),z),(u,side*half(h),h),.0065,"dryjoint",5)
                parts.tube((u,-half(h),h),(u,half(h),h),.008,"dryjoint",5)
        c.obstacle(key,X+4.731*cos(angle),Y+4.731*sin(angle),2.542,.96,Z,3.114,angle)


def forecourt(c,key):
    p=c.part(key,"apron",1)
    rng=Random(3901)
    # Dark grey slab paving on the north and south sides of the podium.
    # The grass behind the sculpture is uninterrupted across the axis.
    x0,x1=X-9.78,X+9.78
    y0,y1=-83.28,-65.96
    p.block(x0,x1,y0,y1,Z-.09,Z-.004,"joint")
    dx,dy=(x1-x0)/31,(y1-y0)/54
    for j in range(54):
        for i in range(32 if j%2 else 31):
            a=max(x0,x0+dx*(i-.5*(j%2)))
            b=min(x1,x0+dx*(i+1-.5*(j%2)))
            x=(a+b)*.5;y=y0+dy*(j+.5)
            if hypot(x-X,y-Y)<RINGS[0][0]-.38:continue
            p.top(x,y,Z,b-a-.006,dy-.006,rng.choice(("flag_light","flag_dusk","flag_grey","flag_hint")))
    # A narrower paved walk continues between two parallel hedges.
    for i in range(16):
        x=X+(i-7.5)*.637
        for j in range(19):
            y=y0-(j+.5)*.629
            p.top(x,y,Z+.002,.629,.621,rng.choice(("stair","plaza2","pitch")))
    for side in (-1,1):
        # Southern ends stop at the angled walk across the lawn.
        end=-93.657 if side<0 else -95.294
        p.box(X+side*5.19,(y0+end)*.5,Z+.016,.172,y0-end,.118,"stone")
        # The outer edging joins the brick path and parking strip.
        # A high continuous kerb across both junctions blocks the walk.
        p.box(X+side*9.731,-74.64,Z-.0505,.133,17.43,.109,"stone")


def star(c):
    key=c.group("star","南京大学星 · 3901","prop",
                "NJU 421451 · VR 1-03 / 1-07 / 1-08 / 1-18",xy=(X,Y))
    base(c,key)
    spindle(c,key)
    arc(c,key)
    forecourt(c,key)
