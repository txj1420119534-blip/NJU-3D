"""North connection. A measured grid faces the trees and student towers."""
from math import cos, sin, pi
from random import Random

from model import Batch, place
from surface import finish
from detailing import tube, rounded
from lending import area
from visitor_control import LIGHT, WINDOW, M, DESK_X, DESK_STEP

ZONE = 'Du Xia | Window study'
X,Y,Z = LIGHT
TOP = .768
ROW = Y-.856
TONE = ('sill','anode','cover','entryblue','paper')


def bridge():
    g=Batch()
    a,b=X-M*.857,X+9*M
    mid,h=WINDOW
    # Raked neighbour meets the opening at the end pier. A few of the
    # alternate top-hung lights are ajar. Never double a tilted pane.
    for x in (a,b):
        for j in range(7):
            g.box('mineral',x,Y-.072,Z+.269+j*.538,.279,.841,.536)
        g.box('iron',x,Y-.072,Z+.038,.284,.854,.072)
    for i in range(-1,10):
        x=X+i*M if i>=0 else a
        g.box('iron',x,Y,Z+h/2,.112,.134,h)
        if i==9:
            break
        width=X+(i+1)*M-x
        centre=x+width/2
        for level in (.083,mid,h):
            g.box('iron',centre,Y,Z+level,width,.139,.084)
        g.box('pinesmoke',centre,Y+.047,Z+(mid+.083)/2,width-.101,.021,mid-.15)
        operable=i>=0 and not i%2
        if operable:
            g.box('iron',centre,Y,Z+2.485,width,.124,.081)
            g.box('iron',centre,Y-.08,Z+mid+.064,.108,.064,.028)
            tube(g,'iron',(centre,Y-.1,Z+mid+.086),(centre+.055,Y-.124,Z+mid+.108),.014)
        split=2.485 if operable else mid
        g.box('pinesmoke',centre,Y+.036,Z+(h+split)/2,width-.101,.015,h-split-.093)
        if not operable:
            continue
        gap=(.156 if i==2 else .121 if i==6 else 0.)
        def panel(tag,l,r,thick):
            g.curtain(tag,(l,Y+gap),(r,Y+gap),(l,Y),(r,Y),Z+mid+.055,Z+split-.042,thick)
        panel('pinesmoke',x+.084,x+width-.084,.018)
        for k in (-1,1):
            t=centre+k*(width/2-.084)
            panel('iron',t-.026,t+.026,.053)
        g.box('iron',centre,Y+gap,Z+mid+.052,width-.113,.074,.062)
        if gap:
            tube(g,'anode',(x+width-.127,Y,Z+mid+.181),(x+width-.127,Y+gap,Z+mid+.088),.009)
    g.box('mineral',(a+b)/2,Y,Z+3.604,b-a,.842,1.06)
    for z,r in ((1.237,.025),(.996,.013),(.767,.013),(.544,.013),(.306,.013)):
        tube(g,'mirrorstrip',(a,Y-.225,Z+z),(b,Y-.225,Z+z),r,14)
    for j in range(10):
        x=a+.913+j*1.323
        tube(g,'anode',(x,Y-.225,Z),(x,Y-.225,Z+1.104),.019)
        tube(g,'anode',(x,Y-.225,Z+1.104),(x,Y-.263,Z+1.24),.019)
        g.post('anode',x,Y-.225,Z,.058,.028,12)
    # A lowered ceiling extends towards the C wing. Lighting channels
    # and access panels alternate. This is a visual fit, not an HVAC plan.
    for i in range(25):
        x=7.21+i*1.025
        g.box('mineral',x,63.38,Z+3.262,.938,8.469,.081)
        g.box('anode',x+.511,63.38,Z+3.311,.092,8.468,.023)
        for j in range(3):
            y=60.47+2.63*j
            g.box('sill',x+.51,y,Z+3.241,.092,1.932,.043)
            g.box('strip',x+.51,y,Z+3.218,.084,1.763,.017)
        if i%6==2:
            g.box('anode',x,63.05,Z+3.204,.805,.813,.041)
            for j in range(8):
                g.box('shade',x,62.78+.076*j,Z+3.178,.619,.032,.039)
        if i%9==7:
            g.box('anode',x,64.,Z+3.11,.024,.024,.241)
            g.box('iron',x,64.,Z+2.958,.114,.461,.172)
            g.box('led',x-.061,64.,Z+2.958,.011,.426,.141)
    g.box('mineral',28.3,68.097,Z+1.611,8.806,.238,3.22)
    for i in range(3):
        x=25.233+i*2.667
        g.box('iron',x,67.921,Z+1.156,1.434,.113,2.295)
        g.box('cover',x,67.824,Z+1.141,1.354,.115,2.202)
        for sign in (-1,1):
            g.box('silver',x+.079*sign,67.722,Z+.983,.036,.124,.536)
            g.box('pinesmoke',x+.371*sign,67.721,Z+1.352,.383,.019,.713)
    g.finish('bridge_window',ZONE)
    area('bridge',(17.,63.7,Z+3.089),172,(14.,4.55))
    area('bridge',(28.,63.7,Z+3.074),189,(8.,6.2))


def chair():
    g=Batch()
    rounded(g,'meshchair',0,0,.426,.471,.476,.055,.119,5)
    for sign in (-1,1):
        for side in (-1,1):
            tube(g,'iron',(.224*side,.246*sign,.014),(.191*side,.18*sign,.452),.013,10)
            g.post('latex',.224*side,.246*sign,0,.016,.024,10)
        x=.242*sign
        arm=[(x,-.042,.446),(x,-.138,.609),(x,-.135,.639),(x,-.09,.661),
             (x,.108,.658),(x,.203,.621),(x,.213,.553),(x,.147,.428)]
        for u,v in zip(arm,arm[1:]):
            tube(g,'meshchair',u,v,.018,10)
    def back(t,h):
        return .237*t*(1+.078*h),.219+.109*h-.088*t*t,.482+.403*h+.028*t*t*h
    for i in range(24):
        a,b=i/12-1,(i+1)/12-1
        for h,r in ((0.,.009),(1.,.016)):
            tube(g,'iron',back(a,h),back(b,h),r,8)
        g.curtain('sling',back(a,0)[:2],back(b,0)[:2],back(a,1)[:2],back(b,1)[:2],
                  .492,back(a,1)[2],.006)
    for t in (-1.,1.):
        tube(g,'meshchair',back(t,0),back(t,1),.012)
    g.finish('mesh_chair')


def study():
    g=Batch()
    rounded(g,'iron',0,0,TOP-.051,1.307,1.268,.016,.026)
    rounded(g,'foilboard',0,0,TOP-.035,1.311,1.272,.035,.027)
    g.box('foliofelt',0,0,TOP+.239,.034,1.237,.478)
    for sign in (-1,1):
        x=sign*.608
        g.box('pearl',x,0,TOP-.075,.042,1.226,.068)
        for side in (-1,1):
            y=side*.588
            g.post('anode',x,y,.013,.034,TOP-.085,12)
            g.post('latex',x,y,0,.036,.023)
            g.box('pearl',sign*.026,side*.242,TOP+.134,.024,.119,.111)
            g.box('iron',sign*.039,side*.242,TOP+.137,.011,.041,.027)
            g.box('anode',sign*.024,side*.581,TOP+.091,.014,.069,.169)
            # Flexible gooseneck lamp and an inset warm diffuser.
            y=side*.363
            arc=[]
            for i in range(15):
                t=i/14
                arc.append((sign*(.048+.203*(1-cos(pi*t))*.5), y,
                            TOP+.178+.255*sin(2.71*t)+.074*t))
            for p,q in zip(arc,arc[1:]):
                tube(g,'iron',p,q,.007,8)
            x1,y1,z1=arc[-1]
            g.post('iron',x1,y1,z1-.109,.017,.113,14)
            g.post('strip',x1,y1,z1-.111,.012,.003,12)
            g.post('iron',sign*.048,y,TOP+.014,.028,.168,10)
            g.box('anode',sign*.044,y,TOP+.018,.076,.089,.027)
    g.finish('window_desk')


def laptop():
    g=Batch()
    rounded(g,'sill',0,0,0,.241,.334,.017,.013)
    for j in range(5):
        for k in range(14):
            g.box('iron',.013+.017*j,(k-6.5)*.021,.019,.015,.018,.003)
    g.box('anode',-.057,0,.018,.072,.11,.002)
    g.curtain('iron',(.107,-.166),(.107,.166),(.161,-.166),(.161,.166),.013,.217,.011)
    g.curtain('monitor',(.101,-.153),(.101,.153),(.155,-.153),(.155,.153),.029,.21,.003)
    g.finish('open_laptop')


def build():
    finish('meshchair','1f2427',.37,.117,.078,51.)
    finish('sling','242526',.56,.038,.089,57.,glaze=.39)
    finish('foliofelt','848a85',.66,.067,.111,97.)
    bridge()
    study()
    chair()
    laptop()
    rng=Random(1305)
    props=Batch()
    for i in range(4):
        x=X+DESK_X+i*DESK_STEP+.654
        place(ZONE,'window_desk',x,ROW,Z)
        for j in range(4):
            sign=-1 if j<2 else 1
            y=ROW+(.314 if j%2 else -.314)
            a=pi/2 if sign<0 else -pi/2
            place(ZONE,'mesh_chair',x+sign*(.911+rng.uniform(-.069,.167)),y,Z,a+rng.uniform(-.24,.24))
            if (3*i+j)%4==0:
                place(ZONE,'open_laptop',x+sign*.351,y,Z+TOP,0 if sign<0 else pi)
            elif (i+j)%2:
                for k in range(rng.randint(1,3)):
                    shift=rng.uniform(-.042,.042)
                    angle=rng.uniform(-.16,.16)
                    props.box(rng.choice(TONE),x+sign*.307+shift,y,Z+TOP+.022*k+.012,.244,.289,.022,angle)
                    props.box('paper',x+sign*.307+shift,y,Z+TOP+.022*k+.012,.247,.284,.017,angle)
            if j==0:
                u,v=x-.316,y-.252
                props.post('red' if i%2==0 else 'iron',u,v,Z+TOP,.041,.157,12)
                props.post('anode',u,v,Z+TOP+.157,.039,.032,12,.027)
                props.post('red',u,v,Z+TOP+.189,.024,.045,12)
        # A paper book bag propped at the leg nearest the aisle.
        u,v=x+.721,ROW-.693
        props.box('slip' if i%2==0 else 'honey',u,v,Z+.144,.141,.227,.285)
        for sign in (-1,1):
            arc=[(u+.065*sign,v+.069*cos(pi*k/7),Z+.282+.11*sin(pi*k/7)) for k in range(8)]
            for p,q in zip(arc,arc[1:]):
                tube(props,'iron',p,q,.004,6)
    props.finish('window_carry',ZONE)
