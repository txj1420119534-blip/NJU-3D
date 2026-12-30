"""Southwest end room and the detached shading screen above it.

Local E1/E2 fan and two side doors. Upper storeys, perimeter gallery and
door positions are provisional. The outer fold is intentionally separate
from the lower plan. See survey/screenfit.py and survey/slopefit.py.
"""
from math import pi,hypot
from facade import glazed,local
from geometry import AXIS,wing,rect
from skywalk import portal
from road_frame import RETURN, WING

SCREEN=(-70.265640,136.125062,-51.21219,129.96387,23.676867,127.64665,15.54011,9.290634)
FASCIA=5.956232
WALL=-49.25
END=-66.994
CENTRE=-121.16
NORTH=-110.855
SOUTH=-130.867
MOUTH=-52.706
ROW=.936
COUNT=12
RISE=.16
REAR=MOUTH-COUNT*ROW
BACK=2*COUNT*RISE
LANE=3.794
UP=5.25
LOW_SLOT=5.821
HIGH_SLOT=6.528
CORNER=5.243
WALK=8.696
DEPTH=7.692


def chair(s,key,name,width=.576):
    """One shared armchair per room, facing +X. Components stay editable."""
    m=s.part('10_places',key,'南雍楼 | '+name,tags=(8,),proto=True)
    m.box('iron',-.074,0,.233,.158,.212,.426)
    m.box('gunmetal',-.073,0,.032,.318,.37,.064)
    m.box('oak',.006,0,.411,.475,width-.074,.068)
    m.box('winery',.021,0,.49,.487,width-.064,.104)
    m.beam('teak',(-.209,0,.423),(-.306,0,1.045),width-.039,.085)
    m.beam('upholstery',(-.153,0,.523),(-.247,0,1.033),width-.059,.108)
    m.box('rouge',-.243,0,1.049,.147,width-.077,.082)
    m.box('brass',-.342,0,.968,.012,.106,.042)
    for k in (-1,1):
        y=k*(width-.026)/2
        m.box('iron',-.031,y,.32,.142,.046,.601)
        m.box('oak',-.012,y,.661,.446,.062,.072)
    return m


def folding(s):
    a,d,b,D,h,r,u,v=SCREEN
    corners=[(b,-r),(b,-D),(a,-d),WING,RETURN]
    # The western corner is open. Build the folded panels inside the
    # posts. The small perforations use a camera-filtered screen material.
    cage=s.east('mountain_screen','南雍楼 | 西南角金属屏与回折框')
    metal=s.east('mountain_weave','南雍楼 | 可透光细屏、角码与竖龙骨',level=1)
    for j,(p,q) in enumerate(zip(corners,corners[1:])):
        length=hypot(q[0]-p[0],q[1]-p[1])
        bays=(2,15,16,5)[j]
        w=length/bays
        for z,Z in [(v-.203,v),(u-.14,u),(h-.219,h)]:
            cage.wall('gunmetal',p,q,z,Z,.184,.004)
            cage.wall('alum',p,q,Z-.039,Z,.227,.009)
        for k in range(bays+1):
            x,y=local(p,q,k*w)
            cage.box('gunmetal',x,y,(v+h)/2,.103,.103,h-v)
            # Fine posts and ties. Strip ends fix into solid back rails.
            X,Y=local(p,q,k*w,.044)
            metal.box('steel',X,Y,(v+h)*.5,.042,.042,h-v-.01)
            if k==bays:break
            for z0,z1 in [(v,u),(u,h)]:
                for z in (z0+(z1-z0)*.318,z0+(z1-z0)*.684):
                    metal.wall('steel',local(p,q,k*w,.03),local(p,q,(k+1)*w,.03),z,z+.026,.052)
            if j in (1,2):
                z0=v+.19
                for t in range(3):
                    z=z0+6.759*t
                    X,Y=local(p,q,k*w,.617)
                    metal.beam('steel',(x,y,z),(X,Y,z-.059),.072,.059)
        for k in range(bays):
            if (j==1 and k==bays-1) or (j==2 and k==0):continue
            left=local(p,q,w*k+.028,-.019)
            right=local(p,q,w*(k+1)-.028,-.019)
            for lo,hi in [(v,u),(u,h)]:
                cage.poly('perforated',[(*right,lo),(*left,lo),(*left,hi),(*right,hi)])
            for i in range(1,8):
                z=v+(h-v)*i/8.
                metal.wall('steel',left,right,z-.016,z+.016,.052)
    return cage


def upper(s,levels):
    # Only the GIS build uses triangulation. Blender imports the light
    # rig and level elevations without loading GIS packages.
    import shapely as sh
    c=s.east('mountain_return','南雍楼 | 高窗、山侧悬廊与出挑支承')
    d=s.east('mountain_return_trim','南雍楼 | 吊顶与采光边框',level=1)
    a,D,b,E,h,r,u,v=SCREEN
    x0,north,south=-66.327,-111.93,-127.115
    # Three storeys meet the upper hall, with a gallery behind the screen.
    contour=[(b-.146,-E+.144),(WALL,-127.391),(WALL,north),
             (RETURN[0],RETURN[1]-.117),(WING[0]+.18,WING[1]-.199),(a+.18,-D+.16)]
    shell=sh.Polygon(contour)
    # The short fold facing A12 turns in, producing a concave corner.
    assert shell.is_valid
    triangles=[list(face.exterior.coords)[:-1] for face in
               sh.get_parts(sh.constrained_delaunay_triangles(shell))]
    # Close the wedges outside the oblique gallery over the lower hall.
    # The side gallery and both door recesses need a continuous soffit.
    lower=sh.box(END-.114,SOUTH-.204,WALL,NORTH+.204)
    wedges=sh.difference(lower,shell)
    for face in sh.get_parts(sh.constrained_delaunay_triangles(wedges)):
        c.prism('roof',list(face.exterior.coords)[:-1],levels[2]-.434,levels[2])
    for j in (2,3,4,5):
        z=levels[j]
        if j==4:
            c.slab('walk',x0,south,WALL,north,z-.272,z)
        else:
            for triangle in triangles:
                c.prism('roof' if j==5 else 'walk',triangle,z-.323,z)
                c.prism('inside',triangle,z-.434,z-.322)
            for p,q in zip(contour[2:]+contour[:1],contour[3:]+contour[:2]):
                c.wall('smoke',p,q,z-.48,z+.033,.141)
                if j==5:c.wall('gunmetal',p,q,z,z+.854,.126)
                if j<5:
                    c.rail((*p,z+.008),(*q,z+.008),1.113,1.547,'iron',True)
                    d.wall('light',p,q,z+1.023,z+1.049,.069)
        if j>=5:
            c.slab('roof',x0+.239,south+.2,WALL-.21,north-.25,z,z+.267)
            break
        top=levels[j+1]-.284
        for p,q in [((WALL,north),(x0,north)),((x0,south),(WALL,south))]:
            glazed(c,p,q,z,top,1.55,'clear','iron',cross=1)
            c.wall('iron',p,q,z,z+.668,.267)
            c.wall('gunmetal',p,q,top-.521,top+.293,.208)
        if j==4:
            glazed(c,(x0,north),(x0,south),z,top,1.72,'clear','iron',cross=1)
            c.wall('iron',(x0,north),(x0,south),z,z+.941,.196)
        else:
            for lo,hi in [(north,CENTRE+1.492),(CENTRE-1.492,south)]:
                glazed(c,(x0,lo),(x0,hi),z,top,1.72,'clear','iron',cross=1)
                c.wall('iron',(x0,lo),(x0,hi),z,z+.666,.187)
            portal(c,(x0,CENTRE-1.492),(x0,CENTRE+1.492),z,top)
        for X in (-64.59,-61.24,-57.71,-54.12,-50.86):
            d.box('light',X,-119.36,top-.271,.108,13.36,.047)
            d.box('steel',X,-119.36,top-.217,.151,13.54,.064)
        for y in (-124.438,-115.746):
            for i in range(5):
                X=x0+2.07+i*3.119
                d.box('oak',X,y,z+.766,1.968,1.63,.089)
                for side in (-1,1):
                    d.box('steel',X+side*.793,y,z+.37,.073,1.369,.724)
                    d.box('oak',X,y+side*1.26,z+.476,1.936,.451,.091)
                    d.box('slate',X,y+side*1.26,z+.228,1.36,.308,.448)
    # Align the inner columns with the two jambs, outside the public doors.
    for y in (-111.752,-115.973,CENTRE+1.618,CENTRE-1.618,-126.742,-129.78):
        x=-65.956
        c.box('iron',x,y,15.667,.236,.267,13.426)
        # Canted beam below the projecting gallery.
        # The short return now ends at the corner of the lecture room.
        # Do not project a beam into open air behind the last screen panel.
        tip=RETURN[0]+.135 if y>WING[1] else a+.198
        d.beam('gunmetal',(x,y,7.707),(tip+.318,y,9.164),.308,.237)
        for z in (9.058,13.332,21.841):
            d.beam('steel',(x,y,z),(tip,y,z),.224,.192)
    folding(s)
    import tongue
    tongue.pool_screen(s)
    s.meta['mountain_screen']=list(SCREEN)


def entrances(m,levels):
    # Opening through the elevator-side wing. This replaces the old west
    # balconies in the one bay where both floor plans show a shared room.
    for j,z in enumerate(levels[:-1]):
        top=levels[j+1]-.234
        slot=HIGH_SLOT if j==1 else LOW_SLOT
        doors=[CENTRE-slot,CENTRE+slot] if j<2 else [CENTRE]
        width=(2.39,2.531)[j] if j<2 else 3.073
        ends=[(d-width*.5,d+width*.5) for d in doors]
        edge=SOUTH
        for low,high in ends:
            m.slab('slate',WALL-.124,edge,WALL+.181,low,z,top+.134)
            portal(m,(WALL,low),(WALL,high),z,top)
            edge=high
        m.slab('slate',WALL-.124,edge,WALL+.181,NORTH,z,top+.134)
        if j<=1:
            # Protect the widened area on the room side of the cross hall.
            for dir in (-1,1):
                y=CENTRE+dir*3.524
                m.box('oak',WALL+3.507,y,z+1.847,.238,.319,3.68)
                m.box('gunmetal',WALL+3.507,y,z+2.726,.304,.472,.492)
                m.box('light',WALL+3.669,y,z+2.726,.028,.321,.091)
    m.slab('bluebrick',WALL-.156,SOUTH,WALL+.124,NORTH,22.041,23.156)
    for z in levels[1:-1]:
        for y in [-130.19,-112.211]:
            # A common mullion ties back from the red facade.
            m.box('graphite',WALL-.77,y,z+1.93,1.541,.184,4.032)


def loggia(s):
    """West-facing spandrel glass and ventilation behind the seating.

    A12 and F33.6 show the masonry ends and dark, mullioned panels.
    The upper glass is open to the cross-aisle, the lower panels retain
    the wall of the first-floor lecture room immediately behind them.
    """
    m=s.east('mountain_loggia','南雍楼 | 西南端玻璃带、百叶与砖墩')
    x=-67.067
    left,right=NORTH-1.167,SOUTH+1.304
    for u,v in ((left,NORTH),(SOUTH,right)):
        m.slab('lightbrick',x,u,x+.61,v,0.,FASCIA)
        m.slab('coalbrick',x-.033,u,x+.115,v,-.216,.158)
        # Only the outer wythe turns the corner. The second-floor aisle
        # beside the upper bank of seats stays clear at d=129.856.
        y=NORTH if v==NORTH else SOUTH
        m.slab('lightbrick',x+.33,y-.189,x+2.824,y+.189,.111,FASCIA-.43)
        for j in range(22):
            m.slab('joint',x-.007,u,x+.026,v,.219+j*.201,.23+j*.201)
        m.slab('graphite',x-.012,u+.22,x+.017,v-.226,.805,4.133)
        for j in range(27):
            z=.879+j*.119
            m.beam('alum',(x-.027,u+.233,z),(x-.027,v-.241,z),.065,.061)
    m.slab('slate',x-.194,SOUTH,x+.266,NORTH,4.74,FASCIA)
    m.slab('stone',x-.207,SOUTH,x+.46,NORTH,FASCIA-.195,FASCIA-.117)
    m.slab('smoke',x-.211,SOUTH,x+.35,NORTH,FASCIA-.048,FASCIA+.013)
    m.slab('limestone',x-.214,SOUTH,x+.493,NORTH,4.63,4.813)
    for j in range(23):
        y=SOUTH+.11+j*.861
        m.box('step' if j%4 in (1,2) else 'stone',x-.199,y+.397,5.39,.024,.735,.294)
    for y in (SOUTH,NORTH):
        m.wall('slate',(x-.17,y),(x+2.829,y),4.71,FASCIA,.14)
        m.wall('stone',(x-.21,y),(x+2.875,y),FASCIA-.146,FASCIA-.083,.193)
    m.slab('coalbrick',x-.268,right,x+.491,left,-.17,.091)
    m.slab('shadow',x+.041,right,x+.108,left,.079,4.714)
    glazed(m,(x-.038,left),(x-.038,right),.114,4.662,
           mat=('vision','graphite','vision','jade'),metal='alum',mull=.059,cross=0,splits=16)
    # Six smaller ventilation lights, visually like a door but with no
    # claim of an additional exit through the bank of seats.
    for i in (1,4,7,8,11,14):
        y=left+(right-left)*(i+.5)/16
        for sgn in (-1,1):
            m.box('steel',x-.081,y+sgn*.389,2.326,.132,.041,4.344)
        m.box('alum',x-.108,y,3.014,.086,.827,.069)
        m.box('sky',x-.089,y,3.667,.038,.723,1.158)
    m.slab('steel',x-.026,SOUTH,x+.16,NORTH,5.964,6.022)


def shell(s,levels):
    m=s.east('nanyong_lecture','南雍楼 | 西南阶梯教室、侧门与后排双廊')
    entrances(m,levels)
    m.slab('walk',END,SOUTH,WALL,NORTH,-.241,.011)
    # The rear wall and two flanks are solid below the clerestory.
    for side in (-1,1):
        y=NORTH if side==1 else SOUTH
        m.wall('bluebrick',(END,y),(WALL,y),-.261,5.228,.381)
        m.wall('iron',(END,y),(WALL,y),5.176,5.462,.424)
        glazed(m,(END,y),(WALL,y),5.449,9.19,1.37,('vision','clear','clear'),'iron')
        m.wall('gunmetal',(END,y),(WALL,y),8.481,9.25,.174)
        for i in range(25):
            z=.148+i*.201
            m.wall('joint',(END,y+.196*side),(WALL,y+.196*side),z,z+.013,.019)
        for k in range(8):
            x=END+1.159+2.21*k
            m.box('oak',x,y-side*.247,2.58,2.116,.118,4.97)
            m.box('steel',x,y-side*.348,4.164,2.067,.082,.049)
    m.slab('coalbrick',END-.073,SOUTH,END+.292,NORTH,-.167,5.21)
    glazed(m,(END+.08,NORTH),(END+.08,SOUTH),5.201,9.231,1.526,'clear','iron',cross=2)
    m.slab('inside',END-.078,SOUTH,END+.236,NORTH,8.35,9.268)
    loggia(s)
    # Rear cross-aisle leads to two short flights. Reserve a small turning
    # landing on either side before the upper return to the teaching bar.
    m.slab('walk',END+.271,CENTRE-5.023,REAR,CENTRE+5.023,BACK-.353,BACK)
    for side in (-1,1):
        def at(d):return CENTRE+side*d
        end=NORTH-.143 if side>0 else SOUTH+.143
        m.stair('walk',(END+.271+REAR)/2,at(5.023),BACK,DEPTH-5.023,REAR-END-.271,
                UP-BACK,9,pi/2*side,'brass',.388)
        m.rail((END+.39,at(5.03),BACK+.036),(END+.39,at(DEPTH),UP),.997,1.26,'brass')
        m.rail((REAR-.121,at(5.09),BACK+.07),(REAR-.121,at(DEPTH),UP),1.03,1.21,'iron',True)
        m.slab('walk',END+.086,at(DEPTH),WALL,end,UP-.306,UP)
        # Keep the upper landing outside the projection cone from the
        # outer chairs. Both doors return into the cross-corridor.
        m.slab('walk',MOUTH-.012,at(CORNER),WALL,at(DEPTH),UP-.306,UP)
        m.rail((MOUTH+.046,at(CORNER+.042),UP),(WALL-.24,at(CORNER+.042),UP),1.084,1.41,'iron',True)
        m.rail((MOUTH+.046,at(CORNER+.042),UP),(MOUTH+.046,at(DEPTH),UP),1.084,1.41,'iron',True)
        m.rail((MOUTH+.046,at(DEPTH),UP),(REAR-.113,at(DEPTH),UP),1.095,1.403,'iron',True)
        m.beam('oak',(MOUTH+.046,at(DEPTH),UP+.068),(REAR-.16,at(DEPTH),UP+.068),.141,.325)
        m.beam('light',(MOUTH+.046,at(DEPTH),UP-.309),(REAR-.16,at(DEPTH),UP-.309),.076,.052)
    s.avoid(m,rect((WALL+END)/2,CENTRE,WALL-END+.42,NORTH-SOUTH+.52))
    s.avoid(m,[(SCREEN[0]-.52,-SCREEN[1]-.234),(-50.03,-130.68),
               (-50.03,-109.21),(WING[0]-.531,WING[1]+.951)],overhead=True)
    return m


def seating(s,m):
    g=s.east('mountain_desks','南雍楼 | 西南阶梯教室台口、吊顶与光带',level=1)
    seats=chair(s,'southwest_chair','西南教室翻座')
    # Three banks as seen on both E1 and E2. The side seats turn towards
    # the lecturer. Full-height risers under seats, half-rises in the aisles.
    for j in range(COUNT):
        x=MOUTH-j*ROW
        z=(j+1)*RISE*2
        for side in (-1,1):
            y=CENTRE+side*LANE
            for k in (0,1):
                top=z-RISE*(1-k)
                X=x-.5*k*ROW
                m.slab('oak',X,y-.719,X-.5*ROW,y+.719,-.058,top)
                m.box('brass',X-.035,y,top+.003,.038,1.386,.009)
                g.box('light',X+.004,y+.574*side,top-.077,.018,.177,.056)
        for y0,y1,n,a in [(-DEPTH,-LANE-.719,5,.169),(-LANE+.719,LANE-.719,10,0.),
                          (LANE+.719,DEPTH,5,-.169)]:
            m.slab('teak',x,CENTRE+y0,x-ROW,CENTRE+y1,-.071,z)
            for i in range(n):
                y=CENTRE+y0+(y1-y0)*(i+.5)/n
                X=x-.554
                seats.add(*wing(X,y),z,a+AXIS)
            length=y1-y0-.113
            g.box('oak',x-.087,CENTRE+(y1+y0)*.5,z+.765,.264,length,.039)
            for t in (y0+.177,(y0+y1)*.5,y1-.177):
                g.box('iron',x-.058,CENTRE+t,z+.392,.039,.063,.74)
    # Keep the two side entries open to the centre and stair aisles.
    m.slab('teak',WALL-.041,CENTRE-3.05,-51.317,CENTRE+3.05,-.02,.311)
    m.slab('oak',-51.317,CENTRE-3.05,-51.623,CENTRE+3.05,-.013,.161)
    for dir in (-1,1):
        m.slab('oak',-51.29,CENTRE+dir*3.04,WALL-.105,CENTRE+dir*3.352,-.015,.16)
    g.box('slate',WALL-.244,CENTRE,3.936,.206,8.45,6.41)
    g.box('opal',WALL-.369,CENTRE,3.669,.055,7.992,4.127)
    # Original projection content. No logo or photograph.
    for j in range(17):
        y=CENTRE-3.387+j*.421
        h=.236+1.344*((17*j+5*j*j)%23)/23.+.421*(j/16)
        g.box('bluecoat' if j%3 else 'merlot',WALL-.408,y,2.118+h/2,.034,.307,h)
        if j:
            g.beam('scarlet',(WALL-.454,y-.421,last),(WALL-.454,y,2.465+h),.055)
        last=2.465+h
    g.box('oak',WALL-1.286,CENTRE+2.03,.847,.61,1.166,1.076)
    g.box('gunmetal',WALL-1.286,CENTRE+2.03,1.431,.798,1.327,.075)
    for j in range(8):
        x=WALL-1.478-2.062*j
        z=8.118+j*.086
        g.box('inside',x,CENTRE,z-.083,1.934,18.43,.197)
        g.box('oak',x,CENTRE,z-.236,1.856,18.41,.114)
        g.box('light',x+.761,CENTRE,z-.311,.119,16.813,.054)
        for i in range(1,5):
            g.box('teak',x+.713-i*.356,CENTRE,z-.312,.065,18.417,.064)
    s.meta['southwest_seating']=dict(rows=COUNT,places=len(seats.transforms),
            step=RISE,upper=UP,cross_aisle=BACK,side_flights=9)


def build(s,levels):
    m=shell(s,levels)
    seating(s,m)
    upper(s,levels)
