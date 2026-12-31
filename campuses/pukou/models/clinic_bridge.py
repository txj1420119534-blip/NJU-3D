"""Two flights visible in 3-05. Landing subdivisions are provisional."""
import clinic as h
from foresteps import slope
from clinic_parts import E
from details import handrail


def flight(p,detail,x0,x1,y0,y1,z0,z1,n):
    step=(y1-y0)/n
    rise=(z1-z0)/n
    slope(p,x0,x1,y0,y1,z0-.213,z1-.213,z0,z1,"concrete")
    for j in range(n):
        y=y0+j*step
        z=z0+j*rise
        p.block(x0,x1,y,y+step,z-.014,z+rise,"stair")
        detail.box((x0+x1)/2,y-.004,z+rise-.014,x1-x0+.018,.039,.035,"stone")
    for x in (x0+.04,x1-.04):
        slope(p,x-.063,x+.063,y0,y1,z0-.258,z1-.258,z0+.162,z1+.162,"porcelain")
        for i in range(7):
            y=y0+(y1-y0)*i/6
            z=z0+(z1-z0)*i/6
            detail.cyl(x,y,z+.117,.031,.981,"metal",7)
        for dz in (.366,.647,1.081):
            detail.tube((x,y0,z0+dz),(x,y1,z1+dz),.029 if dz<1 else .052,"rail",7)


def build(c,t):
    p=c.part(h.KEY,"bridge")
    f=c.part(h.KEY,"escape_rails",1)
    p.block(h.CORE,h.BX,h.TN,h.BY,h.BRIDGE-.237,h.BRIDGE,"concrete")
    for x in (h.CORE+.106,h.BX-.127):
        p.box(x,(h.TN+h.BY)*.5,h.BRIDGE-.341,.216,h.BY-h.TN,.362,"wall")
    for x,y in ((h.BX-.158,h.BY-.165),(h.BX-.165,h.NS-.382)):
        p.box(x,y,4.964,.227,.246,4.774,"wall")
    handrail(f,(h.BX-.066,h.TN),(h.BX-.066,h.BY),h.BRIDGE,1.058,1.27)
    t.light(h.CORE,89.192,h.BRIDGE+.769,E,2.061,1.963,"pane1",True,.461)
    t.light(h.CORE,89.368,h.SILL+.047,E,3.821,2.647,"pane0",True,.587)
    t.fan(h.CORE,86.671,h.BRIDGE+.223,E)
    x0,x1=h.NOTCH+.059,h.BX-.052
    top=h.LOW-.591
    landing=h.NS-.334
    flight(p,f,x0,x1,h.BY,landing,h.BRIDGE,top,18)
    p.block(x0,x1,landing,h.NS+.215,top-.216,top,"concrete")
    # The lower run stops at an intermediate landing. No unverified
    # continuation inside the ward is used as a navigation shortcut.
    z=6.956
    y=h.NS-1.185
    flight(p,f,x0,x1,90.89,y,h.ROAD,z,23)
    p.block(x0,x1,y,h.NS,z-.247,z,"concrete")
    t.light((x0+x1)/2,h.NS,z,0,1.246,2.594,"pane1",True,.433)
    c.obstacle(h.KEY,(x0+x1)/2,(90.89+h.NS)/2,x1-x0,h.NS-90.89,h.GRADE,top-h.GRADE)
    c.obstacle(h.KEY,(h.BX+h.CORE)/2,(h.BY+h.TN)/2,h.BX-h.CORE,h.BY-h.TN,h.BRIDGE-.525,1.57)
