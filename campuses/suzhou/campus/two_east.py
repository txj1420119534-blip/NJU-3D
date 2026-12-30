"""Stepped C/A wings. The short east arms face the public teaching building."""
import shapely as sh
from contour import extrude
from facade import glazed
from two_frame import (part,FRONT,NOTCH,RIGHT,INNER_N,INNER_S,NECK,E,ROOF,L,R,C,
                       PAR,HIGH,EXTENT,FLOORS)
from two_skin import ribbon

WEST=E+.13
CAVITY=(138.109,154.197)


def sides(shape):
    f=sh.orient_polygons(shape)
    for i,ring in enumerate([f.exterior,*f.interiors]):
        for a,b in zip(ring.coords,ring.coords[1:]):
            yield a,b,i


def crown(p,shape,z,h):
    # Pair the white roof strips with an upper band of clerestory glazing.
    extrude(p,'inside',shape,z,h-.468)
    extrude(p,'lab_band',shape,h-.484,h)
    for a,b,i in sides(shape):
        glazed(p,a,b,z+.114,h-2.003,1.447,'lab_bay','lab_mull',cross=1)
        p.wall('pearl' if i else 'lab_mull',a,b,h-2.02,h-.011,.176)
        for v in (h-2.077,h-.071):
            p.wall('two_silver',a,b,v-.039,v+.043,.324)
        u,v=a
        x,y=b
        m=max(1,round((abs(x-u)+abs(y-v))/2.974))
        for j in range(m):
            p.box('steel',u+(x-u)*j/m,v+(y-v)*j/m,h-1.029,.127,.214,2.162)
    x,y,X,Y=shape.bounds
    for i in range(1,16):
        a=x+(X-x)*i/16
        pieces=shape.intersection(sh.LineString([(a,y-.3),(a,Y+.3)]))
        for k in sh.get_parts(pieces):
            if k.length<.23:continue
            p.wall('alum',k.coords[0],k.coords[-1],h-.017,h+.084,.132)


def grilles(p,near,far,h):
    x=159.758
    length=abs(far-near)-.44
    p.box('mist',x,(near+far)/2,h+.129,8.437,length,.269)
    for j in range(2):
        u=x+3.328*(j-.5)
        p.box('two_pane',u,(near+far)/2,h+.298,3.042,length-.277,.137)
        for k in range(14):
            p.box('alum',u,(near+far)/2+length*((k+.5)/14-.5),h+.413,3.191,.091,.115)


def court(p,north):
    # z=0 is provisional. A service court is open to the sky.
    if north:
        street=INNER_N
        front=FRONT+.324
        bend=-200.792
        box=sh.box(NOTCH,front,RIGHT,bend).union(sh.box(WEST,street,NECK,C-3.6))
        box=box.union(sh.box(NOTCH,C+1.,NECK,C-4.18))
        w0,w1=-178.382,-202.065
        elevated=sh.box(NOTCH,C,R,-192.131).union(sh.box(L,C-3.6,NECK,HIGH))
        z,h=FLOORS[4],PAR
        # The short west shoulder is behind a narrow glazed connector.
        p.slab('tar',L,C-4.176,NOTCH,C,z-.126,z+.242)
        p.slab('lab_band',L,C-3.603,NOTCH,C,ROOF-.471,ROOF)
        glazed(p,(NOTCH,C),(L,C),z+.171,ROOF-.381,1.526,'two_pane','steel',cross=3)
        for x in (L+.089,NOTCH-.424):
            p.box('two_joint',x,C-1.913,(z+ROOF)/2,.184,3.762,ROOF-z)
    else:
        street=INNER_S
        front=EXTENT
        bend=-260.427
        box=sh.box(WEST,front,RIGHT,bend).union(sh.box(WEST,street,NECK,front))
        w0,w1=-249.969,-278.854
        elevated=sh.box(132.493,-290.775,178.639,-267.289)
        elevated=elevated.union(sh.box(132.493,-287.722,NECK,-245.997))
        z,h=FLOORS[5],27.056
    well=sh.box(CAVITY[0],w0,CAVITY[1],w1)
    box=box.difference(well)
    extrude(p,'inside',box,-.105,z-.167)
    extrude(p,'mist',box,z-.196,z+.057)
    for a,b,i in sides(box):
        if abs(a[0]-WEST)<.01 and abs(b[0]-WEST)<.01:continue
        ribbon(p,a,b,end=4 if north else 5,inner=i>0)
    crown(p,elevated.difference(well),z,h)
    grilles(p,w0,w1,h)
    p.slab('tar',CAVITY[0],w0,CAVITY[1],w1,-.162,.047)
    p.slab('base',CAVITY[0],w0+(w1-w0)*.237,CAVITY[1],w0+(w1-w0)*.763,
           FLOORS[1]-.362,FLOORS[1])
    y=w1+1.453 if north else w0-1.453
    p.box('lab_band',145.41,y,h-1.232,13.492,4.328,3.287)
    for i in range(5):
        p.box('lab_bay',140.55+i*2.412,y-2.211,h-1.646,1.176,.103,1.58)


def build(s):
    p=part(s,'two_c','C 栋与北侧凹口')
    court(p,True)
    y=C-2.77
    glazed(p,(NOTCH,y),(E+.079,y),.087,ROOF-.332,1.192,'two_pane','steel',cross=15)
    for x in (E+.203,NOTCH-.131):
        p.box('two_slate',x,y,ROOF*.5,.455,.497,ROOF)
    court(part(s,'two_a','A 栋与天井'),False)
