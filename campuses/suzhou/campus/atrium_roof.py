"""Glazed roof between the garden and the two east teaching blocks.

A19–A21, A26 and F74–77, F94–96 constrain the folds and framing. The support
sections, head heights and return under each glazed link remain estimates.
"""
from geometry import lerp
from skywalk import LINKS
from arc_frame import LIGHT


def fascia(d,h):
    # Keep the roof drainage line. Drop the inner steel lip to the
    # underside of the splayed light well, then rise at the last doorway.
    t=max(0.,min(1.,(d-58)/6.,(112-d)/6.))
    return h-.069-t*1.482


def edge(d,h):
    # Pinch the continuous canopy below each of the three crossing decks.
    top=min(19.84,15.03+(130-d)*.218)
    for y,i in LINKS[:3]:
        distance=abs(d+y)
        soffit=(13.79 if i==3 else 18.06)-.62
        t=max(0.,min(1.,(distance-4.18)/3.3))
        top=min(top,soffit+(20.-soffit)*t*t*(3-2*t))
    # The third gallery is visible all the way to the turn in A26. The
    # sloped strip rises above its glass edge and folds back to the facade.
    w=max(0.,min(1.,(d-54)/8.,(120-d)/8.))
    shoulder=(1-w)*(h+2.081)+w*max(h+5.19,13.079)
    inner=(1-w)*(h+2.364)+w*max(h+5.851,13.179)
    return [(4.453,-d,fascia(d,h)),
            (10.71,-d,min(shoulder,top-.283)),
            (13.16,-d,min(inner,top-.163)),
            (17.967,-d,top)]


def sconce(m,x,y,z):
    from math import cos,sin,pi
    m.tube('alum',(x-.063,y,z),(x-.009,y,z),.079,n=16)
    base=m.verts([(x,y,z)]+[(x-.009,y+.061*cos(i*pi/8),z+.061*sin(i*pi/8)) for i in range(16)])
    m.index(base,[(0,1+i,1+(i+1)%16) for i in range(16)],'opal')


def bay(skin,frame,d,D,z,Z,profile):
    a,b=edge(d,z),edge(D,Z)
    for j,n in enumerate((8,3,5)):
        for k in range(n):
            x,y=lerp(a[j],a[j+1],k/n),lerp(a[j],a[j+1],(k+1)/n)
            u,v=lerp(b[j],b[j+1],k/n),lerp(b[j],b[j+1],(k+1)/n)
            # A single outer sheet. Share the edges across 2 m bays. The
            # diagonals carry a short folded sunshade on the interior face.
            skin.poly('clear',[u,v,y,x])
            frame.beam('iron',x,u,.082,.121)
            frame.beam('anodized',x,y,.098,.169)
            if D==130:frame.beam('anodized',u,v,.098,.169)
            if j==0 and 56<=d<114:
                m,n0=lerp(x,u,.5),lerp(y,v,.5)
                frame.beam('steel',m,n0,.064,.122)
                for P,Q,R,S in [(x,y,m,n0),(m,n0,u,v)]:
                    frame.beam('anodized',P,S,.086,.142)
                    foot=lerp(P,S,.06)
                    toe=lerp(P,S,.956)
                    l=(foot[0],foot[1]-.06,foot[2]-.147)
                    r=(toe[0],toe[1]-.27,toe[2]-.523)
                    frame.poly('alum',[foot,l,r,toe])
                    frame.beam('iron',l,r,.051,.081)
                continue
            if j==1:
                frame.beam('alum',u,y,.063,.117)
                continue
            p,q=(u,y) if (k+j)%2==0 else (x,v)
            frame.beam('steel',p,q,.058,.143)
            if 54<=d<106:
                # Taper down the diagonal, leaving the pane open to the sky.
                w,t=lerp(p,q,.07),lerp(p,q,.9)
                w0=(w[0],w[1],w[2]-.091)
                t0=(t[0],t[1],t[2]-.447)
                frame.poly('alum',[w0,t0,t,w])
                frame.beam('iron',w0,t0,.034,.043)
        frame.beam('steel',a[j+1],b[j+1],.129,.167)
    # Exterior side glazing is brought down behind the teaching blocks at
    # the two open courts. Stop it above each passage and bridge.
    link=next((j for y,j in LINKS[:3] if abs((d+D)*.5+y)<3.1),None)
    base=13.774 if 76<=d<94 else 9.498 if 40<=d<58 or 112<=d<130 else 13.779
    if link is not None:base=18.06 if link==4 else 13.79
    if min(a[-1][2],b[-1][2])>base+.05:
        pt,qt=(17.967,-d,base),(17.967,-D,base)
        skin.poly('clear',[pt,qt,b[-1],a[-1]])
        frame.beam('iron',pt,a[-1],.095,.131)
        frame.beam('steel',pt,qt,.104,.144)
        if d%4==0:frame.beam('alum',pt,b[-1],.058,.081)
    for C,h in ((a,z),) if d==20 else ((b,Z),) if D==130 else ():
        bottom=h-.178 if d==20 else h-.074
        for p,q in zip(C,C[1:]):
            x,y=(p[0],p[1],bottom),(q[0],q[1],bottom)
            skin.poly('clear',[x,y,q,p])
            frame.beam('steel',y,q,.11,.12)
    if 60<=d<118:
        # Opaque upstand and regularly spaced round lights on the atrium side.
        h,H=a[0][2],b[0][2]
        def low(h):return max(2.871,h-1.47)
        frame.solid('white',[(x,-i,v) for ceiling in (False,True)
                   for x,i,v in [(4.302,D,H-.102 if ceiling else low(H)),
                                 (4.459,D,H-.102 if ceiling else low(H)),
                                 (4.459,d,h-.102 if ceiling else low(h)),
                                 (4.302,d,h-.102 if ceiling else low(h))]])
        frame.beam('iron',(4.453,-d,h-.104),(4.453,-D,H-.104),.169,.236)
        if abs(h-z)>.2 or abs(H-Z)>.2:
            frame.poly('white',[(4.348,-d,h-.095),(4.348,-D,H-.095),
                                (4.348,-D,Z-.11),(4.348,-d,z-.11)])
        x,y,u,drop=LIGHT
        for k in range(-4,49):
            Y=y+k*u
            if d<=-Y<D:
                if 0<=k<16:
                    centre=profile(-Y)+drop
                else:
                    t=(-Y-d)/(D-d)
                    centre=h*(1-t)+H*t-.455
                sconce(frame,x,Y,centre)
    if d in (24,30,36,114,120,126):
        x=14.56 if d<54 else 4.82
        foot=a[2] if x>10 else a[0]
        adj=a[3] if x>10 else a[1]
        h=foot[2]+(adj[2]-foot[2])*(x-foot[0])/(adj[0]-foot[0])
        frame.cylinder('white',x,-d,0,h-.053,.231,16)
