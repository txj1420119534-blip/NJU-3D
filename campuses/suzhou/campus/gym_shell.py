"""Metric envelope of the west gym, #30. See survey/gymfit.py.

G05/G06 constrain the west and the adjacent southerly return only. The
opposite side follows the same system. V125 supplies the stepped roof,
gallery split and the adjacency to the pool. No photographic textures.
"""
from math import sin,cos,pi,radians,hypot
from geometry import lerp,rect
from facade import glazed,local
from gym_frame import BOX,ORIGIN,RED,FLUTE,END,radial

W,E,N,H=BOX
FINISH=.034
SKIRT=11.312
TOP=H-1.288
SOUTH_DOOR=(47.5,58.5)
GATE=10.5
HEAD=3.54
OBLONG=(-27.41,-63.419,7.73,6.94)
GLASS_TOP=6.855


def part(s,key,title):
    return s.site('06_sport',key,'体育馆 | '+title,*ORIGIN,tags=(30,))


def flutes(p,a,b,count):
    """Rectangular head ring. Differing upper/lower lobe centres leave
    a triangular reveal in each folded metal strip, as in G06 and V125.
    """
    length=hypot(b[0]-a[0],b[1]-a[1])
    bay=length/count
    def at(u,d,z):
        return *local(a,b,u*bay,d),z
    p.wall('steel',a,b,SKIRT,H-.18,.145)
    p.wall('pearl',a,b,H-.18,H,.215)
    for j in range(count+1):
        # End vertex at the survey station on the exposed head of each fin.
        for sign in (1,-1):
            v=j+sign*.015
            p.inclined('pearl',[at(k,d,0.)[:2] for k,d in
                      [(j,.023),(j,FLUTE),(v,FLUTE),(v,.023)]],[H]*4,H-SKIRT)
    for i in range(count):
        def station(k,z):
            f=(z-SKIRT)/(H-SKIRT)
            t=k/12.
            # An asymmetric bowed sheet, past the edge of the seam plate.
            phase=t+.191*(1.-2*f)*sin(t*pi)
            d=.10+(.694+.092*cos(f*pi))*sin(t*pi)**.74
            return at(i+.015+.97*phase,d,z)
        def row(z):
            return [station(j,z) for j in range(13)]
        lo=row(SKIRT)
        for k in range(10):
            z=SKIRT+(H-SKIRT-.044)*(k+1)/10
            hi=row(z)
            seam=row(z+.017) if k<9 else hi
            for j in range(12):
                # Thin recessed joint line between courses.
                tone='pearl' if j<10 else 'alum'
                p.poly(tone,[lo[j],lo[j+1],hi[j+1],hi[j]])
                if k<9:p.poly('steel',[hi[j],hi[j+1],seam[j+1],seam[j]])
                else:
                    p.poly('alum',[hi[j],hi[j+1],
                           at(i+.015+.97*(j+1)/12,.06,H),at(i+.015+.97*j/12,.06,H)])
            lo=seam


def silver(s):
    p=part(s,'gym_silver','四十与二十跨 · 旋折银板')
    for a,b,n in [((W,N),(W,-N),40),((W,-N),(E,-N),20),
                  ((E,-N),(E,N),40),((E,N),(W,N),20)]:
        flutes(p,a,b,n)
        p.wall('inside',a,b,11.19,TOP,.19)
    # Shallow north lights inferred from the long stripes on M1 and V125.
    p=part(s,'gym_lights','主馆屋面与条窗')
    for x0,x1 in ((W,W+4.6),(E-4.6,E)):
        p.slab('tar',x0,-N,x1,N,TOP-.27,TOP)
        for j in range(12):
            p.slab('alum',x0+.15,-N+1+j*9.651,x1-.15,-N+1.078+j*9.651,TOP,TOP+.082)
    n=13
    pitch=2*N/n
    for i in range(n):
        u=-N+pitch*i
        v=-N+pitch*(i+1)
        x,X=W+4.6,E-4.6
        h=TOP+1.102
        p.inclined('alloy',[(x,u),(X,u),(X,v-.14),(x,v-.14)],[TOP,TOP,h,h],.166)
        for e in [x,X]:
            p.poly('pearl',[(e,u,TOP-.166),(e,v,TOP-.166),(e,v,h),(e,u,TOP)])
            p.beam('alum',(e,u,TOP),(e,v-.14,h),.184,.087)
        glazed(p,(X,v-.079),(x,v-.079),TOP-.173,h-.047,1.911,'clerestory','steel',cross=0)
        p.slab('pearl',x-.18,v-.254,X+.18,v-.012,h-.061,h+.055)
        for j in range(33):
            k=x+.18+j*(X-x-.36)/32
            p.beam('pearl',(k,u,TOP),(k,v-.14,h),.061,.065)
    for a,b in [((W+.28,-N+.48),(E-.28,-N+.48)),((E-.28,-N+.48),(E-.28,N-.48)),
                ((E-.28,N-.48),(W+.28,N-.48)),((W+.28,N-.48),(W+.28,-N+.48))]:
        p.wall('base',a,b,TOP-.22,H-.25,.17)
        p.wall('pearl',a,b,H-.25,H+.017,.244)


def retreat(n):
    # The lower red feet do not follow a second, concentric arc. Account
    # for the smaller rake seen in the last bays of the southern elevation.
    stops=[(0.,5.42),(12.,5.42),(30.,4.21),(38.,3.79),(42.,3.06),
           (47.,2.31),(54.,1.97),(62.,1.3),(END,.58)]
    for (a,b),(c,d) in zip(stops,stops[1:]):
        if a<=n<=c:return b+(d-b)*(n-a)/(c-a)
    raise ValueError(n)


def curtain(n,z,depth=.387,tangent=0.):
    x,y,h,a=radial(abs(n))
    sign=1 if n>=0 else -1
    r=depth+retreat(abs(n))*(1-z/h)
    # Signed n is continuous from the north return through the west
    # centre to the south return. Positive tangent follows this direction.
    return x+r*cos(a)+sign*tangent*sin(a),sign*(y+r*sin(a))-tangent*cos(a),z


def feet(n,N):
    if abs((n+N)*.5)<GATE:return HEAD
    if n>=SOUTH_DOOR[0] and N<=SOUTH_DOOR[1]:return GLASS_TOP-.122
    return .021


def jamb(p,n,low):
    h=radial(abs(n))[2]
    for sign in (1,-1):
        base=[(0.,0.),(0.,sign*.142),(.449,sign*.142),(.449,0.)]
        if sign<0:base.reverse()
        # Two coplanar halves provide the exact centre tip for read-back.
        p.solid('scarlet',[curtain(n,z,d,t) for z in (low,h) for d,t in base])
    p.beam('winery',curtain(n,low,.465),curtain(n,h-.075,.465),.311,.073)
    for z in (2.94,5.88,8.82):
        if low+.14<z<h-.16:
            p.beam('rouge',curtain(n,z,-.002,-.14),curtain(n,z,-.002,.14),.017,.022)


def backing(n):
    """Extend the apron a little into the head ring to close the corners."""
    x,y,h=curtain(n,radial(abs(n))[2],.427)
    m=(W+E)*.5
    r=max(abs(x-m)/((E-W)/2-.47),abs(y)/(N-.47))
    return m+(x-m)/r,y/r,h-.033


def sweep(s):
    p=part(s,'gym_ribs','西侧弧肋与转角')
    q=part(s,'gym_curtain','倾斜玻璃与檐口')
    for j in range(178):
        n=j-END
        nxt=n+1.
        h=radial(abs(n))[2]
        jamb(p,n,min(feet(n-1,n),feet(n,nxt)))
        if j==177:break
        low=feet(n,nxt)
        H1=radial(abs(nxt))[2]
        a=curtain(n,h-.063)
        b=curtain(nxt,H1-.063)
        q.poly('graphite',[curtain(n,low),curtain(nxt,low),b,a])
        for z in (low+.084,3.037,5.897,8.89):
            if z<=low:continue
            q.beam('charcoal',curtain(n,z,.368),curtain(nxt,z,.368),.057,.062)
        # Upper eave over the projecting west foyer.
        q.beam('iron',a,b,.41,.151)
        c=backing(nxt)
        d=backing(n)
        q.inclined('tar',[v[:2] for v in (a,b,c,d)],[v[2] for v in (a,b,c,d)],.203)
        q.beam('alum',curtain(n,h-.053,.183),curtain(nxt,H1-.053,.183),.092,.082)
        if j%3==1:
            q.beam('steel',curtain(n,h-.217,.503),(d[0],d[1],d[2]-.238),.17,.198)
    # Close the east end below the high body, leaving doors into the
    # separate through-gallery below the existing eastern coloured screen.
    for a,b in [(-N,-7.8),(-4.23,4.23),(7.8,N)]:
        glazed(q,(E,a),(E,b),.033,11.584,1.552,'jade','charcoal',cross=3)
    for sign in (-1,1):
        q.wall('iron',(E,sign*4.23),(E,sign*7.8),3.47,11.58,.23)
        a=curtain(sign*END,.021)
        b=curtain(sign*END,radial(END)[2]-.063)
        q.poly('iron',[a,(E,-sign*N,.021),(E,-sign*N,b[2]),b])


def door(p,a,b,z=3.09,clear=2.32,recess=.53):
    """Paired sliding doors shown at the open stop, flanked by fixed glass."""
    length=hypot(b[0]-a[0],b[1]-a[1])
    edge=(length-clear)*.5
    assert edge>.25
    for x,X,hand in ((0.,edge,-1),(length-edge,length,1)):
        outer=x if hand<0 else X
        m=local(a,b,outer)
        n=local(a,b,outer,-recess)
        p.wall('alum',m,n,FINISH,z,.106)
        glazed(p,local(a,b,x,-recess),local(a,b,X,-recess),FINISH,z,
               length,'clear','pearl',cross=0,mull=.067)
        j=edge if hand<0 else length-edge
        k=min(clear*.49,edge-.064)
        u=local(a,b,j,-recess+.081)
        v=local(a,b,j+hand*k,-recess+.081)
        p.wall('clear',u,v,FINISH+.033,z-.07,.023)
        for h in (.156,1.296,z-.15):
            p.wall('rouge' if h==1.296 else 'pearl',u,v,h,h+.071,.065)
        p.wall('alum',u,local(a,b,j+hand*.071,-recess+.081),FINISH,z,.077)
        p.cylinder('steel',*local(a,b,j+hand*.191,-recess+.135),.93,1.572,.021,8)
    p.wall('pearl',a,b,z-.076,z+.051,recess*2+.096)
    p.wall('opal',a,b,z+.05,z+.101,.116)


def portico(s):
    p=part(s,'gym_portico','西门正厅与收分墙')
    # Aligned rear door in the recessed glazed facade.
    p.slab('pearl',-56.89,-14.563,-50.729,14.563,HEAD-.161,HEAD+.03)
    p.slab('limestone',-56.8,-14.476,-50.827,14.476,HEAD-.529,HEAD-.158)
    p.slab('alum',-56.856,-14.436,-56.68,14.436,HEAD-.439,HEAD-.267)
    for j in range(-9,10):
        p.slab('alum',-56.668,1.422*j-.018,-51.4,1.422*j+.018,HEAD-.563,HEAD-.525)
    for sign in (-1,1):
        # Positive sweep indices run south. World +y points north.
        a=curtain(-sign*GATE,.026)
        b=curtain(-sign*GATE,HEAD)
        p.poly('graphite',[a,b,(-51.3,sign*13.11,HEAD),(-51.3,sign*13.11,.026)])
        for j in range(3):
            y=sign*(13.46+j*.388)
            p.solid('limestone',[(x-d,v,z) for d,z in [(0.,.026),(1.36,HEAD)]
                                for x,v in rect(-53.36,y,4.52,.389)])
        p.beam('pearl',(-55.64,sign*13.92,.036),(-57.08,sign*13.92,HEAD),.121,.41)
        p.box('light',-52.049,sign*11.73,2.906,.102,1.591,.104)
    x=-51.327
    for j in (-1,0,1):
        y=j*8.7
        door(p,(x,y+2.397),(x,y-2.397),3.01,2.311,.186)
    for a,b in [(-13.28,-11.096),(-6.304,-2.394),(2.394,6.304),(11.096,13.28)]:
        glazed(p,(x,b),(x,a),FINISH,3.027,1.259,'clear','alum',cross=0)
    for y in (-11.67,-5.91,5.91,11.67):
        p.cylinder('pearl',-50.63,y,FINISH,11.442,.265,16)
    p.slab('terrazzo',-52.,-14.62,-44.,14.62,3.53,3.791)
    for y in (-12.31,-5.34,5.34,12.31):
        p.slab('light',-51.04,y-.043,-44.32,y+.043,3.491,3.546)
    for y in (-14.04,14.04):
        p.slab('oak',-50.73,y-.115,-43.571,y+.115,FINISH,3.597)
    p.slab('terrazzo',-56.79,-13.4,-42.09,13.4,.014,FINISH)


def edge(angle):
    x,y,r,t=OBLONG
    return x+r*cos(radians(angle)),y+t*sin(radians(angle))


def vestibule(s):
    p=part(s,'gym_lobby','西南弧形玻璃门厅')
    # Two door chords. The observed curve stops at the sloping glass.
    angles=[166,172,182,192,202,212,220,228,236,244,252,260,268,278,288,
            298,308,318,328,338,348,358]
    portals=[(172,220),(236,278)]
    for a,b in portals:
        door(p,edge(a),edge(b),3.271,2.428,.817)
    points=list(map(edge,angles))
    for i,(a,b) in enumerate(zip(points,points[1:])):
        opening=any(lo<=angles[i]<hi for lo,hi in portals)
        if not opening:
            glazed(p,a,b,FINISH,3.338,3.,'clear','charcoal',cross=0,mull=.047)
            p.wall('steel',a,b,.036,.127,.096)
        glazed(p,a,b,3.315,GLASS_TOP-.061,3.,'veilglass','steel',cross=0,mull=.051)
        p.wall('pearl',a,b,GLASS_TOP-.086,GLASS_TOP+.026,.142)
        if opening:
            m,n=next((m,n) for m,n in portals if m<=angles[i]<n)
            l=angles[i]
            va=lerp(edge(m),edge(n),(l-m)/(n-m))
            vb=lerp(edge(m),edge(n),(angles[i+1]-m)/(n-m))
            # Cap the two shallow circular segments over the flat doors.
            face=[a,b]
            if angles[i+1]!=n:face.append(vb)
            if l!=m:face.append(va)
            p.poly('pearl',[(*v,3.33) for v in face])
        if i%2==0:
            p.cylinder('steel',*a,FINISH if not opening else 3.338,GLASS_TOP,.034,9)
    for n,a in zip(SOUTH_DOOR,(points[0],points[-1])):
        b,c=curtain(n,FINISH),curtain(n,GLASS_TOP)
        p.poly('slate',[b,c,(*a,GLASS_TOP),(*a,FINISH)])
        p.cylinder('pearl',*a,FINISH,GLASS_TOP,.094,12)
    outline=points+[(-19.85,-60.4),(-34.35,-60.4)]
    p.prism('roof',outline,GLASS_TOP-.116,GLASS_TOP-.017)
    p.prism('terrazzo',outline,.012,FINISH)
    # Vestibule, shown as an inferred wind lobby. Leave a wide second
    # opening off the turning space between the two door chords.
    for a,b in [(-34.36,-31.37),(-27.61,-20.23)]:
        p.slab('slate',a,-60.818,b,-60.672,FINISH,GLASS_TOP)
        p.slab('limestone',a+.081,-60.865,b-.081,-60.81,.14,3.21)
        p.slab('opal',a+.2,-60.881,b-.2,-60.808,3.22,3.28)
    p.slab('iron',-31.39,-60.82,-27.59,-60.69,3.286,GLASS_TOP)
    p.slab('inside',-34.8,-63.431,-20.0,-60.37,GLASS_TOP-.136,GLASS_TOP-.094)
    p.cylinder('pearl',-23.878,-63.98,FINISH,GLASS_TOP-.11,.241,16)
    p.circlewall('opal',OBLONG[0],OBLONG[1],4.658,4.239,.078,
                 GLASS_TOP-.182,GLASS_TOP-.125,pi,2*pi,32)
    # Detached pale canopy in the oblique view, along the pool connection.
    p.slab('alum',-31.78,-78.49,-26.72,-67.83,4.941,5.296)
    p.slab('pearl',-31.942,-78.59,-26.59,-67.847,5.279,5.389)
    p.slab('step',-31.817,-78.54,-26.671,-67.81,4.84,4.97)
    for k in range(11):
        y=-68.04-k*1.023
        p.box('steel',-29.173,y,4.834,5.102,.023,.029)
        if k%3==1:p.box('opal',-29.117,y,4.813,2.218,.131,.033)
    for x in (-31.136,-27.283):
        for y in (-71.29,-77.067):
            p.cylinder('pearl',x,y,.019,4.87,.152,16)
            p.cylinder('steel',x,y,.018,.209,.187,16)
    p.slab('terrazzo',-32.04,-78.788,-26.34,-69.925,-.04,.027)


def gallery(s):
    """V125 shows two separate light roofs behind the retained G09 screen."""
    p=part(s,'gym_return','东面分翼与架空夹廊')
    p.slab('step',E,-49.07,42.25,49.07,-.18,.022)
    for sign in (-1,1):
        lo,hi=sorted([sign*5.143,sign*46.946])
        p.slab('lintel',E-.07,lo,40.83,hi,5.763,6.192)
        p.slab('tar',E-.069,lo,40.61,hi,21.39,21.72)
        for x in (E+1.471,28.932,32.17,35.389,38.61):
            p.slab('pearl',x,lo,x+.086,hi,21.719,21.821)
        for y in (lo,hi):
            glazed(p,(E,y),(40.46,y),6.15,21.62,1.47,'vision','steel',cross=4)
            p.wall('pearl',(E,y),(40.63,y),21.32,21.835,.183)
        glazed(p,(40.275,lo),(40.275,hi),6.13,21.52,1.73,'graphite','iron',cross=4)
        for j in range(8):
            y=sign*(7.982+5.236*j)
            for x in (26.372,31.3,39.37):
                p.cylinder('alum',x,y,.021,5.81,.211,12)
        p.wall('alum',(40.57,lo),(40.57,hi),21.34,21.845,.164)
        # South and north end screens have no matching frontal shot.
        for j in range(13):
            x=E+.69+j*1.236
            for k in range(14):
                z=6.652+1.041*k
                tone='pearl' if (j-2*k)%17<2 else ('winery','scarlet','rouge')[(k+j)%3]
                p.box(tone,x,sign*47.236,z,1.19,.121,.996)
    p.slab('roof',E,-5.4,36.591,5.4,10.66,11.09)
    p.wall('steel',(36.591,-5.4),(36.591,5.4),6.,10.83,.093)
    for y in (-5.22,5.22):p.wall('vision',(E,y),(36.61,y),6.,10.84,.1)


def build(s,park):
    p=part(s,'gym','主馆与门廊')
    s.avoid(p,rect(0,0,111.71,133.41))
    p.slab('walk',-57.,-66.32,30.114,66.32,-.13,.021)
    p.slab('walk',-58.6,-76.31,-19.73,-65.99,-.146,.024)
    silver(s)
    sweep(s)
    portico(s)
    vestibule(s)
    gallery(s)
    for sign in (-1,1):
        park.local(p,'human',-53.53,sign*6.71,FINISH,1.21*sign,conf=3 if sign>0 else 4)
        for j in range(7):
            y=sign*(22.74+5.49*j)
            x=-60.84+.00498*y*y
            park.local(p,'tree',x,y,.026,.137*j,k=.924,conf=2 if j%2 else 1,mode='sapling')
    s.meta['gym_envelope']=dict(flutes=[40,20],red_half=89,eave=list(RED),box=list(BOX),
                                inference='G05 G06 V125 M1 M2')
