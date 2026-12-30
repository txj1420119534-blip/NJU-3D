"""Canteen 19 envelope. Joint V125/G07 estimate. All internal grades inferred."""
from math import dist
from itertools import pairwise
import shapely as sh
from geometry import ccw
from facade import local,glazed
from dining_frame import (X,Y,U,V,B,H,R,Z,ENTRY,WEST,CROSS,LO,END,SOUTH,NORTH,
                          GROUND,DECK,LEVELS,shell,glass,outline,part)

HALF=2.124


def edges(p):return pairwise([*p,p[0]])


def width(q):
    a,b=q
    return min(1.,max(0.,(a-77.)/19.))


def boundary(off):
    # The eaves grow on the lake side only. All three sweeps are solid,
    # without coplanar decals or an extrusion through the glazed floors.
    return [(x+off*width((x,y)),y) for x,y in outline()]


def patch(p,name,outline,lo,hi):
    """Closed slab with a full-height rectangular stair cut."""
    rings=[ccw(list(outline)),[(LO,SOUTH),(LO,NORTH),(END,NORTH),(END,SOUTH)]]
    poly=sh.Polygon(rings[0],rings[1:])
    assert poly.is_valid
    for face in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
        v=ccw(list(face.exterior.coords)[:-1])
        p.poly(name,[(x,y,hi) for x,y in v])
        p.poly(name,[(x,y,lo) for x,y in v[::-1]])
    for r in rings:
        for a,b in edges(r):p.poly(name,[(*a,lo),(*b,lo),(*b,hi),(*a,hi)])


def profile(level,t):
    x,y=t
    # Fitted roof vertices share a horizontal datum. The depth of the
    # fascia and its lower arris vary across the near and far returns.
    r=width(t)
    f=min(1.,max(0.,(y-R)/(V-R)))
    f=f*f*(3.-2.*f)
    z=LEVELS[level]
    hi=Z if level==3 else z+.593+.871*r*f
    lo=hi-(1.54+.404*r-.178*r*f)
    return lo,hi


def ribbon(p,j):
    ring=outline()
    east=1.039*(3-j)
    high=boundary(east)
    low=boundary(east+1.03)
    def point(i,a=0.):
        # a is the inwards thickness, expressed as a plan inset.
        x,y=ring[i];u,v=low[i];m,n=high[i]
        lo,hi=profile(j,(x,y))
        dy=min(1.,max(-1.,(y-(V+Y)*.5)/22.))
        west=min(1.,max(0.,(80.-x)/10.))
        w=.733*(1.-width(ring[i]))+width(ring[i])
        f=1.-min(1.,max(0.,(x-94.)/8.))
        return [(u+a*(west-w*width(ring[i])),v-a*f*dy,lo),
                (m+a*(west-w*width(ring[i])),n-a*f*dy,hi)]
    for i,(a,b) in enumerate(edges(ring)):
        k=(i+1)%len(ring)
        l,h=point(i)
        v,t=point(k)
        x,y=point(i,.168)
        u,w=point(k,.168)
        # Explicit normals from the CCW perimeter. Interpolate seams along
        # the actual inclined face rather than through the horizontal plane.
        p.solid('porcelain19',[l,v,u,x,h,t,w,y])
        p.beam('brim19',l,v,.099,.116)
        p.beam('porcelain19',h,t,.121,.091)
        count=max(1,round(dist(a,b)/1.849))
        for m in range(count):
            def mix(P,Q):return tuple(x+(y-x)*m/count for x,y in zip(P,Q))
            p.beam('seam19',mix(l,v),mix(h,t),.023,.024)
        if width(a)>.19 or width(b)>.19:
            # Dark recessed return below the lip, tucked inside the frame.
            p.beam('seam19',(l[0]-.111,l[1],l[2]+.092),(v[0]-.111,v[1],v[2]+.092),.237,.156)
            if abs(v[1]-l[1])>.01:
                p.inclined('opal19',[l[:2],v[:2],(v[0]-2.,v[1]),(l[0]-2.,l[1])],
                           [l[2]+.163,v[2]+.163,v[2]+.163,l[2]+.163],.123)


def floors(p):
    p.prism('base',shell(.268),-.19,GROUND-.104)
    p.prism('alabaster',shell(.247),GROUND-.106,GROUND-.013)
    p.prism('terrazzo',shell(),GROUND-.017,GROUND)
    for j,z in enumerate(LEVELS[1:],1):
        ring=boundary((3-j)*1.039)
        patch(p,'brim19',ring,z-.592,z-.084)
        patch(p,'terrazzo' if j<3 else 'pool_paving',ring,z-.087,z)
        patch(p,'opal19',ring,z-.753,z-.585)
        ribbon(p,j)


def lights(p,a,b,lo,hi):
    d=dist(a,b)
    if d<.033:return
    def at(t,q):return local(a,b,t,q)
    # One thin pane per bay. The upper spandrel conceals the slab seats.
    n=max(1,round(d/1.465))
    p.wall('lab_rib',a,b,lo-.173,lo+.162,.14)
    p.wall('pier19',a,b,hi-.638,hi+.089,.198)
    p.wall('anodized',a,b,hi-.769,hi-.625,.155)
    for i in range(n):
        l=d*i/n
        u=l+d/n
        p.poly('veilglass',[(*at(l,0.),lo+.137),(*at(u,0.),lo+.137),
                            (*at(u,0.),hi-.724),(*at(l,0.),hi-.724)])
        p.box('rail19',*at(l,0.),(hi+lo)/2,.087,.091,hi-lo)
        if not i:
            p.box('rail19',*at(d,0.),(hi+lo)/2,.089,.092,hi-lo)
        p.wall('rail19',at(l,0.),at(u,0.),hi-1.613,hi-1.552,.085)


def opening(p,a,b,lo,hi):
    d=dist(a,b)
    for l in (0.,d):
        p.box('rail19',*local(a,b,l),(lo+hi)/2,.179,.174,hi-lo)
        p.box('lab_lip',*local(a,b,l,.011),lo+.151,.222,.218,.302)
    glazed(p,a,b,lo+3.216,hi,1.23,'veilglass','rail19',mull=.084,cross=0)
    p.wall('pier19',a,b,lo+2.811,lo+3.346,.312)
    p.wall('brim19',local(a,b,-.572,.481),local(a,b,d+.572,.481),
           lo+3.084,lo+3.213,1.523)
    for i in range(4):
        p.box('light',*local(a,b,d*(i+.5)/4,.807),lo+3.065,.176,.139,.062)


def facade(p):
    ring=shell()
    curve=glass()
    east=[]
    for j,(lo,hi) in enumerate(pairwise(LEVELS)):
        cuts=[]
        for k,(a,b) in enumerate(edges(ring)):
            x,y=a;u,v=b
            if not j and k==0:
                cuts=(ENTRY-HALF,ENTRY+HALF)
                m,n=[(px,y) for px in cuts]
            elif not j and x==u and abs(x-X-1.357)<.01:
                m,n=(x,WEST+HALF),(x,WEST-HALF)
            elif not j and abs(y-(V-1.933))<.001 and abs(v-y)<.001:
                m,n=(ENTRY+HALF,y),(ENTRY-HALF,y)
            elif not j and a in curve and b in curve and abs(.5*(y+v)-CROSS)<2.293:
                east.append(a)
                east.append(b)
                continue
            else:
                lights(p,a,b,lo,hi)
                continue
            lights(p,a,m,lo,hi)
            opening(p,m,n,lo,hi)
            lights(p,n,b,lo,hi)
    assert len(east)>=4
    opening(p,east[0],east[-1],GROUND,LEVELS[1])


def build(s):
    p=part(s,'canteen_19','临水环窗与三道折板')
    s.avoid(p,boundary(3.491))
    floors(p)
    facade(p)
