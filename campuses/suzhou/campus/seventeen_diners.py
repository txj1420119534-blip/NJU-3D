"""Small removable groups at the dining tables. Local front is positive X."""
from math import pi
from figures import eating


def guest(m,k):
    eating(m,k)
    for dy in (-.009,.009):
        m.tube('oak',(.412,.194+dy,1.039),(.61,.041+dy,.901),.006,n=5)
    m.box('green17',.613,.0,.833,.373,.475,.014)
    m.cylinder('ivory',.593,.004,.839,.887,.123,14)
    m.cylinder('paper',.593,.004,.881,.895,.102,14)
    for y,c in [(-.173,'green_lane'),(.18,'ribbon17')]:
        m.cylinder(c,.651,y,.841,.952,.046,10)
        m.cylinder('oak',.651,y,.948,.956,.037,10)


def install(patrons,tables,floor):
    for j,(x,y) in enumerate(tables):
        if (j+2*floor)%3:continue
        for side in ((-1,1) if j%2 else (1,)):
            code=(j//3+floor*2+(1 if side>0 else 0))%6
            patrons(code,x+.383*(1 if j%2==0 or side>0 else -1),y+side*.781,-side*pi*.5)
