"""The curved white plant room, roof garden and glazed northern lantern."""
from math import dist
from random import Random
import shapely as sh
from facade import glazed,local
from plants import bulb,spray
from dining_ribbons import edges
from dining_frame import (part,service,kiosk,DECK,outline,A,E,G,N,P,C,D,J,W,
                          X,Q,K,L,Z,point)
from terrain import fill

ACCESS=136.947


def rim(p):
    rng=Random(193114)
    shell=sh.Polygon(outline())
    inset=shell.buffer(-.476,join_style=2)
    r=list(inset.exterior.coords)
    for a,b in zip(r,r[1:]):
        p.wall('brim19',a,b,DECK-.012,Z+.036,.267,.071)
        p.rail((*a,Z-.124),(*b,Z-.124),.925,1.751,'seam19',True)
    # Planters leave an open path from all doors to the lookout.
    strip=shell.buffer(-.821,join_style=2).difference(shell.buffer(-2.236,join_style=2))
    areas=[sh.box(70.,124.,79.508,135.),sh.box(86.817,124.,109.626,139.098),
           sh.box(94.701,142.,110.,157.91),sh.box(91.261,167.,109.,178.71),
           sh.box(72.,190.,96.24,198.)]
    for i,r in enumerate(areas):
        bed=strip.intersection(r)
        for z,mat in [(DECK+.341,'earth'),(DECK+.382,'green')]:
            fill(p,mat,bed,z)
        for geo in sh.get_parts(bed):
            if geo.area<.3:continue
            line=list(geo.exterior.coords)
            for a,b in zip(line,line[1:]):
                if dist(a,b)<.01:continue
                p.wall('ivory',a,b,DECK,DECK+.411,.148,.031)
            b=geo.buffer(-.323)
            if b.is_empty:continue
            for j in range(round(geo.length*.31)):
                v=geo.exterior.interpolate(j*1.56)
                pt=sh.shortest_line(v,b).coords[-1]
                t=DECK+.635+.075*(j%3)
                colours=('fir','gan','lime19') if j%5 else ('green','gan','flax')
                bulb(p,colours,*pt,t,.412,.377,.357,7,4,rng,.165)
                for k in range(7):
                    spray(p,(*pt,t+.247),k*.87+.31*j,colours,rng,8,.405)


def penthouse(p):
    def wall(a,b):
        p.wall('porcelain19',a,b,DECK,C-.279,.318,.027)
        p.wall('brim19',a,b,DECK-.098,Z,.383,.018)
        n=max(1,round(dist(a,b)/1.432))
        for j in range(n):
            p.box('seam19',*local(a,b,dist(a,b)*j/n,.157),(Z+C)/2,.022,.036,C-Z)
    r=service()
    for i,(a,b) in enumerate(edges(r)):
        if i==1:
            u=(D,ACCESS-1.418)
            v=(D,ACCESS+1.418)
            wall(a,u)
            wall(v,(D,J-2.431))
            p.wall('porcelain19',u,v,DECK+2.642,C-.224,.338,.066)
            p.wall('pier19',u,v,DECK+2.531,DECK+2.803,.512)
            for q in (u,v):
                p.box('rail19',*q,DECK+1.36,.634,.157,2.736)
            glazed(p,(D,J-2.432),(D,J),DECK,DECK+2.674,1.238,'greyblue','rail19',cross=0)
            p.wall('porcelain19',(D,J-2.441),(D,J),DECK+2.647,C-.188,.323)
        elif i==7:
            glazed(p,a,b,DECK,DECK+2.641,1.127,'greyblue','rail19',cross=0)
            p.wall('porcelain19',a,b,DECK+2.624,C-.211,.323)
        else:
            wall(a,b)
        if i in (0,10):
            # Short, capped concrete bases at the corners read in G07.
            p.slab('brim19',b[0]-.228,b[1]-.216,*b,Z-.39,Z)
    p.prism('brim19',r,C-.325,C)

    for x in (72.967,79.638):
        p.slab('seam19',x,Q+.164,x+.093,L-.188,C,C+.121)
        p.slab('porcelain19',x-.046,Q+.13,x+.173,L-.159,C+.094,C+.144)
    for x in (71.438,78.363,84.73):
        for y in (135.827,141.97,147.69):
            p.box('light',x,y,C-.385,.462,2.73,.072)
    # A service enclosure is independent of the southern landing.
    p.slab('brim19',W+2.836,153.613,83.919,164.286,DECK,C-.336)
    for j in range(11):
        p.box('alloy',76.43,153.187,DECK+.951+j*.218,3.17,.074,.086)


def lantern(p):
    top=kiosk()
    p.prism('porcelain19',top,P-.359,P)
    ring=[(A+1.288,E+1.522),(G-1.198,E+1.522),(G-1.198,N-3.421),
          (G-3.548,N-1.313),(A+1.288,N-1.313)]
    for j,(a,b) in enumerate(edges(ring)):
        p.wall('rail19',a,b,P-.641,P-.357,.231)
        if j:
            glazed(p,a,b,DECK,P-.568,1.364,'veilglass','alloy',cross=0)
        else:
            glazed(p,a,(83.493,a[1]),DECK,P-.568,1.363,'veilglass','alloy',cross=0)
            glazed(p,(86.887,b[1]),b,DECK,P-.568,1.327,'veilglass','alloy',cross=0)
        p.cylinder('porcelain19',*a,DECK,P-.274,.192,12)
    # Dark glazing divided by two longitudinal members is visible from V125.
    p.slab('rail19',A+1.042,E+2.14,G-3.143,N-.884,P,P+.272)
    for j in range(6):
        p.box('sky',A+1.708+1.394*j,(E+N+1.21)/2,P+.287,1.302,N-E-3.247,.143)
    for x in (A+2.621,G-2.784):
        p.box('oak',x,E+5.49,DECK+.428,1.132,3.13,.113)
        for g in (-1.,1.):
            p.box('rail19',x,E+5.49+g*1.228,DECK+.193,.983,.193,.386)


def build(s):
    p=part(s,'canteen_19_roof','曲墙、花园及玻璃亭')
    penthouse(p)
    lantern(p)
    rim(p)
