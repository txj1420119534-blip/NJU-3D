"""West stand edges, handrails, coping stones and movement joints.

The pale parapet and muted green guards are visible in the rear and
south views. Post spacing, riser details and edge protection are estimates.
"""
from math import atan2,ceil,hypot

import inlet
import press as r
from press import xy,DECK,LOWEST,KEY,YARD,Y,OUT,POST,LAND,WALL


def line(c,p,a,b,offset=0.,tone="rig_green",high=1.041,block=True,full=False):
    x,y,z=a
    dx,dy,dz=(u-v for u,v in zip(b,a))
    length=hypot(dx,dy)
    n=max(1,ceil(length/1.481))
    def pos(t,h):return x+t*dx,y+t*dy,z+t*dz+h
    for h,size in ((high,.034),(high-.167,.022),(offset+.147,.024)):
        p.tube(pos(0.,h),pos(1.,h),size,tone,10 if size>.03 else 8)
    for i in range(n+1):
        t=i/n
        # Stair shoes extend below the interpolated guard centre.
        base=offset-(.237 if abs(dz)>.01 else .086)
        p.tube(pos(t,base),pos(t,high),.031,tone,10)
        if not dz:p.cyl(*pos(t,offset-.016),.069,.066,"chrome",10)
    if full:
        for i in range(8*n):
            if i%8:
                p.tube(pos(i/(8*n),offset+.146),pos(i/(8*n),high-.166),.011,tone,6)
    if block:
        c.obstacle(KEY,x+dx*.5,y+dy*.5,length,.07,min(z,z+dz)-.093,
                   abs(dz)+high+.122,atan2(dy,dx))


def apron(c,p,d):
    end=Y-LAND
    start=Y+LAND
    def band(depth,y,h,z):
        a,b=xy(depth,end),xy(depth,start)
        p.girder(a,b,z,z+h,y,"white_tile")
    # Two strong horizontal edges. Keep the returned lip on the raised
    # deck, exposing the stair below from the pitch side.
    k=OUT+.056
    band(k,.168,.352,DECK-.062)
    for z,m,w,h in ((DECK+.277,"stone",.236,.067),(DECK-.304,"clad",.211,.063),
                    (LOWEST+.02,"slate",.173,.172),(DECK-.189,"granite",.193,.035)):
        p.girder(xy(k,end),xy(k,start),z,z+h,w,m)
    line(c,d,xy(k,end+.067,DECK),xy(k,start-.067,DECK),.337,
         high=1.057,block=False,full=True)
    for i in range(1,18):
        y=end+(start-end)*i/18
        x=r.toe(y)-OUT+.009
        d.box(x,y,(DECK+LOWEST-.107)*.5,.024,.014,DECK-LOWEST-.291,"cool")
    for side in (-1,1):
        t=Y+side*(LAND-.057)
        a,b=xy(k,t,DECK),xy(-.017,t,DECK)
        p.girder(a,b,DECK-.023,DECK+.326,.145,"porcelain")
        line(c,d,a,b,.321,"rig_green",1.059,full=True)
        # Handrails descend onto the track. They sit outside the clear
        # width of the access walk, with free approaches at both ends.
        for D in (.031,r.SET-.076):
            line(c,d,xy(D,t,DECK),xy(D,Y+side*(LAND+r.RUNG*r.TREAD+.043),LOWEST))
    h=POST-r.WING*.5-.04
    a,b=xy(WALL+.075,Y-h,YARD),xy(WALL+.075,Y+h,YARD)
    p.girder(a,b,YARD-.159,YARD+.478,.186,"white_tile")
    p.girder(a,b,YARD+.455,YARD+.519,.231,"stone")
    d.girder(a,b,YARD-.176,YARD-.102,.228,"concrete")
    line(c,d,xy(WALL+.075,Y-h+.071,YARD),xy(WALL+.075,Y+h-.071,YARD),.51,high=1.034,full=True)
    for j in range(1,12):
        y=Y-h+2*h*j/12
        d.box(r.toe(y)-WALL+.009,y,(YARD+DECK-.127)/2,.033,.018,YARD-DECK-.187,"cool")
    for side in (-1,1):
        v=Y+side*POST
        for sign in (-1,1):
            t=v+sign*(r.WING*.5-.075)
            a=xy(WALL+.012,t,DECK+.092)
            b=xy(WALL+(r.PEDESTAL-.505)*r.PITCH,t,inlet.top(t))
            line(c,d,a,b,full=True)
        # End returns protect the outer upper edge from the seating
        # gap down to the start of the lower flight.
        t=Y+side*(LAND-1.32)
        u=Y+side*(r.GAP-.131)
        a,b=xy(r.SET+.073,t,YARD),xy(r.SET+.073,u,inlet.top(u))
        line(c,d,a,b,tone="rig_fade",full=True)
        d.girder(a,b,YARD-.083,YARD-.012,.212,"stone")


def slab_edges(c,d):
    for a,b,start,x,w,z,h,k in r.PANELS:
        if k!="seat":continue
        # Worn pale concrete over dark risers, divided into precast
        # panels. The face is recessed from the storm lip.
        q=xy(start-.012,a,z)
        m=xy(start-.012,b,h)
        d.panel([q,(q[0],q[1],z-.086),(m[0],m[1],h-.086),m],"smoke")
        d.panel([(q[0],q[1],z-.087),(q[0],q[1],z-.099),
                 (m[0],m[1],h-.099),(m[0],m[1],h-.087)],"iron")
        n=max(1,round((b-a)/3.67))
        for j in range(1,n):
            y=a+(b-a)*j/n
            d.box(r.toe(y)-start+.012,y,z+(h-z)*j/n-.339,.026,.015,.449,"seam")
    for lo,hi,side,gaps in r.limits():
        end=lo if side>0 else hi
        t=end+side*r.OUTSIDE
        y=t+side*r.RUNG*r.TREAD
        for u in (.023,r.END_LIP-.092):
            line(c,d,xy(u,t,LOWEST),xy(u,y,DECK),tone="rail")
        line(c,d,xy(.039,y+.015*side,DECK),xy(.039,end+side*8.47,DECK),
             .067,"rail",block=False)
        # A narrow painted line follows the change of level along the
        # front. No solid barrier across any of the transverse aisles.
        for v in (lo+.082,hi-.082):
            a,b=xy(r.DEPTH-r.RUN+.178,v,inlet.top(v)),(inlet.east(v)+.298,v,inlet.top(v))
            if abs(b[0]-a[0])>.14:
                line(c,d,a,b,tone="rail")
        for centre in gaps:
            for sign in (-1,1):
                t=centre+sign*(r.WID*.5-.035)
                line(c,d,xy(r.VERGE+.029,t,DECK+.1),
                     xy(r.DEPTH-.177,t,inlet.top(t)),tone="rail")


def build(c):
    d=c.part(KEY,"balustrades",1)
    apron(c,c.part(KEY,"parapets"),d)
    slab_edges(c,d)
