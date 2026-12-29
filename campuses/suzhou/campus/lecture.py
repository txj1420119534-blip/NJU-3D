"""Two red fan-shaped volumes east of the west teaching street.

Outer corners from V124/V125. Public interior, upper flight, stage and
provisional seats are editable alternatives until as-built drawings exist.
"""
from math import cos,sin,pi,radians,atan2,hypot
import numpy as np
import shapely as sh

from civic import SCHOOL,xyz
from contour import extrude
from facade import glazed
from school_lounge import part
from geometry import GRID,lerp

X,Y=5.89043,5.92336
OUT,IN=42.76644,19.51943
A,B=76.34418,75.54196
H={1:17.021,-1:10.313}
F=.051
STOREY=5.283
CLIP=-27.815
END=166.3
FLIGHTS=[(90.,112.),(122.,144.)]
SLOTS=[(94.,97.6),(106.45,109.85),(122.5,126.25),(147.4,151.)]
FRONT=26.91
ROW=1.1
RISE=.316
COUNT=10


def local(k,r,t):
    a=radians(t)
    return X+r*cos(a),k*(Y+r*sin(a))


def curve(k,r,t,u,n):
    return [local(k,r,j) for j in np.linspace(t,u,n+1)]


def strip(k,r,R,t,u,n=12):
    return sh.Polygon(curve(k,r,t,u,n)+curve(k,R,u,t,n))


def outline(k,delta=0.):
    front=curve(k,IN+delta,B,END,33)
    back=curve(k,OUT-delta,A,END,48)
    footprint=sh.Polygon(front+back[::-1]).intersection(sh.box(CLIP+delta,-55.,32.,55.))
    return footprint,front,back


def glazing(p,k,n,r,pts,face,top):
    """Window wall with a separate deep baffle at every structural line."""
    inner=r==IN
    for j,(a,b) in enumerate(zip(pts,pts[1:])):
        if min(a[0],b[0])<CLIP:
            if a[0]<CLIP:break
            b=lerp(a,b,(CLIP-a[0])/(b[0]-a[0]))
        x,y=lerp(a,b,.5)
        t=atan2(y-k*Y,x-X)
        maroon=j%4==2
        # Reserve two entrance bays towards the garden in C only.
        door=k==1 and inner and j in (8,9,10,11)
        zlow=3.83 if door else F
        glazed(p,a,b,zlow,top-.631,1.75,'clear' if not maroon else 'merlot',
               'anodized',splits=1,mull=.079,cross=2*n-1)
        if door:p.wall('winery',a,b,3.531,3.872,.66)
        else:p.wall('rosemetal',a,b,F,.269,.429)
        p.wall('rosemetal',a,b,top-.832,top,.492,.018)
        for i in range(1,n):
            h=i*(STOREY if k==1 else 4.815)
            p.wall('merlot',a,b,h-.636,h+.21,.318)
            p.wall('rosemetal',a,b,h-.236,h+.117,.414)
        if j not in (9,10,11) or not door:
            q=atan2(a[1]-k*Y,a[0]-X)
            p.box('rosemetal',a[0]+face*.377*cos(q),a[1]+face*.377*sin(q),
                  (top+F)*.5,1.036,.187,top-F,q)
        else:
            p.box('rosemetal',a[0],a[1],(top+3.682)*.5,.877,.172,top-3.682,t)
        # Fixed transoms and a divided spandrel just behind the fins.
        if j%3==1:
            p.wall('rosemetal',a,b,top-2.054,top-.736,.094)
        if j%6==2:
            p.wall('iron',a,b,top-2.133,top-2.057,.16)


def sides(p,k,face,top):
    for a,b in [(local(k,IN,B),local(k,OUT,A)),
                (local(k,IN,END),(CLIP,k*(Y+(X-CLIP)*sin(radians(END))/-cos(radians(END)))) )]:
        r=hypot(a[0]-b[0],a[1]-b[1])
        c,d=(lerp(a,b,w/r) for w in (2.59,6.17))
        p.wall('rosemetal',a,c,F,top,.483)
        p.wall('rosemetal',c,d,3.634,top,.483)
        p.wall('rosemetal',d,b,F,top,.483)
        p.wall('merlot',c,d,3.512,4.511,.521)
        for t in np.linspace(0.,1.,max(3,int(r/1.711))):
            q=lerp(a,b,t)
            h=.32 if t*r<2.594 or t*r>6.161 else 3.732
            p.box('winery',*q,(h+top)/2,.531,.573,top-h)
        for v in range(1,3 if k==1 else 2):
            z=v*STOREY
            p.wall('winery',a,b,z-.219,z+.134,.564)
    edge=[q for q in face.exterior.coords if abs(q[0]-CLIP)<.001]
    left=sorted(set(edge))
    assert len(left)==2
    p.wall('rosemetal',*left,F,top,.422)
    # Projecting service tower at the short, west return.
    h=top+1.215
    p.slab('rosemetal',-30.028,k*15.478,-25.192,k*22.282,F,h)
    p.slab('roof_plant',-29.713,k*15.766,-25.506,k*22.068,h,h+.038)
    p.box('merlot',-27.73,k*15.452,top/2,.982,.106,top-1.479)
    for j in range(2):
        p.box('gunmetal',-30.011,k*(17.876+j*2.431),top/2,.214,.384,top-.912)


def envelope(p,k):
    face,front,back=outline(k)
    top=H[k]
    n=3 if k==1 else 2
    extrude(p,'terrazzo',face,-.217,F)
    extrude(p,'ivory',face,top-1.102,top-.693,base='white')
    extrude(p,'rosemetal',face.difference(face.buffer(-.403)),top-.847,top)
    glazing(p,k,n,IN,front,-1,top)
    glazing(p,k,n,OUT,back,1,top)
    sides(p,k,face,top)
    # Roof loggia, planter beds and dark louvres. V125 shows a pale
    # terrace on both buildings, with planting confined to the perimeter.
    for r,R,a,b in [(20.5,22.12,96.,138.),(38.16,41.52,82.,95.),
                    (29.,32.35,147.,161.),(23.,34.17,78.85,84.74)]:
        bed=strip(k,r,R,a,b,11)
        extrude(p,'stone',bed,top-.717,top-.397)
        extrude(p,'fern',bed.buffer(-.12),top-.403,top-.343)
    for d in np.linspace(38.994,41.232,7):
        path=curve(k,d,106.,127.,12)
        p.path('anodized',path,.267,.092,top-.312)
    for t in (106.,113.,120.,127.):
        p.wall('steel',local(k,38.92,t),local(k,41.35,t),top-.7,top-.353,.143)
    return face


def winding_stair(m,t,u,z):
    """Arc stairs with separate continuous soffit and landings at each end."""
    n=32
    r,R=24.12,27.42
    dz=STOREY/n
    for j in range(n):
        a=t+(u-t)*j/n
        b=t+(u-t)*(j+1)/n
        h=z+dz*j
        pts=[local(1,r,a),local(1,R,a),local(1,R,b),local(1,r,b)]
        m.prism('step',pts,h-.159,h+dz)
        m.inclined('alabaster',pts,[h,h,h+dz,h+dz],.239)
        m.wall('brass',pts[0],pts[1],h+dz,h+dz+.004,.028)
    for rad in (r,R):
        for j in range(12):
            a=local(1,rad,t+(u-t)*j/12)
            b=local(1,rad,t+(u-t)*(j+1)/12)
            m.rail((*a,z+STOREY*j/12),(*b,z+STOREY*(j+1)/12),1.141,.99,'brass',True)
            m.rail((*a,z+STOREY),(*b,z+STOREY),1.135,1.12,'gunmetal',True)
    m.rail((*local(1,r,t),z+STOREY),(*local(1,R,t),z+STOREY),1.134,1.24,'gunmetal',True)


def gallery(s,park,face):
    from entrance import library
    m=part(s,'lecture_c_gallery','C 区弧梯、通廊与自习区')
    pod=s.part('04_science','teaching_tables','教学楼 | C 区四人桌',proto=True,tags=(3,))
    library(pod,0.,0.,0.)
    for i,(t,u) in enumerate(FLIGHTS):
        shape=face.difference(strip(1,24.114,27.426,t,u,32))
        z=F+i*STOREY
        extrude(m,'terrazzo',shape,z+STOREY-.299,z+STOREY,base='white',edge='oak')
        winding_stair(m,t,u,z)
    for i in range(3):
        z=F+STOREY*i
        for t in (88.,104.,119.,134.):
            for r in (31.36,36.738):
                m.box('alabaster',*local(1,r,t),z+2.527,.613,.613,5.092,radians(t))
        for r in (32.969,38.676):
            for j,t in enumerate((82.5,93.,100.5,112.,124.,131.)):
                pod.add(*xyz(SCHOOL,*local(1,r,t),z),GRID+radians(t))
                m.box('opal',*local(1,r,t),z+4.738,3.981,.139,.088,radians(t))
        for j,t in enumerate((87.,114.,141.)):
            park.local(m,'human',*local(1,21.271,t),z,radians(t)+.486*i,conf=(i+j)%6)


def stage(m):
    podium=strip(-1,20.67,24.442,104.,144.,23)
    extrude(m,'oak',podium,F-.06,F+.473,edge='teak')
    for j in range(2):
        stair=strip(-1,24.413,25.149-.339*j,120.,129.1,8)
        extrude(m,'teak',stair,F-.051,F+.157*(j+1),edge='oak')
    for j in range(15):
        a=local(-1,21.28,108.5+j*2.053)
        b=local(-1,21.28,108.5+(j+1)*2.053)
        m.wall('ink',a,b,.51,6.873,.287)
        m.wall('oak',a,b,.552,1.607,.424)
        m.wall('teak',a,b,6.574,7.163,.359)
        if j in range(2,13):
            # Curved screen and a custom, non-text diagram.
            q=local(-1,21.474,108.5+j*2.053)
            w=local(-1,21.474,108.5+(j+1)*2.053)
            m.wall('opal',q,w,2.211,6.216,.056)
            t=108.5+(j+.5)*2.053
            h=2.888+.44*sin(j*1.774)+.163*j
            m.box('bluecoat',*local(-1,21.568,t),(h+2.571)*.5,.053,.353,h-2.571,-radians(t))
            if j!=2:m.beam('rosemetal',point,(*local(-1,21.606,t),h+.429),.055)
            point=(*local(-1,21.606,t),h+.429)
    m.box('oak',*local(-1,23.884,111.253),1.059,.847,1.511,1.082,-radians(111.253))
    m.box('gunmetal',*local(-1,23.884,111.253),1.628,.911,1.627,.066,-radians(111.253))


def theatre(s,park):
    m=part(s,'lecture_d_auditorium','D 区阶梯讲堂、径向通道与讲台')
    prototype=s.part('04_science','lecture_d_seat','教学楼 | D 区翻座',tags=(3,),proto=True)
    prototype.box('teak',-.261,0.,.667,.103,.567,.764)
    prototype.box('winery',-.187,0.,.772,.084,.517,.556)
    prototype.box('upholstery',.041,0.,.435,.488,.49,.134)
    for side in (-1,1):
        prototype.box('iron',.02,side*.269,.317,.224,.048,.626)
        prototype.box('oak',.016,side*.269,.682,.474,.071,.063)
    stage(m)
    for j in range(COUNT):
        r=FRONT+j*ROW
        z=F+j*RISE
        for left,right in zip(SLOTS[:-1],SLOTS[1:]):
            t,u=left[1],right[0]
            row=strip(-1,r,r+ROW,t,u,13)
            extrude(m,'oak',row,F-.038,z+RISE,edge='teak')
            n=int(r*radians(u-t)/.693)
            for i in range(n):
                a=t+(i+.5)*(u-t)/n
                x,y=local(-1,r+.79,a)
                heading=pi-radians(a)
                prototype.add(*xyz(SCHOOL,x,y,z+RISE),GRID+heading)
                if (7*j+13*i+round(t))%31==0:
                    park.local(m,'seated',x,y,z+RISE,heading,conf=(j+i)%6)
            m.path('brass',curve(-1,r+.076,t,u,13),.031,.007,z+RISE+.003)
        for t,u in SLOTS:
            for half in (0,1):
                rr=r+ROW*.5*half
                stairs=strip(-1,rr,rr+ROW*.5,t,u,3)
                extrude(m,'step',stairs,F-.026,z+RISE*.5*(half+1),edge='grey_tile')
                m.path('brass',curve(-1,rr+.041,t,u,3),.042,.006,z+RISE*.5*(half+1)+.004)
        for t in (SLOTS[0][0],SLOTS[-1][-1]):
            m.rail((*local(-1,r,t),z),(*local(-1,r+ROW,t),z+RISE),.985,2.6,'brass')
    back=strip(-1,r+ROW,r+ROW+1.784,94.,151.,42)
    extrude(m,'walk',back,F-.146,z+RISE,edge='oak')
    rim=curve(-1,r+ROW+1.784,94.,151.,32)
    for a,b in zip(rim,rim[1:]):
        m.rail((*a,z+RISE),(*b,z+RISE),1.133,1.722,'gunmetal',True)
    for a in (94.,151.):
        m.rail((*local(-1,r+ROW,a),z+RISE),(*local(-1,r+ROW+1.784,a),z+RISE),
               1.155,1.57,'brass',True)
    for r in (25.,29.9,34.81,39.6):
        for a,b in zip(range(86,138,6),range(92,144,6)):
            p,q=local(-1,r,a),local(-1,r,b)
            m.wall('teak',p,q,8.653,8.971,.379)
            m.wall('light',p,q,8.551,8.661,.14)


def build(s,park):
    for k,key,name in [(1,'lecture_c','C 区三层弧厅'),(-1,'lecture_d','D 区二层高讲堂')]:
        m=part(s,key,name)
        face=envelope(m,k)
        if k>0:gallery(s,park,face)
        else:theatre(s,park)
        s.avoid(m,list(face.buffer(1.02).exterior.coords)[:-1])
