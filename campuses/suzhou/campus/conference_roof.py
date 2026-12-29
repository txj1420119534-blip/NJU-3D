"""Three folded edges at the international centre. V195, M1/M2, F2–13.

Standing seam spacing, skylights, joints and vents are interpretation.
The glazed slot between the two wings is interrupted by three short ties.
"""
from conference_frame import FOLDS,LOW_GATE
from conference import piece
from facade import glazed

LEFT,FRONT,BAY,LOW,BACK,HIGH,EAST,START,GAP,PEAK=FOLDS
WEST=76.068
CAP=96.68247986
LENGTH=14*BAY
RIGHT=LEFT+LENGTH
NORTH=-126.381
INNER=-181.627
END=START+14*GAP
TAIL=-93.60828844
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
    if north and LEFT+BAY*.74<x<LEFT+BAY*11.4:
        # Hypothesis for the repeated narrow daylight bands in F20–24.
        # A vertical light between two sloping roofs, with real mullions.
        from conference_floor import SOUTH,MID
        m.slab('graphite',x-.066,y,x+.12,SOUTH,u-.214,h-.121)
        m.slab('graphite',x-.066,MID,x+.12,far,u-.214,h-.121)
        m.slab('clerestory',x-.066,SOUTH,x-.038,MID,u-.143,h-.119)
        for j in range(27):
            a=SOUTH+(MID-SOUTH)*j/26
            m.box('steel',x-.014,a,h-.582,.222,.089,.98)
    else:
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
    LOBBY,CAP=WEST,EAST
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


def connection(m):
    # Offset between the columns at street level and the clerestory above.
    for x,X in ((LOBBY-.187,WEST+.162),(EAST-.195,CAP+.3)):
        m.slab('titanium',x,START,X,END,SOFFIT-.217,SOFFIT+.154)
        for j in range(14):
            m.box('paper',(x+X)*.5,START+(j+.5)*GAP,SOFFIT-.253,X-x,.457,.236)
    m.slab('paper',LOBBY,-190.9,CAP,START,SOFFIT-.187,SOFFIT+.148)
    # Shorter low roof beyond the rear fold.
    pitch=(TAIL-END)/7
    for j in range(7):
        y=END+pitch*j
        h=12.493
        plate(m,'steel',LOBBY-1.421,CAP+.887,y,y+3.99,h-.854,h,.254)
        plate(m,'vision',LOBBY-1.421,CAP+.887,y+3.99,y+pitch,h,h-.854,.173)
        for x in (LOBBY-1.363,CAP+.839):
            m.slab('iron',x-.113,y,x+.137,y+pitch,10.918,12.396)


def canopy(m):
    # A continuous sloped pan each time, with the next one overlapping
    # it in plan. The daylight slot is open through the two side ribs.
    left,right,front,h,pitch,span,drop=LOW_GATE
    for j in range(3):
        y=front+j*pitch
        a=y+span
        z=h-drop
        plate(m,'alloy',left,right,y,a,h,h-drop,.146)
        plate(m,'carbon',left+.47,right-.47,y+.012,a-.032,h-.146,z-.137,.228)
        for x,X in ((left,left+.536),(right-.536,right)):
            plate(m,'alum',x,X,y,a,h,z,.553)
            # A short diagonal web and a horizontal return frame the slot.
            if j<2:
                p=y+pitch-.346
                m.beam('alum',((x+X)*.5,p,z-.269),((x+X)*.5,p+.847,h-.298),.536,.51)
                plate(m,'alum',x,X,p+.756,a+.08,h-.257,h-.923,.352)
            else:
                plate(m,'titanium',x,X,a-1.756,a,z+.795,z+.621,.412)
        m.box('pearl',(left+right)*.5,y+.07,h-.218,right-left,.14,.436)
        if j:
            plate(m,'pearl',left+.364,right-.364,y-1.734,y,h-1.588,h-.288,.214)
            m.box('steel',(left+right)*.5,y-.04,h-.398,right-left-.615,.211,.612)
        for i in range(3):
            m.box('opal',left+3.213+i*5.354,a-.864,z-.129,3.943,.094,.05)
    x0=left+1.593
    for k in range(5):
        x=x0+k*3.456
        m.beam('pearl',(x,START+.102,15.475),(x,front+pitch*2-.197,h-.174),.108)
        m.box('iron',x,START-.043,15.136,.146,.168,1.217)
        m.box('steel',x,front+pitch*2-.037,h-.21,.227,.416,.512)
    # The rear edge bears on two bracket lines over the glazed entrance.
    for x in (left+1.283,right-.452):
        m.beam('titanium',(x,START,SOFFIT),(x,-190.553,h-1.731),.546,.538)
        m.box('carbon',x,-190.318,11.174,.581,.633,.935)


def build(s):
    two_rows(s)
    m=piece(s,'zenith','入口三折悬挑、上部折板与天窗')
    ridges(m)
    connection(m)
    canopy(m)
    s.meta['forum_halls']=dict(fold_m=FOLDS,entry_m=LOW_GATE,
                               front_roof=14,rear_roof=14,atrium=14)
