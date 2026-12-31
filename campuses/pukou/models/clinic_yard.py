"""West approach and the service path behind the Pukou clinic."""
from math import pi,sin
from random import Random

from shapely import box,LineString,Point,union_all

from foresteps import slope
import clinic as h


def paving(c):
    p=c.part(h.KEY,"apron")
    with p.at(0.,0.,0.,-pi/2):
        slope(p,-108.67,-78.421,-649.75,-631.,h.BASE,h.BASE,h.apron(-649.75),h.APR,"concrete")
    front=union_all([box(-631.,78.421,h.WEST,h.END),
                     box(-631.,h.END,h.NW,108.67),box(-631.,h.FRONT_N,h.ENTRY,h.END)])
    pit=Point(-625.41,80.233).buffer(.951,quad_segs=7)
    p.prism(front.difference(pit),h.BASE,h.APR,"concrete")
    p.prism(pit,h.BASE,h.APR-.074,"soil")
    # The side connector has a short return down to the existing path.
    slope(p,-630.968,-627.717,108.67,111.869,h.BASE,h.BASE,h.APR,h.ROAD,"concrete")
    f=c.part(h.KEY,"paving_seams",2)
    for y in (79.661,83.392,87.12,90.848,94.576,98.304,102.032,105.76):
        for a,b in ((-649.28,-631.),(-631.,-624.007)):
            f.panel([(a,y-.011,h.apron(a)+.002),(b,y-.011,h.apron(b)+.002),
                     (b,y+.011,h.apron(b)+.002),(a,y+.011,h.apron(a)+.002)],"aggregate")
    for x in (-645.54,-641.34,-637.14,-632.94,-628.74,-624.54):
        f.box(x,93.542,h.apron(x)+.001,.018,30.168,.005,"aggregate")
    path=[(-570.906,52.),(-570.563,73.935),(-569.701,111.688)]
    artery=LineString(path).buffer(1.68,cap_style="flat",join_style="mitre")
    court=union_all([artery,box(-606.89,87.367,-570.,89.784),
                     box(h.EAST,73.282,-570.,75.575),box(-579.896,89.783,-577.349,h.NS),
                     box(-607.991,87.619,-605.819,91.09)])
    p.prism(court,h.BASE,h.ROAD,"walk")
    c.lanes.append(dict(name="校医院东侧",width=3.36,points=path))
    c.lanes.append(dict(name="校医院内院",width=2.417,points=[(-606.61,88.576),(-570.07,88.576)]))
    c.lanes.append(dict(name="校医院门前",width=3.538,points=[(-654.99,h.DOOR),(h.TOE,h.DOOR)]))
    # Exposed drain grilles, without extending over any stairs.
    for x,y in ((-645.74,79.63),(-632.94,104.28),(-583.03,88.521)):
        z=h.apron(x) if x<-620. else h.ROAD
        f.box(x,y,z+.008,.492,.746,.014,"shadowline")
        for k in range(11):
            f.box(x,y+(k-5)*.0691,z+.02,.435,.028,.016,"metal")


def planting(c,s):
    from landscape import broadleaf,hedge
    from avenue_plants import cedar
    from ball_grove import bare
    key=c.group("clinicGreen","校医院 · 西侧雪松与东路绿地","veg","VR 3-08 / 2-17",
                (-614.,85.),"estimated planting")
    def put(p,x,y,scale,az=0.):
        c.instance(p,x,y,s.z(x,y),az,scale)
    pine=c.part(key,"cedar")
    cedar(pine,484)
    put(pine,-630.24,76.67,1.552,.521)
    put(pine,-642.41,73.019,.816,2.63)
    fork=c.part(key,"fork")
    bare(fork,38141,False)
    # In the same view the foot of the small deciduous tree interrupts
    # the edge of the apron. Its cut-out stays separate from the canopy.
    c.instance(fork,-625.41,80.233,h.APR-.074,1.347,.498)
    for x,y,w in ((-625.41,80.233,.209),(-630.24,76.67,.811),(-642.41,73.019,.449)):
        c.obstacle(key,x,y,w,w,h.GRADE,4.01)
    t=c.part(key,"shade")
    broadleaf(t,Random(38147),0,False,True,True)
    r=Random(38143)
    # White trunk and dark island to the right of the coach in 2-17.
    # Leave the lamp and the coach visible from the south as in 3-04.
    for x,y in ((-639.925,119.687),(-640.61,115.755),(-636.15,115.755),
                (-631.69,115.755),(-627.23,115.755)):
        put(t,x,y,r.uniform(.696,.851),r.uniform(0,6))
        c.obstacle(key,x,y,.339,.339,s.z(x,y)-.18,3.86)
    for j in range(7):
        put(t,-621.048+6.51*j,61.485,r.uniform(.984,1.316),r.uniform(0,6))
    for y in (57.11,64.511,70.722):
        x=-644.38 if y>69. else -646.377
        put(t,x,y,r.uniform(.819,1.081),r.uniform(0,6))
        c.obstacle(key,x,y,.367,.367,s.z(x,y)-.18,4.21)
    shrub=c.part(key,"low")
    hedge(shrub,Random(38149),"hedge")
    for j in range(19):
        put(shrub,-646.118+j*.722,109.844,r.uniform(.803,1.156),r.uniform(0,6))
    for j in range(12):
        scale,yaw=r.uniform(1.21,2.016),r.uniform(0,6)
        if getattr(c,"minghu",False):
            # The estimated shrub mass at the north end is inside the
            # return of the gallery. Keep the walk and both ends open.
            put(shrub,-567.28+.614*j,90.79+.318*sin(j),scale*.802,yaw)
        else:put(shrub,-565.725+.184*j,91.04+.334*j,scale,yaw)


def build(c,s):
    import clinic_wings,clinic_entry,clinic_bridge
    c.group(h.KEY,"南京大学医院 · 浦口分院（全景时期）",ref="w89782144 · VR 3-08 / 3-05 / 3 / 3-13 / 2-17",
            xy=(-598.4,86.14),confidence="estimated from six stations")
    t=clinic_wings.build(c)
    clinic_entry.build(c,t)
    clinic_entry.notices(c)
    clinic_bridge.build(c,t)
    paving(c)
    planting(c,s)
    h.cameras(c)
    c.clinic=h.guide()
