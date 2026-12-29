"""Two south gables and their glazed corner returns. See survey/gables.py.

Each entry gives a nominal location in x,d, the first red jamb, pitch and
number of complete upper openings before the smaller return. In the oblique
view, the two gables are at different depths. The latter values are fitted.
"""
from facade import glazed

GABLES=(
    (20.83,59.70,148.0,22.512,2.993,12),
    (-49.25,-13.25,130.2,-45.294,3.0,10),
)
RIMS=(24.382,23.94)
SIZE=1.971
FIN=.548
SHIFT=1.008


def bay(row,origin,pitch,n):
    count=n if row==1 else n+1
    first=origin+(SHIFT if row==1 else 0.)
    return [(first+i*pitch,i==count-1) for i in range(count)]


def cladding(f,x,X,d,z,Z,index):
    """Dressed blocks on the piers, with subtle changes of course and tone."""
    if X-x<.1:return
    n=max(1,round((Z-z)/.249))
    for i in range(n):
        h=z+(Z-z)*i/n
        a,b=x+.012,X-.012
        f.slab('slate',a,-d-.341,b,-d-.327,h,h+.009)
        if (i+3*index)%7 in (2,5):
            edge=min(b,a+.989)
            f.slab('lightbrick',a,-d-.337,edge,-d-.328,h+.011,h+.207)
    f.slab('slate',x-.009,-d-.34,x+.012,-d-.329,z,Z)


def courses(m,trim,red,glass,k,j,z,Z,gable):
    x,X,d,origin,pitch,n=gable
    h=z+.185
    H=Z-(.212 if j==2 else .53)
    if k==0:
        H+=(.084,.188,.492)[j]
        if j==2:
            # Raised stone facing over the leading edge of the roof slab.
            Z+=RIMS[k]-23.94
    head=H-(.956 if j==2 else .755)
    def panel(p,mat,a,b,u,v,y,Y):
        p.slab(mat,a,-d-y,b,-d-Y,u,v)
    panel(m,'bluebrick',x,X,z,h,-.32,.33)
    panel(m,'bluebrick',x,X,H,Z,-.32,.33)
    last=x
    for i,(L,corner) in enumerate(bay(j,origin,pitch,n)):
        M=X if corner else L+SIZE
        panel(m,'bluebrick',last,L,h,H,-.32,.33)
        cladding(trim,last,L,d,h,H,i+k*3+j)
        right=M-.24 if corner else M-FIN
        # The header forms one measurable block per bay, outer edge first.
        panel(red,('rouge','vermilion','scarlet')[j],L,M,head,H,-.236,.403)
        panel(trim,'redwood',L,M,head-.056,head+.02,-.208,.307)
        panel(glass,'clear',L,right,h,head,-.258,-.213)
        if not corner:
            panel(trim,'vermilion',right,M,h,head,-.234,.356)
        else:
            # Meet the clear pane on the perpendicular return.
            panel(glass,'clear',right-.051,right+.011,h,head,-.454,-.206)
        panel(trim,'alum',L,M,h,h+.044,-.26,.387)
        for u in (L+.026,right-.026):
            panel(trim,'anodized',u-.026,u+.026,h,head,-.262,-.107)
        if corner and j==1:
            panel(trim,'anodized',M-.832,M-.779,h,head,-.259,-.135)
        for f in (.308,.638):
            b=h+(head-h)*f
            panel(trim,'iron',L,right,b,b+.072,-.27,-.12)
        if (i+j*3+k)%7==2 and not corner:
            # Small inverted infill visible at selected transoms in V127.
            b=(L+right)/2
            t=h+(head-h)*.527
            trim.poly('oxblood',[(b-.09,-d+.208,t),(b,-d+.208,t-.144),
                                  (b+.09,-d+.208,t)])
        if k==1 and i==0 and j==2:
            # Tilted light seen at the extreme left on V127.
            b=h+(head-h)*.638
            c=h+(head-h)*.308
            for u in (L+.067,right-.067):
                trim.beam('iron',(u,-d+.151,b),(u,-d-.309,c),.048)
            trim.poly('clear',[(L+.055,-d+.151,b),(L+.055,-d-.309,c),
                               (right-.055,-d-.309,c),(right-.055,-d+.151,b)])
            trim.box('iron',(L+right)/2,-d-.309,c,right-L-.123,.065,.066)
        last=M


def build(s,body,levels):
    # Leave coping and primary masonry in the shell, so gable landmarks and
    # structural corners remain measurable independently of operable lights.
    trim=s.east('south_trim','运动场立面 | 竖向遮阳、窗梃、滴水与拼缝',level=1)
    red=s.east('south_headers','运动场立面 | 两翼三层错位红窗上楣')
    glass=s.east('south_glass','运动场立面 | 透明窗与转角')
    for k,g in enumerate(GABLES):
        x,X,d,*_=g
        if k:
            glazed(glass,(x,-d+.22),(X,-d+.22),5.25,9.143,1.514,'clear','iron',cross=2)
            body.slab('charcoal',x,-d-.392,X,-d+.26,9.126,9.52)
            trim.box('light',(x+X)/2,-d-.353,9.103,X-x-.052,.082,.043)
        for j in range(3):
            courses(body,trim,red,glass,k,j,*levels[j+2:j+4],g)
        rim=RIMS[k]
        body.slab('bluebrick',x,-d-.329,X,-d+.307,rim-1.61,rim-.131)
        body.slab('steel',x,-d-.446,X,-d+.358,rim-.138,rim)
        if not k:
            body.slab('bluebrick',X-.362,-d+.307,X+.177,-d+2.463,23.929,rim-.117)
            body.slab('steel',X-.428,-d+.307,X+.245,-d+2.493,rim-.13,rim)
        # Header band and the recessed eave strip. Keep room for a downward wash.
        trim.box('charcoal',(x+X)/2,-d-.517,rim-.079,X-x+.04,.311,.118)
        trim.box('light',(x+X)/2,-d-.456,rim-.158,X-x-.052,.158,.054)
        for i in range(39 if not k else 36):
            a=x+(X-x)*i/(39 if not k else 36)
            b=x+(X-x)*(i+1)/(39 if not k else 36)
            cladding(trim,a,b,d,rim-1.604,rim-.164,i+11)
        for i in (0,1,2):
            u=x+3.24+i*11.625
            trim.slab('iron',u,-d+.617,u+8.365,-d+.751,22.309,rim+.283)
