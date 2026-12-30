"""Alternating stone spandrels and folded sills based on V274 and V125."""
from math import atan2,hypot,pi,cos,sin
from facade import local
from two_frame import FLOORS


def ribbon(p,a,b,first=0,end=5,inner=False,cap=True):
    length=hypot(b[0]-a[0],b[1]-a[1])
    if length<.231:return
    angle=atan2(b[1]-a[1],b[0]-a[0])
    m=max(1,round(length/(1.67 if inner else 1.504)))
    w=length/m
    def board(mat,x,y,z,t,d,h):
        p.box(mat,*local(a,b,x,y),z,t,d,h,angle)
    for i in range(first,end):
        low,high=FLOORS[i:i+2]
        ledge=low+1.364
        lip=high-1.346
        if inner:lip+=.611
        # Frame each bay with two staggered courses of unequal length.
        for u,(z,Z) in enumerate([(low-.103,ledge+.016),(lip-.012,high-.014)]):
            p.wall('two_joint',a,b,z,Z,.158)
            j=0
            while j<m:
                n=min(m-j,(4,6,5,3,7)[(3*j+7*i+u*2)%5])
                mat=('two_stone','two_slate','two_shade','two_stone',
                     'two_limestone','two_slate','two_shade')[(j+3*i+4*u)%7]
                if inner:mat='pearl'
                board(mat,(j+n*.5)*w,.123,(z+Z)/2,w*n-.036,.171,Z-z-.117)
                j+=n
        p.wall('two_pane',a,b,ledge-.045,lip+.081,.134)
        p.wall('lab_mull',a,b,ledge-.143,ledge+.023,.617)
        p.wall('steel',a,b,lip-.048,lip+.086,.465)
        p.wall('two_joint',a,b,lip-.664,lip-.589,.224)
        for j in range(m+1):
            x=max(.075,min(j*w,length-.075))
            board('iron',x,.091,(lip+ledge)/2,.074,.122,lip-ledge)
            if j%7==0 and 0<j<m:
                board('two_slate',x,.181,(lip+ledge)/2,.241,.369,lip-ledge)
        if not inner:
            board('two_sill',length*.5,.315,low+.234,length+.149,.885,.165)
            board('two_silver',length*.5,.77,low+.201,length+.198,.071,.158)
        for x in (.122,length-.122):
            board('two_stone',x,.071,(low+high)*.5,.204,.26,high-low)
    if cap:
        p.wall('two_shade',a,b,FLOORS[end]-.045,FLOORS[end]+.527,.356)
        p.wall('two_silver',a,b,FLOORS[end]+.481,FLOORS[end]+.562,.612)


def initials(p,letter,x,y,z,front):
    """Stroke-built wayfinding. North-facing D and south-facing B visible in film."""
    def line(a,b):
        p.beam('lab_band',(x-front*a[0],y,z+a[1]),(x-front*b[0],y,z+b[1]),.145,.195)
    def loop(points):
        for a,b in zip(points,points[1:]):line(a,b)
    line((-.716,-.964),(-.716,.964))
    for v in (-.964,.964):
        line((-.973,v),(-.31,v))
    if letter=='D':
        loop([(-.716,-.964)]+[(.088+.819*cos(k*pi/16),.964*sin(k*pi/16)) for k in range(-8,9)]
             +[(-.716,.964)])
    else:
        for j in (-1,1):
            loop([(-.716,(j-1)*.482)]+[(.177+.618*cos(k*pi/12),j*.482+.482*sin(k*pi/12))
                 for k in range(-6,7)]+[(-.716,(j+1)*.482)])
