"""B's lower south ring. Screen corners are distinct from those of the tall bank."""
import shapely as sh
from contour import extrude
from facade import glazed
from two_skin import initials,ribbon
from two_frame import part,FLOORS,BACK,EXTENT,E,ANNEX_X,ANNEX_Y


def build(s,park):
    p=part(s,'two_annex','B 栋南附楼')
    x,y=ANNEX_X,ANNEX_Y
    X=137.127
    edge=sh.box(x,y,E+.12,BACK).union(sh.box(E-.4,y,X,EXTENT))
    court=sh.box(91.83,-304.771,121.18,-289.685)
    shape=edge.difference(court)
    extrude(p,'inside',shape,-.138,FLOORS[4]-.182)
    extrude(p,'pearl',shape,FLOORS[4]-.221,FLOORS[4]+.043)
    f=sh.orient_polygons(shape)
    for i,ring in enumerate([f.exterior,*f.interiors]):
        for a,b in zip(ring.coords,ring.coords[1:]):
            if b[1]==a[1] and (a[1]==BACK or a[1]==EXTENT):continue
            if a[0]==b[0] and a[0]==E+.12:continue
            ribbon(p,a,b,end=4,inner=bool(i))
            p.wall('two_silver',a,b,FLOORS[4]+.419,20.281,.363)
            p.wall('lab_band',a,b,20.254,20.398,.522)
    initials(p,'B',x+2.167,y-.829,18.907,-1)
    # Return around three sides of a small roof court.
    l,r=84.171,130.517
    v,V=-309.934,-290.718
    a,b=FLOORS[4],26.462
    for start,end in [((l,v),(r,v)),((r,v),(r,V)),((l,V),(l,v))]:
        glazed(p,start,end,a,b,3.69,'lab_mesh','lab_rib',mull=.212,cross=4)
        p.wall('lab_cap',start,end,b-.197,b,.373)
    for x0,x1 in ((l+.367,91.66),(121.418,r-.351)):
        p.slab('alum',x0,v+.53,x1,V,a,26.055)
        p.slab('mist',x0-.076,v+.396,x1+.062,V+.065,26.05,b+.013)
        p.slab('pearl',x0+.569,V-6.256,x1-.382,V-.363,b,b+.563)
    p.slab('tar',91.419,-305.498,121.651,-309.518,a,23.576)
    for i in range(7):
        p.box('lab_rib',94.18+3.88*i,-307.039,24.439,3.251,2.556,1.889)
    p.slab('walk',91.311,-305.475,122.004,-288.668,-.116,.036)
    for i in range(4):
        u=96.546+6.318*i
        p.cylinder('stone',u,-298.377,.025,.338,2.796,19)
        p.cylinder('lawn',u,-298.377,.318,.377,2.511,19)
        park.local(p,'tree',u,-298.377,.372,.768*i,k=.846,conf=i)
