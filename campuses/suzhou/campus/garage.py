"""Teaching complex car park, inferred across sections A31/A32.

The column lines below are an extrapolation of two section cuts. Parking
bays, temporary vehicles and both pedestrian links are schematic. The west
drive meets the aisle at the south wall. Distances run south as -Y.
"""
from geometry import AXIS,wing
from circulation import cut_plate
from garage_frame import (LEVEL as Z,WEST as W,EAST as E,NORTH as N,SOUTH as S,
                          WELL,XS,DS,WALK,ROAD,TOP,BOTTOM,START,END,OPEN,HATCH,ROOF as R)
import report
import garage_drive as drive

UPPER=-4.91
LOWER=report.FLOOR
PATH_L,PATH_R=ROAD-HATCH,ROAD+HATCH


def room(scene):
    m=scene.east('garage_shell','南雍楼 | 地下汽车库 · 外围与板')
    x,d,X,D=WELL
    opening=(x,-D,X,-d)
    cut_plate(m,'slate',W,-S,E,-N,Z-.354,Z,
              [opening,(PATH_L,-S,PATH_R,-TOP)])
    cut_plate(m,'step',W,-S,E,-N,R,R+.331,[opening])
    m.slab('ivory',W-.226,-S,W,-N,Z-.188,R+.212)
    m.slab('ivory',E,-S,E+.226,-N,Z-.188,R+.212)
    m.slab('ivory',W,-N,E,-N+.24,Z-.188,R+.212)
    for a,b in ((W,drive.AISLE-drive.W),(drive.AISLE+drive.W,PATH_L),(PATH_R,E)):
        m.slab('ivory',a,-S,b,-S+.172,Z-.188,R+.212)
    # Close the volume over the lower lobby's header. Leaving it open
    # exposes the underside of the ground at the end of the long ramp.
    m.slab('ivory',PATH_L,-S,PATH_R,-S+.172,report.REAR-.158,R+.212)
    m.box('greyblue',ROAD,-S+.18,report.REAR+.246,2*HATCH,.043,.586)
    for a in (W+.015,E-.015):
        m.box('gunmetal',a,-(S+N)*.5,Z+.306,.055,S-N,.612)
        m.box('ochre',a,-(S+N)*.5,Z+.666,.055,S-N,.096)
    # Return around the lower garden. Its footing is above the garage datum.
    m.slab('limestone',x,-D,X,-D-.14,Z-.188,R+.211)
    m.slab('limestone',x,-d,X,-d+.144,Z-.188,R+.211)
    m.slab('limestone',X,-D,X+.172,-d,Z-.188,R+.211)
    foot=WALK-OPEN
    end=WALK+OPEN
    for u,v in ((d,foot),(end,D)):
        m.slab('limestone',x-.114,-v,x+.061,-u,Z-.189,R+.212)
    m.slab('limestone',x-.114,-end,x+.061,-foot,Z-.188,UPPER-.21)
    m.slab('limestone',x-.114,-end,x+.061,-foot,UPPER+2.677,R+.212)
    # Complete the short perpendicular returns between the two frames.
    for y in (-foot,-end):
        m.box('steel',5.913,y,UPPER+1.343,.624,.111,2.719)
    m.box('steel',5.913,-WALK,UPPER+2.681,.644,2.229,.147)
    m.box('light',5.67,-WALK,UPPER+2.485,.066,1.711,.117)
    m.box('light',6.188,-WALK,UPPER+2.475,.063,1.799,.089)
    m.box('teak',6.132,-WALK,UPPER+2.564,.093,2.393,.355)
    for side in (-1,1):
        y=-WALK+side*OPEN
        m.box('oak',6.141,y,UPPER+1.271,.114,.167,2.566)
    # Both northern shutters remain closed at the model boundary.
    p=scene.east('garage_stop','南雍楼 | 地库模型边界 · 两处卷帘',level=1)
    for x in (-8.22,26.96):
        y=-N
        p.box('steel',x,y-.146,Z+1.806,6.61,.272,3.68)
        for j in range(32):
            p.box('alum',x,y-.293,Z+.056+j*.107,6.183,.073,.095)
        for side in (-1,1):
            p.box('iron',x+3.218*side,y-.328,Z+1.729,.216,.137,3.524)
        p.box('amber',x,y-.348,Z+.243,6.212,.083,.29)
        p.box('gunmetal',x,y-.257,Z+3.75,6.738,.63,.562)
    return m


def columns():
    for i,x in enumerate(XS):
        for j,d in enumerate(DS):
            # Frame the garden and avoid the open side of the pedestrian ramp.
            if 5.52<x<16.918 and 69.3<d<88.561:continue
            if -16.7<x<-12.2 and d>=TOP:continue
            if x==-14.1 and d>84:continue
            if START-.58<x<END+1.1 and 83.2<d<87.4:
                d=87.459
            yield i,j,x,d


def structure(scene):
    col=scene.part('01_nanyong','garage_column','南雍楼 | 地下汽车库 · 带护角柱',
                   proto=True,tags=(8,))
    col.box('cloud',0,0,(R-Z)*.5,.613,.613,R-Z)
    col.box('stone',0,0,.078,.767,.767,.156)
    col.box('ochre',0,0,1.323,.619,.619,.113)
    col.box('greyblue',0,0,1.648,.618,.618,.539)
    col.box('iron',0,0,.277,.621,.621,.272)
    for side in (-1,1):
        for end in (-1,1):
            col.box('gunmetal',.274*side,.274*end,.487,.102,.102,.947)
            for j in range(3):
                col.box('ochre',.274*side,.274*end,.308+j*.231,.108,.108,.096)
    col.box('limestone',0,0,R-Z-.673,.897,.914,.291)
    q=scene.east('garage_beams','南雍楼 | 地库柱网和落梁')
    anchors=[]
    for i,j,x,d in columns():
        col.add(*wing(x,-d),Z,AXIS)
        anchors.append([i,j,x,d])
    for x in XS:
        for d,D in ([(N,69.71),(88.292,S)] if 5.402<x<17.041 else [(N,S)]):
            q.slab('stone',x-.245,-D,x+.245,-d,R-.644,R+.031)
    for d in DS:
        for x,X in ([(W,5.84),(16.641,E)] if WELL[1]<d<WELL[3] else [(W,E)]):
            q.slab('cloud',x,-d-.26,X,-d+.26,R-.749,R+.031)
    # Trimmers above the ramp and the two diverted supports.
    for x in (-2.24,4.61):
        q.slab('cloud',x-.329,-88.471,x+.329,-84.41,R-.808,R-.286)
    q.slab('stone',START-1.69,-87.68,5.835,-87.218,R-.766,R-.008)
    return anchors


def routes(scene):
    q=scene.east('garage_ramps','南雍楼 | 汽车库至庭院及报告厅人行坡道 · 推定')
    p=scene.east('garage_guards','南雍楼 | 地库人行道 · 扶手与隔离边')
    # First, a level threshold at -4.91 and a western descent.
    a,b=START,END
    d,D=WALK-OPEN,WALK+OPEN
    q.inclined('walk',[(a,-D),(b,-D),(b,-d),(a,-d)],[Z,UPPER,UPPER,Z],.21)
    q.slab('walk',b,-D,6.,-d,UPPER-.21,UPPER)
    for side in (-1,1):
        y=-WALK+side*(OPEN-.038)
        p.rail((a,y,Z),(b,y,UPPER),1.042,1.307,'iron')
        p.rail((b,y,UPPER),(5.681,y,UPPER),1.042,1.307,'iron')
        p.tube('oak',(a,y,Z+1.087),(b,y,UPPER+1.087),.036,n=9)
        p.tube('oak',(b,y,UPPER+1.087),(5.681,y,UPPER+1.087),.036,n=9)
        p.beam('ochre',(a,y,Z+.054),(b,y,UPPER+.054),.141,.112)
        p.beam('ochre',(b,y,UPPER+.054),(5.695,y,UPPER+.054),.141,.112)
    # Lower route to the side passage. Cut through the actual slab and
    # maintain a retaining wall with a wall-mounted rail on either side.
    l,r=PATH_L,PATH_R
    q.inclined('base',[(l,-TOP),(l,-BOTTOM),(r,-BOTTOM),(r,-TOP)],
               [Z,LOWER,LOWER,Z],.246)
    q.slab('base',l,-S,r,-BOTTOM,LOWER-.274,LOWER)
    for side in (-1,1):
        x=ROAD+side*HATCH
        q.slab('ivory',x,-S,x+side*.189,-TOP,LOWER-.228,Z+.093)
        q.box('ochre',x+side*.053,-(S+TOP)/2,Z+.106,.211,S-TOP,.086)
        p.rail((x,-TOP,Z),(x,-S,Z),1.118,1.579,'steel')
        X=x-.085*side
        p.tube('steel',(X,-TOP,Z+.873),(X,-BOTTOM,LOWER+.873),.034,n=9)
        for j in range(16):
            d=TOP+(BOTTOM-TOP)*(j+.5)/16
            h=Z+(LOWER-Z)*(j+.5)/16
            p.box('iron',X,-d,h+.481,.052,.044,.793)
            p.box('light',X-side*.028,-d,h+.297,.04,.222,.063)
        p.tube('steel',(X,-BOTTOM,LOWER+.873),(X,-S,LOWER+.873),.034,n=9)
    # Mark the narrow turn by texture, with no discontinuity in the floor.
    q.slab('ochre',l+.12,-TOP-.031,r-.12,-TOP+.027,Z-.018,Z+.001)
    for i in range(3):
        for j in range(9):
            p.cylinder('brass',ROAD-.814+j*.203,-TOP+.182+i*.12,Z-.017,Z+.003,.033,7)


def build(scene):
    import garage_parking
    room(scene)
    supports=structure(scene)
    routes(scene)
    scene.meta['garage']=dict(level=Z,columns=supports,bounds=[W,N,E,S],
                              use='section estimate',access='pedestrian hypothesis')
    garage_parking.parking(scene)
    garage_parking.services(scene)
    drive.tunnel(scene)
