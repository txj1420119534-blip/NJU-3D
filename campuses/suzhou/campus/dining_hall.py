"""19 main stair, dining rooms, garden and penthouses.

The programme and all interior circulation are inferred. The stairs
connect all storeys in the model, including the service roof.
"""
from itertools import pairwise
from math import pi
import shapely as sh
from dining_frame import (part,AX,DECK,LEVELS,LO,HI,END,OUT,IN,SOUTH,NORTH,
                          point,shell)


def stairs(p):
    for level,(z,h) in enumerate(pairwise(LEVELS)):
        rise=(h-z)*.5
        m=z+rise
        p.stair('step',LO,OUT,z,HI-LO,2.24,rise,17,0.,'lounge19',.311)
        p.stair('step',HI,IN,m,HI-LO,2.24,rise,17,pi,'lounge19',.311)
        p.slab('terrazzo',HI-.041,SOUTH,END+.042,NORTH,m-.409,m)
        for y in (OUT-1.063,OUT+1.012):
            p.rail((LO,y,z+.172),(HI,y,m+.045),1.082,1.23,'rail19',True)
        for y in (IN-1.012,IN+1.063):
            p.rail((HI,y,m+.172),(LO,y,h+.045),1.082,1.23,'rail19',True)
        for y in (NORTH-.072,SOUTH+.071):
            p.rail((HI,y,m),(END-.124,y,m),1.126,1.182,'rail19',True)
            p.rail((LO-.034,y,h),(END+.013,y,h),1.196,1.222,'rail19',True)
        for high in (m,h):
            p.rail((END-.061,SOUTH,high),(END-.061,NORTH,high),1.153,1.04,'rail19',True)
        if level==2:
            p.rail((LO+.046,SOUTH,h),(LO+.046,OUT+1.069,h),1.197,1.,'rail19',True)
        p.box('pier19',HI+.647,(OUT+IN)/2,m-.429,1.342,4.535,.147)
        p.box('light',HI+.713,(OUT+IN)/2,m-.514,.058,4.446,.034)
        for i in range(17):
            x=LO+(i+.5)*(HI-LO)/17
            r=z+(i+1)*rise/17
            for y,k in ((OUT,r),(IN,h-(i)*rise/17)):
                p.box('seam19',x,y,k-.128,.115,2.255,.027)
    for y in (OUT-1.228,IN+1.228):
        p.box('porcelain19',END+.299,y,DECK/2,.403,.413,DECK)
        for z in LEVELS:
            p.box('pier19',END+.299,y,z+.489,.462,.441,.812)


def room(p):
    # Six transverse rows. The solid serving strip replaces one column line.
    for u in (73.391,81.813,91.982):
        for y in (135.482,147.386,155.294,166.588,178.126,189.227):
            if u==73.391 and y>166.:continue
            for j,(z,h) in enumerate(pairwise(LEVELS)):
                p.cylinder('ivory',u,y,z,h,.316,14)
                p.cylinder('alloy',u,y,z,z+.316,.341,14)
                p.cylinder('lunch19',u,y,h-.871,h-.764,.438,14)
    for j,(z,h) in enumerate(pairwise(LEVELS)):
        # A slatted canopy, rail lighting and return slots. Clear the stairwell.
        for y in (135.482,147.386,155.294,166.588,178.126,189.227):
            u=95.578 if y>170. else 101.227
            p.slab('ivory',67.859,y-.338,u,y+.338,h-1.113,h-.448)
            for x in (76.829,86.934,94.127):
                p.box('alloy',x,y,h-1.202,1.87,.754,.207)
                for k in range(6):
                    p.box('charcoal',x,y-.224+k*.091,h-1.323,1.643,.044,.042)
        for x in (70.33,78.,85.635,90.213,94.42):
            for a,b in [(131.772,139.883),(146.97,165.34),(166.96,191.461)]:
                p.box('oak',x,(a+b)/2,h-.879,.166,b-a,.269)
                p.box('light',x,(a+b)/2,h-1.033,.091,b-a,.051)
        for k in range(20):
            x=76.471+.31*k
            p.slab('lounge19',x,167.661,x+.119,183.114,h-1.004,h-.522)
        for x in (75.113,86.348,93.859):
            for y in (157.826,168.531,175.813,183.51):
                p.tube('rail19',(x,y,h-1.674),(x,y,h-.535),.022,.022,6)
                p.cylinder('lunch19',x,y,h-1.834,h-1.674,.332,10)
                p.cylinder('light',x,y,h-1.862,h-1.819,.252,12)
        # Link a run of real serving bays to their screened back-of-house.
        p.slab('lunch19',68.194,165.971,70.518,190.381,z,h-.81)
        p.slab('oak',70.476,165.894,73.031,166.191,z,z+3.835)
        p.slab('oak',70.476,188.912,73.031,189.311,z,z+3.835)
        p.slab('opal19',72.986,165.981,73.282,189.287,z+3.526,h-.722)


def furniture(s):
    # Use the same modelled campus furniture as canteen 16. Dedicated
    # prototypes keep the exported asset independent of that building.
    from canteen16 import lunch,booth,counter
    def proto(key,title,fn):
        p=s.part('04_science','canteen_19_'+key,'十九食堂 · '+title,
                 tags=(39,),proto=True,level=1)
        fn(p)
        return p
    table=proto('table','四人桌',lunch)
    banquette=proto('bench','软座与种植箱',booth)
    line=proto('service','选餐窗口',counter)
    def put(p,x,y,z,a=0.):p.add(*point(x,y,z),AX+a)
    shape=sh.Polygon(shell()).buffer(-1.318)
    for j,z in enumerate(LEVELS[:3]):
        for i in range(4):
            put(line,72.798,169.041+5.663*i,z)
        # Leave a continuous cross aisle at each entrance.
        for y in (134.017,137.649,141.284,145.147,148.692,156.921,167.892,
                  171.58,175.322,179.21,183.074,187.125,190.674):
            for x in (76.036,79.014,81.774,88.97,94.824,97.552,100.331):
                if y<146 and x<82.8:continue
                if y==167.892 and x>93.:continue
                if min(abs(b-y) for b in (135.482,147.386,155.294,166.588,178.126,189.227))<1.588 and x==81.774:continue
                if shape.contains(sh.Point(x,y)):put(table,x,y,z)
        for x,y in [(99.672,154.04),(96.368,167.13)]:
            put(banquette,x,y,z,pi/2)
    s.meta['refectory'].update(tables=len(table.transforms),booths=len(banquette.transforms),
                              counters=len(line.transforms))


def build(s):
    p=part(s,'canteen_19_hall','通廊、取餐厅与折返梯')
    stairs(p)
    room(p)
    furniture(s)
