"""Twisted eaves and the staggered river screens of the two halls.

The metal roof is one closed, bilinearly ruled mesh per run. Transverse
standing seams are modelled separately. See survey/seventeenfit.py.
"""
from math import atan,hypot
from facade import local
from seventeen_frame import (YS,YM,YN,YA,YB,LOW,HIGH,N_TOP,REAR,ZA,ZB,
    WIDTH,SKEW,N_START,DECK,east_s,east_n,porch)

SLIDE=atan(SKEW)
SCALE=hypot(1.,SKEW)
FRONT=.44+.185*SKEW


def heights(start,end,t):
    return start+(end-start)*t+1.335*t*(1.-t)


def panel(p,mat,a,b,base,ha,hb,depth):
    """Vertical glazing or spandrel under a varying head."""
    n=hypot(b[0]-a[0],b[1]-a[1])
    u,v=(b[1]-a[1])*.5*depth/n,(a[0]-b[0])*.5*depth/n
    p.solid(mat,[(x+s*u,y+s*v,z if top else base)
            for top in (False,True) for (x,y),z,s in
            ((a,ha,1),(b,hb,1),(b,hb,-1),(a,ha,-1))])


def tray(p,east,y0,y1,h0,h1,center=False):
    # Avoid coincident side plates between adjacent strips. Clockwise
    # around the rim of the soffit, counterclockwise on the weather face.
    count=40 if center else 82
    steps=5
    u=steps+1
    n=(count+1)*u
    depth=.352 if center else .389
    def xyz(t,f,dz=0.):
        y=y0+(y1-y0)*t
        x=east(y)-(1.-f)*WIDTH
        # The NW corner of block D approaches the return of the little
        # canopy. Skew the rear end of the first few ribs towards the north.
        if center:y+=max(0.,1.-t*4.)*max(0.,1.-f*2.)*1.423
        return x,y,REAR+(heights(h0,h1,t)-REAR)*f+dz
    off=p.verts([xyz(i/count,j/steps,h) for h in (-depth,0.)
                 for i in range(count+1) for j in range(u)])
    side=[]
    faces=[]
    for i in range(count):
        for j in range(steps):
            k=i*u+j
            faces.append((k,k+1,k+u+1,k+u))
        k=i*u
        side.append((k+u,k))
        side.append((k+steps,k+steps+u))
    side.extend((j,j+1) for j in range(steps))
    side.extend((n-1-j,n-2-j) for j in range(steps))
    p.index(off,[tuple(reversed(row)) for row in faces],'felt17')
    p.index(off+n,faces,'zinc17')
    p.index(off,[(i,j,j+n,i+n) for i,j in side],'joint17')
    for i in range(count+1):
        t=i/count
        p.beam('joint17',xyz(t,.004,.019),xyz(t,.994,.019),.044,.045)
        p.beam('alum',xyz(t,.009,.045),xyz(t,.991,.045),.022,.013)
        if i%8==0:
            p.beam('joint17',xyz(t,.046,-depth-.096),xyz(t,.929,-depth-.096),.159,.196)
        if not i:continue
        for j in [0.,1.]:
            p.beam('zinc17',xyz((i-1)/count,j,-.103),xyz(t,j,-.103),.157,.246)
            p.beam('alum',xyz((i-1)/count,j,.009),xyz(t,j,.009),.124,.053)
    for t in [0.,1.]:
        p.beam('zinc17',xyz(t,0.,-.069),xyz(t,1.,-.069),.242,.238)
        p.beam('alum',xyz(t,0.,.018),xyz(t,1.,.018),.176,.051)
    for r in (.24,.66):
        for i in range(0,count-7,8):
            p.beam('joint17',xyz(i/count,r,-depth-.21),xyz((i+8)/count,r,-depth-.21),.097,.128)


def terrace(p,east,y0,y1):
    # The return visible from above is a flat triangular service roof.
    x=east(y1)-WIDTH
    corners=[(x,y0),(east(y0)-WIDTH,y0),(x,y1)]
    p.prism('parchment',corners,REAR-1.126,REAR-.802)
    p.wall('plinth17',corners[0],corners[1],REAR-.807,REAR-.17,.194)
    p.wall('plinth17',corners[0],corners[2],REAR-.806,REAR-.17,.194)
    p.wall('alum',corners[0],corners[1],REAR-.173,REAR-.125,.259)
    p.wall('alum',corners[0],corners[2],REAR-.174,REAR-.124,.259)
    p.wall('zinc17',corners[1],corners[2],REAR-.802,REAR-.347,.218)
    for j in range(1,7):
        y=y0+4.862*j
        p.wall('limestone',(x+.154,y),(east(y)-WIDTH-.131,y),REAR-.804,REAR-.796,.038)
    for j in range(3):
        y=y0+2.78+3.96*j
        p.box('alloy',x+1.032,y,REAR-.521,1.271,3.112,.591)
        p.box('joint17',x+1.032,y,REAR-.211,1.161,2.974,.043)
        for k in range(22):
            p.box('alum',x+1.023,y+(k-10.5)*.131,REAR-.17,1.216,.069,.051)
    for i in range(2):
        x0=x+2.43+i*.409
        p.cylinder('pearl',x0,y0+1.368,REAR-.781,REAR+.518,.074,12)
        p.cylinder('iron',x0,y0+1.368,REAR+.503,REAR+.591,.117,12)


def curtain(p,q,east,y0,y1,h0,h1,north=False):
    """Twenty glazing divisions. Adjacent banks step half a sunshade pitch."""
    a=(east(y0)-FRONT-.227,y0+.185)
    b=(east(y1)-.44,y1-.185)
    length=hypot(b[0]-a[0],b[1]-a[1])
    def fy(s):return heights(h0,h1,s/length)-.39
    def at(s,z,o=0.):return *local(a,b,s,o),z
    n=20
    pitch=length/n
    blades=[]
    for j in range(n):
        u=j*pitch
        v=u+pitch
        sky=fy(u)
        top=fy(v)
        # A view through the screen remains possible at seated height.
        cut=min(6.362,sky-.21)
        panel(p,'clear',at(u,0.)[:2],at(v,0.)[:2],DECK+.096,cut,cut,.041)
        mat=('blue17','green17','green17','amber17','blue17','blue17','green17')[j%7]
        panel(p,mat,at(u,0.)[:2],at(v,0.)[:2],cut,sky,top,.068)
        p.beam('iron',at(u,cut,.043),at(v,cut,.043),.139,.099)
        p.beam('joint17',at(u,sky-.054),at(v,top-.054),.231,.157)
        p.beam('anodized',at(u,DECK+.034,.032),at(u,sky,.032),.098,.183)
        z=DECK+.296+.456*((j+int(north))%2)
        count=0
        while z<min(sky,top)-.11:
            # Wrapped aluminium front, a dark support angle, two short fixes.
            lo,hi=u+.056,v-.056
            q.beam('joint17',at(lo,z,.177),at(hi,z,.177),.234,.049)
            q.beam('ribbon17',at(lo,z+.003,.303),at(hi,z+.003,.303),.039,.093)
            q.beam('joint17',at(lo,z-.054,.115),at(hi,z-.054,.115),.081,.035)
            for r in (u+.172,v-.172):
                q.beam('iron',at(r,z-.143,.059),at(r,z-.038,.251),.042,.044)
            z+=.912
            count+=1
        blades.append(count)
    p.beam('anodized',at(length,DECK+.03),at(length,fy(length)),.107,.181)
    p.beam('joint17',at(0.,DECK+.097),at(length,DECK+.097),.19,.197)
    return blades


def build(s,make):
    wings=[]
    for key,name,east,y0,y1,z0,z1 in [
        ('south','南',east_s,YS,YM,LOW,HIGH),
        ('north','北',east_n,N_START,YN,LOW,N_TOP)]:
        p=make(key+'_roof',name+'厅 | 扭转金属屋面及西侧低平台')
        tray(p,east,y0,y1,z0,z1)
        terrace(p,east,y0,y1)
        p=make(key+'_screen',name+'厅 | 临河深窗与幕墙横梃')
        q=make(key+'_shades',name+'厅 | 错列短遮阳板')
        wings.append(curtain(p,q,east,y0,y1,z0,z1,key=='north'))
    tray(make('bridge_roof','连廊 | 上翻小屋面'),lambda y:porch(y)+.82,YA,YB,ZA,ZB,True)
    s.meta['seventeen']['shades']=wings
