"""Activity centre upper structures. Rise estimates from V125 and G09."""
from math import cos,sin,pi
import shapely as sh
from geometry import lerp
from contour import extrude
from terrain import chaikin
from club_frame import L,R,S,N,FOOT,TOP,CX,CY,A,B,Z,U,V,DECK


def red(m,k):
    # Swept, rounded nosing. The sample at d=0, dz=0 is a survey line.
    # Section starts at the underside, traverses the outside and returns
    # below the inner reveal. Share the seam, including the lower cap.
    cut=[(-1.18,-4.12),(-.501,-3.629),(-.119,-3.116),(.034,-2.121),
         (.122,-1.33),(.101,-.57),(.052,-.218),(.0,.0),(-.147,.152),
         (-.346,.211),(-1.786,.212),(-1.954,.148),(-2.093,-.016),
         (-2.164,-.377),(-2.178,-.811),(-2.307,-1.17),(-2.322,-4.07)]
    P=256
    n=len(cut)
    def pt(j,d,h):
        t=j*(2*pi/P)
        return CX+(A+d)*cos(t),CY+(B+d)*sin(t),Z+h+U*cos(t)+V*sin(t)
    start=m.verts([pt(j,d,h) for j in range(P) for d,h in cut])
    panels=[]
    mat=[]
    for j in range(P):
        a,b=j*n,(j+1)%P*n
        for i in range(n):
            ii=(i+1)%n
            panels.append((a+i,b+i,b+ii,a+ii))
            mat.append('club_lip' if 6<=i<=10 else 'club_red' if i<11 else 'club_veil')
    m.index(start,panels,mat)
    # Continuous recessed roof, with a camber over the centre.
    ring0=[pt(j,-2.254,-.785) for j in range(P)]
    base=m.verts([(CX,CY,Z-.747)]+ring0+
                 [(x,y,DECK-.127) for x,y,z in ring0]+[(CX,CY,DECK-.127)])
    m.index(base,[(0,j+1,1+(j+1)%P) for j in range(P)],'club_tile')
    m.index(base,[(j+1,j+1+P,1+P+(j+1)%P,1+(j+1)%P) for j in range(P)],'club_red')
    m.index(base,[(P*2+1,1+P+(j+1)%P,1+P+j) for j in range(P)],'club_red')
    for j in range(32):
        i=8*j
        p,q=pt(i,-.152,.154),pt(i,-1.781,.216)
        k.beam('club_veil',p,q,.026,.018)
        for a,b in zip(cut[2:8],cut[3:9]):
            k.beam('club_veil',pt(i,*a),pt(i,*b),.022,.018)
    # The throat and back of the coloured plinth disappear behind the high room.
    neck=[(-17.1,112.),(16.79,112.),(20.48,119.84),(20.26,124.2),
          (23.16,126.67),(24.342,130.49),(21.06,135.116),(21.8,141.),
          (21.471,147.21),(16.904,152.15),(9.119,154.742),(-6.51,154.336),
          (-14.02,152.35),(-18.96,147.51),(-19.65,137.37),(-18.189,129.095),
          (-20.415,124.1)]
    q=sh.Polygon(chaikin(neck,3,True))
    extrude(m,'club_red',q,DECK-.106,17.96)
    extrude(m,'club_lip',q.buffer(.054),17.903,18.222)
    extrude(m,'club_veil',q.buffer(-1.124),18.173,18.263)


def high(m,k):
    # A standing seam face and 20 folded, tapering fins towards the field.
    xmid=(L+R)/2.
    ymid=(N+S)/2.
    m.slab('cloud',L+.48,S+.673,R-.476,N-.632,FOOT-.182,TOP-.328)
    for x in (L,R):
        for y in (S,N):
            m.box('club_fold',x,y,(TOP+FOOT)*.5,.097,.103,TOP-FOOT)
    m.slab('tar',L+.182,S+.251,R-.194,N-.216,TOP-.435,TOP-.185)
    for y in (S+.376,N-.376):
        m.box('club_fold',xmid,y,TOP-.205,R-L,.752,.41)
    for x in (L+.36,R-.36):
        m.box('club_fold',x,ymid,TOP-.196,.72,N-S-1.37,.392)
    for a,b,count in [((L,S),(R,S),20),((R,S),(R,N),12),
                      ((R,N),(L,N),20),((L,N),(L,S),12)]:
        def corner(j,d,h):
            x,y=lerp(a,b,j/count)
            u,v=b[0]-a[0],b[1]-a[1]
            return x+v*d/(abs(u)+abs(v)),y-u*d/(abs(u)+abs(v)),h
        for j in range(count):
            def point(i,d,h):
                return corner(i+j,d,h)
            # The depth of each central fold dies out in the upper 2.6 m.
            row=[]
            for u,f in ((FOOT,.069),(TOP-2.62,.072),(TOP,-.493)):
                row.extend([point(.006,-.647,u),point(.402,f,u),point(.511,f,u),
                            point(.997,-.647,u),point(.997,-.743,u),point(.006,-.743,u)])
            base=m.verts(row)
            for s in (base,base+6):
                m.index(s,[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)],
                        ['club_fold','pearl','club_fold','alum','base','alum'])
            m.index(base,[(0,2,1),(0,3,2),(0,5,4,3)],'cloud')
            m.index(base+12,[(0,1,2),(0,2,3),(0,3,4,5)],'cloud')
            for z in (FOOT+4.83,TOP-3.237):
                k.beam('base',point(.0,-.64,z),point(.404,.069,z),.015,.029)
                k.beam('base',point(.51,.069,z),point(1.,-.641,z),.015,.029)
    for c in range(3):
        x=xmid+(c-1)*9.953
        for j in range(6):
            for i in range(8):
                k.box('service_pv',x+(j-2.5)*1.491,ymid+.721+(i-3.5)*1.635,TOP-.117,
                      1.464,1.596,.134)
        m.box('alloy',x-1.329,S+1.644,TOP-.027,3.626,1.078,.29)
