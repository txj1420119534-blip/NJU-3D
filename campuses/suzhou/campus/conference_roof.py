"""Three folded edges at the international centre. V195, M1/M2, F2–13.

Standing seam spacing, skylights, joints and vents are interpretation.
The glazed slot between the two wings is interrupted by three short ties.
"""
from conference_frame import FOLDS
from conference import piece
from facade import glazed

LEFT,FRONT,BAY,LOW,BACK,HIGH,CAP,START,GAP,PEAK=FOLDS
LENGTH=14*BAY
RIGHT=LEFT+LENGTH
NORTH=-126.381
INNER=-181.627
END=START+14*GAP
LOBBY=74.073
SOFFIT=11.137


def fold(m,x,y,h,north):
    # At each bay the near fascia is torn back in plan. The crest also
    # sits above the next trough, giving a vertical glazed return at x.
    dy=1.832 if not north else .376
    far=NORTH if north else INNER-.479
    other=far-2.028 if north else INNER
    x1=x+BAY
    z=h-.39
    u=h-.867
    m.inclined('alloy',[(x,y),(x1,y+dy),(x1,other),(x,far)],
               [h,u,u,h],.235)
    m.beam('alum',(x,y,h-.093),(x1,y+dy,u-.093),.217,.296)
    m.beam('steel',(x,far,h-.114),(x1,other,u-.114),.217,.275)
    m.slab('graphite',x-.066,y,x+.12,far,u-.214,h-.121)
    m.slab('pearl',x,y,x+.109,far,h-.181,h)
    for j in range(1,7):
        f=j/7
        X=x+BAY*f
        Z=h+(u-h)*f+.014
        m.box('alum',X,(y+far+(dy+other-far)*f)*.5,Z,.034,
              far-y+(other-far-dy)*f,.039)
    for v,Y in ((y,y+dy),(far,other)):
        corners=[(x,v),(x1,Y),(x1,Y+.053),(x,v+.053)]
        m.solid('graphite',[(a,b,q) for levels in ((SOFFIT,)*4,(h-.136,u-.136,u-.136,h-.136))
                             for (a,b),q in zip(corners,levels)])
        m.beam('steel',(x,v,SOFFIT+.381),(x1,Y,SOFFIT+.381),.114)
        m.beam('iron',(x+BAY*.5,(v+Y)*.5,SOFFIT+.132),
                       (x+BAY*.5,(v+Y)*.5,z-.101),.056)
        hmat='scarlet' if not north else 'titanium'
        if abs(Y-v)>1.1:
            m.slab(hmat,x,v,x+.231,Y,SOFFIT,h)
            m.slab('titanium',x+.028,v,x+.183,Y,SOFFIT-.146,SOFFIT+.164)
    m.slab('scarlet' if not north else 'titanium',x,y,x+.216,y+.461,SOFFIT,h)
    m.slab('graphite',x,y+dy,x1,y+dy+.278,SOFFIT-.313,SOFFIT)
    if north:
        # A high return is visible from the east, facing the river.
        m.slab('carbon',x,NORTH-1.94,x+.188,NORTH,SOFFIT-.196,h)


def two_rows(s):
    a=piece(s,'south','南裙房红色折窗及低屋面')
    b=piece(s,'hall','会议厅北排高屋面')
    for j in range(14):
        x=LEFT+BAY*j
        fold(a,x,FRONT,LOW,False)
        fold(b,x,BACK,HIGH,True)
    for m,y,Y,h in ((a,FRONT,INNER,LOW),(b,BACK,NORTH,HIGH)):
        for x in (LEFT,RIGHT):
            m.slab('titanium',x-.078,y+.336,x+.061,Y-.109,SOFFIT,h-.144)
        # End cap is deliberately separate from the triangular returns.
        m.slab('alloy',RIGHT-.11,y,RIGHT+.359,Y,SOFFIT-.264,h-.646)
    # The shifted row leaves a light slot. M2 shows three ties and a
    # slight change of width towards the centre.
    for j in range(14):
        x=LEFT+BAY*j
        v=INNER+1.191-1.84*(1.-((j-6.5)/6.5)**2)
        a.slab('veilglass',x,v,x+BAY,BACK+.133,SOFFIT-.239,SOFFIT-.177)
        a.box('alum',x,(v+BACK)*.5,SOFFIT-.133,.135,BACK-v,.177)
        a.slab('pearl',x,min(v,INNER)-.552,x+BAY,v+.093,SOFFIT-.313,SOFFIT-.104)
    for j in (2,7,12):
        x=LEFT+BAY*j
        a.box('steel',x,(INNER+BACK)*.5,SOFFIT-.17,1.448,BACK-INNER+1.335,.383)
    return a,b


def plate(m,mat,x,X,y,Y,h,k,d):
    m.inclined(mat,[(x,y),(X,y),(X,Y),(x,Y)],[h,h,k,k],d)


def ridges(m):
    trough=PEAK-2.206
    half=GAP*.5
    for j in range(14):
        y=START+j*GAP
        # Folded steel ribs have glazed north-facing slopes.
        for i in range(2):
            a=y+i*half
            b=a+half
            z,t=(PEAK,trough) if i==0 else (trough,PEAK)
            plate(m,'veilglass' if i else 'alum',LOBBY,CAP,a,b,z,t,.151)
            for x in (LOBBY,CAP-.162):
                plate(m,'pearl',x,x+.162,a,b,z,t,.562)
                m.beam('carbon',(x,a,z-.508),(x,b,t-.508),.112,.171)
                m.slab('graphite',x,a,x+.144,b,SOFFIT-.214,trough-.152)
            for k in range(1,11):
                x=LOBBY+(CAP-LOBBY)*k/11
                plate(m,'steel',x-.064,x+.064,a,b,z-.032,t-.032,.236)
        for x in (LOBBY+.239,CAP-.204):
            m.box('alum',x,y+half,trough-.563,.316,GAP,.831)
        m.box('iron',(LOBBY+CAP)*.5,y+half,trough-.294,CAP-LOBBY,.276,.458)
        m.box('opal',(LOBBY+CAP)*.5,y+half,trough-.543,CAP-LOBBY-.8,.124,.077)
    for y in (START,END):
        glazed(m,(LOBBY,y),(CAP,y),SOFFIT-.043,PEAK-.29,1.34,'jade','iron')
        m.box('alum',(LOBBY+CAP)*.5,y,PEAK-.206,CAP-LOBBY,.237,.37)
    # Long roof light at the north end of the original glass gallery.
    for j in range(9):
        y=END+4.86*j
        h=12.493
        plate(m,'steel',LOBBY-1.421,CAP+.887,y,y+3.99,h-.854,h,.254)
        plate(m,'vision',LOBBY-1.421,CAP+.887,y+3.99,y+4.86,h,h-.854,.173)
        for x in (LOBBY-1.363,CAP+.839):
            m.slab('iron',x-.113,y,x+.137,y+4.86,10.918,12.396)


def canopy(m):
    left,right=74.382,96.764
    # F10 and F12 show three tapering folds set below the fourteen
    # eaves. Across their depth an opening interrupts each lower face.
    a0=-209.732
    b=START+.124
    h=14.285
    for j in range(3):
        a=a0+j*4.217
        y=a+2.177
        for k,(t,u) in enumerate(((a,y),(y,a+4.217))):
            z,Z=(h,h-1.672) if not k else (h-1.672,h)
            mats=('alloy','titanium') if not k else ('steel','graphite')
            for x,X in ((left,left+1.447),(right-1.224,right),(left+1.447,right-1.224)):
                edge=x<left+1.44 or X>right-1.22
                plate(m,mats[0],x,X,t,u,z,Z,.375 if not edge else .659)
                if edge:
                    m.beam('pearl',(X,t,z-.037),(X,u,Z-.037),.101,.08)
        m.box('charcoal',(left+right)*.5,y,h-1.861,right-left-.06,.199,.279)
        for i in range(3):
            m.box('opal',left+4.+i*6.872,y,h-2.019,4.621,.116,.041)
    plate(m,'veilglass',left,right,a0+3*4.217,b,h,h+.24,.14)
    for k in range(5):
        x=77.064+k*4.244
        m.beam('pearl',(x,START,15.846),(x,-201.819,13.511),.087)
        m.box('iron',x,START-.043,15.196,.119,.126,1.529)
    for i in (-1,1):
        x=85.562+i*10.267
        m.box('carbon',x,-196.312,6.371,.648,.702,12.651)


def build(s):
    two_rows(s)
    m=piece(s,'zenith','入口三折悬挑、上部折板与天窗')
    ridges(m)
    canopy(m)
    s.meta['forum_halls']=dict(fold_m=FOLDS,front_roof=14,rear_roof=14,atrium=14)
