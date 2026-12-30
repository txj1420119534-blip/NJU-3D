"""Roof of #29. Arc reconstructed from V125. Steel and glazing inferred."""
from aquatic_frame import D,HALL,HEEL,NORTH,SOUTH,W,STEP,arch,part

SECTIONS=48
DIP=.644
EAVE=HEEL-DIP
WINDOW=8.361


def strip(p,mat,x,X,y,Y,delta,thick):
    a,b=arch(y)-delta,arch(Y)-delta
    p.inclined(mat,[(x,y),(X,y),(X,Y),(x,Y)],[a,a,b,b],thick)


def build(s):
    p=part(s,'pool_shell','十四跨筒拱和条窗')
    q=part(s,'pool_vault','十五道白色拱肋')
    m=part(s,'pool_truss','张弦梁与照明')
    ys=[D*(2*i/SECTIONS-1.) for i in range(SECTIONS+1)]
    for k in range(15):
        x=STEP*(k-7)
        for j,(y,Y) in enumerate(zip(ys,ys[1:])):
            # Top flange, curved web and lower chord. Centre seam kept on
            # the surveyed white arris, including intermediate check points.
            strip(q,'pearl',x-.417,x+.417,y,Y,0.,.141)
            strip(q,'alloy',x-.209,x+.209,y,Y,.136,1.171)
            strip(q,'ivory',x-.303,x+.303,y,Y,1.291,.11)
            if k==14:continue
            X=x+STEP
            if -16.13<y and Y<16.13:
                strip(p,'mist',x+.202,X-1.084,y,Y,DIP,.191)
                strip(p,'clerestory',X-1.089,X-.204,y,Y,DIP,.033)
                strip(p,'alum',X-1.132,X-1.01,y,Y,DIP-.079,.269)
                if j%2==0:
                    p.box('alum',X-.63,y,arch(y)-DIP-.036,.893,.061,.176)
            else:
                strip(p,'mist',x+.204,X-.204,y,Y,DIP,.215)
            for v in (.943,2.17,3.288):
                strip(p,'alloy',x+v,x+v+.031,y,Y,DIP-.038,.061)
        for u in (SOUTH,NORTH):
            z=arch(u)-1.37
            # Bridge the entrance rather than placing a post in its opening.
            if u==SOUTH and k==7:
                m.box('pearl',x,u,3.642,STEP*2,.529,.933)
                m.box('pearl',x,u,(z+4.026)/2,.417,.56,z-3.992)
                continue
            m.box('pearl',x,u,z*.5,.417,.56,z+.041)
            m.box('steel',x,u,7.795,.725,.966,.298)
            m.box('ivory',x,u,.236,.51,.64,.48)
        if k in (0,14):continue
        # A catenary tie modelled as short straight lengths with tension
        # posts. Retain daylight through the actual openings above it.
        knots=[]
        for j in range(13):
            y=SOUTH+(NORTH-SOUTH)*j/12
            z=7.78-.376*(1.-(2*j/12-1.)**2)
            knots.append((x,y,z))
            if 0<j<12:
                m.cylinder('alum',x,y,z-.018,arch(y)-1.342,.047,8)
                m.cylinder('steel',x,y,z-.084,z+.128,.095,8)
        for a,b in zip(knots,knots[1:]):
            m.beam('steel',a,b,.083,.063)
        if k%2:
            for y in (-11.83,0.,11.83):
                h=arch(y)-1.51
                m.box('alum',x,y,h,.298,3.11,.238)
                m.box('opal',x,y,h-.13,.256,3.029,.046)
    for y in (-D,D):
        p.box('pearl',0.,y,EAVE-.151,2*W+.322,.147,.318)
        p.box('iron',0.,y,EAVE-.294,2*W+.283,.173,.079)
        for j in range(15):
            k=j-7
            p.box('mist',STEP*k,y,EAVE+.014,.564,.168,1.014)
    for y in (-15.57,-9.48,-3.164,3.164,9.48,15.57):
        m.box('pearl',0.,y,arch(y)-1.103,2*W,.119,.229)
    ends(s,ys)


def ends(s,ys):
    p=part(s,'pool_drum','两端弧形红色山墙')
    for sign in (-1,1):
        x=sign*HALL
        for i,(y,Y) in enumerate(zip(ys,ys[1:])):
            y=max(y,SOUTH)
            Y=min(Y,NORTH)
            if Y-y<.01:continue
            h=arch(y)-.837
            H=arch(Y)-.837
            p.solid('winery',[(a,b,z) for t in (False,True) for a,b,u in
                      ((x-.1,y,h),(x+.1,y,h),(x+.1,Y,H),(x-.1,Y,H))
                      for z in [u if t else WINDOW-.014]])
            for j in range(3):
                v=y+(Y-y)*(j+.5)/3
                high=arch(v)-.773
                tone=('rouge','cherry','wine_seam','rouge')[(i*3+j)%4]
                p.box(tone,x+.167*sign,v,(WINDOW+high)/2,.213,.238,high-WINDOW)
        p.box('pearl',x,(SOUTH+NORTH)*.5,WINDOW-.058,.788,NORTH-SOUTH,.178)
        for u in (SOUTH,NORTH):
            p.box('ivory',x,u,(WINDOW+arch(u)-.78)/2,.812,.417,arch(u)-.78-WINDOW)
