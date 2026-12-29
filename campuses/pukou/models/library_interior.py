"""Provisional occupied reading level, desks and converted classroom.

Sources establish room types and furniture, not room locations or capacity.
Only the aisle network and level of this model are used for navigation.
"""
from math import pi,cos,sin
import random
import siyuan as s
from siyuan import (EAST,LEVEL as Z,LEFT,DOOR as Y,AISLE as X,CLEAR)
from details import sign

KEY="siyuan"
HIGH=9.25
WALL=-21.37
A=45.02
B=48.65
TABLES=(-44.32,-39.15,-33.95,-28.54)
ROWS=(42.11,46.86,51.61,56.36)
DESKS=(-17.14,-11.53,-5.92)
CLASS=tuple(43.97+i*1.719 for i in range(8))


def repeat(c,p,x,y,z=Z,a=0):
    c.instance(p,*s.world(x,y,z),a+s.ANGLE)


def architrave(c,p,f,barrier):
    # Two full-height glass walls with an opening cut through both bottom
    # lights. Dark sashes, recessed tracks, real pulls and slip-resistant mat.
    a,b=X-CLEAR/2,X+CLEAR/2
    for left,right in ((LEFT,a),(b,-EAST)):
        barrier(c,(left+right)/2,Y+.061,right-left,.275,Z,8.84)
        n=round((right-left)/1.631)
        for j in range(n):
            w=(right-left)/n
            x=left+(j+.5)*w
            p.box(x-w/2,Y,Z+4.27,.103,.188,8.54,"iron")
            p.wall(x,Y+.043,Z+1.56,w,3.12,"curtain")
            p.box(x,Y+.047,Z+3.517,w,.044,.73,"pane2")
            p.box(x,Y+.073,Z+6.246,w,.047,4.21,"sky_glass")
            f.box(x,Y-.097,Z+1.07,w,.07,.147,"ash1")
            f.box(x,Y-.095,Z+1.164,w,.072,.023,"oxblood")
            if j%2==0:
                f.box(x,Y-.081,Z+1.071,.104,.041,.109,"gold",pi/4)
        for h,depth in ((.146,.262),(2.697,.087),(3.14,.181)):
            p.box((left+right)/2,Y,Z+h,right-left,.267,depth,"iron")
    for side in (-1,1):
        x=X+side*CLEAR/2
        p.box(x,Y,Z+4.312,.183,.283,8.623,"iron")
        # Model open leaves with double-sided safety strips and stiles.
        y=Y+.784
        with f.at(x,y,Z,side*pi/2):
            f.wall(0,0,1.362,1.48,2.617,"curtain")
            f.box(0,0,1.07,1.48,.038,.139,"ash2")
            for u in (-.74,.74):
                f.box(u,0,1.36,.074,.078,2.72,"rail")
            for v in (.082,2.64):
                f.box(0,0,v,1.5,.081,.119,"rail")
            for d in (-1.,1.):
                f.cyl(.51*side,d*.106,.663,.028,.905,"brushed",7)
                for h in (.69,1.546):
                    f.tube((.51*side,0,h),(.51*side,d*.106,h),.025,"brushed",7)
        barrier(c,x,y,.18,1.59,Z,2.7)
    p.box(X,Y,Z+2.757,CLEAR,.263,.159,"iron")
    p.wall(X,Y+.025,Z+3.4,CLEAR,1.22,"curtain")
    p.box(X,Y+.072,Z+6.2,CLEAR,.08,4.13,"sky_glass")
    p.box(X,Y-.111,Z+3.343,CLEAR,.239,.442,"bronze")
    sign(f,"思源图书馆",X,Y-.238,Z+3.344,.31,"white",serif=True,spacing=1.77)
    for h,d in ((4.,.416),(6.75,.123),(8.25,.42)):
        p.box((LEFT-EAST)/2,Y,Z+h,-EAST-LEFT,.41,d,"iron")
    for i in range(6):
        x=X-8.61+i*3.44
        p.box(x,Y-.31,Z+5.41,.351,.491,5.49,"rail")
        if i<5:
            f.box(x+1.72,Y-.64,Z+5.343,1.211,.059,4.972,
                  ("green_glass","blue","slate","teal","iron")[i])
            f.box(x+1.72,Y-.681,Z+3.735,1.116,.026,.069,"brass")
            f.box(x+1.72,Y-.683,Z+3.123,1.086,.026,.887,"pane4")
    p.box(X,Y-.021,Z+.015,CLEAR,.457,.03,"rail")
    p.box(X,Y+1.791,Z+.012,4.89,2.75,.026,"oxblood")
    for i in range(15):
        f.top(X,Y+.511+i*.181,Z+.026,4.68,.019,"mahogany")


def desk(p):
    # Six seats around a 3.24 metre reading table.
    p.box(0,0,.737,3.24,1.19,.08,"oak")
    for a in (-1,1):
        p.box(0,a*.47,.639,3.08,.09,.149,"wood")
        p.box(a*1.478,0,.639,.095,1.03,.136,"wood")
        for b in (-1,1):p.box(a*1.478,b*.484,.331,.092,.092,.662,"timber")
    p.box(0,0,.799,1.268,.147,.047,"metal")
    for x in (-.41,0,.41):
        p.box(x,0,.826,.149,.105,.017,"iron")
    for k,x in enumerate((-1.16,-.862,.651)):
        with p.at(x,.172*(-1)**k,.778,.065*k-.136):
            p.box(0,0,.031,.246,.333,.061,("brick","blue","teal")[k])
            p.box(.01,-.001,.031,.231,.324,.04,"paper")


def chair(p):
    # Dark, round bentwood back. Local occupant faces +Y.
    p.cyl(0,0,.422,.235,.058,"timber",14)
    p.cyl(0,0,.451,.221,.033,"leather",14)
    for a in (-1,1):
        for b in (-1,1):
            p.tube((a*.189,b*.171,.00374),(a*.129,b*.131,.432),.026,"wood",6)
    for i in range(11):
        a=-pi*.062+pi*1.124*i/10
        x,y=.261*cos(a),-.245*sin(a)
        h=.679+.154*sin(a)
        if i:
            p.tube(last,(x,y,h),.028,"mahogany",7)
            if 2<=i<=9:
                p.panel([(last[0],last[1],.547),(x,y,.547),(x,y,h),last],"desk_edge")
        if i%2==0:p.tube((x*.73,y*.759,.435),(x,y,h),.018,"wood",6)
        last=(x,y,h)


def rack(p,index):
    # Backs, label channels, staggered book blocks on five supported shelves.
    rng=random.Random(15261+index)
    p.box(0,0,.962,1.19,.026,1.924,"cool")
    for a in (-1,1):
        p.box(a*.594,0,.96,.052,.504,1.92,"birch")
        p.box(a*.594,0,1.94,.054,.41,.042,"metal")
        p.box(a*.622,0,1.66,.014,.35,.15,"blue")
        p.box(a*.633,0,1.65,.012,.27,.043,"white")
    for i in range(6):
        z=.126+i*.348
        p.box(0,0,z,1.163,.482,.039,"porcelain")
        if i==5:break
        for side in (-1,1):
            x=-.558
            for j in range(23):
                w=rng.uniform(.035,.092)
                h=rng.uniform(.201,.302)
                if x+w>.56:break
                if rng.random()>.106:
                    colour=rng.choice(("paper","ink","teal","blue","rust","ash1","paper","red","brass"))
                    p.box(x+w/2,side*.131,z+.019+h/2,w-.002,.21,h,colour)
                    p.wall(x+w/2,side*.238,z+.087,w-.004,.039,"paper")
                x+=w
    p.box(0,0,.062,1.17,.407,.124,"smoke")


def counter(p):
    p.box(0,0,.438,4.592,.821,.876,"birch")
    p.box(0,0,.881,4.714,.859,.089,"marble_cap")
    p.box(0,-.41,.139,4.625,.043,.16,"bronze")
    for j in range(20):
        p.box(-2.213+j*.233,-.418,.507,.021,.043,.625,"desk_edge")
    for x in (-1.06,1.22):
        p.box(x,0,1.199,.63,.08,.439,"iron")
        p.box(x,0,1.062,.056,.063,.259,"rail")
        p.box(x,0,.935,.41,.33,.03,"ink")
        p.wall(x,-.042,1.199,.297,.209,"pane0")
        p.box(x,.212,.938,.561,.19,.03,"ink")
    for i in range(5):
        p.box(0.,-.014,.956+i*.058,.267,.344,.057,("teal","paper","blue")[i%3],i*.064)


def reading(c,p,f,barrier):
    # Accessible aisles run north from the entrance and east to west at
    # 40 and 58 metres. Furniture keeps its true support plane.
    setdesk=c.part(KEY,"tables",1)
    desk(setdesk)
    bentwood=c.part(KEY,"chairs",1)
    chair(bentwood)
    for x in TABLES:
        for y in ROWS:
            repeat(c,setdesk,x,y,Z+.012)
            barrier(c,x,y,3.418,2.55,Z,.93)
            for a in (-1,1):
                for k in (-1,0,1):
                    repeat(c,bentwood,x+k*1.074,y+a*.977,Z+.012,pi if a>0 else 0.)
    stacks=[]
    for i in range(2):
        mod=c.part(KEY,"stacks"+str(i),1)
        rack(mod,i)
        stacks.append(mod)
    for i in range(7):
        x=-45.836+2.568*i
        for j in range(3):
            repeat(c,stacks[(i+j)%2],x,35.981+j*1.257,Z+.012,pi/2)
        barrier(c,x,37.22,.55,3.781,Z,1.98)
    for i in range(2):
        for j in range(9):
            repeat(c,stacks[(i+j)%2],-46.062+j*1.264+i*12.63,60.053,Z+.012)
        barrier(c,-41.+12.63*i,60.053,11.438,.529,Z,1.98)
    # Staff furniture and round table group reflect the recent room images.
    with f.at(-32.42,33.41,Z+.012):
        counter(f)
    barrier(c,-32.42,33.41,4.77,.929,Z,1.5)
    sign(f,"借阅",-32.42,32.95,Z+.57,.264,"bronze",serif=True,spacing=1.85)
    for i,(x,y) in enumerate([(-17.701,34.536),(-13.989,34.064),(-10.489,35.44)]):
        f.cyl(x,y,Z+.012,.394,.065,"metal",16)
        f.cyl(x,y,Z+.072,.092,.65,"rail",12)
        f.cyl(x,y,Z+.697,.741,.066,"porcelain",24)
        for j in range(4):
            t=j*pi/2+i*.14
            repeat(c,bentwood,x+cos(t)*.988,y+sin(t)*.988,Z+.012,t+pi/2)
        barrier(c,x,y,2.35,2.35,Z,1.16)
        f.cyl(x-.21,y+.37,Z+.763,.051,.299,"blue",11)
        for j in range(4):
            f.box(x+.113,y-.311,Z+.786+.046*j,.25,.321,.046,
                  ("paper","teal","brick","paper")[j],.042*j)

def bench(p):
    # Continuous six-place desk. Pull-down red seat pans and pale modesty
    # panel on the side facing the board. Local +Y is the back of the room.
    for x in (-1.953,-.653,.653,1.953):
        p.box(x,.026,.397,.113,.331,.79,"metal")
        p.box(x,.247,.061,.148,.863,.122,"rail")
        p.box(x,.381,.316,.078,.614,.095,"iron")
    p.box(0,0,.761,4.296,.444,.056,"birch")
    p.box(0,-.189,.482,4.183,.061,.512,"birch")
    p.box(0,-.191,.224,4.171,.064,.068,"metal")
    p.tube((-2.127,-.214,.793),(2.127,-.214,.793),.046,"brushed",9)
    p.box(0,.598,.393,4.14,.067,.071,"slate")
    for j in range(6):
        x=(j-2.5)*.698
        p.box(x,.814,.488,.424,.079,.468,"metal")
        p.box(x,.62,.457,.538,.419,.086,"oxblood")
        p.box(x,.832,.712,.531,.086,.444,"felt")
        p.tube((x-.23,.831,.925),(x+.23,.831,.925),.041,"oxblood",7)
        for a in (-1,1):
            p.box(x+.226*a,.813,.494,.056,.101,.399,"rail")


def conversion(c,p,f,barrier):
    # Partition to the 2026 conversion, location provisional. A full clear
    # opening separates lecture hall and reading floor.
    for lo,hi in ((39.,A),(B,59.307)):
        p.block(WALL-.126,WALL+.126,lo,hi,Z,HIGH,"birch")
        barrier(c,WALL,(lo+hi)/2,.28,hi-lo,Z,HIGH-Z)
    p.block(WALL-.126,WALL+.126,A,B,Z+2.62,HIGH,"birch")
    for y in (A,B):
        f.box(WALL,y,Z+1.335,.411,.153,2.67,"desk_edge")
    f.box(WALL,(A+B)/2,Z+2.643,.436,B-A,.147,"desk_edge")
    f.box(WALL-.138,A-.813,Z+1.608,.059,1.369,.441,"bronze")
    sign(f,"教室",WALL-.17,A-.813,Z+1.608,.272,"white",yaw=-pi/2,spacing=1.59)
    for y in (39.06,59.294):
        p.box(-10.953,y,(Z+HIGH)/2,20.937,.221,HIGH-Z,"birch")
        barrier(c,-10.953,y,20.937,.244,Z,HIGH-Z)
        for j in range(17):f.box(-20.712+j*1.217,y,Z+1.958,.019,.23,3.896,"desk_edge")
    for j in range(16):
        y=39.24+j*1.279
        if A<y<B:continue
        f.box(WALL,y,Z+1.99,.266,.019,3.89,"desk_edge")
        f.box(WALL,y,Z+.149,.265,1.232,.219,"wood")
    f.box(-10.94,39.246,Z+1.809,11.19,.21,2.181,"rail")
    f.box(-10.94,39.35,Z+1.809,10.981,.104,1.962,"algae")
    f.box(-10.94,39.416,Z+2.271,4.613,.146,2.474,"chalk")
    f.box(-10.94,39.421,Z+3.539,4.768,.168,.121,"iron")
    f.box(-10.94,39.449,Z+1.023,4.766,.092,.071,"iron")
    for i in range(6):
        f.box(-14.647+.516*i,39.413,Z+.831,.379,.11,.036,"paper")
    f.box(-8.51,40.818,Z+.521,1.537,.691,1.026,"smoke")
    f.box(-8.51,40.818,Z+1.061,1.654,.782,.102,"oak")
    f.box(-8.51,40.838,Z+1.124,.577,.38,.032,"ink")
    barrier(c,-8.51,40.818,1.71,.853,Z,1.19)
    part=c.part(KEY,"class_rows",1)
    bench(part)
    for x in DESKS:
        for y in CLASS:
            repeat(c,part,x,y,Z+.012)
            barrier(c,x,y+.336,4.324,1.148,Z,.994)


def fitout(c,p,f,barrier):
    # The internal route stops at the partition of the western wing.
    for x in (-47.57,-.661):
        p.block(x-.12,x+.12,Y+.09,61.78,Z,HIGH,"porcelain")
        barrier(c,x,46.02,.257,31.801,Z,HIGH-Z)
    p.block(-EAST,-.52,Y-.132,Y+.126,Z,HIGH,"porcelain")
    barrier(c,-7.08,Y,13.011,.278,Z,HIGH-Z)
    p.block(-47.55,-.606,Y+.087,61.851,Z-.016,Z+.012,"alabaster")
    # Full height concrete columns remain clear of the furniture.
    for y in (34.431,44.5,54.046):
        for x in ((-42.004,-36.581,-31.242,-22.61) if y<35 else (*TABLES,-22.61)):
            p.box(x,y,(HIGH+Z)/2,.547,.547,HIGH-Z,"pearl")
            f.box(x,y,Z+.105,.612,.612,.192,"slate")
            barrier(c,x,y,.618,.618,Z,HIGH-Z)
    for j in range(37):
        x=-47.5+(j+1)*1.256
        f.top(x,46.057,Z+.015,.017,31.374,"dryjoint")
    for j in range(24):f.top(-24.,31.603+j*1.256,Z+.015,46.875,.016,"dryjoint")
    for x in (-26.642,-23.416):
        f.top(x,46.,Z+.016,.138,31.286,"slate")
    for y in (31.221,40.287,58.842):
        f.top(-34.177,y,Z+.016,.144+25.776,.121,"slate")
    p.block(-47.56,-.555,Y+.16,61.839,HIGH,HIGH+.079,"ash3")
    # Suspended modular ceiling. Real recessed lights and ventilation slots.
    for i in range(65):
        f.box(-47.16+i*.722,46.,HIGH-.017,.023,31.522,.036,"dryjoint")
    for j in range(44):f.box(-24.,30.564+j*.722,HIGH-.018,46.75,.022,.034,"dryjoint")
    for i in range(13):
        for j in range(9):
            x=-46.077+i*3.61
            y=31.647+j*3.61
            if i%4==1 and j%3==0:
                f.box(x,y,HIGH-.026,.649,.649,.052,"silver")
                for k in range(5):
                    f.box(x+(k-2)*.111,y,HIGH-.064,.065,.541,.049,"metal")
            else:
                f.box(x,y,HIGH-.035,.657,.657,.073,"metal")
                f.box(x,y,HIGH-.071,.611,.611,.034,"tube_light")
    for x in (-42.12,-32.34,-24.96):
        for y in (37.84,51.06):
            f.cyl(x,y,HIGH-.476,.032,.477,"metal",8)
            f.cyl(x,y,HIGH-.58,.142,.183,"rail",12)
            for k in range(3):
                with f.at(x,y,HIGH-.526,2*k*pi/3):
                    f.box(.51,0,0,.867,.127,.023,"metal")
    architrave(c,p,f,barrier)
    reading(c,p,f,barrier)
    conversion(c,p,f,barrier)


def rooms(c,p,f,barrier):
    fitout(c,p,f,barrier)
