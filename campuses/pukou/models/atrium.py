"""Editable independent building in the west court of the teaching district."""
import octagon as o
from octagon import HEIGHT,FLOOR,TURN
from octagon_shell import rooms
from lightwell import well
from atrium_gallery import galleries
from octagon_links import links


def octagon(c):
    key=c.group(o.KEY,"三区 · 八角楼与两端连廊",
                ref="校方全景 2-07、1-24、198-5、209-1 至 4",
                xy=o.world(0.,0.),confidence="registered eaves and atrium, inferred level links and exterior")
    rooms(c)
    well(c)
    galleries(c)
    links(c)
    c.glazing(key)


def cameras(c):
    def w(u,v,z):return o.world(u,v,FLOOR+z)
    for key,title,eye,target,lens in (
        ("Air","西院上空",(-28.841,31.188,33.385),(.387,1.143,5.175),25.7),
        ("Roof","屋面拼缝",(-3.327,7.413,43.177),(.114,.012,7.9),31.34),
        ("Foyer","天井北望",(-2.299,-.436,1.62),(9.487,1.381,2.832),15.82),
        ("SouthGate","南端玻璃门",(.617,.773,1.622),(-9.745,-1.778,1.467),18.323),
        ("Court","东廊转角",(2.778,-.917,1.619),(.227,-7.719,2.053),16.432),
        ("Gallery","二层回廊",(-4.689,-1.139,HEIGHT+1.614),(2.686,.911,HEIGHT+1.232),16.355),
        ("Up","从一层看采光罩",(-1.631,-.601,1.624),(.051,.068,7.919),14.775),
        ("Oblique","侧看天井",(-2.679,-1.507,1.624),(.411,.332,6.133),15.414),
        ("Light","仰看菱格",(-.039,.017,1.613),(.215,.149,8.718),14.573),
        ("Down","从栏杆俯看中庭",(2.694,1.959,HEIGHT+1.627),(.328,.63,2.159),16.026),
        ("Link","北连廊回望",(23.526,1.514,TURN+1.625),(7.519,1.754,HEIGHT+.906),24.603),
        ("Steps","双跑楼梯下端",(8.592,1.737,1.69),(14.586,1.556,2.281),19.185),
        ("Turn","转身向上",(19.628,2.527,TURN+1.691),(10.126,2.342,HEIGHT+1.394),22.753),
        ("Entrance","室外南门",(-15.049,-1.534,1.608),(-8.457,-1.943,1.776),18.272),
        ("Exit","室外短梯",(-12.783,-1.931,1.613),(-19.519,-1.241,1.412),19.121),
        ("Garden","西侧庭院",(-11.981,14.299,1.614),(-2.895,7.545,3.617),17.83),
        ("Grove","内院草地",(-16.194,-38.189,1.637),(-2.064,-35.271,3.119),20.8),
        ("Path","绿篱和南侧人行道",(-16.834,-45.492,1.635),(-16.674,-25.097,2.469),23.03),
        ("Lane","西侧人行道",(14.632,18.123,1.649),(-5.617,17.21,1.879),18.394),
        ("Crown","三区西院",(11.21,-37.142,22.781),(-3.1,-14.775,4.321),18.199),
        ("Corners","东南间斜窗",(-16.618,-20.286,2.746),(-6.838,-7.488,3.539),18.44)):
        c.camera("Octagon"+key,"八角楼 · "+title,w(*eye),w(*target),lens)
    for k,name,x,y,scale in (("North","北",78.,0.,38.),("East","东",1.5,-74.,56.),
                              ("South","南",-82.,0.,38.),("West","西",1.5,79.,56.)):
        c.camera("Octagon"+k+"Ortho","八角楼 · "+name+"立面",w(x,y,4.492),
                 w(1.5 if y else 0.,0.,4.492),ortho=scale)
