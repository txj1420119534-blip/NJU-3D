"""Public lab platforms. The two circulation levels are a design inference."""
from math import pi,ceil
from geometry import rect
from library_frame import CENTER,W,Z,MEZZ,DECK
from platform_frame import SCREENS,END,HALL,LEVELS,envelope
from facade import glazed


def grille(p,n):
    x,w,y,d,h,b=SCREENS[n]
    k=1 if w>0 else -1
    # Four metal louvre walls around a service court. Keep the top rim
    # vertices at the external corners measured in G04.
    X=x+w
    p.slab('roof',x,y,X,y+d,h-b-.12,h-b+.09)
    for side in (-1,1):
        u=x if side<0 else X
        v=y if side<0 else y+d
        p.slab('alabaster',x,v,X,v-side*.242,h-b,h)
        p.slab('alabaster',u,y,u-side*k*.254,y+d,h-b,h)
        for j in range(19):
            z=h-b+.067+(b-.113)*j/18
            p.wall('pearl',(x,v+side*.042),(X,v+side*.042),z,z+.045,.106)
            p.wall('pearl',(u+k*side*.043,y),(u+k*side*.043,y+d),z,z+.045,.109)
    for j in range(5):
        v=y+d*(.09+.205*j)
        p.wall('anodized',(x,v),(X,v),h-.199,h+.028,.14)
    count=ceil(abs(w)/3.41)
    for i in range(count):
        u=x+w*(i+.5)/count
        p.box('steel',u,y+d/2,h-.168,.135,d,.271)
        if i%5<3:
            for v in (.211,.78):
                p.box('cloud',u,y+d*v,h-b*.62,2.56,4.689,b*.764)
                p.box('gunmetal',u,y+d*v,h-b*.221,2.132,4.192,.156)
        if i%8 in (4,5,6):
            p.box('ink',u,y+d/2,h-.013,abs(w)/count-.08,d*.62,.119)


def rail_bay(p,a,b,z,t,i):
    """Continuous bright reveals divided by a series of horizontal ledges."""
    if abs(a[0]-b[0])+abs(a[1]-b[1])<.07:return
    p.wall('dovebrick',a,b,z,z+.909,.39)
    p.wall('alabaster',a,b,t-.976,t,.52)
    glazed(p,a,b,z+.899,t-.974,2.304,
           ('greyblue','vision','sky','graphite','vision') if i>=3 else 'clear',
           'anodized',cross=1,mull=.087)
    for u,width,height in [(z+.927,.91,.139),(t-1.199,1.287,.173),(t-.787,1.396,.134)]:
        p.wall('alum',a,b,u-height,u,width)
    p.wall('pearl',a,b,z+.57,z+.625,.468)


def lab(s,n,park):
    title=('东' if n<19 else '西')+('A' if n%2 else 'B')
    p=s.site('04_science','public_'+str(n),'公共科研平台'+title,*CENTER,tags=(n,))
    a,b,c,d,h,k=envelope(n)
    H=HALL[k]
    # A narrow, navigable circulation zone faces the library. The laboratory
    # floor plates beyond the fire wall remain closed.
    edge=k*71.633
    p.slab('stone',a,c,b,d,-.185,Z)
    p.slab('inside',edge,c+.198,b-k*.235,d-.198,Z,h-.311)
    p.slab('gunmetal',a,c,b,d,h-.311,h)
    levels=(*LEVELS,DECK+(h-DECK)/3,DECK+2*(h-DECK)/3)
    for i,(z,t) in enumerate(zip((Z,*levels),(*levels,h))):
        p.slab('terrazzo',a,c,edge,d,z-.306,z)
        # Draw the horizontal bands separately at the meeting points,
        # so only the reserved circulation zones have open portals.
        for side,v in [(-1,c),(1,d)]:
            join=side==(1 if n%2 else -1)
            if (i in (1,2) and join) or (i==0 and not join):
                for x,u in [(a,H-2.546*k),(H+2.546*k,b)]:
                    rail_bay(p,(x,v),(u,v),z,t,i)
                p.wall('stone',(H-2.546*k,v),(H+2.546*k,v),t-.89,t,.584)
                for x in (H-2.586*k,H+2.586*k):
                    p.box('pearl',x,v,(z+t)/2,.219,.345,t-z)
            else:rail_bay(p,(a,v),(b,v),z,t,i)
        rail_bay(p,(b,c),(b,d),z,t,i)
        if i in (0,1,2):
            e=END[n]
            for u,v in [(c,e-3.199),(e+3.199,d)]:
                rail_bay(p,(a,u),(a,v),z,t,i)
            p.wall('stone',(a,e-3.199),(a,e+3.199),t-.842,t,.664)
            for y in (e-3.288,e+3.288):
                p.box('steel',a,y,(z+t)/2,.274,.165,t-z)
            p.wall('alabaster',(edge,c+.195),(edge,d-.195),z,t,.454)
            for j in (-1,1):
                p.box('opal',H+2.754*k*j,(c+d)/2,t-.638,.163,d-c-1.561,.142)
            for j in range(4):
                y=c+(d-c)*(j+.5)/4
                p.cylinder('cloud',edge-k*1.824,y,z,t,.34,12)
                p.box('oak',edge-k*.41,y,z+1.63,.455,2.223,2.791)
                p.box('steel',edge-k*.658,y,z+1.611,.097,2.109,2.674)
                p.box('graphite',edge-k*.713,y,z+1.944,.029,2.063,1.756)
        else:
            rail_bay(p,(a,c),(a,d),z,t,i)
            p.slab('inside',a+k*.271,c+.214,edge,d-.214,z,t-.194)
    for x in (a,b):
        for v in (c,d):
            p.box('stone',x,v,h/2,.644,.771,h)
    grille(p,n)
    p.slab('walk',k*51.817,c-2.894,edge,d+2.894,-.212,.047)
    v=c-1.44 if n%2 else d+1.44
    for j in range(3):
        park.local(p,'bike',H+2.392*k+j*k,v,.047,pi*.5)
    s.avoid(p,rect((a+b)*.5,(c+d)*.5,abs(b-a)+2.48,d-c+1.64))


def cross(p,start,end,offset,depth):
    """Covered gallery, with an accessible roof. Do not bridge by solid."""
    x,y=start
    X,Y=end
    dx,dy=offset
    # The deck uses exactly the same portal coordinates as the side glazing.
    rect=[(x-dx,y-dy),(X-dx,Y-dy),(X+dx,Y+dy),(x+dx,y+dy)]
    p.scene.avoid(p,rect,overhead=True)
    for h in LEVELS:
        p.inclined('walk',rect,(h,)*4,.387)
    for k in (-1,1):
        a=(x+k*dx,y+k*dy)
        b=(X+k*dx,Y+k*dy)
        p.wall('dovebrick',a,b,MEZZ-.636,MEZZ+.784,.377)
        p.wall('dovebrick',a,b,DECK-.826,DECK+.313,.391)
        glazed(p,a,b,MEZZ+.778,DECK-.822,2.113,'clear','iron',cross=1,mull=.096)
        p.wall('stone',a,b,MEZZ+.698,MEZZ+.863,.574)
        p.wall('stone',a,b,DECK+.223,DECK+.386,.592)
        p.rail((*a,DECK+.288),(*b,DECK+.288),1.018,1.819,'pearl',True)
        p.wall('light',a,b,DECK-.976,DECK-.891,.223)
        for i in range(depth):
            u=(i+.5)/depth
            w=a[0]+u*(b[0]-a[0])
            v=a[1]+u*(b[1]-a[1])
            p.box('bluebrick',w,v,2.112,.773,.793,4.684)
            p.box('stone',w,v,4.291,1.319,1.292,.544)
            p.box('stone',w,v,.191,.919,.937,.392)
    p.wall('opal',start,end,DECK-.496,DECK-.408,.271)


def build(s,park):
    from crossing import library
    library(s)
    for n in SCREENS:lab(s,n,park)
    p=s.site('02_library','library_bridges','图书馆 | 双层连廊与屋面平台',*CENTER,tags=(4,))
    for n in SCREENS:
        a,_,_,_,_,k=envelope(n)
        x=k*(W*.5+.182)
        y=-23.7 if n%2 else 23.7
        cross(p,(x,y),(a,END[n]),(0.,4.396),2)
        # Above the wall and at the mezzanine, keep a full-width connection.
        for j in (-1,1):
            p.box('steel',x,j*4.398+y,MEZZ+1.872,.433,.319,4.058)
    for k,n in [(-1,19),(1,17)]:
        y=envelope(n)[3]
        Y=envelope(n+1)[2]
        a=HALL[k]
        q=s.site('04_science','platform_link_'+str(n),'公共科研平台 | 南北连廊',*CENTER,tags=(n,))
        cross(q,(a,y),(a,Y),(2.886,0.),3 if k<0 else 2)
