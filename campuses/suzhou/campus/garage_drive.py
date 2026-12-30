"""Western approach from F33.4 and F33.6. Behind the portal the alignment,
profile, lights and finishes are inferred, not measured construction data.
Station s advances from Huqiu Avenue to the west aisle. Positive u is left.
"""
from math import atan,cos,sin,pi
from itertools import pairwise
from garage_frame import LEVEL,SOUTH,ROOF
from garage_parking import DRIVES

AVE=-.043
START=(-76.578418,-136.390511)
AX=atan(.04573977)
W=3.456933
WALL=.23
PORT=23.477866
L=31.
AISLE=DRIVES[0]
R=(AISLE-START[0]-L*cos(AX))/(1.-sin(AX))
CX=AISLE-R
CY=START[1]+L*sin(AX)+R*cos(AX)
ARC=(pi/2-AX)*R
EXIT=L+ARC
TOTAL=EXIT-CY-SOUTH
RATIO=.648
EASE_IN=3.1
EASE_OUT=5.1
GRADE=(AVE-LEVEL)/(26.+2.5*(1+RATIO)-EASE_IN/2+(TOTAL-L-EASE_OUT/2)*RATIO)
COVER=30.36
CROWN=1.102038


def pos(s,u=0):
    if s>=EXIT:return AISLE-u,-SOUTH+(s-TOTAL)
    if s<=L:
        return (START[0]+s*cos(AX)-u*sin(AX),START[1]+s*sin(AX)+u*cos(AX))
    a=AX+(s-L)/R
    return CX+(R-u)*sin(a),CY-(R-u)*cos(a)


def grade(s):
    """Parabolic transitions. Start and finish on the two horizontal slabs."""
    if s<=0:return AVE
    if s>=TOTAL:return LEVEL
    run=min(s,EASE_IN)**2/(2*EASE_IN)+max(0.,min(s,L)-EASE_IN)
    run-=(1.-RATIO)*max(0.,min(s,L)-26.)**2/10.
    run+=RATIO*(max(0.,s-L)-max(0.,s-TOTAL+EASE_OUT)**2/(2*EASE_OUT))
    return AVE-run*GRADE


def deck(s):
    f=max(0.,min(1.,(s-PORT)/(COVER-PORT)))
    return .273*(1.-f)+ROOF*f


def sample(s,u=0,h=0):
    return *pos(s,u),grade(s)+h


def opening():
    # Extend a few cm into both walls. Continue under the planted portal
    # until the whole top of the inclined cover is below exterior grade.
    return [pos(s,u) for s,u in [(0,-W-.04),(COVER,-W-.04),(COVER,W+.04),(0,W+.04)]]


def stations():
    return (sorted({0.,.246,.394,.804,1.643,2.398,EASE_IN,6.2,9.7,13.2,16.7,20.2,
                    PORT,PORT+.986,26.,27.,28.,29.,30.,COVER,L})+
            [L+ARC*i/24 for i in range(1,25)]+[TOTAL-EASE_OUT+i*.85 for i in range(7)])


def strip(m,mat,s,t,x,X,bottom,top):
    xy=[pos(s,x),pos(t,x),pos(t,X),pos(s,X)]
    m.solid(mat,[(*q,fn(k)) for fn in (bottom,top) for q,k in zip(xy,(s,t,t,s))])


def level(z):
    return lambda _:z


def raised(fn,h):
    return lambda s:fn(s)+h


def tunnel(s):
    road=s.east('garage_drive','南雍楼 | 虎丘大道至地库 · 西坡与转弯')
    q=s.east('garage_drive_wall','南雍楼 | 西坡 · 挡墙和入口')
    m=s.east('garage_drive_line','南雍楼 | 西坡 · 侧带与防撞踢脚')
    p=s.east('garage_drive_lights','南雍楼 | 西坡 · 排水构件与线灯',level=1)
    for a,b in pairwise(stations()):
        strip(road,'ivory' if a<PORT else 'base',a,b,-W,W,raised(grade,-.332),grade)
        if a>=PORT:
            strip(q,'stone',a,b,-W-.118,W+.118,deck,raised(deck,.321))
            if a<COVER:
                strip(q,'moss',a,b,-W-.077,W+.077,raised(deck,.312),raised(deck,.652))
            if a>=PORT+.986:
                strip(m,'ochre',a,b,-.034,.034,raised(grade,-.016),raised(grade,.004))
        for j in (-1,1):
            lo,hi=sorted((j*W,j*(W+WALL)))
            walltop=level(CROWN-.058) if a<PORT+.986 else raised(deck,.359)
            if PORT+.986<=a<COVER:walltop=raised(deck,.652)
            strip(q,'cloud',a,b,lo,hi,raised(grade,-.285),walltop)
            if a<PORT+.986:
                strip(q,'alabaster',a,b,lo-.028,hi+.028,walltop,level(CROWN))
            if a>=PORT:
                edge=sorted((j*(W-.029),j*(W+.013)))
                for mat,u,v in [('slate',0.,.46),('ochre',.46,.564),('greyblue',.564,.828)]:
                    strip(m,mat,a,b,*edge,raised(grade,u),raised(grade,v))
                strip(m,'line',a,b,*sorted((j*(W-.216),j*(W-.133))),
                      raised(grade,-.014),raised(grade,.005))
    # Portal: a dark lintel above a pale reveal with a thin metal drip.
    strip(q,'inside',PORT-.012,PORT+.986,-W,W,level(.279),level(CROWN-.055))
    strip(q,'alabaster',PORT-.04,PORT+.992,-W-.258,W+.258,level(CROWN-.058),level(CROWN))
    strip(q,'cloud',PORT-.064,PORT+.043,-W-.024,W+.024,level(.144),level(.428))
    strip(q,'iron',PORT-.071,PORT+.01,-W-.018,W+.018,level(.108),level(.147))
    for j in range(15):
        a=PORT+1.057+1.93*j
        for side in (-1,1):
            u=side*(W-.041)
            at=lambda t,h:(*pos(t,u),grade(t)+h)
            p.beam('alum',at(a-.148,.924),at(a+.148,.924),.044,.109)
            p.beam('light',at(a-.123,.924),at(a+.123,.924),.051,.072)
        if j%2==0:
            for mat,x,h in [('iron',1.259,.074),('light',1.173,.131)]:
                p.beam(mat,(*pos(a,-x),deck(a)-h),(*pos(a,x),deck(a)-h),.159,.083)
    # Short transverse grates. Keep the open ramp a continuous, inclined surface.
    for a in (0.,PORT-1.135):
        strip(p,'slate',a,a+.244,-W+.041,W-.041,raised(grade,-.038),raised(grade,.003))
        for j in range(-33,34):
            strip(p,'iron',a+.018,a+.221,.1*j-.027,.1*j+.027,grade,raised(grade,.006))
    for side in (-1,1):
        for j in range(1,20):
            x=j*1.13
            u=(W-.028)*side
            p.box('gunmetal',*pos(x,u),grade(x)+.044,.071,.127,.081,AX)
    # Reader posts are illustrative. No claims about which doors are public.
    for side in (-1,1):
        u=side*(W+.652)
        x,y=pos(-.668,u)
        p.box('ochre',x,y,.008,.81,.52,.168,AX)
        p.box('iron',x,y,.621,.264,.264,1.115,AX)
        p.box('alum',x,y,1.219,.267,.471,.204,AX)
        p.box('green',x,y,1.319,.31,.535,.058,AX)
        p.box('display',*pos(-.817,u),1.21,.071,.382,.157,AX)
    s.meta['west_drive']=dict(source='F33.4, F33.6, A28. Hidden route inferred.',
             opening=opening(),grade=GRADE,length=TOTAL,turn_radius=R,
             header=PORT,width=2*W,entrance=sample(0),end=sample(TOTAL))


def verge(park):
    """Replant the approach after sampling. Preserve all other seeds."""
    from geometry import AXIS,rotate,wing
    from shapely.geometry import Polygon,Point
    clearance=Polygon(opening()).buffer(.84)
    count=trees=0
    for key,p in park.kind.items():
        if key.startswith('leaf_'):
            for i,(x,y,z,a,k) in enumerate(p.transforms):
                X,Y=rotate(x,y,-AXIS)
                if -85<X<-78 and -144.51<Y<-132:
                    # Keep open grass around the paired parking signs. Use
                    # the low ground at the edge of the grove for this tree.
                    dest=(-112.932,-73.41) if Y>-139 else (-82.,-149.868)
                    p.transforms[i]=(*wing(*dest),z,a,k)
                    trees+=1
                elif -81.<X<-42. and clearance.contains(Point(X,Y)):
                    # The open driveway lies below the surface checked by
                    # treecheck. Clear its full footprint after sampling.
                    station=(X-START[0])*cos(AX)+(Y-START[1])*sin(AX)
                    p.transforms[i]=(*wing(*pos(station,-W-6.289)),z,a,k)
                    trees+=1
        if not key.startswith('shrub_'):continue
        for i,(x,y,z,a,k) in enumerate(p.transforms):
            X,Y=rotate(x,y,-AXIS)
            if -67<X<-62 and -140.3<Y<-136.1:
                p.transforms[i]=(*wing(X,Y-3.21),z,a,k)
                count+=1
    park.s.meta['west_drive'].update(shrubs_relocated=count,trees_relocated=trees)
