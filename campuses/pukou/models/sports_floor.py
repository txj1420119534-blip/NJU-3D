"""Adjustable equipment and playable space below the arched fieldhouse.

Courts and benches are instanced in the shared gym collection. The number
plates above 6 and this allocation of rooms are illustrative. See sports.md.
"""
from math import pi,sin,cos,tau
from random import Random
from details import sign
from vault import X,Y,Z,WALL,BACK,FLOOR,DEPTH,INSIDE,OUTSIDE,SCALE

BADMINTON=[(x,y) for y in (15.82,35.55) for x in (-15.35,-5.22,5.22,15.35)]
PING=[(x,y) for y in (49.81,57.1) for x in (-15.,-5.,5.,15.)]


def layout(c,part,x,y,yaw=0):
    c.instance(part,X+x,Y+y,Z+FLOOR,yaw)


def badminton(c):
    p=c.part("gym","badminton")
    d=c.part("gym","mesh",1)
    p.box(0,0,.008,7.31,14.94,.018,"court_green")
    for side in (-1,1):
        for u in (2.59,3.03):
            p.top(side*u,0,.019,.04,13.4,"white")
        for y in (1.98,5.92,6.68):
            p.top(0,y*side,.0195,6.097,.04,"white")
        p.top(0,side*4.34,.019,.041,4.66,"white")
        x=side*3.092
        p.box(side*3.368,0,.078,.683,.511,.124,"court_yellow")
        for j in (-1,1):
            d.cyl(x+side*.475,j*.185,.016,.061,.138,"black",8)
        p.cyl(x,0,.081,.039,1.571,"court_yellow",10)
        p.cyl(x,0,1.586,.046,.082,"white",10)
        p.box(x,-.061,1.324,.275,.061,.371,"court_red")
        d.tube((x,0,.78),(x+side*.427,0,.115),.029,"court_yellow")
    # Open string mesh. A shallow catenary approximation preserves the
    # regulation 1.524 m centre and 1.55 m at the doubles sidelines.
    def post(t,h):return (3.09*t,0,.017+1.524+.026*t*t-h)
    for j in range(8):
        a=j/4.-1;b=(j+1)/4.-1
        p.panel([post(a,.038),post(b,.038),post(b,0),post(a,0)],"white")
        for k in range(1,12):
            v=.76*k/11
            d.panel([post(a,v+.007),post(b,v+.007),post(b,v),post(a,v)],"court_net")
    for j in range(81):
        a=j/40.-1
        d.panel([post(a,.76),post(a+.002,.76),post(a+.002,0.),post(a,0.)],"court_net")
    return p,d


def table(p):
    for side in (-1,1):
        p.box(0,side*.687,.74,1.525,1.369,.04,"court_table")
        p.top(0,side*1.359,.761,1.525,.02,"chalk")
        p.top(side*.752,0,.761,.021,2.738,"chalk")
        p.box(0,side*1.19,.673,1.432,.054,.079,"ink")
        for u in (-1,1):
            x=u*.562
            p.box(x,side*1.02,.365,.055,.082,.69,"iron")
            p.box(x,side*1.02,.066,.244,.323,.086,"ink")
            p.tube((x,side*1.01,.108),(x,side*.31,.681),.024,"rail")
            p.cyl(x,side*1.068,0,.077,.071,"black",8)
        p.cyl(side*.84,0,.714,.012,.221,"iron")
    p.top(0,0,.762,.008,2.731,"chalk")
    p.box(0,0,.838,1.825,.013,.152,"denim")
    p.box(0,0,.911,1.835,.018,.014,"white")
    p.oval(.475,.864,.786,.021,.021,.021,"chalk",10,6)
    p.cyl(.242,1.129,.762,.086,.014,"red",14)
    p.box(.242,1.226,.774,.028,.124,.026,"oak")


def bench(p):
    for x in (-1.077,1.077):
        p.box(x,0,.221,.066,.372,.434,"rail")
        p.box(x,0,.043,.127,.518,.084,"ink")
    for j in range(4):
        p.box(0,(j-1.5)*.117,.458,2.58,.099,.07,"oak")
    p.box(0,0,.365,2.428,.077,.081,"iron")


def cooling(p):
    p.box(0,0,.984,.677,.504,1.964,"clad")
    p.box(0,-.252,1.592,.61,.044,.543,"slate")
    for j in range(8):p.box(0,-.296,1.377+j*.064,.58,.042,.023,"white")
    for j in range(7):p.box(0,-.262,.096+j*.062,.573,.046,.021,"metal")
    p.box(0,-.265,1.239,.163,.035,.052,"black")
    p.box(.056,-.288,1.245,.041,.013,.027,"mint")


def rack(p):
    # Bent square rack, sleeve collars and individually modelled weights.
    for q in (-1,1):
        x=.752*q
        p.box(x,0,.097,.123,1.875,.096,"chrome")
        p.tube((x,-.65,.097),(x,.28,2.091),.063,"chrome")
        p.tube((x,.28,2.091),(x,.701,.097),.064,"rail")
        p.box(x,.153,1.071,.081,.094,1.982,"chrome_edge")
        p.box(x,-.003,1.23,.118,.41,.069,"silver")
        for j in range(2):
            u=q*(.884+.059*j)
            p.tube((u,0,1.284),(u+.047*q,0,1.284),.226,"black",24)
            p.tube((u+.047*q,0,1.284),(u+.052*q,0,1.284),.133,"ink",20)
        p.tube((q*.801,0,1.284),(q*1.068,0,1.284),.037,"brushed",12)
        p.tube((0,-.338,.266),(q*.49,-.338,.049),.039,"rail")
        p.box(.36*q,-.641,.048,.146,.565,.088,"ink")
    p.tube((-.76,.285,2.079),(.76,.285,2.079),.061,"chrome")
    p.tube((-.851,0,1.284),(.851,0,1.284),.023,"metal",9)
    p.box(0,-.192,.191,.092,1.451,.119,"chrome")
    p.box(0,-.308,.407,.417,1.348,.116,"tread")
    for k in (-.682,.187):
        p.box(0,k,.292,.089,.088,.17,"brushed")


def wing_rooms(c,part,stop):
    p=part("fitness")
    d=part("changing",1)
    mid=(INSIDE+OUTSIDE)*.5
    w=OUTSIDE-INSIDE
    p.box(mid,-DEPTH/2,FLOOR+.002,w-.291,DEPTH-.21,.012,"blue_rubber")
    for j in range(24):d.top(INSIDE+.42+j*.768,-DEPTH/2,FLOOR+.009,.009,DEPTH-.33,"black")
    for j in range(6):d.top(mid,-DEPTH+.69+j*.774,FLOOR+.009,w-.3,.011,"black")
    for side in (-1,1):
        for j in range(4):
            u=side*(INSIDE+2.71+4.38*j)
            d.box(u,-2.16,4.566,1.79,.254,.152,"white")
            d.box(u,-2.16,4.481,1.674,.189,.063,"beam")
            d.box(u,-.273,2.268,4.274,.068,2.476,"mirror" if side>0 else "frost")
            d.box(u,-.378,.982,4.345,.172,.11,"rail")
    frame=c.part("gym","weight_rack",1)
    rack(frame)
    for j in range(4):
        x=13.34+4.15*j
        layout(c,frame,x,-1.674)
        stop(c,x,-1.674,2.16/SCALE,1.975/SCALE)
        d.box(x+.17,-1.411,3.124,.76,.086,.341,"wall")
    for j in range(21):
        x=-INSIDE-1.235-j*.823
        p.box(x,-.683,FLOOR+1.,.81,.817,2.,"clad")
        for k in (0,1):
            d.box(x,-1.097,FLOOR+.504+k,.763,.03,.966,"porcelain")
            d.box(x-.27,-1.117,FLOOR+.481+k,.053,.043,.177,"rail")
            for l in range(3):d.box(x,-1.114,FLOOR+.76+k+l*.054,.421,.029,.019,"seam")
    stop(c,-mid,-.695,17.44,.918)
    for j in range(4):
        x=-13.23-j*4.08
        layout(c,c.part("gym","benches"),x,-3.387)
        stop(c,x,-3.387,2.59/SCALE,.533/SCALE)


def install(c,part,stop):
    p=part("gym_floor")
    d=part("interior",1)
    p.block(-WALL,WALL,0,BACK,-.267,FLOOR-.018,"concrete")
    step=WALL*2/132
    rng=Random(378)
    # Long planks with staggered cross-joints. Leave the central circulation
    # aisle unbroken through both ranks of courts.
    for j in range(132):
        x=-WALL+(j+.5)*step
        p.box(x,BACK/2,FLOOR-.019,step+.0001,BACK,.038,
              rng.choice(("court_floor","court_floor","court_boards","court_wood")))
        for k in range(13):
            y=.89+(j%3)*1.421+k*4.55
            if y<BACK:d.top(x,y,FLOOR+.0007,step,.009,"wood")
    court,mesh=badminton(c)
    for j,(x,y) in enumerate(BADMINTON):
        for item in (court,mesh):layout(c,item,x,y)
        stop(c,x,y,7.431/SCALE,.448/SCALE,2.02/SCALE)
        for side in (-1,1):
            sign(d,str(j+1),x+side*3.092/SCALE,y-.097/SCALE,FLOOR+1.324/SCALE,
                 .27/SCALE,"white",thick=.007)
    unit=c.part("gym","pingpong")
    table(unit)
    for x,y in PING:
        layout(c,unit,x,y)
        stop(c,x,y,1.853/SCALE,2.738/SCALE,1.27/SCALE)
    benches=c.part("gym","benches")
    bench(benches)
    cool=c.part("gym","ac")
    cooling(cool)
    for side in (-1,1):
        # Counter walls break at the front and in the corridors. This keeps
        # sight and movement through the central aisle possible.
        for k in range(6):
            # The seating closest to the entry divider must clear the
            # padding. Both cabinets retain their original metric width.
            y=6.076+k*9.96
            layout(c,benches,side*21.094,y,-side*pi/2)
            stop(c,side*21.094,y,.579/SCALE,2.609/SCALE)
            for j in (-1,1):
                layout(c,cool,side*21.724,y+3.055+j*.368/SCALE,-side*pi/2)
            stop(c,side*21.724,y+3.055,.637/SCALE,1.426/SCALE)
        for j in range(20):
            y=(j+.5)*BACK/20
            p.box(side*22.614,y,FLOOR+1.073,.296,BACK/20-.052,2.152,"court_red")
            d.box(side*22.425,y,FLOOR+.064,.166,BACK/20-.04,.135,"wood")
        p.box(side*22.39,BACK*.5,3.293,.187,BACK,.224,"porcelain")
        for j in range(7):
            x=side*(3.+3.021*j)
            for y in (.58,BACK-.71):
                p.box(x,y,FLOOR+.989,2.969,.229,1.984,"court_red")
        stop(c,side*12.16,.571,21.5,.326)
        stop(c,side*12.16,BACK-.69,21.5,.326)
        p.box(side*12.46,4.12,2.45,19.44,.266,4.14,"wall")
        p.box(side*12.46,4.322,1.572,19.44,.224,2.269,"court_red")
        stop(c,side*12.46,4.13,19.498,.69,4.728)
        p.box(side*2.764,4.14,2.095,.195,.566,3.49,"rail")
        d.box(side*12.438,3.901,2.153,5.712,.083,1.711,"teal")
        for j in range(6):
            d.box(side*(10.347+j*.829),3.835,2.13,.73,.056,1.256,"paper")
            d.box(side*(10.347+j*.829),3.788,2.58,.607,.031,.128,"blue")
    p.box(0,4.12,4.031,5.83,.427,.923,"pearl")
    d.box(0,4.398,3.906,1.084,.081,.314,"teal")
    sign(d,"羽毛球",0,3.819,4.03,.49,"ochre_type",spacing=1.41)
    wing_rooms(c,part,stop)
