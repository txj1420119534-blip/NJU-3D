"""Glazed roof between the garden and the two east teaching blocks.

A19–A21, A26 and F74–77, F94–96 constrain the folds and framing. The support
sections, head heights and return under each glazed link remain estimates.
"""
from geometry import lerp
from link_frame import LINKS, RIGHT, HALF, PARAPET
from arc_frame import LIGHT

HEAD_X, HEAD_Z = 12.87, 24.321
SILL_Z = 13.343
BRIDGE_HEAD = 13.79 + PARAPET


def fascia(d,h):
    # Keep the roof drainage line. Drop the inner steel lip to the
    # underside of the splayed light well, then rise at the last doorway.
    t=max(0.,min(1.,(d-58)/6.,(112-d)/6.))
    return h-.069-t*1.482


def edge(d,h):
    # From the lawn the roof inclines outwards, returns under the balcony
    # and climbs in a second, much steeper plane. It stays below both decks.
    w=max(0.,min(1.,(d-54)/8.,(120-d)/8.))
    shoulder=(1-w)*(h+2.081)+w*max(h+5.19,13.079)
    clear=min(abs(y+d) for y,_ in LINKS)
    t=max(0.,min(1.,(clear-4.3)/5.71))
    knee=min(16.56,shoulder,12.672+4.7*t)
    # In A19 the fold runs down almost to the grass at the south return.
    # The upper seams continue across it. V200 and A20 show a reversed
    # reflection further up the hill, and a short soffit above the vents.
    r=max(0.,min(1.,(d-100.)/10.))
    knee+=(min(12.672+4.7*t,max(h+.892,11.49-.318*(d-112)))-knee)*r
    sill=max(SILL_Z,knee+.694)
    X=RIGHT+(HEAD_X-RIGHT)*(knee-SILL_Z)/(HEAD_Z-SILL_Z)
    root=10.71+(X-10.71)*r
    return [(4.453,-d,fascia(d,h)),(root,-d,knee),
            (RIGHT,-d,sill),(HEAD_X,-d,HEAD_Z)]


def clerestory(skin,frame):
    """Vertical module rising behind both glazed links. Split actual holes.

    The standing seams climb diagonally and the panel joints run horizontally.
    No glazing crosses a bridge door. Around the high section set the toe
    above the level-four balcony to follow the lower fold.
    """
    from ridge import height
    edges={float(d) for d in range(22,140,2)}|{139.54}
    lips=[(y-HALF,y+HALF) for y,_ in LINKS]
    for a,b in lips:edges.update((-a,-b))
    def at(d,h):
        base=edge(min(130,d),height(min(d,130)))[2]
        x,y,z=base
        return x+(HEAD_X-x)*max(0.,(h-z)/(HEAD_Z-z)),-d,max(h,z)
    head=BRIDGE_HEAD+.038
    levels=(SILL_Z,14.612,15.848,17.101,head,19.648,20.876,22.127,23.252,HEAD_Z)
    steps=sorted(edges)
    for i,(d,D) in enumerate(zip(steps,steps[1:])):
        door=any(a<-(d+D)/2<b for a,b in lips)
        for j,(z,Z) in enumerate(zip(levels,levels[1:])):
            if door and j<4:continue
            x,y,u,v=at(d,z),at(d,Z),at(D,z),at(D,Z)
            if x==y and u==v:continue
            # Winding faces the open roof garden.
            if x==y:skin.poly('veilglass',[u,v,x])
            elif u==v:skin.poly('veilglass',[u,y,x])
            else:skin.poly('veilglass',[u,v,y,x])
            if x!=y:
                frame.beam('steel',x,y,.061,.081)
                if (i+7*j)%19==5:
                    frame.beam('alum',lerp(x,y,.93),lerp(u,v,.93),.022,.089)
                if j in (1,3,5,7) and (i+3*(j//2))%7 in (3,5) and D-d>1.5:
                    # High vent, short stainless stays and folded lip.
                    c,e=lerp(x,y,.941),lerp(u,v,.941)
                    if min(y[2]-x[2],v[2]-u[2])>.95:
                        left,right=lerp(c,e,.061),lerp(c,e,.937)
                        glass=[]
                        for q in (left,right):
                            l=(q[0]-.433,q[1],q[2]-.856)
                            frame.beam('anodized',q,l,.041,.037)
                            frame.beam('steel',l,(q[0]-.18,q[1],q[2]-.787),.022,.027)
                            glass.append(l)
                        frame.beam('alum',*glass,.054,.052)
                        skin.poly('clear',[left,right,glass[1],glass[0]])
            if d==138 and u!=v:frame.beam('charcoal',u,v,.158,.18)
            frame.beam('steel',y,v,.034,.033)
            if j==0 or (door and j==4):frame.beam('anodized',x,u,.095,.096)
        a=at(d,HEAD_Z);b=at(D,HEAD_Z)
        frame.beam('alum',a,b,.178,.16)
        frame.beam('iron',(HEAD_X,-d,24.808),(HEAD_X,-D,24.808),.26,.95)
    # Close the triangle at both ends against the stone return. Do not
    # insert a wall across either of the high galleries behind it.
    for d in (22.,139.54):
        x=at(d,SILL_Z)
        a,b,c=(12.265,-d,x[2]),(12.265,-d,HEAD_Z),at(d,HEAD_Z)
        v=lerp(x,c,(a[0]-x[0])/(c[0]-x[0]))
        skin.poly('graphite',[a,v,x])
        skin.poly('iron',[v,c,b])
        frame.beam('anodized',x,c,.147,.187)
        frame.beam('steel',x,a,.157,.183)
        for z in (14.76,17.91,20.5):
            u=at(d,z)
            frame.beam('steel',u,(12.292,-d,u[2]),.075,.081)
    for start,end in lips:
        for y in (start,end):
            a=at(-y,head)
            frame.beam('charcoal',(RIGHT,y,13.382),a,.19,.18)
        # Soffit and sloping glass return around the level-four opening.
        t,b=at(-start,head),at(-end,head)
        x,y=(RIGHT,start,BRIDGE_HEAD-.01),(RIGHT,end,BRIDGE_HEAD-.01)
        skin.poly('charcoal',[x,t,b,y])
        for pt,w in ((x,t),(y,b)):
            skin.poly('anodized',[(RIGHT,pt[1],13.352),pt,w])
    # The southern return is visible above the lateral garden entrance.
    for d,D in ((130,132),(132,134),(134,136),(136,138),(138,139.54)):
        for j in range(5):
            z,Z=6.14+(13.343-6.14)*j/5,6.14+(13.343-6.14)*(j+1)/5
            a=lerp((11.92,-d,6.14),(RIGHT,-d,13.343),j/5)
            b=lerp((11.92,-d,6.14),(RIGHT,-d,13.343),(j+1)/5)
            u,v=(a[0],-D,z),(b[0],-D,Z)
            if D<=134 and j<=1:continue
            skin.poly('veilglass',[u,v,b,a])
            frame.beam('steel',a,b,.052,.082)
            frame.beam('iron',a,u,.061,.052)
        frame.beam('iron',(RIGHT,-d,13.343),(RIGHT,-D,13.343),.173,.209)


def sconce(m,x,y,z):
    from math import cos,sin,pi
    m.tube('alum',(x-.063,y,z),(x-.009,y,z),.079,n=16)
    base=m.verts([(x,y,z)]+[(x-.009,y+.061*cos(i*pi/8),z+.061*sin(i*pi/8)) for i in range(16)])
    m.index(base,[(0,1+i,1+(i+1)%16) for i in range(16)],'opal')


def bay(skin,frame,d,D,z,Z,profile):
    a,b=edge(d,z),edge(D,Z)
    for j,n in enumerate((8,3)):
        for k in range(n):
            x,y=lerp(a[j],a[j+1],k/n),lerp(a[j],a[j+1],(k+1)/n)
            u,v=lerp(b[j],b[j+1],k/n),lerp(b[j],b[j+1],(k+1)/n)
            # A single outer sheet. Share the edges across 2 m bays. The
            # diagonals carry a short folded sunshade on the interior face.
            skin.poly('veilglass',[u,v,y,x])
            truss=j==0 and 56<=d<106
            frame.beam('iron' if truss else 'steel',x,u,.082 if truss else .026,.121 if truss else .045)
            frame.beam('anodized' if truss else 'alum',x,y,.098 if truss else .059,.169 if truss else .076)
            if D==130:frame.beam('anodized',u,v,.068,.129)
            if truss:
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
            # Rectangular outer panes in F75/76 and A19. Keep diagonal
            # braces below the reflective surface, not on top of the glass.
            if j==1 and d>=110:continue
            p,q=(u,y) if (k+j)%2==0 else (x,v)
            w,t=lerp(p,q,.012),lerp(p,q,.984)
            frame.beam('steel',(w[0]+.059,w[1],w[2]-.113),
                       (t[0]+.059,t[1],t[2]-.113),.042,.082)
        frame.beam('steel',a[j+1],b[j+1],.129,.167)
    # The south end returns around the folded light well.
    if d==20:
        clerestory(skin,frame)
        for p,q in zip(a[:2],a[1:3]):
            pt,qt=(p[0],-d,9.46),(q[0],-d,9.46)
            skin.poly('clear',[qt,pt,p,q])
            frame.beam('iron',pt,p,.13,.15)
    if D==130:
        for p,q in zip(b[:2],b[1:3]):
            pt,qt=(p[0],-D,5.39),(q[0],-D,5.39)
            skin.poly('veilglass',[pt,qt,q,p])
            frame.beam('steel',pt,p,.111,.133)
    # Close the long light-well edge under the upper floor on the atrium side.
    A,B=a[2],b[2]
    if A[2]>13.33 and B[2]>13.33:
        skin.poly('clear',[(13.812,-D,13.361),(13.812,-d,13.361),A,B])
    if 40<=d<58 or 112<=d<130:
        glazed_bottom=9.498
        skin.poly('clear',[(17.967,-d,glazed_bottom),(17.967,-D,glazed_bottom),
                           (17.967,-D,13.42),(17.967,-d,13.42)])
        frame.box('iron',17.967,-d,11.42,.094,.11,4.04)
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
        foot,adj=a[:2]
        h=13.38 if x>10 else foot[2]+(adj[2]-foot[2])*(x-foot[0])/(adj[0]-foot[0])
        base=0.
        if d==126:
            # The return is over the hall. Transfer the post to the gallery
            # beam instead of extending a free end into the seating volume.
            from report import GALLERY_Z
            base=GALLERY_Z+.318
            frame.box('steel',x,-d,base+.159,.644,.644,.341)
        frame.cylinder('white',x,-d,base,h-.053,.231,16)
