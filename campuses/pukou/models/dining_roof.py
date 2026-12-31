"""Three-sided rooftop frame, raised west room and east service bay.

The beam runs, orientation, two main service clusters and roof colours
are based on 2-06_r and 2-17_d. Equipment and mountings are representative.
"""
from math import pi,cos,sin
from dining import (WALL,HALF,DEPTH,GRILLE,LATTICE,CROWN,CABIN,CAB_HALF,
                    CAB_LOW,CAB_TOP,SIDE_X,SIDE_Y,SIDE_END,SIDE_Z)
from refectory_east import EAST as BACK_X,SPAN as BACK_Y,CROWN as BACK_Z,WEST
from dining_apron import part
from dining_front import window,POSTS
from masonry import roof

DECK=WALL-1.525
REAR=9.041


def lattice(p,q):
    """Repeated thin cross members between continuous rails."""
    # Clear leading edge on 2-03. Deep transverse members behind it.
    for i,x in enumerate((LATTICE,-2.683,1.157,5.702,SIDE_X)):
        for sign in (1,-1):
            a,b=sorted((sign*(0. if i<2 else CAB_HALF-.019),sign*GRILLE))
            p.block(x,x+.429,a,b,CROWN-.537+(i>0)*.119,CROWN,"stone")
    for j in range(21):
        y=2*GRILLE*(j/20-.5)
        x=CABIN if abs(y)<CAB_HALF+.05 else SIDE_X+.364
        p.block(LATTICE+.421,x,y-.175,y+.175,CROWN-.398,CROWN-.015,"clad")
    for y in POSTS:
        q.box(-3.821,y,CROWN-.504,2.883,.639,.162,"stone")
    # Two long side runs. The rails overhang the roof plan.
    for k in (-1,1):
        for y in (SIDE_Y-.337,29.148,20.067):
            p.box((SIDE_X+SIDE_END)*.5,y*k,SIDE_Z-.342,SIDE_END-SIDE_X,.62,.684,"stone")
        a,b=sorted((k*(19.76),k*(SIDE_Y+.024)))
        for j in range(17):
            x=SIDE_X+.261+(SIDE_END-SIDE_X-.522)*j/16
            p.block(x-.212,x+.212,a,b,SIDE_Z-.477,SIDE_Z-.013,"clad")
        for j in range(7):
            x=SIDE_X+.428+(SIDE_END-SIDE_X-.856)*j/6
            for y in (19.986,28.991):
                p.box(x,y*k,.5*(DECK+SIDE_Z)-.15,.587,.551,SIDE_Z-DECK-.213,"wall")
                q.box(x,y*k,DECK+.114,.793,.747,.286,"cool")
    for k in (-1,1):
        a,b=sorted((k*BACK_Y,k*19.81))
        p.block(SIDE_END-.623,SIDE_END,a,b,SIDE_Z-.581,SIDE_Z,"stone")
        for y in (9.843,13.548,18.064):
            p.box(SIDE_END-.318,k*y,(SIDE_Z+DECK)/2,.528,.457,SIDE_Z-DECK-.107,"stone")


def west_room(p,q):
    # Clerestory faces the outermost set of roof posts.
    p.block(CABIN,REAR,-CAB_HALF,CAB_HALF,DECK-.088,CAB_LOW-.002,"stone")
    p.block(CABIN+.013,REAR-.005,-CAB_HALF+.014,CAB_HALF-.014,CAB_TOP-1.201,CAB_TOP,"wall")
    p.block(CABIN+.332,REAR-.089,-CAB_HALF+.067,CAB_HALF-.067,CAB_LOW-.046,CAB_TOP-.833,"dark")
    for k in (-1,1):
        y=k*(CAB_HALF-.084)
        p.box((REAR+CABIN)/2,y,CAB_LOW+.906,REAR-CABIN-.063,.159,1.886,"wall")
    for j in range(6):
        a=-CAB_HALF+.213+j*(2*CAB_HALF-.426)/6
        b=a+(2*CAB_HALF-.426)/6
        window(q,CABIN+.071,a,b,CAB_LOW+.052,CAB_TOP-1.246,
               "pane2" if j%3 else "buff_glass",3,None,"rail")
        p.box(CABIN+.169,a,CAB_LOW+.965,.399,.223,1.931,"stone")
    roof(p,CABIN+.154,REAR-.154,-CAB_HALF+.153,CAB_HALF-.153,CAB_TOP+.017)
    for y in (-CAB_HALF+.109,CAB_HALF-.109):
        p.box((REAR+CABIN)/2,y,CAB_TOP+.064,REAR-CABIN,.195,.245,"stone")
    for x in (CABIN+.114,REAR-.114):
        p.box(x,0.,CAB_TOP+.059,.205,2*CAB_HALF-.317,.229,"stone")
    # Vent grilles on the side, thin glazing below the raised roof.
    for sign in (-1,1):
        for j in range(5):
            x=.938+1.648*j
            y=sign*(CAB_HALF+.061)
            q.box(x,y,CAB_LOW+.697,1.223,.096,1.117,"iron")
            for m in range(9):
                q.box(x,y+.069*sign,CAB_LOW+.186+m*.123,1.223,.079,.049,"chrome")


def compressor(p):
    p.box(0.,0.,.186,1.115,.884,.265,"stone")
    p.box(0.,0.,.754,1.052,.827,.976,"metal")
    for i in range(10):
        p.box(0.,-.42,.385+.073*i,.85,.026,.036,"rail")
    p.cyl(0.,0.,1.236,.354,.062,"ink",16)
    p.cyl(0.,0.,1.293,.082,.04,"metal",9)
    for i in range(7):
        a=i*2*pi/7
        p.oval(.204*cos(a),.204*sin(a),1.309,.116,.055,.018,"rail",6,3)


def extract(p):
    p.box(0.,0.,.143,2.062,1.595,.234,"stone")
    p.box(0.,0.,.846,1.786,1.492,1.208,"blue")
    for i in (-.71,0.,.71):
        p.box(i,0.,1.429,.046,1.496,.062,"metal")
    for j in range(8):
        p.box(0.,-.769,.46+.117*j,1.477,.094,.043,"iron")
    p.box(0.,.916,.89,1.42,.365,.728,"duct")


def services(p,q,walls):
    # Two opposed groups with blue enclosures, ducts and a lower drain.
    for i,k in enumerate((-1,1)):
        for j in range(7):
            x=33.17+(j%3)*2.754
            y=k*(9.962+3.136*(j//3))
            walls.repeat(p,"extractor",(x,y,DECK,i*pi),extract)
            q.box(x,y-k*1.27,DECK+.856,1.018,1.263,.737,"duct")
        for j in range(3):
            q.box(35.918,k*(8.25+3.14*j),DECK+.819,6.694,.802,.893,"chrome_edge")
        for x in (11.19,18.43,27.612,41.051):
            q.box(x,k*9.896,DECK+.044,.163,20.187,.121,"smoke")
        q.box(23.,k*18.513,DECK+.052,28.,.173,.134,"cool")
        for j in range(14):
            x=10.778+(j%6)*1.29
            y=k*(10.6+(j//6)*1.217)
            if j>10:x+=3.78
            walls.repeat(p,"roof_fan",(x,y,DECK,i*pi),compressor)
        for j in range(8):
            x=14.717+(j%4)*1.375
            y=k*(16.914+(j//4)*1.296)
            walls.repeat(p,"roof_fan",(x,y,DECK,i*pi),compressor)
    q.box(27.6,0.,DECK+.069,.216,36.796,.149,"metal")
    for y in (-5.899,5.899):
        q.box(22.196,y,DECK+.072,10.817,.155,.146,"metal")


def rear_shed(p,q):
    # The eastmost .414 m has a real cut for the ribbon window. The
    # room is seen from opposite directions in 2-06_r and 2-17_d.
    a=WEST
    # Seat the raised room behind the parapets and the gallery header.
    # The return above the eaves meets the ribbon casing exactly.
    x=DEPTH-.367
    p.block(a,x,-BACK_Y+.019,BACK_Y-.019,DECK-.274,BACK_Z,"load_red")
    p.block(x,BACK_X-.414,-BACK_Y,BACK_Y,WALL,BACK_Z,"load_red")
    roof(p,a+.103,BACK_X-.124,-BACK_Y+.124,BACK_Y-.124,BACK_Z+.023)
    for j in (-1,0,1):
        p.box(a-.024,j*6.163,DECK+.801,.097,1.467,1.577,"iron")
        p.box(a-.076,j*6.163,DECK+.788,.041,1.336,1.49,"chrome_edge")
        x=49.55+j*.526
        y=j*6.276
        h=4.853 if j!=0 else 8.793
        p.box(x,y,BACK_Z+.223,1.176,1.158,.403,"stone")
        p.cyl(x,y,BACK_Z+.38,.079,h,"rail",9)
        for k in (-1,1):
            q.box(x,y+k*.212,BACK_Z+h-.426,.206,.12,1.244,"wall")
            q.tube((x,y,BACK_Z+.571*h),(x+1.213,y+k*1.141,BACK_Z+.045),.032,"metal",7)
        with q.at(x,y,BACK_Z):
            q.tube((-1.433,.14,.086),(0.,0.,.662*h),.031,"rail",7)
            for az in (.18,2.2744,4.3688):
                u,v=1.509*cos(az),1.509*sin(az)
                q.box(u,v,.157,.376,.318,.237,"concrete")
                q.tube((u,v,.233),(0.,0.,.767*h),.045,"gunmetal",8)
                q.tube((u*.476,v*.476,.283),(u,v,.323),.049,"gunmetal",8)
            for k in range(3):
                q.cyl(0.,0.,.555+k*1.21,.12,.081,"chrome",9)
            q.box(-.79,.63,.447,.618,.373,.771,"load_strip")
            q.box(-.796,.63,.838,.66,.419,.067,"metal")
            q.tube((-.79,.63,.393),(-1.376,.63,.048),.028,"ink",7)
    q.box(a+.797,0.,BACK_Z+.093,.078,17.357,.114,"smoke")


def east_plant(p,q):
    # 2-17_d shows two sets of transverse white cylinders on pink
    # metal frames. Do not infer a particular process or manufacturer.
    for k in range(2):
        x,y=48.649,22.791+3.518*k
        p.tube((x-1.914,y,DECK+.877),(x+1.914,y,DECK+.877),.297,"metal",20)
        for t in (-1,1):
            q.tube((x+t*1.924,y,DECK+.877),(x+t*1.956,y,DECK+.877),.274,"clad",18)
        for j in (-1,0,1):
            u=x+1.628*j
            p.box(u,y-.885,DECK+.083,.419,2.616,.117,"concrete")
            q.box(u,y-.048,DECK+.516,.061,.059,.829,"load_rose")
            q.box(u,y-1.965,DECK+.796,.061,.059,1.391,"load_rose")
            q.tube((u,y-.171,DECK+1.052),(u,y-1.956,DECK+1.476),.038,"load_rose",7)
            q.tube((u,y-.138,DECK+.163),(u,y-1.953,DECK+1.312),.033,"load_rose",7)
        q.box(x,y-1.976,DECK+1.476,3.888,.064,.067,"load_rose")
        q.box(x,y-1.976,DECK+.796,3.888,.064,.067,"load_rose")
    for x,y,z in ((48.612,-26.686,1.226),(48.448,-15.473,.941)):
        p.box(x,y,DECK+.159,1.841,1.375,.281,"concrete")
        q.box(x,y,DECK+z*.5+.173,1.47,1.114,z,"gunmetal")
        q.box(x,y,DECK+z+.238,1.615,1.226,.153,"roof_rust")


def roofscape(c,walls):
    with part(c,"membrane") as p,part(c,"roof_details",1) as q:
        roof(p,0.,DEPTH,-HALF,HALF,DECK,finish="bitumen")
        # Perimeter membrane is below the parapets and their tile caps.
        for k in (-1,1):
            y=k*(HALF-.184)
            p.box(.5*DEPTH,y,WALL-.139,DEPTH-.031,.334,.288,"wall")
            q.box(.5*DEPTH,y,WALL+.029,DEPTH,.406,.076,"stone")
        west_room(p,q)
        rear_shed(p,q)
        east_plant(p,q)
        services(p,q,walls)
    with part(c,"pergola") as p,part(c,"roof_footings",1) as q:
        lattice(p,q)
