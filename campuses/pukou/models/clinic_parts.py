"""Reusable sashes and structural details at 3-08. Outside is local -Y."""
from math import pi

from library import conditioner
import clinic as s

W=-pi/2
E=pi/2
N=pi


def sash(p,w,h,glass="pane1",divide=True,fan=.48,bars=False,hood=False):
    """Shallow steel surround, separate transom light and opening leaves."""
    a=w*.5
    p.box(0,-.034,h/2,w+.092,.087,h+.103,"shadowline")
    p.box(0,-.083,h/2,w,.029,h,glass)
    p.box(0,-.111,-.022,w+.155,.276,.068,"lintel")
    strip="metal" if not bars else "brushed"
    for side in (-1,1):
        p.box(side*(a-.019),-.116,h/2,.045,.088,h,strip)
    for z in (.018,h-.018):
        p.box(0,-.116,z,w,.09,.046,strip)
    top=h-fan if fan else h
    if divide:
        p.box(0,-.121,top*.5,.048,.087,top,strip)
    if fan:
        p.box(0,-.114,top+fan*.5,w-.072,.035,fan-.046,"pane0")
        p.box(0,-.141,top,w,.088,.057,strip)
    if bars:
        n=round(w/.144)
        for k in range(n+1):
            p.box(-a+w*k/n,-.202,h/2,.022,.039,h+.09,"chrome")
        for z in (.31*h,.745*h):
            p.box(0,-.219,z,w+.08,.044,.031,"chrome")
    if hood:
        p.box(0,-.266,h+.131,w+.19,.573,.129,"pale")
        p.box(0,-.509,h+.168,w+.22,.112,.084,"stone")


class Stock:
    def __init__(self,c):
        self.c=c
        self.bank={}

    def shape(self,token,kind,fn,detail=1):
        if token not in self.bank:
            p=self.c.part(s.KEY,kind+str(len(self.bank)),detail)
            fn(p)
            self.bank[token]=p
        return self.bank[token]

    def light(self,x,y,z,angle,w=1.96,h=1.87,glass="pane1",divide=True,fan=.46,bars=False,hood=False):
        key=w,h,glass,divide,fan,bars,hood
        p=self.shape(key,"sash",lambda p:sash(p,*key))
        self.c.instance(p,x,y,z,angle)

    def fan(self,x,y,z,angle,double=False):
        p=self.shape(("fan",double),"cooler",lambda p:conditioner(p,0,-.335,0,0.,double),2)
        self.c.instance(p,x,y,z,angle)


def envelope(c):
    # Closed wards. Draw the terminal traces as their own meshes, and leave
    # the centre of the terrace hollow. It is modelled in clinic_entry.
    for name,shape,cap,curb,skin,deck in zip(
            ("ward","north","tower"),s.polygons(),(s.TOP,s.LOW,s.HIGH),(.847,.591,.674),
            (s.WALL,s.NORTH_WALL,s.WALL),("bluebrick2","clinic_brown","bluebrick1")):
        p=c.part(s.KEY,name)
        roof=c.part(s.KEY,name+"_cap")
        z=cap-curb
        p.prism(shape,s.BASE,z-.119,skin)
        inner=shape.buffer(-.213,join_style="mitre")
        roof.prism(inner,z-.119,z,deck)
        face=shape.difference(inner)
        rim=shape.buffer(.022,join_style="mitre").difference(shape.buffer(-.235,join_style="mitre"))
        if name=="north":
            from shapely import box
            exit_=box(s.NOTCH+.036,s.NS-.118,s.BX+.024,s.NS+.255)
            face=face.difference(exit_)
            rim=rim.difference(exit_)
        roof.prism(face,z-.119,cap-.046,skin)
        roof.prism(rim,cap-.046,cap,"porcelain")
        if name=="north":
            # Keep the warm street frontage at 3-08. Above the garden
            # in 2-17 b and 3-05 l the return is off-white.
            from materials import MAT
            for item in (p,roof):
                for i,tri in enumerate(item.faces):
                    if item.materials[i]!=MAT[s.NORTH_WALL]:continue
                    if min(item.vertices[k][0] for k in tri)>s.NOTCH-.36:
                        item.materials[i]=MAT["clinic_fascia"]
    def area(x0,x1,y0,y1,top):
        c.obstacle(s.KEY,(x0+x1)*.5,(y0+y1)*.5,x1-x0,y1-y0,s.BASE,top-s.BASE)
    area(s.WEST,s.RETURN,s.SOUTH,s.BACK,s.TOP)
    area(s.RETURN,s.EAST,s.STEP,s.BACK,s.TOP)
    area(s.WEST,s.TW,s.BACK,s.FRONT_N,s.TOP)
    area(s.ELBOW,s.TE,s.TS,s.KNEE,s.HIGH)
    area(s.TW,s.TE,s.KNEE,s.TN,s.HIGH)
    area(s.NW,s.NOTCH,s.END,s.NN,s.LOW)
    area(s.NOTCH,s.NE,s.NS,s.NN,s.LOW)
    area(s.ENTRY,s.NOTCH,s.TIP,s.END,s.LOW)


def vents(c):
    p=c.part(s.KEY,"rooftop",1)
    for x,y in ((-579.84,73.58),(-582.36,74.42),(-582.58,79.16),(-579.92,78.07)):
        z=s.TOP-.847
        p.box(x,y,z+.373,.82,.79,.754,"wall")
        p.box(x,y,z+.746,.91,.898,.116,"pearl")
        p.box(x,y-.401,z+.522,.598,.036,.171,"shadowline")
    p.box(-603.96,77.75,15.83,1.71,1.117,1.721,"clad")
    for j in range(8):
        p.box(-603.08,77.76,15.43+j*.129,.066,.824,.046,"rail")
    for x in (-598.83,-591.13,-580.22):
        for z in (4.,7.446,10.682):
            p.box(x,s.NS-.097,z,.179,.227,.081,"ash1")
        p.tube((x,s.NS-.118,2.73),(x,s.NS-.118,s.LOW+.26),.064,"ash1",9)
        p.tube((x,s.NS-.118,s.LOW+.26),(x,s.NS+.51,s.LOW+.26),.064,"ash1",9)
