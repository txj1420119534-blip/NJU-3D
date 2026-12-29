"""The long upper gallery and its two end walls.

Read with A13–15, A19–20, G08, F69–77, A28 and EW. The two colour layers
stand in for dressed stone and anodised metal at the projecting window
reveals. The precise staggering, hinge angles and parapet build-up can vary.
"""
from math import hypot
from facade import glazed,local
from link_frame import RIGHT,LINKS,HALF,SOFFIT

RIM=23.94
HEAD=25.43
XEND=20.83


def recesses(m,p,q,z,j,seed,full=False):
    """One of the three staggered rows seen in G08, A19, F75 and F76.

    Here j=0 is the lowest red band. Positive offsets face the garden
    for the long west bar and the courtyard for the short returns.
    """
    L=hypot(q[0]-p[0],q[1]-p[1])
    n=max(1,round(L/3.17))
    w=L/n
    direction=-1 if j==1 else 1
    offset=min(.423,max(0.,w*.165-.129))*direction if n>1 else 0.
    sill,head=z+.394,z+3.915
    def strip(mat,a,b,h,H,d,D):
        m.wall(mat,local(p,q,a,(d+D)*.5),local(p,q,b,(d+D)*.5),h,H,D-d)
    strip('bluebrick',0,L,z,sill,-.302,.232)
    strip('bluebrick',0,L,head,z+4.27,-.302,.232)
    strip('coalbrick',0,L,z+.029,z+.041,.231,.238)
    if full:
        for i in range(n):
            if (i+j*5)%7 in (0,3):
                a=i*w
                strip('lightbrick',a,a+.54*w,z+.058,z+.274,.232,.236)
    last=0.
    for i in range(n):
        a=(i+.179)*w+offset
        b=(i+.821)*w+offset
        corner=(p[0]==q[0] and (p==(59.7,-148.) or p==(-13.25,-130.2)))
        if corner and not i:
            strip('clear',last,a,sill,head,-.261,-.217)
            strip('vermilion',last,a,head-.596,head,-.263,.36)
            for dz in (.935,1.984):
                strip('iron',last,a,sill+dz,sill+dz+.066,-.294,-.161)
        else:
            strip('lightbrick' if (i+j*5+seed)%11==7 else 'bluebrick',
                  last,a,sill,head,-.302,.232)
        if full and not (corner and not i):
            for k in range(1,15):
                u=sill+(head-sill)*k/15.
                strip('iron',last,a,u,u+.011,.231,.238)
            if (i+seed+2*j)%9==3:
                strip('lightbrick',last,a,sill+.001,sill+.231,.232,.237)
        last=b
        if (corner or (p[0]==-49.25 and p[1]==q[1] and p[1]>=-95) or
                (p[1]==q[1]==-130. and min(p[0],q[0])>0) or
                (p[0]==q[0]==59.7 and max(p[1],q[1])<=-94.)):
            mat='clear'
        else:
            mat=('vision','graphite','bronze','vision','graphite','sky')[(i+j*5+seed)%6]
        strip(mat,a,b,sill,head,-.274,-.231)
        reveal=min((b-a)*.238,.441)
        depth=.488 if full else .426
        edge='vermilion' if j==0 else 'scarlet'
        back='rouge' if j==1 else 'vermilion'
        strip(edge,a,b,head-depth,head,-.233,.306)
        strip('redwood',a,b,head-depth-.07,head-depth,-.238,.272)
        c,d=(a,a+reveal) if direction<0 else (b-reveal,b)
        strip(back,c,d,sill,head-depth,-.229,.282)
        a,b=(d,b) if direction<0 else (a,c)
        for t in [a+.02,b-.02]:
            strip('iron',t-.021,t+.021,sill,head-depth,-.237,.107)
        strip('alum',a,b,sill,sill+.059,-.229,.27)
        h=sill+1.172
        strip('iron',a,b,h,h+.049,-.233,-.085)
        h=head-depth-.933
        strip('iron',a,b,h,h+.077,-.244,-.071)
        if (i*7+j*3+seed)%13 in (2,6):
            # A light-coloured vent, projecting from the upper rail.
            left=(*local(p,q,a+.06,-.108),h+.871)
            right=(*local(p,q,b-.06,-.108),h+.871)
            toe=(*local(p,q,b-.06,.318),h+.093)
            heel=(*local(p,q,a+.06,.318),h+.093)
            m.poly('sky',[left,heel,toe,right])
            m.beam('anodized',heel,toe,.064,.045)
            for P,Q in ((left,heel),(right,toe)):
                m.beam('steel',P,Q,.052,.043)
    strip('bluebrick',last,L,sill,head,-.302,.232)


def broad(m,levels,north):
    """Two recessed levels and three courses of staggered red openings."""
    D=1 if north else -1
    y=-22. if north else -148.
    lo,hi=XEND,59.7
    pitch=(hi-lo)/12
    def panel(mat,x,X,z,Z,d0,d1):
        m.slab(mat,x,y+D*d0,X,y+D*d1,z,Z)
    glazed(m,(lo,y-D*.22),(hi,y-D*.22),5.25,9.143,1.62,
           ('graphite','vision','bronze','graphite') if north else 'clear','iron',cross=1)
    panel('charcoal',lo,hi,9.117,9.52,-.33,.41)
    panel('iron',lo-.04,hi+.04,9.188,9.262,.41,.47)
    panel('light',lo+.07,hi-.07,9.1,9.135,.28,.34)
    # A red riser and a solid return visually separate wing and light wall.
    panel('redwood',18.2,lo,5.252,23.11,-.407,.062)
    panel('scarlet',18.14,lo,13.911,23.105,.052,.164)
    panel('bluebrick',lo-.23,lo+.052,9.26,RIM,-.38,.428)
    panel('iron',18.186,lo,23.095,23.168,-.445,.181)
    if not north:return
    for j in range(3):
        z,Z=levels[2+j:4+j]
        h,H=z+.38,Z-.406
        panel('bluebrick',lo,hi,z,h,-.32,.33)
        panel('bluebrick',lo,hi,H,Z,-.32,.33)
        offset=((-1 if north else 1) if j==1 else (1 if north else -1))*.475
        last=lo
        for i in range(12):
            mid=lo+(i+.5)*pitch+offset
            L,M=mid-1.067,mid+1.067
            panel('bluebrick' if (i+3*j)%7 else 'lightbrick',last,L,h,H,-.32,.33)
            mat=('graphite','vision','graphite','sky')[(i+2*j)%4]
            panel(mat if north else 'clear',L,M,h,H,-.296,-.246)
            panel('charcoal',L,M,h+.054,h+.126,-.24,-.057)
            for a in (.64,.81):
                panel('iron',L,M,h+a*(H-h),h+a*(H-h)+.057,-.25,-.13)
            shade=('rouge','vermilion','scarlet')[j]
            panel(shade,L,M,H-.814,H,-.25,.447)
            panel('redwood',L,M,H-.883,H-.799,-.18,.381)
            left=(j==1) != north
            T=L if left else M-.472
            panel(shade,T,T+.472,h,H-.799,-.219,.407)
            panel('anodized',M-.049 if left else L,M if left else L+.049,h,H-.784,-.187,.319)
            panel('alum',L,M,h,h+.054,-.242,.448)
            if (i*5+j*7+int(north))%7==3:
                # Hinged upper vent with short stays.
                X=(L+.5 if left else L+.073)
                L1=X+1.51
                t=h+.797*(H-h)
                m.poly('sky',[(X,y-D*.142,t),(L1,y-D*.142,t),
                              (L1,y+D*.321,t-.694),(X,y+D*.321,t-.694)])
                m.box('anodized',(X+L1)/2,y+D*.32,t-.693,L1-X,.059,.047)
            last=M
        panel('bluebrick',last,hi,h,H,-.32,.33)
    panel('bluebrick',lo,hi,levels[-1],RIM-.138,-.32,.33)
    panel('steel',lo,hi,RIM-.138,RIM,-.38,.412)
    for k in range(3):
        panel('lightbrick' if k!=1 else 'bluebrick',lo,hi,23.08+.218*k,
              23.282+.218*k,.334,.342)
    panel('light',lo+.09,hi-.09,23.765,23.797,.337,.382)


def terminal(m,north):
    """Canted stone jamb, recessed glazing, deep top reveal."""
    d,D=(22.,1) if north else (148.,-1)
    y=-d
    # Outer returns flank the window. Stop the south cheek short of the
    # lateral second-floor route to the garden.
    y0=y+D*1.193
    back=y-D*(3.9 if north else 8.46)
    def strip(mat,l,r,h,t,a,b):
        m.slab(mat,l,y0-D*a,r,y0-D*b,h,t)
    strip('bluebrick',11.887,12.358,.008,HEAD-.16,0,abs(y0-back))
    strip('charcoal',12.29,12.56,.008,HEAD-.53,.13,abs(y0-back))
    for j in range(16):
        z=.26+1.482*j
        m.beam('grey_tile',(11.879,y0,z),(11.879,back,z),.035,.037)
    strip('charcoal',12.334,17.592,HEAD-.793,HEAD-.363,.053,1.734)
    strip('bluebrick',11.87,17.779,HEAD-.368,HEAD-.061,0,abs(y0-back))
    strip('alum',11.841,17.812,HEAD-.069,HEAD+.079,-.056,abs(y0-back))
    # Deep return beside the vertically continuous vision strip.
    for i,mat in enumerate(('bluebrick','anodized')):
        a=y0-D*(.401 if i else .001)
        W=.346 if not i else .6
        x=15.674+1.095+(.69 if not i else .001)
        h=13.338
        pts=[(x,a,h),(x+W,a,h),(x+W,a-D*1.33,h),(x,a-D*1.33,h)]
        if D>0:pts=pts[::-1]
        m.solid(mat,pts+[(p-1.095,q,HEAD-.358) for p,q,_ in pts])
    strip('bluebrick',17.831,20.86,13.28,13.871,.03,1.516)
    strip('graphite' if north else 'clear',12.275,18.27,.03,HEAD-.561,1.004,1.089)
    for x in (12.371,13.87,15.331,16.87,18.188):
        strip('iron',x-.035,x+.035,.086,HEAD-.651,.91,1.056)
    for z in (5.17,9.54,13.77,18.04,22.33):
        strip('steel',12.345,18.2,z,z+.061,.91,1.07)
    strip('bluebrick',12.2,18.32,.012,.447,.802,1.242)
    if not north:
        # The glazed surface projects beyond the solid side wall.
        glazed(m,(12.309,-139.58),(18.244,-139.58),.044,13.368,1.56,'graphite','iron')


def gallery(s,levels):
    m=s.east('ridge_high','南雍楼 | 东侧四五层通长廊与折面玻璃端墙')
    k=s.east('ridge_pair','南雍楼 | 端墙格栅与室内灯槽',level=1)
    y0,y1=-148.,-22.
    for north in (False,True):
        terminal(m,north)
    # On level four a void along the inclined roof separates the two tongues.
    for j,x in ((3,13.79),(4,11.803),(5,12.577)):
        z=levels[j]
        m.slab('walk' if j<5 else 'roof',x,y0,18.2,y1,z-.302,z)
        m.slab('pearl',x,y0,18.2,y1,z-.388,z-.304)
        m.slab('charcoal',x-.074,y0,x+.094,y1,z-.41,z-.083)
        for a,b in ((40.,58.),(76.,94.),(112.,130.)):
            edge=22.55 if a==76. else 18.2
            # Front wall within the east courts. Avoid duplicated slabs at
            # the middle gallery and the fourth-floor lateral passages.
            if edge>18.2:
                m.slab('walk' if j<5 else 'roof',18.2,-b,edge,-a,z-.31,z)
            if j<5:
                start=a+(3.67 if a!=76. and j==3 else 0.)
                glazed(m,(edge,-start),(edge,-b),z,levels[j+1]-.269,1.49,
                       ('vision','jade','graphite','vision'),'iron',cross=1)
                m.box('charcoal',edge,-(start+b)/2,z+.159,.196,b-start,.319)
        if j==5:continue
        if j==4:
            x1=12.098
            m.rail((x1,y0+.22,z),(x1,y1-.22,z),1.173,1.627,glass=True)
            m.slab('steel',x1-.071,y0,x1+.071,y1,z-.023,z+.102)
        else:
            x1=14.12
            for a,b in ((-147.79,-114.127),(-110.07,-42.97),(-38.92,-22.16)):
                m.rail((x1,a,z),(x1,b,z),1.15,1.734,glass=True)
                m.slab('light',x1-.116,a,x1-.023,b,z+.057,z+.124)
        for i in range(42):
            d=23.5+i*3.
            for x1 in (14.247,17.114):
                k.box('light',x1,-d,z+3.841,.052,2.931,.046)
            k.box('slate',16.03 if j==3 else 14.995,-d,z+3.859,
                  4.08 if j==3 else 5.836,.027,.039)
            k.box('grey_tile',16.85,-d,z+.002,.158,2.991,.004)
    # Open the outer face of the upper gallery only at occupied corridors.
    for y,level in LINKS:
        z=levels[level]
        A,B=y-HALF,y+HALF
        m.slab('walk',RIGHT,A,13.79,B,z-SOFFIT,z+.019)
        for sy in (A,B):
            m.rail((RIGHT+.017,sy,z+.019),(14.14,sy,z+.019),1.15,1.45,glass=True)
            m.box('smoke',(RIGHT+13.79)/2,sy,z-.16,13.79-RIGHT,.122,.316)
        # The bar ends beside, not in the centre of, each east doorway.
        end=-40. if y>-70 else -112.
        m.slab('walk',18.2,end-3.67,25.826,end,z-.31,z)
        m.slab('pearl',18.211,end-3.67,25.826,end,17.764,18.056)
        glazed(m,(25.826,end-3.67),(25.826,end),z,17.76,1.51,'clear','iron')
        glazed(m,(18.2,end-3.67),(25.826,end-3.67),z,17.76,1.53,'clear','iron')
        m.box('charcoal',21.987,end-3.67,z+.227,7.612,.291,.463)
        k.box('light',21.915,end-1.911,17.753,6.313,.061,.044)
    for z in (22.37,24.35):
        m.box('charcoal',15.185,-85.,z,6.344,126.,.219)
    m.slab('slate',11.867,-148.09,18.41,-22.,24.429,HEAD-.082)
    m.slab('steel',11.843,-148.16,18.578,-21.937,HEAD-.09,HEAD+.059)
    for a,b in ((40.,58.),(76.,94.),(112.,130.)):
        X=22.604 if a==76. else 18.204
        m.slab('bluebrick',X-.29,-b,X+.09,-a,22.34,HEAD-.086)
    for i in range(13):
        d=26.+9.7*i if i!=8 else 99.63
        if min(abs(d+y) for y,_ in LINKS)<3.5:continue
        k.box('white',17.583,-d,17.964,.357,.392,8.165)
        k.box('steel',17.583,-d,14.021,.394,.45,.471)
        k.box('slate',16.895,-d,18.268,.627,2.53,.399)
        k.box('oak',16.819,-d,18.491,.787,2.571,.069)
