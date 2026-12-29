"""Glass, masonry, the projecting frame and its four separate sign panels.

Source planes are measured from the west. X increases into the dining hall,
Y towards the northern end, the text reads towards decreasing Y.
"""
from math import pi
from dining import (HALF,WALL,PITCH,END,COLUMN,GRILLE,LATTICE,CROWN,GATE,FACE,CAP,
                    VISOR,SPAN,HOOD,CABIN,CAB_HALF,CAB_LOW,CAB_TOP,
                    SECOND,THIRD,TOP,DOOR,LOBBY,JAW)
from dining_apron import barrier,part,Q
from details import sign

POSTS=(-END,-1.5*PITCH,-.5*PITCH,.5*PITCH,1.5*PITCH,END)
EDGE=END+.384
CHEEK=GATE-.679
HEADROOM=SECOND-.989
GAP=1.092


def window(q,x,a,b,l,h,m="curtain",n=4,transom=None,edge="chrome_edge"):
    """A single transparent sheet and narrow bars, between actual piers."""
    if a>=b or l>=h:raise ValueError((a,b,l,h))
    q.panel([(x,b,l),(x,a,l),(x,a,h),(x,b,h)],m)
    for j in range(n+1):
        y=a+(b-a)*j/n
        q.box(x,y,(l+h)/2,.124,.071,h-l+.022,edge)
    for z in (l,h):
        q.box(x-.002,(a+b)/2,z,.147,b-a+.05,.077,edge)
    if transom is not None:
        q.box(x-.006,(a+b)/2,transom,.127,b-a-.048,.078,edge)


def blocks(c):
    # The view down the avenue shows the flanks extending behind the
    # screen. The plane of the screen is substantially forward of them.
    with part(c,"end_walls") as p,part(c,"cladding",1) as q:
        for k in (-1,1):
            a,b=sorted((k*EDGE,k*HALF))
            p.block(0.,.458,a,b,-.388,.704,"sandstone")
            p.block(0.,.458,a,b,.704,WALL,"marble_buff")
            p.block(LOBBY-.203,.267,k*EDGE-.183,k*EDGE+.183,-.398,WALL-.101,"sand")
            p.block(.459,1.09,a,b,-.367,WALL-.42,"sand")
            # The projection occupies much of the inner part of each panel.
            # Count approximately four square bays on the exposed outer edge.
            for i in range(1,6):
                y=k*(HALF-i*1.309)
                q.box(-.004,y,(.704+WALL)/2,.018,.015,WALL-.704,"dryjoint")
            for i in range(1,12):
                z=.704+(WALL-.704)*i/12
                q.box(-.006,(a+b)/2,z,.019,b-a,.017,"dryjoint")
            q.box(.197,(a+b)*.5,WALL-.016,.478,b-a+.016,.088,"stone")
            barrier(c,LOBBY-.199,.459,k*EDGE-.18,k*EDGE+.18,-.388,WALL)
            barrier(c,0.,1.09,a,b,-.388,WALL)
            # Side windows are inset behind a stack of actual light shelves.
            lo,hi=sorted((k*(GATE-.021),k*(EDGE-.164)))
            p.block(LOBBY-.147,LOBBY+.211,lo,hi,-.343,TOP+.793,"sand")
            for j,(z,h) in enumerate(((TOP+.793,HEADROOM),(SECOND+.591,THIRD-1.059),
                                       (THIRD+.574,WALL-1.619))):
                window(p,LOBBY-.009,lo,hi,z,h,"pane"+str(1+j),4,z+1.126,"metal")
                prev=(SECOND+.591,THIRD+.574,WALL-.471)[j]
                p.block(LOBBY-.138,LOBBY+.209,lo,hi,h,prev,"stone")
            barrier(c,LOBBY-.158,LOBBY+.216,lo,hi,-.342,WALL)
            p.box(LOBBY-.369,k*16.764,8.442,1.049,.498,14.54,"pale")
            for j,h in enumerate((3.322,4.275,5.215,7.083,8.047,9.01,11.873,12.769,13.673)):
                a,b=sorted((k*(GATE-.056),k*(END-.175)))
                q.box(COLUMN+.352,(a+b)*.5,h,.856,b-a,.139,"clad")
                q.box(COLUMN-.067,(a+b)*.5,h-.034,.049,b-a-.023,.057,"weatherbar")
            for j,z in enumerate((TOP,SECOND,THIRD,15.685)):
                a,b=sorted((k*(GATE-.096),k*(END-.231)))
                low=z-.731 if j==0 else z-.962
                p.block(COLUMN+.064,LOBBY+.136,a,b,low,z-.037,"lintel")
                for i in range(1,4):
                    q.box(COLUMN+.054,a+(b-a)*i/4,z-.413,.023,.018,.547,"seam")


def arcade(c):
    # First and second floor girders terminate against the round posts.
    with part(c,"rotunda_posts") as p,part(c,"column_bands",1) as q:
        for j,y in enumerate(POSTS):
            z=TOP if j in (2,3) else (-.335 if j in (0,5) else CAP-.22)
            r=.346 if j in (2,3) else .329
            p.cyl(COLUMN,y,z,r,CROWN-z-.271,"lintel",24)
            for i in range(10):
                h=1.788+i*1.825
                if h<=z or h>CROWN-.251:continue
                q.cyl(COLUMN,y,h,r+.009,.023,"chrome_edge",24)
                q.cyl(COLUMN,y,h+.023,r+.015,.025,"brushed",24)
            if j not in (1,4):
                barrier(c,COLUMN-r,COLUMN+r,y-r,y+r,z,CROWN)
        for z in (HEADROOM,THIRD-.967,14.551):
            p.block(COLUMN-.036,LOBBY+.077,-CHEEK,CHEEK,z,z+.893,"clad")
            for i in range(-8,9):
                q.box(COLUMN-.042,i*1.463,z+.459,.015,.016,.856,"dryjoint")
        for k in (-1,1):
            a,b=sorted((k*CHEEK,k*GATE))
            p.block(FACE,-2.291,a,b,TOP-.012,CAP-.585,"dining_ceramic")
            q.box((FACE-2.291)/2,k*(CHEEK-.009),(TOP+CAP-.582)/2,
                  -2.316-FACE,.027,CAP-.582-TOP,"dining_reveal")
            for j in range(1,9):
                h=TOP+(CAP-.613-TOP)*j/9
                q.box(FACE-.004,(a+b)*.5,h,.012,b-a-.008,.015,"tile")
            barrier(c,FACE,-2.291,a,b,.098,CAP)
        # Strongly coloured border, open from underneath.
        p.block(FACE,-2.29,-GATE,GATE,CAP-.585,CAP,"dining_ceramic")
        q.block(FACE+.007,-2.3,-CHEEK,CHEEK,CAP-.603,CAP-.581,"dining_reveal")
        for j in range(-8,9):
            q.box(FACE-.004,1.483*j,CAP-.292,.017,.015,.562,"tile")


def glazed(c):
    with part(c,"lobby_windows") as p,part(c,"transoms",1) as q:
        for j,(z,h) in enumerate(((SECOND-.111,THIRD-.964),(THIRD-.113,14.558))):
            for i in range(12):
                a,b=2.15*(i-6),2.15*(i-5)
                window(p,LOBBY,a,b,z,h,("buff_glass","pane3","pane4","buff_glass")[(i+j)%4],
                       2,(z+h)/2+.321)
            for y in (-PITCH,0.,PITCH):
                q.box(COLUMN+.621,y,(z+h)*.5,1.181,.239,h-z+.115,"chrome_edge")
                q.box(COLUMN+.025,y,(z+h)*.5,.092,.191,h-z+.132,"brushed")
            q.box(COLUMN+.122,0.,z+.891,.086,CHEEK*2,.081,"metal")
            for i in range(-9,10):
                q.cyl(COLUMN+.116,i*1.337,z,.028,.86,"brushed",8)
            for h2 in (.278,.502,.721):
                q.box(COLUMN+.106,0.,z+h2,.038,CHEEK*2-.043,.022,"brushed")
        # Two recessed door leaves are kept open on the centreline.
        for k in (-1,1):
            a,b=sorted((4.064*k,CHEEK*k))
            window(p,LOBBY,a,b,TOP+.037,HEADROOM-.029,"curtain",4,TOP+2.34)
            barrier(c,LOBBY-.051,LOBBY+.051,a,b,TOP,HEADROOM)
            for z in (TOP+.119,TOP+3.36):
                q.box(LOBBY-.043,(a+b)/2,z,.086,b-a,.078,"chrome_edge")
            p.block(LOBBY-.048,DOOR+.05,k*4.064-.091,k*4.064+.091,TOP,HEADROOM,"brushed")
            barrier(c,LOBBY-.049,DOOR+.061,k*4.064-.09,k*4.064+.09,TOP,HEADROOM)
            a,b=sorted((k*GAP,k*4.061))
            window(p,DOOR,a,b,TOP+.04,TOP+2.497,"curtain",3,None,"brushed")
            q.box(DOOR-.044,(a+b)*.5,TOP+1.251,.019,b-a,.068,"rust")
            barrier(c,DOOR-.077,DOOR+.077,a,b,TOP,TOP+2.487)
            # Model operating position, hinge, patch fittings and pull bar.
            a,b=sorted((k*(GAP-.036),k*(GAP+.022)))
            y=(a+b)/2
            with p.at(DOOR,y,0.,Q):
                window(p,0.,-1.078,.019,TOP+.057,TOP+2.433,"curtain",1,None,"brushed")
            # yaw +90 directs local +Y west. The open panel extends to the east.
            with q.at(DOOR,y,0.):
                for x in (.053,1.016):
                    q.box(x,0.,TOP+1.267,.092,.086,2.472,"chrome")
                for z in (TOP+.113,TOP+2.384):
                    q.box(.532,0.,z,1.076,.094,.123,"metal")
                q.tube((.921,-k*.133,TOP+.984),(.921,-k*.133,TOP+1.638),.023,"brushed",8)
                for h in (.987,1.624):
                    q.tube((.921,0.,TOP+h),(.921,-k*.133,TOP+h),.02,"brushed",8)
            barrier(c,DOOR-.03,DOOR+1.107,y-.162,y+.162,TOP,TOP+2.517)
        p.block(DOOR-.091,DOOR+.121,-4.068,4.068,TOP+2.48,TOP+2.697,"iron")
        window(p,DOOR,-4.061,4.061,TOP+2.7,HEADROOM,"curtain",8,None,"metal")
        q.box(DOOR-.151,0.,TOP+2.633,.137,.526,.117,"ink")
        # Two closed glass sidelights flank the pair in operating position.
        for k in (-1,1):
            y=k*2.05
            q.box(DOOR-.021,y,TOP+1.244,.098,.047,2.419,"chrome_edge")
            for d in (-1,1):
                a=y+.136*d
                q.tube((DOOR-.126,a,TOP+.924),(DOOR-.126,a,TOP+1.689),.022,"brushed",8)
                for h in (.936,1.678):
                    q.tube((DOOR-.022,a,TOP+h),(DOOR-.126,a,TOP+h),.016,"brushed",7)
            q.cyl(COLUMN+.135,k*2.421,HEADROOM-.067,.166,.078,"tube_light",14)
        for j in (-1,1):
            q.cyl(DOOR-.164,j*.185,TOP+2.558,.023,.019,"glass",7)


def canopy(c):
    # Slim steel canopy with full-depth tension rods. Its leading edge
    # bears four separate square plates, not the operating unit number.
    with part(c,"visor") as p,part(c,"fascia",1) as q:
        x1=LOBBY-.026
        p.block(VISOR,VISOR+.158,-SPAN,SPAN,HOOD-.165,HOOD,"lintel")
        p.block(VISOR-.012,VISOR+.105,-SPAN-.027,SPAN+.027,HOOD-.197,HOOD-.146,"rail")
        for i in range(15):
            y=(i-7)*SPAN/7
            p.box((VISOR+x1)*.5,y,HOOD-.248,x1-VISOR,.103,.219,"rail")
            q.box((VISOR+x1)*.5,y,HOOD-.355,x1-VISOR,.144,.047,"brushed")
            q.box((VISOR+x1)*.5,y,HOOD-.038,x1-VISOR,.148,.032,"metal")
        for x in (VISOR+.184,VISOR+2.376,x1-.057):
            p.box(x,0.,HOOD-.178,.158,SPAN*2+.063,.101,"rail")
        p.top((x1+VISOR+.143)*.5,0.,HOOD-.068,x1-VISOR-.143,2*SPAN,"curtain")
        for k in (-1,1):
            for d in (2,5):
                y=k*d*SPAN/7
                q.tube((VISOR+.358,y,HOOD-.139),(COLUMN-.166,k*.5*PITCH,HOOD+1.41),.033,"chrome_edge",9)
                q.cyl(VISOR+.358,y,HOOD-.077,.064,.192,"rail",10)
        for i,ch in enumerate("学生餐厅"):
            y=(1.5-i)*2.171
            q.box(VISOR+.126,y,HOOD+.491,.152,1.038,.986,"sand")
            q.box(VISOR+.028,y,HOOD+.491,.076,1.004,.953,"marble_buff")
            sign(q,ch,VISOR-.017,y,HOOD+.492,.78,"sign_gold",-Q,serif=True,thick=.059)
            for t in (-1,1):
                q.box(VISOR+.231,y+t*.361,HOOD+.169,.083,.079,.431,"rail")


def stairwell(c):
    """The two flights visible behind the lobby glass, turn inferred.

    Keep them out of the playable area. Neither the upper meeting point
    nor public access to the next floors is documented.
    """
    with part(c,"corner_stairs") as p,part(c,"stair_rails",1) as q:
        for k in (-1,1):
            a,b=sorted((k*5.26,k*12.83))
            barrier(c,LOBBY+.08,2.65,a,b,TOP,THIRD)
            for i in (0,1):
                z0,z1=((TOP,SECOND),(SECOND,THIRD))[i]
                rise=(z1-z0)/28.
                for j in (0,1):
                    axis=-1.739+2.043*j
                    direction=k*(1-2*j)
                    base=z0+j*14*rise
                    start=k*(5.87+4.872*j)
                    for m in range(14):
                        y=start+direction*(.348*m+.174)
                        h=base+(m+1)*rise
                        p.box(axis,y,h-.206,1.899,.348,.412,"stone")
                        q.box(axis,y-.157*direction,h-.018,1.932,.053,.037,"smoke")
                    for x in (axis-.872,axis+.872):
                        for m in range(0,15,2):
                            q.cyl(x,start+direction*m*.348,base+m*rise-.073,.029,1.184,"brushed",8)
                        for h in (1.108,.574):
                            q.tube((x,start,base+h),(x,start+direction*4.872,base+h+14*rise),
                                   .043,"brushed",8)
                p.box(-.72,k*11.712,z0+14*rise-.097,3.939,1.94,.194,"granite")
                p.box(-.72,k*4.936,z1-.124,3.939,1.862,.248,"slate")
            p.block(1.315,1.536,a,b,TOP,THIRD-.144,"wall")


def entrance(c):
    blocks(c)
    arcade(c)
    glazed(c)
    canopy(c)
    stairwell(c)
