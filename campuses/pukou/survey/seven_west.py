"""Curved west flight and public counter. Local metres, angles in degrees.

Both the level and the partitioning of the steps behind the corner are
estimates. Keep analytic edges for the landing, shop and upper entrance.
"""
from math import radians,sin,cos,hypot
import seven as s

WEST=(17.76830250,21.25251257,16.89184569,18.81960776,
      7.70172790,5.71994539,-5.25583787,4.04450876,9.58794385,
      18.91495352,42.88859916,24.16671052,4.12738207,14.07370374,
      11.60231149,42.73195432)
LOBBY=(19.15264782,-.92974970,4.92493033,6.76014687,5.69887914)

IN,OUT,WALL,AWNING,LEVEL,MID,START,FIRST,SECOND,FINISH,END,DOOR,LEFT,RIGHT,ROOF,LAST=WEST
FACE,TURN,GAP,HEAD,BAR=LOBBY
X,Y,R,H,BACK=s.ARC
CENTER=(IN+OUT)*.5
POST=.137
SKIN=.212
CHEEK=.769
RAIL=1.009
# Cropped at the bottom and partly hidden behind the access wall.
# Divide both runs into 12 with the first and last leading edges fixed.
COUNT=12
TRACE=tuple((j*COUNT+i,
             a+(d-a)*i/(COUNT-1),
             z+(h-z)*(i+1)/COUNT)
        for j,(a,d,z,h) in enumerate(((START,FIRST,s.STEP,MID),(SECOND,FINISH,MID,LEVEL)))
        for i in range(COUNT))
EXIT,ENTRY=6,7
N=18


def circle(angle,r):
    a=radians(angle)
    return X+r*sin(a),Y-r*cos(a)


def arc(angle,z,r):
    return (*circle(angle,r),z)


def joint(i):
    # The glass folds back behind the inner cheek. A concentric
    # continuation to the west would cut across the first tread.
    return -7.23 if i==1 else TURN-i*GAP


def chord(i):
    return circle(joint(i),IN-.353 if i==1 else FACE),circle(joint(i+1),FACE)


def unit(a,b):
    x,y=b[0]-a[0],b[1]-a[1]
    length=hypot(x,y)
    return length,x/length,y/length


def survey(v):
    rin,rout,rwall,rx,top,first,toe,f1,f2,f3,f4,base,w0,w1,canopy,arcend=v
    pts={}
    def edge(key,a,z):
        for j,r in (("i",rin),("o",rout)):
            pts[j+key]=arc(a,z,r)
    for k,t,z in (("0",toe,s.STEP),("1",f1,first),("2",f2,first),("3",f3,top)):
        edge(k,t,z)
        edge(k+"b",t,z+CHEEK)
        edge(k+"r",t,z+RAIL)
    edge("4",f4,top)
    edge("4r",f4,top+RAIL)
    for tag,t in (("w",w0),("j",w1)):
        for j,z in enumerate((s.FOOT+.119,first+.722,first-.123)):
            edge(tag+str(j),t,z)
    pts["shade1"]=arc(base,canopy-.244,rx)
    pts["shade2"]=arc(arcend,canopy-.244,rx)
    pts["shadew"]=arc(base,canopy,rwall)
    pts["shadej"]=arc(arcend,canopy,rwall)
    return pts
