"""Glazed roof between the garden and the two east teaching blocks.

A19–A21, A26 and F74–77, F94–96 constrain the folds and framing. The support
sections, head heights and return under each glazed link remain estimates.
"""
from geometry import lerp
from skywalk import LINKS


def edge(d,h):
    # Pinch the continuous canopy below each of the three crossing decks.
    top=min(19.84,15.03+(130-d)*.218)
    for y,i in LINKS[:3]:
        distance=abs(d+y)
        soffit=(13.79 if i==3 else 18.06)-.62
        t=max(0.,min(1.,(distance-4.18)/3.3))
        top=min(top,soffit+(20.-soffit)*t*t*(3-2*t))
    return [(4.453,-d,h-.069),
            (10.71,-d,min(h+2.081,top-.94)),
            (13.16,-d,min(h+2.364,top-.68)),
            (17.967,-d,top)]


def bay(skin,frame,d,D,z,Z):
    a,b=edge(d,z),edge(D,Z)
    for j,n in enumerate((5,2,5)):
        for k in range(n):
            x,y=lerp(a[j],a[j+1],k/n),lerp(a[j],a[j+1],(k+1)/n)
            u,v=lerp(b[j],b[j+1],k/n),lerp(b[j],b[j+1],(k+1)/n)
            # A single outer sheet. Share the edges across 2 m bays. The
            # diagonals carry a short folded sunshade on the interior face.
            skin.poly('clear',[u,v,y,x])
            frame.beam('iron',x,u,.082,.121)
            frame.beam('anodized',x,y,.098,.169)
            if D==130:frame.beam('anodized',u,v,.098,.169)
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
        def low(h):return min(h-.434,max(4.154,h-2.041))
        frame.solid('white',[(x,-i,v) for ceiling in (False,True)
                   for x,i,v in [(4.302,D,Z-.137 if ceiling else low(Z)),
                                 (4.489,D,Z-.137 if ceiling else low(Z)),
                                 (4.489,d,z-.137 if ceiling else low(z)),
                                 (4.302,d,z-.137 if ceiling else low(z))]])
        frame.beam('iron',(4.453,-d,z-.136),(4.453,-D,Z-.136),.169,.237)
        for q in (.5,1.5):
            h=z+(Z-z)*q*.5
            centre=(h+low(h))*.5
            frame.tube('alum',(4.485,-d-q,centre),(4.509,-d-q,centre),.092,n=16)
            frame.tube('opal',(4.5,-d-q,centre),(4.517,-d-q,centre),.07,n=16)
    if d in (24,30,36,102,108,114,120,126):
        x=14.56 if d<54 else 4.82
        foot=a[2] if x>10 else a[0]
        adj=a[3] if x>10 else a[1]
        h=foot[2]+(adj[2]-foot[2])*(x-foot[0])/(adj[0]-foot[0])
        frame.cylinder('white',x,-d,0,h-.053,.231,16)
