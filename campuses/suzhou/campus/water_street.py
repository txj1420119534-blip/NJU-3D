"""Commercial water street. The public deck and the side bays are distinct
structures. Map paths and photographs constrain the plan, not shop tenants.
"""
from math import atan2,pi,hypot
from geometry import rect
from facade import local,glazed
from water_frame import WEST,BACK,QUAY,LIMIT,PONDS,DECK,RIVER,COVER,ORIGIN


def tiles(m,q,colour='roof',gables=True):
    x,y,w,d,h,t=q
    left,right=x-w/2,x+w/2
    lo,hi=y-d/2,y+d/2
    # Standing seam metal over a pale, ventilated return. Thin strips
    # on both ends let the gable read separately under a low winter sun.
    for sign in (-1,1):
        X=x+sign*w/2
        points=[(x,lo),(X,lo),(X,hi),(x,hi)]
        heights=[h,h-t,h-t,h]
        m.inclined(colour,points,heights,.146)
        m.inclined('cedar',points,[v-.144 for v in heights],.082)
        for s in (lo,hi):
            m.beam('charcoal',(x,s,h-.082),(X,s,h-t-.082),.195,.242)
            m.beam('steel',(x,s,h+.014),(X,s,h-t+.014),.159,.063)
        n=round(d/.486)
        for i in range(1,n):
            a=lo+(hi-lo)*i/n
            m.beam('slate',(x,a,h+.019),(X,a,h-t+.019),.036,.046)
        m.box('charcoal',X,y,h-t-.113,.186,d+.17,.286)
        m.box('alum',X,y,h-t-.043,.231,d+.203,.051)
        if gables:
            p=y+sign*(d/2-.819)
            m.poly('teak',[(left+.661,p,h-t-.27),(right-.661,p,h-t-.27),(x,p,h-.198)])
            for i in range(-9,10):
                U=i*(w-1.43)/20
                high=h-.213-abs(2*U*t/w)
                m.box('cedar',x+U,p+.046*sign,(high+h-t-.263)/2,.049,.072,high-h+t+.314)
    m.box('iron',x,y,h+.012,.157,d+.202,.118)


def glazing(p,a,b,h,entry=False,back=False):
    d=hypot(b[0]-a[0],b[1]-a[1])
    angle=atan2(b[1]-a[1],b[0]-a[0])
    spans=[(0.,d)] if not entry else [(0.,d/2-1.231),(d/2+1.231,d)]
    for first,last in spans:
        A,B=local(a,b,first),local(a,b,last)
        if back:
            glazed(p,A,B,DECK,h,1.11,('ink','quay_deep','graphite'),'charcoal',cross=0)
            p.wall('teak',A,B,DECK,.565,.209)
            p.wall('iron',A,B,2.6,2.708,.213)
        else:
            glazed(p,A,B,DECK,h,1.08,'clear','anodized',cross=0,mull=.078)
            p.wall('steel',A,B,.109,.218,.152)
            p.wall('steel',A,B,2.432,2.503,.131)
        n=max(1,round((last-first)/3.18))
        for j in range(n+1):
            u=first+(last-first)*j/n
            p.box('teak',*local(a,b,u,.044),h/2,.197,.247,h,angle)
    if entry:
        for sign in (-1,1):
            p.box('iron',*local(a,b,d/2+1.229*sign),1.302,.11,.143,2.57,angle)
            p.box('clear',*local(a,b,d/2+1.247*sign,-.527),1.303,.052,1.136,2.469,angle)
            p.box('brass',*local(a,b,d/2+1.176*sign,-.936),1.215,.061,.051,.711,angle)
        if h>2.635:
            glazed(p,local(a,b,d/2-1.22),local(a,b,d/2+1.22),2.573,h,1.201,'bronze','iron',cross=0)
    p.wall('teak',a,b,h-.221,h,.247)
    p.wall('brass',a,b,h-.261,h-.218,.257)


def shop(s,m,q,index):
    x,y,w,d,h,t=q
    e=h-t-.231
    W,D=w/2-.67,d/2-.819
    m.slab('base',x-W-.293,y-D-.386,x+W+.293,y+D+.386,-.136,DECK-.009)
    m.slab('oak',x-W-.228,y-D-.308,x+W+.228,y+D+.308,DECK-.017,DECK+.004)
    m.slab('oak',x-W,y-D,x+W,y+D,e-.075,e+.049)
    tiles(m,q,'roof' if index!=1 else 'charcoal')
    outline=rect(x,y,W*2,D*2)
    for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
        entry=(i==0 and index<2) or i==2 or (i==1 and index!=1)
        glazing(m,a,b,e,entry)
    for i in (-1.,1.):
        m.box('opal',x+i*1.416,y,e-.103,.104,2*D-.754,.058)
    m.box('teak',x-W+.963,y,.589,.956,D*1.39,1.081)
    m.box('stone',x-W+.965,y,1.161,1.084,D*1.431,.13)
    for j in range(3):
        m.box('oak',x-W+.313,y,1.66+j*.35,.592,D*1.301,.064)
        for i in range(8):
            m.box(('paper','cedar','opal','steel')[(i+j)%4],x-W+.428,
                  y+(i-3.5)*D*.149,1.78+j*.35,.224,.177,.176)
    for i in (-1,1):
        m.box('oak',x+W-.653,y+i*D*.61,.774,.909,1.011,.098)
        m.box('gunmetal',x+W-.653,y+i*D*.61,.383,.192,.191,.714)
    return outline


def rail(m,a,b,level=DECK,glass=False):
    length=hypot(a[0]-b[0],a[1]-b[1])
    n=max(1,round(length/1.677))
    m.wall('teak',a,b,level+1.022,level+1.099,.114)
    m.wall('steel',a,b,level+.128,level+.175,.078)
    for j in range(n+1):
        m.box('anodized',*local(a,b,length*j/n),level+.529,.068,.082,1.084)
    if glass:
        m.wall('veilglass',a,b,level+.169,level+1.018,.037)
    else:
        for j in range(1,n*9):
            if j%9:m.box('charcoal',*local(a,b,length*j/(n*9)),level+.617,.039,.033,.87)


def crossing(m,a,b,w=3.042,roof=False,rails=True):
    """Timber bridge with real guards, soffit and two rows of supports."""
    length=hypot(a[0]-b[0],a[1]-b[1])
    turn=atan2(b[1]-a[1],b[0]-a[0])
    def block(mat,t,u,z,l,r,h):
        m.box(mat,*local(a,b,t,u),z,l,r,h,turn)
    block('charcoal',length/2,0.,DECK-.094,length,w,.181)
    n=max(1,round(length/.261))
    for j in range(n):
        block('teak' if j%4 else 'cedar',(j+.5)*length/n,0.,DECK-.011,
              length/n-.009,w-.045,.041)
    cols=max(1,round(length/3.288))
    for sign in (-1.,1.):
        u=(w/2-.086)*sign
        if rails:rail(m,local(a,b,0.,u),local(a,b,length,u),DECK,not roof)
        block('gunmetal',length/2,u,DECK+.013,length,.138,.133)
        for i in range(cols+1):
            t0=.12+i*(length-.24)/cols
            block('base',t0,u*.876,-.226,.258,.258,.411)
            if roof:
                block('teak',t0,u,1.56,.176,.21,3.119)
                block('iron',t0,u,.372,.208,.237,.659)
        if roof:
            block('teak',length/2,u,2.843,length,.21,.306)
            block('charcoal',length/2,u*1.17,3.002,length+.13,.143,.214)
            poly=[local(a,b,t,k) for t,k in ((0.,0.),(length,0.),(length,1.18*u),(0.,1.18*u))]
            m.inclined('roof',poly,[3.406,3.406,3.062,3.062],.147)
            block('opal',length/2,u*.617,2.933,length-.54,.078,.046)
    if roof:block('iron',length/2,0.,3.426,length+.211,.153,.118)


def terrace(p):
    x,y,w,d,h,t=COVER
    lo,hi=y-d/2,y+d/2
    heights=[h-t*.5,h-t*.5,h+t*.5,h+t*.5]
    p.inclined('base',rect(x,y,w,d),heights,.264)
    p.inclined('alum',rect(x,y,w-.518,d-.39),[a+.157 for a in heights],.202)
    for sign in (-1.,1.):
        X=x+(w/2-.442)*sign
        p.beam('steel',(X,lo,h-t/2-.24),(X,hi,h+t/2-.24),.233,.307)
        for i in (-1,1):
            Y=y+i*(d/2-.446)
            upper=h+i*t*.411
            p.box('ivory',X,Y,upper/2,.383,.426,upper)
            p.box('iron',X,Y,.41,.418,.465,.782)
        p.box('teak',x+sign*(w/2-1.393),y,.587,.824,d-2.1,.214)
        for i in (-1.,1.):
            p.box('base',x+sign*(w/2-1.393),y+i*(d/2-1.562),.282,.71,.455,.508)
    p.slab('stone',x-w/2+.159,lo,x+w/2-.159,hi,-.162,DECK-.014)
    for j in range(16):
        p.box('oak',x+(j-7.5)*.518,y,DECK-.008,.508,d,.037)
    for sign in (-1.,1.):
        u=x+sign*(w/2-.326)
        rail(p,(u,lo+.151),(u,hi-.151),glass=True)


def folded(p,q,index):
    """Short east bays have a clipped ridge and a stepped eave. The
    farther half of each roof and the vertical seams are inferred."""
    x,y,w,d,h,t=q
    low=rect(x,y,w,d)
    upper=rect(x,y,.264*w,.401*d)
    level=h-.431
    for j in range(4):
        k=(j+1)%4
        a,b,c,f=low[j],low[k],upper[k],upper[j]
        colour='quay_panel' if (j+index)%3 else 'roof'
        p.inclined(colour,[a,b,c,f],[h-t,h-t,level,level],.252)
        p.beam('steel',(*a,h-t+.012),(*f,level+.014),.154,.137)
        p.wall('iron',a,b,h-t-.287,h-t+.034,.192)
        p.wall('teak',a,b,h-t-.314,h-t-.229,.151)
        count=round(hypot(b[0]-a[0],b[1]-a[1])/.464)
        for i in range(1,count):
            u=i/count
            p.beam('slate',(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,h-t+.024),
                   (f[0]+(c[0]-f[0])*u,f[1]+(c[1]-f[1])*u,level+.026),.041,.053)
    p.box('charcoal',x,y,level+.103,.264*w,.401*d,.263)
    p.box('quay_panel',x,y,h-.118,.286*w,.426*d,.206)
    for sign in (-1.,1.):
        p.box('teak',x+sign*(w/2-.713),y,h-t-.343,.117,d-1.582,.179)


def row(p,q,index):
    x,y,w,d,h,t=q
    W=w/2-.686
    D=d/2-.822
    e=h-t-.214
    p.slab('slate',x-W-.224,y-D-.217,x+W+.224,y+D+.217,-.218,DECK)
    p.slab('inside',x-W+.19,y-D+.296,x+W-.19,y+D-.296,DECK,e)
    if index in (0,3,6,8):folded(p,q,index)
    else:tiles(p,q,'charcoal' if index in (2,5,7) else 'quay_panel')
    outline=rect(x,y,2*W,2*D)
    for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
        glazing(p,a,b,e,back=True)
        l=hypot(b[0]-a[0],b[1]-a[1])
        n=max(1,round(l/3.367))
        for j in range(n):
            pt=(j+.5)*l/n
            r,s=local(a,b,pt-1.259,.136),local(a,b,pt+1.259,.136)
            p.wall('oak',r,s,2.793,3.126,.25)
            p.wall('opal',r,s,2.774,2.821,.231)
        if i in (1,3):
            for j in (0,n-1):
                u=(j+.5)*l/n
                v=u-.55
                for k in range(8):
                    p.box('teak',*local(a,b,v+k*.147,.213),1.573,.072,.158,2.336)
    # The light end panels break up the dark sill on the long wing.
    if index in (2,4,7):
        for sign in (-1,1):
            p.box('ivory',x-W-.126,y+sign*(D-.911),1.707,.254,1.642,3.324)
    return outline


def timber(p):
    # A to the bridge, B to the shade pavilion. No façade strip across doors.
    x,y,w,d,_,_=WEST[0]
    crossing(p,(x,y+d/2-.78),(x,10.367),roof=True)
    crossing(p,(x,-25.023),(x,y-d/2+.803),roof=True)
    p.slab('step',x-1.543,-28.115,LIMIT+.215,-24.993,-.188,.067)
    rail(p,(x-1.487,-28.064),(LIMIT-.01,-28.064))
    rail(p,(x-1.487,-28.052),(x-1.487,-25.011))
    rail(p,(x+1.447,-25.077),(LIMIT-.026,-25.077))
    crossing(p,(x+w/2-.625,y),(LIMIT+.245,y),w=2.836,rails=False)
    x,y,w,d,_,_=WEST[1]
    crossing(p,(x,18.267),(x,y-d/2+.829))
    x0,y0,width,depth,_,_=COVER
    crossing(p,(x,y+d/2-.859),(x0,y0-depth/2+.012),roof=True)
    terrace(p)
    crossing(p,(x0,y0+depth/2-.009),(x0,78.152))
    x,y,w,d,_,_=WEST[2]
    crossing(p,(x+w/2-.606,y),(LIMIT+.356,y),w=2.657,rails=False)
    crossing(p,(x,y+d/2-.866),(x,132.877),roof=True)
    p.slab('teak',x-1.53,132.851,LIMIT+.374,135.963,-.217,.063)
    rail(p,(x+1.334,135.88),(LIMIT,135.88))
    rail(p,(x-1.46,133.01),(x-1.46,135.94))
    # Short walk on the north bank to reach the wing from the river path.
    crossing(p,(x,135.91),(x,139.395),2.624,rails=False)


def basin(p,park):
    west=196.712
    # Four basins with stone returns. The paths at y=14,81 and 142
    # cross the full reserve. Keep the western bank continuous.
    p.slab('grey_tile',west,-39.417,QUAY,182.362,-.224,.047)
    for i in range(188):
        p.box('step',198.719,-38.9+i*1.178,.049,3.89,.019,.008)
    for u in (197.063,199.802):
        p.box('stone',u,71.193,.047,.096,221.447,.018)
    # Grade tie to the old paved axis. Taper before each crossing,
    # maintaining the old guide-map road beneath.
    p.inclined('step',[(196.197,-39.42),(197.852,-39.42),
                       (197.852,182.392),(196.197,182.392)],[-.041,.053,.053,-.041],.177)
    # Level crossing between the east track promenade and Pu courtyard.
    # The two approaches are 73 mm apart vertically.
    p.inclined('quay_cap',[(189.56,12.25),(198.268,12.25),(198.268,16.55),(189.56,16.55)],
               [-.023,.052,.052,-.023],.157)
    for j in range(11):
        t=(j+.5)/11.
        p.box('stone',189.56+8.708*t,14.4,-.022+.075*t,.027,4.264,.01)
    for y0,y1 in ((-39.411,PONDS[0][0]),(PONDS[0][1],PONDS[1][0]),
                  (PONDS[1][1],PONDS[2][0]),(PONDS[2][1],PONDS[3][0]),
                  (PONDS[3][1],182.386)):
        p.slab('step',QUAY-.21,y0,LIMIT+.25,y1,-.162,.052)
        for j in range(8):
            p.box('stone',201.416+j*1.35,(y0+y1)/2,.054,.027,y1-y0,.008)
    p.slab('slate',LIMIT,-37.112,222.558,80.167,-.219,.045)
    p.slab('slate',LIMIT,82.294,221.282,141.877,-.219,.045)
    p.slab('slate',LIMIT,144.03,213.25,181.777,-.219,.045)
    for a,b in ((10.06,18.5),(78.538,84.229),(139.554,145.35),(-39.39,-36.991)):
        p.slab('step',LIMIT-.067,a,222.449,b,-.219,.047)
    p.slab('walk',218.019,11.916,231.94,16.599,-.238,.044)
    p.slab('walk',218.486,77.997,228.317,85.071,-.231,.041)
    for i,(lo,hi) in enumerate(PONDS):
        p.slab('quay_water',QUAY,lo,LIMIT,hi,RIVER-.036,RIVER)
        for x in (QUAY,LIMIT):
            p.box('stone',x,(lo+hi)/2,-.036,.294,hi-lo,.232)
            p.box('quay_cap',x,(lo+hi)/2,.068,.319,hi-lo,.022)
        for y in (lo,hi):
            p.box('stone',(QUAY+LIMIT)/2,y,-.042,LIMIT-QUAY,.147,.181)
        rail(p,(QUAY-.11,lo+.11),(QUAY-.11,hi-.11),.049,True)
        for j in range(int((hi-lo)/12.55)):
            y=lo+2.439+j*12.55
            p.box('stone',QUAY+.786,y,-.051,1.476,2.419,.316)
            p.box('earth',QUAY+.786,y,.082,1.375,2.327,.127)
            for k in range(3):
                park.local(p,'reed',QUAY+.738,y+(k-1)*.676,.108,
                           k+j*.319,k=.958 if k==1 else .663,mode='spec')
    for index,y in enumerate((-32.11,-20.17,-6.7,6.009,21.318,40.78,59.33,73.41,90.84,
                              105.8,123.208,134.602,151.372,167.179,179.111)):
        x=197.672
        p.box('base',x,y,.023,1.257,1.689,.258)
        p.box('earth',x,y,.127,1.184,1.635,.132)
        park.local(p,'tree',x,y,.163,.347*index,k=.719+.046*(index%4),conf=index%4,mode='sapling')
        for i in range(2):
            park.local(p,'shrub',x,y+(i-.5)*.951,.169,.426*i+index,
                       k=.252,conf=3 if index%4 else 0,mode=1)
        if index%2:
            park.local(p,'light',197.393,y+2.727,.071,-1.415,k=.866)
        if index in (2,5,10):
            park.local(p,'human',199.52,y+1.887,.061,.772*index,conf=1+index%5)
    for x,y,j in ((204.,14.76,0),(208.89,80.687,2),(204.48,143.71,4)):
        park.local(p,'human',x,y,.052,2.16*j,conf=j)
    for j in range(6):park.local(p,'bike',213.481+j*.873,17.692,.051,-1.42)


def build(s,park):
    def part(key,title):return s.site('05_housing',key,'商业水街 | '+title,*ORIGIN,tags=(41,))
    anchor=part('retail_water','河岸与四池')
    spans=part('quay_spans','回廊、过桥与斜檐')
    basin(anchor,park)
    timber(spans)
    bodies={}
    for i,q in enumerate(WEST):
        key='quay_shop_'+str(i+1)
        bodies[key]=shop(s,part(key,'临水店面 '+str(i+1)),q,i)
    for i,q in enumerate(BACK):
        key='quay_east_'+str(i+1)
        bodies[key]=row(part(key,'东岸屋面 '+str(i+1)),q,i)
    s.avoid(anchor,[(196.3,-39.811),(222.94,-39.811),(222.94,182.826),(196.3,182.826)])
    s.meta['water_street']=dict(bays=bodies,basins=PONDS,level=DECK)
