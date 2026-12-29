"""International Academic Exchange Centre, #35.

Both an exterior screen and a separate enclosure are needed. The east
elevation covers the void between the two bars. On the west the court is
open below a high connecting gallery. See the map and photo observations
in survey/conferencefit.py. All interior floor plans are interpretations.
"""
from math import sin,cos,pi
from conference_frame import CENTER,SHAPE,depth,level,rib
from geometry import rect
from facade import glazed

X0,Y0,W,D,H,TOP,PITCH,LIP,SPACING,END,PROJ=SHAPE
X1=X0+W
Y1=Y0+D
CX,CY=X0+W*.5,Y0+D*.5
FIN=15
BASE=level(SHAPE,FIN)
RANGE=[depth(SHAPE,j) for j in range(39)]
FLOOR=.062
WELL0,WELL1=RANGE[10],RANGE[28]
KEY='11_innovation'


def piece(s,key,title,level=0):
    code='forum_'+key if key else 'forum'
    return s.site(KEY,code,'国际学术交流中心 | '+title,*CENTER,level=level,tags=(35,))


def slats(m,north):
    # Wide, deep-headed fins taper in two directions. The row breaks in
    # V195 step down every second floor, above the two-storey portico.
    ys=Y1 if north else Y0
    side=-1 if north else 1
    for j in range(11):
        x,y,_=rib(SHAPE,j,-1)
        y=ys+side*PROJ
        for r in range(-1,14,2):
            high,low=level(SHAPE,r),level(SHAPE,r+2)
            def ring(z,top):
                u=x if top else x+.274
                v=y if top else y+.576*side
                a=x+.692
                b=y+side*1.267
                p=[(u,v,z),(a,v,z),(a,b,z),(u,b,z)]
                return p if side==1 else list(reversed(p))
            m.solid('alum' if j%3 else 'pearl',ring(low+.062,False)+ring(high,True))
            m.slab('steel',x+.278,y+.569*side,x+.689,y+side*1.257,low,low+.088)
            m.beam('iron',(x+.471,y-.018*side,high-.067),
                   (x+.471,y+.553*side,low+.047),.053,.032)
            m.slab('redwood',x-.032,y-.05*side,x+.721,y+1.016*side,high-.049,high-.012)
    y=ys+side*1.436
    for j in range(12):
        u=CX+(j-6)*SPACING
        m.slab('graphite',u,y,u+SPACING+.008,y+side*.072,BASE,H-.186)
        for k in range(3):
            m.box('iron',u+k*SPACING/3,y,(H+BASE)*.5,.082,.142,H-BASE)
    for j in range(16):
        h=level(SHAPE,j)
        m.slab('carbon',X0+1.034,y-.087,X1-1.034,y+.086,h-.069,h+.048)
    m.slab('steel',X0+.827,y-.177,X1-.827,y+.182,H-.218,H+.016)
    # At grade, the much shorter piers carry the floor edge.
    for j in range(11):
        x=CX+(j-5)*SPACING+.324
        m.box('stone',x,y-side*.476,BASE*.5,1.411,1.494,BASE)
        m.box('steel',x,y-side*.476,BASE-.393,1.535,1.547,.775)
        for k in range(4):m.box('lintel',x,y-side*1.229,1.844+k*2.111,1.407,.018,.033)


def endwall(m,east):
    # Keep each grid intersection as an actual corner of a mullion, for
    # reprojection after serialisation. The two terminal bays project
    # beyond the building. Screen glass behind the name is set inboard.
    x,sign=(X1,1.) if east else (X0,-1.)
    def band(mat,a,b,z,Z,outer,inner):
        m.slab(mat,x-sign*outer,a,x-sign*inner,b,z,Z)
    for j,(a,b) in enumerate(zip(RANGE,RANGE[1:])):
        spans=[(-1,3.5),(4,FIN)]
        if not east and 10<=j<28:
            spans=[(-1,3.5)]
        for r,t in spans:
            short=j in (0,37)
            void=east and t==FIN and 10<=j<28
            glaze='veilglass' if short else 'jade' if void or t==3.5 or j%6!=2 else 'vision'
            band(glaze,a,b,level(SHAPE,t),level(SHAPE,r)-.082,.294,.345)
            indices=[-1,0,1,2,3,3.5] if r==-1 else list(range(4,FIN+1))
            for i,k in zip(indices,indices[1:]):
                z,Z=level(SHAPE,k),level(SHAPE,i)
                band('alum',a,a+.074,z,Z,0.,.462)
                if j==37:band('alum',b-.074,b,z,Z,0.,.462)
                if void:
                    band('iron',a-.036,a+.113,z+.391,Z,.179,.532)
                    if (j-1-2*(i%2))%4==0:
                        band('sky',a+.094,b-.042,Z-1.348,Z-.161,.163,.229)
                        band('alum',a+.061,b-.02,Z-1.38,Z-1.31,.105,.394)
                        band('alum',a+.061,b-.02,Z-.163,Z-.074,.105,.394)
                        band('steel',a+.088,a+.139,Z-1.339,Z-.162,.13,.327)
                        band('steel',b-.094,b-.041,Z-1.339,Z-.162,.13,.327)
                band('alloy' if t==3.5 else 'alum',a,b,Z-.071,Z,.067,.389)
            band('pearl',a,b,level(SHAPE,t),level(SHAPE,t)+.12,0.,.583)
            band('iron',a,b,level(SHAPE,r)-.107,level(SHAPE,r),.11,.681)
        if 1<=j<=36:
            y=level(SHAPE,4)
            band('graphite',a,b,y,level(SHAPE,3.5),1.21,1.274)
            band('steel',a,a+.07,y,level(SHAPE,3.5),1.131,1.352)
            band('carbon',a,b,y-.223,y,.051,1.363)
        if east and 10<=j<28:
            band('steel',a,b,level(SHAPE,14),level(SHAPE,14)+.098,.24,.714)
    for a in (RANGE[1],RANGE[37]):
        band('graphite',a-.015,a+.015,BASE,H-.147,.31,1.319)
        band('steel',a-.066,a+.068,BASE,H-.133,1.218,1.551)


def nameplate(s):
    from signs import relief
    # The four newly typeset glyphs reuse our own Noto composition.
    # Two plain enamel plates take the place of the university seal.
    m=piece(s,'letters','东面独立校名与可替换色板')
    x=X1+.473
    relief(m,'lilac','stone',x,-160.116,58.76,.318,3.273,4.927)
    for mat,w,h,d in [('white',1.891,2.453,.358),('lilac',1.532,1.624,.408)]:
        path=[(w,h),(-w,h),(-w,-.29*h)]+[(w*cos(pi+j*pi/16),
              -.29*h+.71*h*sin(pi+j*pi/16)) for j in range(1,17)]
        n=len(path)
        base=m.verts((px,-170.91+y,58.421+z) for px in (X1-.028,X1+d) for y,z in path)
        m.index(base,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat)
        m.index(base,[(0,j+1,j) for j in range(1,n-1)],mat)
        m.index(base,[(n,n+j,n+j+1) for j in range(1,n-1)],mat)
    for j in range(4):
        for h in (57.427,59.639):
            m.box('iron',X1+.071,-166.113+j*3.993,h,.463,.216,.143)


def plant(m):
    # A row of roof plant and two large hooded ducts appear in F8, at the
    # back of the east sign. Fans and panel counts remain estimates.
    u=X1-2.969
    for i in range(13):
        y=CY+(i-6)*3.021
        m.box('titanium',u,y,H-.293,2.917,2.616,.428)
        for j in (-1,1):
            v=y+.622*j
            m.box('alum',u,v,H+.421,2.429,1.148,1.287)
            for c in (-1,1):
                x=u+c*.577
                m.cylinder('iron',x,v,H+1.039,H+1.096,.462,12)
                for k in range(3):m.box('steel',x,v,H+1.101,.775,.046,.024,pi*k/3)
        m.box('pearl',u-1.394,y,H+.072,.083,3.023,.185)
    for j in (-1,1):
        a,b=(Y0+1.571,WELL0) if j<0 else (WELL1,Y1-1.571)
        y=(a+b)*.5
        for k in range(8):
            x=CX-14.71+4.177*k
            m.box('alum' if k%4 else 'pearl',x,y,H+.218,3.884,4.143,1.359)
            for i in range(7):m.box('charcoal',x,y+(i-3)*.549,H+.934,3.625,.174,.064)
        m.box('slate',X0+4.436,y,H+.389,4.656,5.887,1.917)
        x=X1-10.058
        m.box('pearl',x,CY+2.31*j,H+.904,9.419,3.892,2.666)
        m.box('steel',x,CY+2.31*j,H+2.241,7.216,3.483,.205)
        for k in range(6):
            q=x-3.198+k*1.292
            m.box('alum',q,CY+2.31*j,H+2.441,.092,3.544,.246)
        m.beam('pearl',(x-4.65,CY+2.307*j,H+1.312),
                         (x-6.27,CY+2.307*j,H+.104),1.705,1.278)
    for j in (-1,1):
        m.rail((X0+8.341,CY+j*13.213,H-.322),(X1-7.874,CY+j*13.213,H-.322),
               1.186,1.848,'iron')


def bars(s):
    m=piece(s,'','南北两翼、内庭高廊及玻璃竖井')
    f=piece(s,'ribs','双层收分立柱、南北两面幕墙')
    e=piece(s,'screen','东、西两面竖梃与独立玻璃分格')
    service=piece(s,'plant','屋面风机及管道',level=1)
    for j in (-1,1):
        slats(f,j==1)
        endwall(e,j==1)
        a,b=(Y0+1.37,WELL0) if j==-1 else (WELL1,Y1-1.37)
        m.slab('slate',X0+.399,a,X1-.347,b,BASE-.397,BASE)
        m.slab('inside',X0+1.48,a+.218,X1-1.484,b-.202,BASE,H-.481)
        m.slab('tar',X0+.381,a,X1-.35,b,H-.51,H-.314)
        y=WELL0 if j==-1 else WELL1
        p,q=(X0+.38,y),(X1-.398,y)
        glazed(m,p,q,BASE,H-.639,1.571,'graphite','steel',cross=0)
        for r in range(FIN):
            z=level(SHAPE,r)
            m.wall('alum',p,q,z-.103,z,.161)
            if r%2==0:m.wall('iron',p,q,z,z+.471,.131)
        for i in range(3):
            x=X0+8.18+i*7.08
            m.box('vision',x,y-j*.161,BASE+(H-BASE)*.5,4.477,.44,H-BASE-.384)
            for k in (-1,1):
                m.box('alum',x+k*2.234,y-j*.399,BASE+(H-BASE)*.5,.093,.171,H-BASE-.268)
            for r in range(FIN):
                z=level(SHAPE,r)
                m.box('steel',x,y-j*.399,z,4.522,.162,.103)
    for side,x,d,z in ((-1,X0+.392,7.591,level(SHAPE,4)),
                         (1,X1-.406,-8.176,BASE)):
        u=x+d
        # West bridge over a real opening towards the hill.
        m.slab('iron',x,WELL0,u,WELL1,z-.42,z)
        m.slab('roof',x,WELL0,u,WELL1,H-.782,H-.327)
        glazed(m,(u,WELL0),(u,WELL1),z,H-.768,1.618,'graphite','steel',cross=0)
        for r in range(5 if side<0 else FIN):
            k=level(SHAPE,r)
            m.slab('slate',x,WELL0,u,WELL1,k-.241,k)
            m.box('alum',u,CY,k,.195,WELL1-WELL0,.119)
        m.rail((u,WELL0,H-.36),(u,WELL1,H-.36),1.215,1.87,'iron')
    shaft(s)
    nameplate(s)
    plant(service)
    s.meta['forum_tower']=dict(bounds=(X0,Y0,X1,Y1),bar_depth=WELL0-Y0,
        height=H,screens=38,ribs=11,column_band=SPACING,break_m=PITCH*2,
        sign_bottom=level(SHAPE,3.5),portico=BASE)


CORE=X1-16.658
WIDE=5.361


def shaft(s):
    m=piece(s,'well','院内竖井及短廊')
    hj=H+1.793
    for j in (-1,1):
        m.box('titanium',CORE+4.617,CY+4.463*j,hj*.5,9.181,1.817,hj)
        m.box('steel',CORE-.059,CY+4.463*j,hj*.5,.193,1.817,hj)
        m.box('iron',CORE+4.617,CY+3.532*j,hj*.5,9.094,.245,hj)
    m.slab('graphite',CORE+7.261,CY-WIDE,X1-8.,CY+WIDE,.04,H)
    m.slab('alloy',CORE,CY-WIDE,X1-8.,CY+WIDE,hj-.431,hj)
    glazed(m,(CORE,CY-3.556),(CORE,CY+3.556),FLOOR,hj,1.742,'veilglass','alum',cross=0)
    for j in (-1,1):
        glazed(m,(X1-8.131,CY+WIDE*j),(CORE,CY+WIDE*j),FLOOR,hj-.436,1.79,
               'vision','steel',cross=0)
        m.box('steel',CORE+2.462,CY+j*2.884,hj*.5,.272,.249,hj)
        m.box('iron',CORE+5.483,CY+j*2.912,hj*.5,.345,.28,hj)
    for r in range(19):
        m.box('alum',CORE-.019,CY,level(SHAPE,r),.106,7.281,.077)
    for z in (16.481,35.178):
        m.box('carbon',CORE+3.347,CY,z,4.771,5.971,3.028)
        m.box('jade',CORE+.844,CY,z,.314,5.697,2.81)
        m.box('opal',CORE+.836,CY,z+1.311,.378,5.484,.062)


def foyer(s):
    m=piece(s,'foyer','首层架空入口及绕庭回廊')
    m.slab('terrazzo',X0-1.11,Y0-1.057,X1+.553,Y1+.934,-.174,FLOOR)
    for i in (-1,1):
        ya,yb=(Y0+2.313,WELL0) if i<0 else (WELL1,Y1-2.313)
        left,right=X0+1.137,X1-1.487
        gap=CX+3.62
        for y in (ya,yb):
            for a,b in ((left,gap-3.216),(gap+3.216,right)):
                glazed(m,(a,y),(b,y),FLOOR,BASE-.382,1.886,'clear','iron')
            m.box('graphite',gap,y,7.647,6.443,.124,6.301)
            m.box('steel',gap,y,4.491,6.552,.904,.224)
        for x in (left,right):
            mid=(ya+yb)*.5
            for a,b in ((ya,mid-2.2),(mid+2.2,yb)):
                glazed(m,(x,a),(x,b),FLOOR,BASE-.391,1.734,'clear','iron')
            m.box('vision',x,mid,7.754,.172,4.566,6.14)
        y=(ya+yb)*.5
        for j in range(6):
            x=X0+4.26+8.306*j
            for sign in (-1,1):
                m.box('slate',x,y+sign*3.602,BASE*.5,.725,.776,BASE)
            m.box('opal',x,y,BASE-.441,5.741,.226,.072)
        for j in range(3):
            x=X0+4.651+j*7.412
            m.box('oak',x,y+2.446,.398,4.372,.993,.686)
            for g in (-1,1):
                m.box('slate',x+g*1.623,y+2.446,.242,.328,1.116,.359)
    y=(WELL1+Y1-2.313)*.5
    s.meta['forum_lobby']=dict(floor=FLOOR,transverse_x=CX+3.62,upper_y=y)


def build(s,park):
    import conference_roof,conference_floor,conference_gate,conference_gallery,conference_rooms
    bars(s)
    foyer(s)
    m=piece(s,'court','内庭台地与雨棚')
    courtyard(m,park)
    conference_roof.build(s)
    conference_floor.shell(s)
    conference_gate.build(s,park)
    conference_gallery.build(s,park)
    conference_rooms.build(s,park)
    s.avoid(m,rect(CX,CY,W+4.936,D+4.631))
    s.avoid(m,rect(114.261,-156.239,83.336,95.617))
    s.avoid(m,rect(84.912,-105.09,27.118,23.568))
    s.avoid(m,rect(87.118,-201.358,142.87,29.971))
    s.meta['forum_court']=dict(x=CX,y=CY)


def courtyard(m,park):
    # F26/28 and G20: tower over the short east link, a rectangular green
    # panel facing the hill, clipped end of a glazed entrance canopy.
    a,b=25.261,45.761
    w=6.618
    m.slab('charcoal',a-.613,CY-w-.585,b+.616,CY+w+.585,FLOOR,.273)
    m.slab('step',a-.391,CY-w-.389,b+.391,CY+w+.389,.264,.393)
    m.slab('moss',a,CY-w,b,CY+w,.384,.458)
    m.path('ivory',rect((a+b)*.5,CY,b-a-1.988,2*w-1.771),.137,.059,.493,True)
    # A blank interchangeable outline on the lawn, not a copy of the seal.
    p=[(28.918,CY+3.658),(28.918,CY-3.658),(36.627,CY-3.658),
       (39.159,CY-2.862),(41.573,CY),(39.159,CY+2.862),(36.627,CY+3.658)]
    m.path('stone',p,.208,.085,.525,True)
    for side in (-1,1):
        y=CY+11.023*side
        for k in range(3):
            x=28.619+k*7.236
            m.box('lintel',x,y,.231,6.69,1.983,.362)
            m.box('fern',x,y,.462,6.523,1.731,.141)
            for j in range(4):
                park.local(m,'shrub',x+(j-1.5)*1.823,y,.518,k+.165*j,
                           conf=(k+j)%4,k=.861)
            m.box('teak',x-1.721,y-1.141*side,.521,3.851,.661,.129)
        m.box('alum',X0+1.181,CY+8.149*side,2.272,1.726,1.244,4.551)
    m.slab('step',4.436,CY-10.132,X0-.928,CY+10.132,-.166,.044)
    m.slab('slate',6.312,CY-10.152,X0+2.187,CY+10.152,4.385,4.886)
    for i in range(3):
        x=8.974+i*4.272
        m.box('stone',x,CY,4.944,2.537,16.628,.186)
        for j in range(8):m.box('jade',x,CY+(j-3.5)*2.014,5.042,2.364,1.905,.05)
    for side in (-1,1):
        y=CY+8.986*side
        for x in (7.18,14.694):
            m.box('iron',x,y,2.192,.462,.536,4.444)
        glazed(m,(X0+1.19,CY+8.47*side),(X0+1.19,CY+3.697*side),.061,4.431,1.616,'clear')
