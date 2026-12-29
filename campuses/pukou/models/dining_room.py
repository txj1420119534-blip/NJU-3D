"""Representative accessible dining level at the Jinling Avenue entrance.

The August photograph shows the stainless windows, serving pass, number
plates, light tiled base, dark strip and square lights. The room depth,
furniture arrangement, circulation and concession location are hypotheses.
"""
from math import pi,cos,sin
from dining import TOP,SECOND
from dining_apron import part,barrier,Q
from dining_front import window
from details import sign

CEILING=TOP+3.512
FRONT=22.94
MODULE=3.053
COUNT=12
SPAN=.5*MODULE*COUNT
AISLE=21.937
LIMIT=22.904
ROWS=(2.896,5.476,8.056,11.893,14.473,17.053)
TABLES=(4.438,7.518,12.599,15.837)
COLUMNS=(2.139,9.197,17.738)


def tray(p):
    p.box(0.,0.,.014,.421,.309,.024,"chrome")
    for k in (-1,1):
        p.box(0.,.147*k,.033,.416,.014,.029,"brushed")
        p.box(.202*k,0.,.033,.013,.289,.029,"brushed")
    p.frustum(.081,.0,.024,.076,.093,.067,"ivory",12)
    p.oval(.081,0.,.084,.081,.078,.027,"cloth",9,4)
    p.oval(-.083,.022,.054,.085,.067,.039,"ginger",8,4)
    p.oval(-.094,-.074,.039,.078,.043,.021,"hedge2",8,4)
    for k in (0,1):
        p.tube((.181,.127-.014*k,.057),(-.121,.127-.014*k,.058),.005,"wood",5)


def dining_set(p,style):
    # Green fixed seats glimpsed at the edge of the photograph.
    # Shared underframe, splayed metal struts and separate seat backs.
    p.box(0.,0.,.77,1.575,.785,.048,"pearl")
    p.box(0.,0.,.725,1.536,.761,.042,"chrome")
    p.box(0.,0.,.659,1.508,.512,.103,"chrome_edge")
    for k in (-1,1):
        x=.428*k
        p.box(x,0.,.376,.092,.093,.659,"metal")
        p.box(x,0.,.16,.104,1.474,.081,"chrome_edge")
        for d in (-1,1):
            y=.701*d
            p.cyl(x,y,0.,.081,.15,"ink",8)
            p.cyl(x,y,.134,.062,.304,"brushed",8)
            p.box(x,y,.432,.42,.377,.064,"tray_green")
            p.box(x,y-.145*d,.443,.398,.098,.06,"tray_green")
            for u in (-.149,.149):
                p.tube((x+u,y+.117*d,.395),(x+u,y+.218*d,.766),.023,"chrome",7)
            p.box(x,y+.217*d,.737,.398,.052,.205,"tray_green")
            p.box(x,y+.195*d,.647,.362,.049,.066,"tray_green")
    if style==1:
        with p.at(.349,.169,.794,-.042):tray(p)
        p.cyl(-.182,-.224,.794,.043,.189,"blue",12)
        p.cyl(-.182,-.224,.983,.044,.031,"brushed",12)
    elif style==2:
        with p.at(-.362,-.205,.794,pi+.097):tray(p)
    if style in (1,2):
        p.box(.026,0.,.857,.088,.168,.132,"chalk")
        p.box(.026,0.,.923,.032,.103,.005,"stone")


def service(p,kind):
    """Window unit facing west. Keep a genuine open slot at tray level."""
    r=MODULE/2
    p.block(-.463,.605,-r,r,.0,.187,"shadowline")
    p.block(-.436,.627,-r,r,.187,.738,"alabaster")
    for j in range(-3,4):
        p.box(-.441,j*MODULE/7,.453,.016,.008,.531,"seam")
    p.box(-.444,0.,.477,.013,MODULE,.011,"seam")
    p.block(-.557,.776,-r,r,.738,.936,"ink")
    p.block(-.563,.882,-r,r,.936,.988,"brushed")
    for j in range(5):
        y=(j-2)*.493
        p.box(.49,y,.994,.593,.462,.022,"rail")
        p.box(.49,y,1.009,.513,.389,.019,"metal")
        p.box(.49,y,1.022,.467,.347,.011,("ginger","hedge","ochre_type","cloth","lemon")[(j+kind)%5])
        for k in range(3):
            p.oval(.41+k*.067,y+.076*(k-1),1.041,.079,.057,.031,
                   ("hedge2","copper","honey","maple")[(kind+j+k)%4],8,3)
    for y in (-1.415,-1.211):
        p.cyl(.191,y,.992,.095,.233,"pearl",10)
        for h in range(5):
            p.cyl(.191,y,1.044+.039*h,.099,.013,"shell",10)
    for y in (-r+.043,0.):
        p.box(.008,y,1.823,.098,.089,1.709,"brushed")
        p.box(.015,y,1.53,.173,.115,.078,"chrome")
    window(p,.034,-r+.045,r-.018,1.564,2.552,"curtain",2,None,"brushed")
    p.box(0.,0.,1.538,.127,MODULE,.093,"chrome")
    p.block(-.097,.172,-r,r,2.569,3.379,"iron")
    p.box(-.108,0.,2.957,.037,MODULE-.091,.712,"screen_idle")
    # Neutral panel motifs stand in for menus. No prices, brands or meal claims.
    for j in (-1,1):
        y=j*.722
        p.box(-.139,y,2.957,.029,1.389,.618,"chalk")
        p.box(-.163,y+.458,2.934,.022,.361,.486,("maple","ginger","mint")[kind])
        for m in range(3):
            p.box(-.167,y-.163,3.094-m*.126,.018,.709-.098*(m%2),.025,
                  "tray_green" if not m else "chrome_edge")
    p.box(.056,0.,3.447,.547,MODULE,.146,"menu_brown")
    p.box(.242,0.,2.509,.126,MODULE-.254,.053,"tube_light")
    # Tiled walls and metal cupboard doors behind the servery.
    p.box(2.843,0.,1.721,.14,MODULE,3.437,"wall")
    for h in range(1,10):
        p.box(2.766,0.,h*.332,.017,MODULE,.01,"seam")
    p.box(2.438,0.,.449,.707,MODULE-.131,.892,"chrome")
    p.box(2.384,0.,.907,.84,MODULE-.076,.064,"brushed")
    for j in (-1,0,1):
        p.box(2.071,j*.942,.507,.035,.899,.632,"clad")
        p.box(2.039,j*.942,.709,.048,.37,.042,"chrome_edge")
    if kind==0:
        p.box(2.45,.461,1.753,.539,1.287,1.629,"metal")
        p.box(2.164,.461,1.872,.047,1.141,1.13,"pane1")
    elif kind==1:
        p.cyl(2.33,-.577,.939,.132,.422,"rail",12)
        p.cyl(2.33,-.577,1.346,.147,.092,"metal",12)


def counters(c,walls):
    with part(c,"food_hall") as p,part(c,"stall_numbers",1) as q:
        for j in range(COUNT):
            y=(5.5-j)*MODULE
            k=(j+1)%3
            walls.repeat(p,"stall"+str(k),(FRONT,y,TOP,0.),service,k,detail=0)
            # Numbering is illustrative. A purple window badge is visible
            # in the August photograph. Keep upper level names off this sign.
            q.box(FRONT-.047,y+1.291,TOP+1.926,.061,.387,.443,"seat")
            sign(q,str(j+1),FRONT-.085,y+1.291,TOP+1.921,.221,"chalk",-Q,spacing=.676,thick=.014)
        barrier(c,FRONT-.57,26.,-SPAN,SPAN,TOP,CEILING+.02)
        p.block(FRONT+2.896,26.341,-22.631,22.631,TOP-.066,CEILING+.006,"shell")
        for k in (-1,1):
            a,b=sorted((k*SPAN,k*22.625))
            p.block(FRONT,FRONT+2.896,a,b,TOP-.036,CEILING+.015,"pale")
            y=k*(SPAN+2.158)
            p.box(FRONT-.119,y,TOP+1.17,.256,1.849,2.317,"chrome")
            p.box(FRONT-.257,y,TOP+1.153,.035,1.648,2.217,"chrome_edge")
            for v in (-.45,.45):
                p.box(FRONT-.287,y+v,TOP+1.631,.031,.307,.491,"pane1")
                p.box(FRONT-.291,y+.37*v,TOP+1.074,.043,.064,.281,"brushed")
            barrier(c,FRONT-.364,26.342,a,b,TOP,CEILING)
        # No entrance to the inferred staff area from the public route.
        barrier(c,26.339,51.57,-29.041,29.041,TOP-.011,CEILING+.081)


def finish(p):
    # One ceiling cassette with recessed light, seams and an air grille.
    z=0.
    p.box(0.,0.,z+.016,3.598,3.596,.052,"shell")
    for i in range(-2,4):
        u=i*.6-.297
        p.box(0.,u,z-.009,3.601,.018,.013,"dryjoint")
        p.box(u,0.,z-.011,.018,3.601,.012,"dryjoint")
    p.box(0.,0.,z-.026,.609,.61,.041,"white")
    p.box(0.,0.,z-.048,.566,.57,.013,"tube_light")
    p.box(-1.196,.604,z-.015,.519,.393,.031,"stone")
    for k in range(-3,4):
        p.box(-1.196,k*.047+.604,z-.033,.469,.023,.024,"rail")


def structure(c,walls):
    with part(c,"columns") as p,part(c,"floor_finish",1) as q:
        # Hanging ceiling stops at the side walls. Hidden upper rooms
        # remain individually editable without closing off the lobby.
        p.block(1.866,26.247,-LIMIT+.034,LIMIT-.034,CEILING+.048,SECOND-.264,"stone")
        p.block(-2.327,1.9,-4.016,4.016,CEILING-.005,SECOND-.334,"shell")
        for i in range(7):
            for j in range(13):
                walls.repeat(p,"square_light",(3.637+3.6*i,(j-6)*3.6,CEILING,0.),finish,detail=0)
        for j in range(3):
            p.box(-1.528+1.52*j,0.,CEILING-.031,.483,.482,.036,"tube_light")
        for k in (-1,1):
            for x in COLUMNS:
                for j,T in enumerate((5.856,13.235,20.801)):
                    y=k*T
                    p.box(x,y,TOP+1.765,.558,.558,3.53,"alabaster")
                    p.box(x,y,TOP+.125,.594,.594,.322,"slate")
                    p.box(x,y,CEILING-.265,.586,.588,.459,"white")
                    barrier(c,x-.29,x+.29,y-.29,y+.29,TOP,CEILING)
            a,b=sorted((3.994*k,22.616*k))
            p.block(1.184,1.943,a,b,TOP-.028,CEILING+.118,"pearl")
            p.block(1.068,2.029,a-.019,b+.019,TOP-.052,TOP+.299,"chrome_edge")
            p.block(LOBBY_EDGE,-1.16,min(4.424*k,4.036*k),max(4.424*k,4.036*k),
                    TOP,CEILING+.015,"alabaster")
            barrier(c,-2.484,1.973,a,b,TOP,CEILING)
        # Tile joints are separate from the closed walkable slab.
        q.block(.08,22.359,-22.63,22.63,TOP-.009,TOP+.007,"chalk")
        for j in range(1,28):
            q.box(j*.801,.0,TOP+.008,.007,45.256,.003,"dryjoint")
        for j in range(-28,29):
            q.box(11.2,.801*j,TOP+.009,22.229,.007,.003,"dryjoint")
        for y in (-19.225,-9.612,-1.602,1.602,9.612,19.225):
            q.box(11.187,y,TOP+.012,22.37,.289,.004,"slate")
        for x in (2.401,9.611,17.622,21.631):
            q.box(x,0.,TOP+.014,.274,45.012,.005,"slate")


LOBBY_EDGE=-2.48


def shop(c):
    # The campus guide puts a supermarket on the first floor. The
    # location against the north wall and its glazing are provisional.
    with part(c,"market") as p,part(c,"market_detail",1) as q:
        for k in (1,-1):
            u,v=sorted((k*22.627,k*LIMIT))
            barrier(c,.072,26.214,u,v,TOP-.023,SECOND)
            p.block(1.055,26.228,u,v,TOP,CEILING+.067,"porcelain")
            q.block(1.057,22.862,u-.028,v+.028,TOP-.068,TOP+.24,"shadowline")
        p.box(12.199,22.515,TOP+1.411,12.126,.391,2.813,"dark")
        p.box(12.189,22.263,TOP+2.781,12.186,.441,.738,"teal")
        sign(q,"教育超市",12.193,22.038,TOP+2.779,.423,"chalk",spacing=1.542)
        for j in range(10):
            x=6.838+j*1.193
            q.wall(x,22.282,TOP+1.237,1.159,2.33,"pane"+str((j%3)+1))
            q.box(x-.591,22.24,TOP+1.231,.074,.145,2.397,"metal")
            q.box(x,22.219,TOP+1.033,1.185,.052,.093,"teal")
            q.box(x,22.217,TOP+.093,1.178,.049,.132,"chrome")
        barrier(c,6.088,18.306,22.179,22.71,TOP,CEILING-.015)
        # Return counter with tray openings on the opposite wall.
        p.box(9.638,-22.198,TOP+.516,6.361,.892,1.027,"chrome")
        p.box(9.638,-22.195,TOP+1.041,6.425,.952,.095,"rail")
        for j in range(4):
            q.box(7.37+1.5*j,-22.134,TOP+1.097,1.214,.619,.029,"dark")
            q.box(7.37+1.5*j,-22.561,TOP+1.452,1.453,.108,.502,"brushed")
        barrier(c,6.4,12.882,-22.713,-21.619,TOP,TOP+1.733)


def public_room(c,walls):
    structure(c,walls)
    counters(c,walls)
    shop(c)
    with part(c,"food_hall") as p:
        for j,x in enumerate(TABLES):
            for k in (1,-1):
                for i,t in enumerate(ROWS):
                    y=k*t
                    style=(1+(i+j)%2) if (i*3+j+int(k<0))%7==0 else 0
                    walls.repeat(p,"table"+str(style),(x,y,TOP+.011,0.),dining_set,style,detail=0)
                    barrier(c,x-.784,x+.784,y-.946,y+.946,TOP,TOP+.864)
